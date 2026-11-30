/* Reference browser preparation for explicitly authorized media URLs.
   Not installed in Seanime or Tenji. No automatic source discovery. */
export function bufferedAhead(video, position=video.currentTime) {
  for(let i=0;i<video.buffered.length;i++) {
    if(video.buffered.start(i)<=position && video.buffered.end(i)>position) return video.buffered.end(i)-position;
  }
  return 0;
}
function waitUntil(video, predicate, signal, deadline) {
  return new Promise((resolve,reject)=>{
    let timer;
    function done(error) {
      clearTimeout(timer); signal?.removeEventListener('abort',cancel);
      if(error) reject(error); else resolve();
    }
    function cancel(){done(new Error('Preparation cancelled'));}
    function check(){
      if(signal?.aborted)return cancel();
      if(video.error)return done(new Error('Media error'));
      if(performance.now()>=deadline)return done(new Error('Preparation timed out'));
      if(predicate())return done();
      timer=setTimeout(check,40);
    }
    signal?.addEventListener('abort',cancel,{once:true});check();
  });
}
export function releaseVideo(video) {
  video.pause();video.removeAttribute('src');video.load();
}
export async function prepareVideo(video,url,{position=0,minBuffer=3,timeoutMs=5000,signal}={}) {
  if(!Number.isFinite(position)||position<0||!Number.isFinite(minBuffer)||minBuffer<.5||minBuffer>10||!Number.isFinite(timeoutMs)||timeoutMs<100||timeoutMs>15000)throw new Error('Invalid preparation limits');
  const deadline=performance.now()+timeoutMs;
  if(signal?.aborted)throw new Error('Preparation cancelled');
  video.pause();video.preload='auto';video.src=url;video.load();
  try {
    await waitUntil(video,()=>video.readyState>=1,signal,deadline);
    if(!Number.isFinite(video.duration)||position+minBuffer>video.duration)throw new Error('Insufficient media duration');
    if(Math.abs(video.currentTime-position)>.01)video.currentTime=position;
    await waitUntil(video,()=>!video.seeking && video.readyState>=3 && Math.abs(video.currentTime-position)<=.04 && bufferedAhead(video,position)>=minBuffer,signal,deadline);
    return {video,position,bufferedSeconds:bufferedAhead(video,position)};
  }catch(error){releaseVideo(video);throw error;}
}
export async function firstReady(candidates,{timeoutMs=5000,minBuffer=3,signal}={}) {
  if(!Array.isArray(candidates)||candidates.length<1||candidates.length>2||new Set(candidates.map(x=>x.video)).size!==candidates.length)throw new Error('Expected one or two distinct approved candidates');
  const ctrls=candidates.map(()=>new AbortController());
  const abortAll=()=>ctrls.forEach(c=>c.abort());
  if(signal?.aborted)throw new Error('Preparation cancelled');
  signal?.addEventListener('abort',abortAll,{once:true});
  try {
    const attempts=candidates.map((c,i)=>prepareVideo(c.video,c.url,{position:c.position??0,timeoutMs,minBuffer,signal:ctrls[i].signal}).then(result=>({...result,index:i})));
    const winner=await Promise.any(attempts);
    if(signal?.aborted)throw new Error('Preparation cancelled');
    for(let i=0;i<candidates.length;i++)if(i!==winner.index){ctrls[i].abort();releaseVideo(candidates[i].video);}
    await Promise.allSettled(attempts);
    return winner;
  } catch(error) {
    abortAll();candidates.forEach(c=>releaseVideo(c.video));throw error;
  } finally {signal?.removeEventListener('abort',abortAll);}
}
