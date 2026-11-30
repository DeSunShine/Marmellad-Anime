"""Marmellad Instant: verified byte-range preparation for authorized media.

Source callbacks read a specified range from a caller-owned representation.
No URL discovery, torrent fetching, authentication or player integration.
A trusted digest manifest must come from an authorized, complete reference.
"""
from collections import OrderedDict
from dataclasses import dataclass
from hashlib import sha256
from threading import RLock
import math

@dataclass(frozen=True)
class Representation:
    media_id: str
    episode: int
    cut_id: str
    audio_id: str
    size: int
    chunk_size: int
    hashes: tuple
    def __post_init__(self):
        if not all((self.media_id,self.cut_id,self.audio_id)) or self.episode<1 or self.size<1:
            raise ValueError("Missing representation identity")
        if not 1024<=self.chunk_size<=1024*1024:
            raise ValueError("Chunk size outside safe bounds")
        if len(self.hashes)!=math.ceil(self.size/self.chunk_size):
            raise ValueError("Incomplete trusted digest manifest")
        if any(not isinstance(h,str) or len(h)!=64 or any(c not in '0123456789abcdef' for c in h) for h in self.hashes):
            raise ValueError("Invalid digest")
    def span(self,index):
        if not 0<=index<len(self.hashes):raise IndexError(index)
        start=index*self.chunk_size
        return start,min(self.chunk_size,self.size-start)

def manifest_from_bytes(data,media_id,episode,cut_id,audio_id,chunk_size=65536):
    if not 1024<=chunk_size<=1024*1024:raise ValueError("Invalid chunk size")
    return Representation(media_id,episode,cut_id,audio_id,len(data),chunk_size,
        tuple(sha256(data[i:i+chunk_size]).hexdigest() for i in range(0,len(data),chunk_size)))

class VerifiedReader:
    """A bounded cache and source fallback; returns only digest-verified bytes."""
    def __init__(self, representation, sources, budget=8*1024*1024):
        if not 0<budget<=32*1024*1024:raise ValueError("Invalid cache budget")
        self.rep=representation
        self.sources=tuple(sources)
        if not self.sources or not all(callable(s) for s in self.sources):raise ValueError("No sources")
        self.budget=budget
        self.cache=OrderedDict()
        self.used=0
        self.lock=RLock()
        self.stats={"cache_hits":0,"verified_chunks":0,"source_failures":0}
    def chunk(self,index):
        start,length=self.rep.span(index)
        with self.lock:
            if index in self.cache:
                self.cache.move_to_end(index);self.stats["cache_hits"]+=1
                return self.cache[index]
            for source in self.sources:
                try:
                    data=source(start,length)
                    if not isinstance(data,bytes) or len(data)!=length or sha256(data).hexdigest()!=self.rep.hashes[index]:
                        raise ValueError("Representation mismatch")
                except Exception:
                    self.stats["source_failures"]+=1
                    continue
                self.stats["verified_chunks"]+=1
                if length<=self.budget:
                    while self.used+length>self.budget:
                        _,old=self.cache.popitem(last=False);self.used-=len(old)
                    self.cache[index]=data;self.used+=length
                return data
            raise IOError("No source supplied the expected verified bytes")
    def prefer_sources(self,sources):
        """Explicit handoff after the caller establishes the new source is ready."""
        sources=tuple(sources)
        if not sources or not all(callable(s) for s in sources):raise ValueError("No sources")
        with self.lock:self.sources=sources
    def prepare(self,max_bytes=2*1024*1024):
        """Warm prefix and tail (container indexes) within a fixed budget."""
        limit=min(max_bytes,self.budget,self.rep.size)
        if limit<min(self.rep.chunk_size,self.rep.size):return 0
        slots=max(1,limit//self.rep.chunk_size)
        n=len(self.rep.hashes);indices=[0]
        if slots>=2 and n>1:indices.append(n-1)
        for i in range(1,min(n-1,slots-1)):indices.append(i)
        total=0
        for i in indices:total+=len(self.chunk(i))
        return total
    def read(self,offset,length):
        """One bounded range; callers can iterate for larger requests."""
        if offset<0 or length<0 or length>4*1024*1024 or offset+length>self.rep.size:
            raise ValueError("Invalid or oversized read")
        if length==0:return b""
        end=offset+length
        first=offset//self.rep.chunk_size;last=(end-1)//self.rep.chunk_size
        data=b"".join(self.chunk(i) for i in range(first,last+1))
        start=offset-first*self.rep.chunk_size
        return data[start:start+length]

def preload_allowed(current_size,next_size,cache_capacity,system_free,additional_bytes,reserve=512*1024*1024):
    """Conservative admission for one current and one next episode.
    Current usage includes all existing media cache allocations.
    Unknown sizes must not trigger speculative downloads.
    """
    vals=(current_size,next_size,cache_capacity,system_free,additional_bytes,reserve)
    if any(not isinstance(v,int) or isinstance(v,bool) or v<0 for v in vals):return False
    if not current_size or not next_size or additional_bytes<next_size:return False
    return current_size+next_size<=cache_capacity and system_free-additional_bytes>=reserve
