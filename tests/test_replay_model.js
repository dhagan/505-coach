const test=require("node:test"), assert=require("node:assert/strict");
const M=require("../coach/web/replay-model.js");
const fix=(ordinal,utc_us,quality="valid",lon_deg=ordinal)=>({ordinal,utc_us,quality,lon_deg,lat_deg:50});
const edge=(a,b,gap=false)=>({start_us:a.utc_us,end_us:b.utc_us,from_ordinal:a.ordinal,to_ordinal:b.ordinal,gap,gap_reason:gap?"time threshold":null,speed_mps:gap?null:2});
const fs=[fix(0,0),fix(1,10),fix(2,40),fix(3,50)];
const track={state:"verified_nonempty",source_id:"fixture",fixes:fs,edges:[edge(fs[0],fs[1]),edge(fs[1],fs[2],true),edge(fs[2],fs[3])]};
test("exact fixes, interpolation and half-open speed edges",()=>{
  assert.equal(M.sample(track,0).position_status,"observed");
  assert.equal(M.sample(track,5).position.lon_deg,0.5);
  assert.deepEqual(M.sample(track,5).position_ordinals,[0,1]);
  assert.equal(M.sample(track,5).speed_mps,2);
  assert.equal(M.sample(track,10).position_status,"observed");
  assert.equal(M.sample(track,10).speed_mps,null);
  assert.equal(M.sample(track,50).position_status,"observed");
  assert.equal(M.sample(track,50).speed_mps,null);
});
test("no gap or coverage extrapolation; ambiguous retained fix not shown",()=>{
  assert.equal(M.sample(track,20).position,null);
  assert.equal(M.sample(track,20).speed_mps,null);
  assert.equal(M.sample(track,20).position_status,"time threshold");
  assert.equal(M.sample(track,-1).position,null);
  assert.equal(M.sample(track,51).speed_mps,null);
  const ambiguous={state:"verified_nonempty",fixes:[fix(0,0,"ambiguous_duplicate")],edges:[]};
  assert.equal(M.sample(ambiguous,0).position,null);
  assert.equal(M.sample({state:"verified_empty",fixes:[],edges:[]},0).position_status,"verified_empty");
});
test("window clipping excludes gaps and preserves synchronized times",()=>{
  assert.deepEqual(M.interval({start_us:0,end_us:50},5,45),{start:5,end:45});
  assert.throws(()=>M.interval({start_us:0,end_us:50},45,5));
  assert.throws(()=>M.interval({start_us:0,end_us:50},-1,5));
  assert.deepEqual(M.segments(track,5,45).map(x=>[x.start,x.end]),[[5,10],[40,45]]);
  assert.equal(M.segments(track,5,45)[0].from.lon_deg,0.5);
  assert.deepEqual(M.segments(track,20,30),[]);
});
test("shortest longitude path across antimeridian",()=>{
  const a=fix(0,0,"valid",179), b=fix(1,10,"valid",-179);
  const s=M.sample({fixes:[a,b],edges:[edge(a,b)]},5);
  assert.equal(s.position.lon_deg,-180);
});
