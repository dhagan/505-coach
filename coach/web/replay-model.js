/* Shared replay model: no browser dependencies. */
const ReplayModel = (() => {
  const clamp = (x,a,b) => Math.min(b,Math.max(a,x));
  function lowerBound(fixes,t) {
    let lo=0,hi=fixes.length;
    while(lo<hi){const m=(lo+hi)>>1;if(fixes[m].utc_us<t)lo=m+1;else hi=m;}
    return lo;
  }
  function longitude(a,b,q) {
    const delta=((b-a+540)%360)-180;
    return ((a+q*delta+540)%360)-180;
  }
  function point(a,b,t) {
    const q=(t-a.utc_us)/(b.utc_us-a.utc_us);
    return {lat_deg:a.lat_deg+q*(b.lat_deg-a.lat_deg),lon_deg:longitude(a.lon_deg,b.lon_deg,q)};
  }
  function sample(track,t) {
    const fs=track.fixes, es=track.edges, i=lowerBound(fs,t);
    const exact=i<fs.length && fs[i].utc_us===t;
    const edge=es[exact?i:i-1];
    const active=edge && edge.start_us<=t && t<edge.end_us;
    let position=null,position_status,position_ordinals=[];
    if(exact){
      const f=fs[i]; position_ordinals=[f.ordinal];
      position_status=f.quality==="valid"?"observed":"ambiguous fix";
      if(f.quality==="valid")position={lat_deg:f.lat_deg,lon_deg:f.lon_deg};
    }else if(i===0||i===fs.length){
      position_status=fs.length?"outside track coverage":track.state;
    }else if(!active||edge.gap){
      position_status=edge?.gap_reason||"unsupported";
      if(edge)position_ordinals=[edge.from_ordinal,edge.to_ordinal];
    }else{
      position=point(fs[i-1],fs[i],t);position_status="estimated between fixes";
      position_ordinals=[edge.from_ordinal,edge.to_ordinal];
    }
    return {position,position_status,position_ordinals,
      speed_mps:active&&!edge.gap?edge.speed_mps:null,
      speed_status:active?(edge.gap?edge.gap_reason:"supported edge average"):"no active edge",
      edge:active?edge:null,source_id:track.source_id};
  }
  function interval(payload,start,end) {
    if(!Number.isSafeInteger(start)||!Number.isSafeInteger(end)||start>end||start<payload.start_us||end>payload.end_us)
      throw Error("Invalid UTC interval");
    return {start,end};
  }
  function segments(track,start,end) {
    const result=[];
    for(let i=0;i<track.edges.length;i++){
      const e=track.edges[i];
      if(e.gap||e.end_us<=start||e.start_us>=end)continue;
      const a=Math.max(start,e.start_us),b=Math.min(end,e.end_us);
      result.push({start:a,end:b,from:point(track.fixes[i],track.fixes[i+1],a),
        to:point(track.fixes[i],track.fixes[i+1],b),speed_mps:e.speed_mps});
    }
    return result;
  }
  return {clamp,sample,interval,segments};
})();
if(typeof module!=="undefined") module.exports=ReplayModel;
