import {test} from 'node:test';
import assert from 'node:assert/strict';
import {firstReady,prepareVideo,bufferedAhead} from './instant_player.mjs';
class FakeVideo {
  constructor(mode='ok'){this.mode=mode;this.readyState=0;this.currentTime=0;this.duration=20;this.error=null;this.seeking=false;this.paused=true;this.src='';this.end=0;this.buffered={length:1,start:()=>0,end:()=>this.end};}
  pause(){this.paused=true;}
  removeAttribute(){this.src='';}
  load(){clearTimeout(this.timer);this.readyState=0;this.end=0;this.error=null;if(!this.src)return;this.timer=setTimeout(()=>{if(this.mode==='bad')this.error={};else if(this.mode==='ok'){this.readyState=4;this.end=10;}else if(this.mode==='short'){this.readyState=3;this.end=1;}},30);}
}
test('bad source cannot block valid source',async()=>{const a=new FakeVideo('bad'),b=new FakeVideo();const r=await firstReady([{video:a,url:'bad'},{video:b,url:'good'}]);assert.equal(r.index,1);assert.equal(a.src,'');assert.equal(b.src,'good');assert.ok(r.bufferedSeconds>=3);});
test('second decoder prepares while primary continues',async()=>{const a=new FakeVideo(),b=new FakeVideo();a.paused=false;const r=await prepareVideo(b,'good',{position:2});assert.equal(r.position,2);assert.equal(a.paused,false);assert.equal(b.paused,true);assert.ok(bufferedAhead(b)>=3);});
test('insufficient buffer times out and releases',async()=>{const b=new FakeVideo('short');await assert.rejects(prepareVideo(b,'short',{timeoutMs:150}),/timed out/);assert.equal(b.src,'');});
test('cancelled race releases both',async()=>{const a=new FakeVideo('slow'),b=new FakeVideo('slow'),c=new AbortController();const p=firstReady([{video:a,url:'a'},{video:b,url:'b'}],{signal:c.signal});setTimeout(()=>c.abort(),20);await assert.rejects(p);assert.equal(a.src,'');assert.equal(b.src,'');});
