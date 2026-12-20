// A deterministic, offline insert renderer. All geometry uses one source-to-screen transform.
(() => {
  const clamp=(x,l=0,h=1)=>Math.min(h,Math.max(l,x));
  const mix=(a,b,t)=>a+(b-a)*t;
  const smooth=x=>clamp(x)**2*(3-2*clamp(x));
  const out=x=>1-(1-clamp(x))**4;
  const move=x=>x<.5?8*clamp(x)**4:1-8*(1-clamp(x))**4;
  const ease=(x,a=.65,b=.25)=>{
    if(x<=0||x>=1)return clamp(x);
    let l=0,r=1;
    for(let i=0;i<19;i++){
      const t=(l+r)*.5,u=1-t;
      if(3*u*u*t*a+3*u*t*t*b+t*t*t<x)l=t;else r=t;
    }
    return smooth((l+r)*.5);
  };
  const blend=(a,b,t)=>a.map((v,i)=>mix(v,b[i],t));
  const center=(x,y,w,h)=>[x-w/2,y-h/2,w,h];
  window.prepareStage=async ({c,uri,width,height})=>{
    const canvas=document.querySelector("canvas");
    canvas.width=width;canvas.height=height;
    const g=canvas.getContext("2d",{alpha:true,willReadFrequently:true});
    const img=new Image();
    img.src=uri;
    await img.decode();
    const k=width/1920, [W,H]=c.units, [x,y,w,h]=c.lines;
    const px=img.naturalWidth/W,py=img.naturalHeight/H;
    if(Math.abs(px/py-1)>.006)throw Error("Image aspect ratio differs from the measurement basis. Check units.");
    const warnings=[];
    const lift=c.mode==="lift",strip=c.mode==="strip";
    const focus=c.focus||c.lines;
    // Keep the selected lines in view. Move the viewport and its crop as a single camera.
    const [fx,fy,fw,fh]=focus;
    const fit=(mw,mh,sw,sh,left,top)=>{
      const bw=Math.min(mw,sw),bh=Math.min(mh,sh);
      return [clamp(left,0,sw-bw),clamp(top,0,sh-bh),bw,bh];
    };
    const desired=t=>{
      if(strip)return c.lines;
      const starting=c.start || null;
      const targetWidth=Math.min(W,Math.max(fw*(lift ? 1.35 : 1.135),fh*2.1,W*.28));
      const targetHeight=Math.min(H,Math.max(fh*1.30,targetWidth*(lift ? .36 : .314)));
      const final=c.focus || fit(targetWidth,targetHeight,W,H,fx+(fw-targetWidth)*.5,fy+(fh-targetHeight)*.5);
      const aw=Math.min(W,Math.max(targetWidth*1.28,W*.66));
      const ah=Math.min(H,Math.max(aw*.45,targetHeight));
      const open=starting||fit(aw,ah,W,H,fx+(fw-aw)*.5,Math.min(fy-ah*.18,fy+fh-ah*.76));
      return blend(open,final,t);
    };
    function shape(r,radius) {
      g.beginPath();
      g.roundRect(...r,Math.max(0,Math.min(radius,r[2]/2,r[3]/2)));
    }
    const block=(r,rad,col,opacity=1)=>{
      g.save();g.globalAlpha=opacity;shape(r,rad);g.fillStyle=col;g.fill();g.restore();
    };
    const edge=(r,rad,weight,opacity=1)=>{
      if(weight<=0)return;
      g.save();g.globalAlpha=opacity;shape(r,rad);g.lineWidth=weight;g.strokeStyle=c.edge;g.stroke();g.restore();
    };
    const bg=(t)=>{
      const grad=g.createLinearGradient(0,0,0,1080);
      grad.addColorStop(0,"#061116");grad.addColorStop(.64,"#0d4d57");grad.addColorStop(.88,"#147280");grad.addColorStop(1,"#073444");
      g.fillStyle=grad;g.fillRect(0,0,1920,1080);
      const light=(cx,cy,sz,a,b)=>{
        const r=g.createRadialGradient(cx,cy,0,cx,cy,sz);r.addColorStop(0,a);r.addColorStop(1,b);g.fillStyle=r;g.fillRect(0,0,1920,1080);
      };
      light(1290+172*Math.sin(.45*t),411+66*Math.cos(.54*t),934,"#39c6d1c2","#279aa900");
      light(216+196*Math.cos(.28*t),106,943,"#000306ec","#00060900");
      light(1110,792,770,"#53e9eb46","#59faf900");
      g.save();
      g.translate(44+12*Math.sin(t*.36),-14+t*3%247);
      g.beginPath();
      for(let i=-1;i<9;i++) {g.moveTo(i*258,-300);g.lineTo(i*258,1190)}
      for(let j=-2;j<6;j++) {g.moveTo(-90,j*247);g.lineTo(1980,j*247)}
      g.strokeStyle="#c8f9fa19";g.lineWidth=1.4;g.stroke();
      g.beginPath();
      for(let i=0;i<8;i++)for(let j=-1;j<6;j++){
        const x=i*258,y=j*247;
        g.moveTo(x-14,y);g.lineTo(x+14,y);g.moveTo(x,y-14);g.lineTo(x,y+14);
      }
      g.strokeStyle="#c2fbff29";g.lineWidth=2.5;g.stroke();g.restore();
      const wash=g.createLinearGradient(0,860,0,1080);
      wash.addColorStop(0,"#02151900");wash.addColorStop(1,"#011014c4");
      g.fillStyle=wash;g.fillRect(0,860,1920,220);
    };
    const project=(a,src,dst)=>{
      const sx=dst[2]/src[2],sy=dst[3]/src[3];
      return [dst[0]+(a[0]-src[0])*sx,dst[1]+(a[1]-src[1])*sy,a[2]*sx,a[3]*sy];
    };
    function paper(src,dst,rad,t,mark){
      const [x,y,w,h]=src;
      g.save();shape(dst,rad);g.clip();
      g.drawImage(img,x*px,y*py,w*px,h*py,...dst);
      if(mark){
        g.globalCompositeOperation=c.dark?"screen":"multiply";
        g.fillStyle=c.ink;
        for(const [i,r] of c.rects.entries()){
          const q=(t-c.cues[i])/c.sweep, v=c.soft_sweep?ease(q,.2,.05):out(q);
          if(v<=0)continue;
          const pad=Math.min(1,r[3]*.045);
          const box=project([r[0]-2*pad,r[1]-pad,r[2]+4*pad,r[3]+2*pad],src,dst);
          if(c.direction==="rtl")box[0]+=box[2]*(1-v);
          box[2]*=v;
          shape(box,3);g.fill();
        }
      }
      g.restore();
    }
    const layout=t=>{
      const q=ease((t-c.move_start)/c.move_duration);
      const crop=desired(q);
      if(c.host_space){
        const pw=Math.min(1498,754*crop[2]/crop[3]);
        return {crop,dst:center(817,462+65*(1-out(t/.47)),pw,pw*crop[3]/crop[2])};
      }
      const w=strip?Math.min(1690+76*smooth(t/c.duration),745*crop[2]/crop[3]):Math.min(1690,802*crop[2]/crop[3]);
      const h=w*crop[3]/crop[2];
      const cy=strip?538+Math.min(221,Math.max(0,443-h/2))*(1-out(t/.69)):491+Math.min(78,Math.max(0,458-h/2))*(1-out(t/.51));
      const dst=center(960,cy,w,h);
      return {crop,dst};
    };
    const bigWidth=t=>Math.min(1695+30*smooth((t-c.lift_at)/3),(c.host_space ? 244 : 655)*w/h);
    const last=layout(c.duration),baseScale=last.dst[2]/last.crop[2];
    const peakScale=lift?Math.max(baseScale,bigWidth(c.duration)/w):baseScale;
    const minBox=Math.min(...c.rects.map(r=>r[3]))*peakScale;
    if(c.host_space)warnings.push("Host space assumes a separate 442 by 412 inset at center (1637,779). Check it in the final composite.");
    for(const [i,r] of c.rects.entries()){
      const t=c.cues[i], v=layout(t);
      const box=project(r,v.crop,v.dst);
      if(box[0]<v.dst[0]-1 || box[1]<v.dst[1]-1 || box[0]+box[2]>v.dst[0]+v.dst[2]+1 || box[1]+box[3]>v.dst[1]+v.dst[3]+1)
        throw Error("A highlighted line is outside the panel at its cue. Adjust the crop or timing.");
      if(c.host_space && box[0]+box[2]>1396 && box[1]+box[3]>553)
        warnings.push("Highlight "+(i+1)+" could touch a presenter. Check the inset before delivery.");
    }
    if(peakScale*k>px*1.08)warnings.push("The tightest crop enlarges the source pixels. Recapture at greater density.");
    if(minBox<28)warnings.push("Small text at 1080p. Read at phone size. Consider a narrower section or shorter quote.");
    if(lift && bigWidth(c.duration)/w<=baseScale*1.04)warnings.push("Very little enlargement. Widen the context view or choose a tighter excerpt.");
    g.font="500 31px "+c.font;
    if(g.measureText(c.credit).width>1710)throw Error("Shorten the visible credit and keep the full locator in shot.json.");
    window.drawFrame=t=>{
      g.setTransform(k,0,0,k,0,0);
      g.clearRect(0,0,1920,1080);
      g.imageSmoothingEnabled=true;
      g.imageSmoothingQuality="high";
      if(c.background==="grid")bg(t+(c.bg_offset||0));
      const {crop,dst}=layout(t);
      const f=lift?move((t-c.lift_at)/c.lift_duration):0;
      const rad=strip?5:Math.min(44,dst[3]*.11);
      paper(crop,dst,rad,t,f===0);
      if(!strip)edge(dst,rad,4);
      if(f>0){
        const origin=project(c.lines,crop,dst);
        const bw=bigWidth(t);
        const liftY=c.host_space ? 394 : clamp(origin[1]+origin[3]*.5,395,530);
        const dest=center(c.host_space ? 950 : 955,clamp(liftY,bw*h/w/2+86,906-bw*h/w/2),bw,bw*h/w);
        const rc=blend(origin,dest,f);
        const pad=18*f;
        const outer=[rc[0]-pad,rc[1]-pad,rc[2]+pad*2,rc[3]+pad*2];
        block(dst,rad,"#03191e",.64*f);
        block(outer,10*f,c.dark?"#101719":"#ffffff",f);
        paper(c.lines,rc,0,t,true);
        edge(outer,10*f,3.25*f,f);
      }
      g.save();
      g.fillStyle="#ffffff";g.font="500 31px "+c.font;
      g.letterSpacing="-.4px";g.textBaseline="middle";
      g.shadowColor="#000c";g.shadowBlur=6*k;g.shadowOffsetY=k*2;
      g.fillText(c.credit,86,1009);
      g.restore();
      return canvas.toDataURL("image/png").split(",")[1];
    };
    return {size:[width,height],lineCount:c.rects.length,markHeightsAt1080: c.rects.map(r=>Math.round(r[3]*peakScale)),
      sourcePixelsPerOutputPixel:+(px/(peakScale*k)).toFixed(2),warnings};
  };
})()
