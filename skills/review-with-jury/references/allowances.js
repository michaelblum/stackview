// All times here are Unix seconds. Keep measured and projected series separate.
const allowances = (() => {
  const clock = (t, seconds=false) => new Date(t*1000).toLocaleString(undefined,{
    month:"short",day:"numeric",hour:"numeric",minute:"2-digit",second:seconds?"2-digit":undefined
  });
  const number = n => Number(n.toFixed(2)).toLocaleString();
  const pct = n => number(n)+"%";
  const stamp = t => Date.parse(t)/1000;
  const duration = n => /5.hour|five.hour|session|300min/i.test(n) ? 5 : /week|7.day/i.test(n) ? 168 : null;
  const charts = new Map();

  function readings(row) {
    return (getRow(row.k)?.history?.[row.n] || []).map(([t,v])=>[stamp(t),100-v])
      .filter(([t,v])=>Number.isFinite(t) && v>=0 && v<=100);
  }
  function burn(points, end) {
    // Use the closest prior reading at least five minutes away to reduce rounding noise.
    const [t,left]=points[end];
    for(let i=end-1;i>=0;i--) {
      const elapsed=t-points[i][0];
      if(elapsed>=300) return {rate:(points[i][1]-left)*3600/elapsed,seconds:elapsed};
    }
    return null;
  }
  function projection(points, f, now) {
    const [at,left]=points.at(-1), reset=stamp(f?.reset);
    if (!(at<=now && now-at<=3600 && reset>now && f.rate>0 && f.samples>=3 &&
          f.minutes>=15 && left>0)) return [];
    const end=Math.min(reset,at+left*3600/f.rate);
    return [[at,left],[end,Math.max(0,left-f.rate*(end-at)/3600)]];
  }
  function estimate(line,t) {
    if (!line.length || t<line[0][0] || t>line[1][0]) return null;
    const [[x,a],[y,b]]=line;
    return a+(b-a)*(t-x)/(y-x);
  }
  function bounds(values) {
    if (!values.length) return [0,100];
    const low=Math.min(...values), high=Math.max(...values);
    const pad=Math.max(1,(high-low)*.12);
    return [Math.max(0,Math.floor(low-pad)),Math.min(100,Math.ceil(high+pad))];
  }
  function nearest(times,t) {
    let l=0,r=times.length-1;
    while(l<r) {
      const m=(l+r)>>1;
      if(times[m]<t) l=m+1;
      else r=m;
    }
    return l && t-times[l-1]<times[l]-t ? l-1 : l;
  }
  function mount(root, row, rows, horizon) {
    const query=s=>root.querySelector(s);
    const css=v=>getComputedStyle(root).getPropertyValue("--"+v).trim();
    const peers = rows.filter(r=>r.k!==row.k && duration(row.n) && duration(r.n)===duration(row.n) && readings(r).length>1);
    const candidates = [row,...peers].map(r=>{
      const data=getRow(r.k), points=readings(r);
      const forecast=data.forecast?.[r.n]?.[horizon];
      return {row:r,points,forecast,reset:stamp(forecast?.reset),label:names[r.k]+" · "+pretty(r.n),
        events:(data.events||[]).filter(e=>!e.window||e.window===r.n)};
    });
    const selected=new Set([0]);
    let chart, lo, hi, times, series, start, end, future=false, focusTime, drag;
    root.innerHTML='<div class="plotTools"><div class="plotKeys"></div><button class="outlook" aria-pressed="false">To reset</button></div>'+
      '<div class="plotMain"></div><div class="plotCaption"></div>'+
      '<div class="navigator"><svg viewBox="0 0 100 40" aria-hidden="true" preserveAspectRatio="none"></svg>'+
      '<div class="brush" data-drag="move" title="Drag to pan">'+
      ['start','end'].map(side=>'<button type="button" data-drag="'+side+'" role="slider" aria-label="Range '+side+'"></button>').join("")+
      '</div></div><div class="plotFooter"><span></span><button class="flat">Full history</button></div>';
    const plot=query(".plotMain"), nav=query(".navigator"), brush=query(".brush"), outlook=query(".outlook");
    const foot=query(".plotFooter span"), reset=query(".plotFooter button");
    query(".plotKeys").innerHTML=candidates.map(({label,row:r},i)=>
      '<button data-peer="'+i+'" style="--tone:var(--'+r.k+')" aria-pressed="'+(!i)+'" '+
      (i?'title="Compare '+esc(label)+'"':'aria-disabled="true"')+'>'+
      '<i></i>'+esc(candidates.filter(c=>c.row.k===r.k).length>1?label:names[r.k])+'</button>').join("");
    query(".plotKeys").onclick=e=>{
      const b=e.target.closest("button");
      if(!b || !+b.dataset.peer) return;
      const i=+b.dataset.peer;
      if(selected.has(i)) selected.delete(i);
      else {
        for(const j of selected) if(candidates[j].row.k===candidates[i].row.k) selected.delete(j);
        selected.add(i);
      }
      query(".plotKeys").querySelectorAll("button").forEach((el,j)=>el.setAttribute("aria-pressed",selected.has(j)));
      rebuild(true);
    };
    function scale() {
      const left=times[lo],right=times[hi];
      const values=series.flatMap(s=>[...s.points,...s.projected].filter(([t])=>t>=left&&t<=right).map(p=>p[1]));
      for(const s of series) {
        for(const edge of [left,right]) {
          const v=estimate(s.projected,edge);
          if(v!=null) values.push(v);
        }
      }
      const [min,max]=bounds(values);
      chart.batch(()=>{
        chart.setScale("x",{min:left,max:right});
        chart.setScale("y",{min,max});
      });
      const pos=t=>100*(t-start)/(end-start);
      brush.style.left=pos(left)+"%";
      brush.style.width=(pos(right)-pos(left))+"%";
      for(const [index,b] of [...brush.children].entries()) {
        const v=index?hi:lo;
        b.setAttribute("aria-valuemin",index?lo+1:0);
        b.setAttribute("aria-valuemax",index?times.length-1:hi-1);
        b.setAttribute("aria-valuenow",v);
        b.setAttribute("aria-valuetext",clock(times[v],true));
      }
      foot.textContent=clock(left)+" – "+clock(right);
      reset.disabled=lo===0 && hi===times.length-1;
      for(const el of plot.querySelectorAll(".mark")) {
        const t=+el.dataset.at;
        el.hidden=t<left || t>right;
        el.style.left=100*(t-left)/(right-left)+"%";
      }
      const visible=series[0].points.filter(([t])=>t>=left && t<=right);
      const count=visible.length;
      const span=count>1?visible.at(-1)[0]-visible[0][0]:0;
      const used=count?visible[0][1]-visible.at(-1)[1]:0;
      query(".plotCaption").textContent=names[row.k]+" · "+(count?count+" recorded "+(count===1?"reading":"readings"):"No recorded readings in range")+
        (span>=300?" · "+number(used)+" pt used · "+number(used*3600/span)+" pt/h":"")+
        (series.some(s=>s.projected.length)?" · Dashed lines show estimates":"")+
        (future?" · Vertical lines mark resets":"");
      hide();
    }
    function hide() {
      focusTime=undefined;
      plot.querySelectorAll(".plotTip,.hair").forEach(el=>el.hidden=true);
    }
    function inspect(t) {
      const ticks=series.flatMap(s=>s.points.map(p=>p[0])).filter(v=>v>=times[lo]&&v<=times[hi]).sort((a,b)=>a-b);
      const ahead=future && t>Math.max(...series.map(s=>s.points.at(-1)[0]));
      if(!ticks.length && !ahead)return hide();
      focusTime=ahead?Math.min(times[hi],t):ticks[nearest(ticks,t)];
      const x=chart.valToPos(focusTime,"x");
      const tip=query(".plotTip"), hair=query(".hair");
      hair.style.left=x+"px";
      hair.hidden=tip.hidden=false;
      hair.replaceChildren();
      tip.innerHTML="<strong>"+esc(clock(focusTime,true))+"</strong>";
      for(const s of series) {
        if(focusTime>s.points.at(-1)[0] && future) {
          const v=estimate(s.projected,focusTime);
          const status=v!=null?"Est. "+pct(v)+" left":
            focusTime>=s.reset?"After reset":s.projected.length?"Projected empty":"No estimate";
          tip.innerHTML+='<div><b style="color:'+s.color+'">'+esc(names[s.row.k])+'</b> · '+status+'</div>'+
            (s.reset?'<small>Reset · '+esc(clock(s.reset))+'</small>':'');
          continue;
        }
        const i=s.points.findLastIndex(p=>p[0]<=focusTime);
        if(i<0 || focusTime>s.points.at(-1)[0] || s.points[i][0]<times[lo]) continue;
        const [at,left]=s.points[i], pace=burn(s.points,i);
        if(at===focusTime) {
          const dot=document.createElement("i");
          dot.style.cssText="top:"+chart.valToPos(left,"y")+"px;background:"+s.color;
          hair.append(dot);
        }
        tip.innerHTML+='<div><b style="color:'+s.color+'">'+esc(names[s.row.k])+'</b> · '+pct(left)+' left</div>'+
          (at!==focusTime?'<small>Prior · '+esc(clock(at,true))+'</small>':'')+
          '<small>'+(pace?number(pace.rate)+' pt/h over '+number(pace.seconds/60)+' min':'Burn unavailable')+'</small>';
      }
      tip.style.left=Math.max(0,Math.min(plot.clientWidth-tip.offsetWidth,chart.over.offsetLeft+
        (x>chart.over.clientWidth/2?x-tip.offsetWidth-14:x+14)))+"px";
    }
    function rebuild(keep=false) {
      const previous=keep && times?[times[lo],times[hi]]:null;
      chart?.destroy();
      plot.replaceChildren();
      const now=Date.now()/1000;
      series=[...selected].map(i=>({...candidates[i],color:css(candidates[i].row.k)}));
      const last=Math.max(...series.map(s=>s.points.at(-1)[0]));
      outlook.hidden=!series.some(s=>projection(s.points,s.forecast,now).length);
      if(outlook.hidden) future=false;
      outlook.setAttribute("aria-pressed",future);
      const lines=[],tables=[],markers=[];
      for(const s of series) {
        s.projected=future?projection(s.points,s.forecast,now):[];
        function add(points,dashed) {
          tables.push([points.map(p=>p[0]),points.map(p=>p[1])]);
          lines.push({stroke:s.color,width:2.25,spanGaps:true,points:{show:!dashed && points.length<25,size:5},
            ...(dashed?{dash:[7,5]}:{})});
        }
        add(s.points,false);
        if(s.projected.length)add(s.projected,true);
        if(future && s.reset>now)markers.push([s.reset,"Reset",s]);
        for(const e of s.events) if(/reset|increased|refill/i.test(e.reason))markers.push([stamp(e.at),e.reason,s]);
      }
      const data=uPlot.join(tables);
      start=data[0][0];
      end=Math.max(last,...markers.map(m=>m[0]).filter(Number.isFinite));
      times=[...new Set([...data[0],end,...markers.map(m=>m[0]).filter(t=>start<=t && t<=end)])].sort((a,b)=>a-b);
      const boundary=last-horizon*3600;
      if(boundary>start) times.splice(times.findIndex(t=>t>=boundary),0,...(times.includes(boundary)?[]:[boundary]));
      lo=previous?nearest(times,previous[0]):times.findIndex(t=>t>=last-horizon*3600);
      hi=previous?nearest(times,previous[1]):times.length-1;
      if(hi<=lo){lo=Math.max(0,hi-1);hi=Math.max(hi,lo+1)}
      const axis={stroke:css("quiet"),font:"11px system-ui",ticks:{show:false},grid:{stroke:css("line"),width:1}};
      chart=new uPlot({width:plot.clientWidth,height:220,padding:[16,future?44:32,0,0],cursor:{show:false},select:{show:false},
        legend:{show:false},scales:{x:{time:true},y:{auto:false,range:[0,100]}},series:[{},...lines],
        axes:[{...axis,size:32,gap:9,space:105,grid:{show:false},values:(u,ts)=>ts.map(t=>
          u.scales.x.max-u.scales.x.min>=86400?new Date(t*1000).toLocaleDateString(undefined,{month:"short",day:"numeric",hour:"numeric"}):
          new Date(t*1000).toLocaleTimeString(undefined,{hour:"numeric",minute:"2-digit",second:u.scales.x.max-u.scales.x.min<120?"2-digit":undefined}))},
          {...axis,size:49,space:38,gap:8,values:(_,vs)=>vs.map(pct)}]},data,plot);
      for(const [t,label,s] of markers) {
        if(!(t>=start&&t<=end))continue;
        const marker=document.createElement("span");
        marker.className="mark";
        marker.dataset.at=t;
        marker.title=names[s.row.k]+" · "+label+" · "+clock(t);
        marker.style.borderColor=s.color;
        chart.over.append(marker);
      }
      chart.over.insertAdjacentHTML("beforeend",'<div class="hair" hidden></div>');
      plot.insertAdjacentHTML("beforeend",'<div class="plotTip" role="status" hidden></div>');
      const over=chart.over;
      over.tabIndex=0;
      over.setAttribute("role","group");
      over.setAttribute("aria-label","Remaining allowance. Use left and right arrows to inspect readings.");
      const point=e=>inspect(chart.posToVal(e.clientX-over.getBoundingClientRect().left,"x"));
      over.onpointerdown=e=>{over.setPointerCapture(e.pointerId);point(e)};
      over.onpointermove=point;
      over.onpointerleave=e=>{if(e.pointerType==="mouse")hide()};
      over.onblur=hide;
      over.onkeydown=e=>{
        if(e.key==="Escape")return hide();
        if(!["ArrowLeft","ArrowRight","Home","End"].includes(e.key))return;
        e.preventDefault();
        const forward=e.key==="ArrowRight";
        const values=times.slice(lo,hi+1).filter(t=>series.some(s=>s.points.some(p=>p[0]===t)));
        const i=values.indexOf(focusTime);
        inspect(e.key==="Home"?times[lo]:e.key==="End"?times[hi]:
          values[i<0?(forward?0:values.length-1):Math.max(0,Math.min(values.length-1,i+(forward?1:-1)))]??times[lo]);
      };
      const [min,max]=bounds(series.flatMap(s=>[...s.points,...s.projected].map(p=>p[1])));
      query(".navigator svg").innerHTML=series.map(s=>[s.points,s.projected].map((points,i)=>
        points.length?'<polyline fill="none" stroke="'+s.color+'" '+(i?'stroke-dasharray="5 4"':'')+
        ' vector-effect="non-scaling-stroke" stroke-width="1.4" points="'+
        points.map(([t,y])=>[100*(t-start)/(end-start),36-32*(y-min)/(max-min)]).join(" ")+'"/>':""
      ).join("")).join("");
      scale();
    }
    outlook.onclick=()=>{future=!future;rebuild()};
    reset.onclick=()=>{lo=0;hi=times.length-1;scale()};
    nav.onpointerdown=e=>{
      const mode=e.target.dataset.drag;
      if(!mode)return;
      nav.setPointerCapture(e.pointerId);
      drag={mode,x:e.clientX,lo,hi};
    };
    nav.onlostpointercapture=()=>drag=null;
    nav.onpointermove=e=>{
      if(!drag)return;
      const dx=(e.clientX-drag.x)*(end-start)/nav.clientWidth;
      if(drag.mode==="start")lo=Math.min(hi-1,nearest(times,times[drag.lo]+dx));
      else if(drag.mode==="end")hi=Math.max(lo+1,nearest(times,times[drag.hi]+dx));
      else {
        const delta=Math.min(end-times[drag.hi],Math.max(start-times[drag.lo],dx));
        lo=Math.min(times.length-2,nearest(times,times[drag.lo]+delta));
        hi=Math.max(lo+1,nearest(times,times[drag.hi]+delta));
      }
      scale();
    };
    nav.onkeydown=e=>{
      const side=e.target.dataset.drag;
      if(!side||!["ArrowLeft","ArrowRight","Home","End"].includes(e.key))return;
      e.preventDefault();
      const step=e.key==="Home"?-times.length:e.key==="End"?times.length:e.key==="ArrowLeft"?-1:1;
      if(side==="start")lo=Math.max(0,Math.min(hi-1,lo+step));
      else hi=Math.min(times.length-1,Math.max(lo+1,hi+step));
      scale();
    };
    rebuild();
    const resize=new ResizeObserver(()=>{
      if(plot.clientWidth && chart.width!==plot.clientWidth) {
        hide();
        chart.setSize({width:plot.clientWidth,height:220});
      }
    });
    resize.observe(plot);
    charts.set(root,{redraw:()=>rebuild(true),destroy(){resize.disconnect();chart.destroy()}});
  }
  function clear(){charts.forEach(c=>c.destroy());charts.clear()}
  return {mount,clear,redraw:()=>charts.forEach(c=>c.redraw()),readings,duration,bounds,burn,projection,estimate,nearest};
})();
