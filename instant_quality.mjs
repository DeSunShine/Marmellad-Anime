// Experimental playback policy for operator-approved media. Not integrated into Seanime/Tenji.
// Inputs must be validated by trusted media inspection. Source labels alone are not verified.
// Heuristic source/resolution weights are provisional, not objective picture quality.
// Comparable measured scores must use a common reference and metric; audio eligibility is mandatory.
// Bitrate, codec, HDR and bit depth are exposed for manual selection, not blindly ranked.
// upgradeAllowed is only permission to prepare: actual switching requires instant_sync's fine checks.
function qualityScore(c) {
  const prior={remux:35,bluray_encode:29,web_dl:25,webrip:18,hdtv:10,unknown:0};
  const source=c.sourceVerified===true?(prior[c.source]??0):0;
  const h=Number.isFinite(c.nativeHeight)?c.nativeHeight:0;
  const resolution=h>=2160?20:h>=1080?15:h>=720?9:h>=480?4:0;
  const damage=c.upscaled===true?12:0;
  const audio=c.losslessAudio===true?3:0;
  return source+resolution-damage+audio;
}
export function choosePlayback(candidates,{audioId,episodeId,mode="auto",manualId}={}) {
  if(!audioId||!episodeId||!["auto","maximum","fast","manual"].includes(mode))throw new Error("Missing playback policy");
  const eligible=candidates.filter(c=>c.authorized===true&&c.playable===true&&c.episodeId===episodeId&&c.audioVerified===true&&c.audioId===audioId);
  const comparable=eligible.length>0&&eligible.every(c=>Number.isFinite(c.visualScore)&&c.visualScore>=0&&c.visualScore<=100&&c.referenceId&&c.referenceId===eligible[0].referenceId&&c.metricId&&c.metricId===eligible[0].metricId);
  const score=c=>comparable?c.visualScore:qualityScore(c);
  const rank=[...eligible].sort((a,b)=>score(b)-score(a)||String(a.id).localeCompare(String(b.id)));
  const target=mode==="manual"?rank.find(c=>c.id===manualId):rank[0];
  const ready=rank.filter(c=>c.decoderReady===true&&Number.isFinite(c.bufferSeconds)&&c.bufferSeconds>=3);
  const sameTimeline=(a,b)=>a.id===b.id||(a.timelineVerified===true&&b.timelineVerified===true&&a.timelineId&&a.timelineId===b.timelineId);
  const initial=mode==="maximum"||mode==="manual"?ready.find(c=>c.id===target?.id):ready.find(c=>target&&sameTimeline(c,target));
  const options=rank.map(c=>({id:c.id,source:c.source??"unknown",height:c.height??null,nativeHeight:c.nativeHeight??null,bitrateMbps:c.bitrateMbps??null,codec:c.codec??null,hdr:c.hdr??null,bitDepth:c.bitDepth??null,audio:c.audio??null,score:score(c),confidence:comparable?"measured":"heuristic"}));
  return {initialId:initial?.id??null,targetId:target?.id??null,upgradeAllowed:mode==="auto"&&!!initial&&!!target&&initial.id!==target.id,options};
}
