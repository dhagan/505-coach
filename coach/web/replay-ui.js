(() => {
  "use strict";
  const data=JSON.parse(document.getElementById("payload").textContent), M=ReplayModel;
  const $=id=>document.getElementById(id), colors=["#57d7c5","#f5bd63","#84aaff","#f08ca5","#b6df7b","#c6a3f4"];
  const start=data.start_us,end=data.end_us, elapsed=t=>(t-start)/1e6, utc=t=>new Date(t/1000).toISOString();
  let window=M.interval(data,start,end), cursor=start, playing=false,last=0,frame=0;
  const visible=new Set(data.tracks.map(t=>t.sail));
  const tracks=()=>data.tracks.map((t,i)=>({t,c:colors[i%colors.length]})).filter(x=>visible.has(x.t.sail));
  const coords=data.tracks.flatMap(t=>t.fixes.filter(f=>f.quality==="valid"));
  const origin=coords[0]||{lat_deg:0,lon_deg:0}, cos=Math.cos(origin.lat_deg*Math.PI/180);
  const local=p=>({x:(((p.lon_deg-origin.lon_deg+540)%360)-180)*111195*cos,y:(p.lat_deg-origin.lat_deg)*111195});
  const points=coords.map(local);
  let minx=Infinity,maxx=-Infinity,miny=Infinity,maxy=-Infinity;
  for(const p of points){minx=Math.min(minx,p.x);maxx=Math.max(maxx,p.x);miny=Math.min(miny,p.y);maxy=Math.max(maxy,p.y);}
  if(!points.length)minx=miny=0,maxx=maxy=1;
  function canvas(id){
    const el=$(id),dpr=devicePixelRatio||1,w=el.clientWidth,h=el.clientHeight;
    if(el.width!==Math.round(w*dpr)||el.height!==Math.round(h*dpr)){el.width=Math.round(w*dpr);el.height=Math.round(h*dpr);}
    const ctx=el.getContext("2d");ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);return {el,ctx,w,h};
  }
  function line(ctx,x1,y1,x2,y2,color,width=1){ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke();}
  function marker(ctx,x,y,color,hollow){ctx.beginPath();ctx.arc(x,y,5,0,2*Math.PI);ctx.lineWidth=2;ctx.strokeStyle=color;ctx.fillStyle=color;if(!hollow)ctx.fill();ctx.stroke();}
  function drawMap(){
    const {ctx,w,h}=canvas("map"),scale=Math.min((w-46)/Math.max(1,maxx-minx),(h-46)/Math.max(1,maxy-miny));
    const project=p=>{const q=local(p);return {x:w/2+(q.x-(minx+maxx)/2)*scale,y:h/2-(q.y-(miny+maxy)/2)*scale};};
    ctx.font="12px system-ui";ctx.fillStyle="#9db1c6";ctx.fillText("N ↑",12,18);
    const metres=Math.max(1,Math.pow(10,Math.floor(Math.log10(60/Math.max(scale,1e-12)))));
    line(ctx,14,h-18,14+metres*scale,h-18,"#9db1c6",2);ctx.fillText(metres+" m",14,h-24);
    for(const {t,c} of tracks()){
      for(const seg of M.segments(t,window.start,window.end)){const a=project(seg.from),b=project(seg.to);line(ctx,a.x,a.y,b.x,b.y,c,1.5);}
      const s=M.sample(t,cursor);
      if(s.position){const p=project(s.position);marker(ctx,p.x,p.y,c,s.position_status!=="observed");}
    }
  }
  const knots=x=>x*1.9438444924406;
  let plot={left:44,right:0};
  function drawSpeed(){
    const {ctx,w,h}=canvas("speed"),l=44,r=w-14,b=h-28,top=16;
    plot={left:l,right:r};
    const span=Math.max(1,window.end-window.start),x=t=>l+(t-window.start)/span*(r-l);
    const segments=tracks().map(({t,c})=>({c,t,s:M.segments(t,window.start,window.end)}));
    let max=5;for(const {s} of segments)for(const e of s)max=Math.max(max,knots(e.speed_mps));
    max=Math.ceil(max/5)*5;
    const y=k=>b-k/max*(b-top);
    ctx.font="11px system-ui";ctx.fillStyle="#9db1c6";
    for(let i=0;i<=4;i++){const k=max*i/4,Y=y(k);line(ctx,l,Y,r,Y,"#26394c");ctx.fillText(k.toFixed(1),5,Y+4);}
    for(let i=0;i<=4;i++){const t=window.start+(window.end-window.start)*i/4;ctx.fillText(elapsed(t).toFixed(0)+"s",Math.min(r-30,x(t)),h-8);}
    for(const {c,s,t} of segments){
      let prior=null;
      for(const e of s){line(ctx,x(e.start),y(knots(e.speed_mps)),x(e.end),y(knots(e.speed_mps)),c,1.4);
        if(prior&&prior.end===e.start)line(ctx,x(e.start),y(knots(prior.speed_mps)),x(e.start),y(knots(e.speed_mps)),c,1.1);prior=e;}
      const v=M.sample(t,cursor).speed_mps;if(v!==null)marker(ctx,x(cursor),y(knots(v)),c,false);
    }
    line(ctx,x(cursor),top,x(cursor),b,"#edf5ff",1);
  }
  function evidence(){
    const tbody=$("evidence");tbody.replaceChildren();
    for(const {t,c} of tracks()){
      const s=M.sample(t,cursor),tr=document.createElement("tr");
      const values=[t.sail+(t.subject?" · subject":""),s.position_status+(s.position?" · "+s.position.lat_deg.toFixed(6)+", "+s.position.lon_deg.toFixed(6):""),
        s.speed_mps===null?"— "+s.speed_status:knots(s.speed_mps).toFixed(2)+" kn · edge average",
        "Fix: "+(s.position_ordinals.join(" → ")||"—")+"; speed edge: "+(s.edge?s.edge.from_ordinal+" → "+s.edge.to_ordinal:"—"),s.source_id||"—"];
      for(const [i,v] of values.entries()){const td=document.createElement("td");td.textContent=v;if(i===0)td.style.color=c;tr.append(td);}tbody.append(tr);
    }
  }
  function render(){
    $("cursor").value=String(cursor);$("time").textContent=utc(cursor);
    drawMap();drawSpeed();evidence();
  }
  function setCursor(t){cursor=M.clamp(Math.round(t),window.start,window.end);render();}
  function selectInterval(a,b){
    window=M.interval(data,a,b);$("cursor").min=String(a);$("cursor").max=String(b);$("cursor").step="1";
    $("start").value=String(elapsed(a));$("end").value=String(elapsed(b));
    $("interval").textContent=utc(a)+" → "+utc(b);
    $("error").textContent="";setCursor(cursor);
  }
  function stop(){playing=false;cancelAnimationFrame(frame);$("play").textContent="Play";}
  function tick(now){if(!playing)return;const next=cursor+(now-last)*1000*Number($("rate").value);last=now;setCursor(next);if(cursor>=window.end)stop();else frame=requestAnimationFrame(tick);}
  $("play").onclick=()=>{if(playing){stop();return;}if(cursor===window.end)setCursor(window.start);if(window.start===window.end)return;playing=true;last=performance.now();$("play").textContent="Pause";frame=requestAnimationFrame(tick);};
  $("cursor").oninput=e=>{stop();setCursor(Number(e.target.value));};
  $("speed").onclick=e=>{stop();const rect=$("speed").getBoundingClientRect(),q=M.clamp((e.clientX-rect.left-plot.left)/(plot.right-plot.left),0,1);setCursor(window.start+q*(window.end-window.start));};
  $("apply").onclick=()=>{stop();try{if($("start").value===""||$("end").value==="")throw Error("Enter both interval endpoints");selectInterval(start+Math.round(Number($("start").value)*1e6),start+Math.round(Number($("end").value)*1e6));}catch(e){$("error").textContent=e.message;}};
  $("reset").onclick=()=>{stop();selectInterval(start,end);};
  for(const [i,t] of data.tracks.entries()){
    const label=document.createElement("label"),input=document.createElement("input"),swatch=document.createElement("span");
    input.type="checkbox";input.checked=true;input.onchange=()=>{if(input.checked)visible.add(t.sail);else visible.delete(t.sail);render();};
    swatch.className="swatch";swatch.style.background=colors[i%colors.length];label.append(input,swatch,document.createTextNode(t.sail+(t.subject?" (subject)":"")));$("boats").append(label);
  }
  // Downstream reviewed-event selections will call the same contract.
  window = M.interval(data,start,end);
  globalThis.replay = Object.freeze({selectInterval:(a,b)=>{stop();selectInterval(a,b);},setCursor:t=>{stop();setCursor(t);},
    state:()=>({start:window.start,end:window.end,cursor,samples:tracks().map(({t})=>({sail:t.sail,...M.sample(t,cursor)}))})});
  new ResizeObserver(render).observe($("map"));new ResizeObserver(render).observe($("speed"));
  selectInterval(start,end);
})();
