/* Article insert renderer. Source pixels and marker geometry always travel together.
   All layout coordinates below refer to a 1920 x 1080 design surface. */
(() => {
 const sat=x=>Math.max(0,Math.min(1,x)), lerp=(a,b,t)=>a+(b-a)*t;
 const blend=(a,b,t)=>a.map((v,i)=>lerp(v,b[i],t));
 const out=x=>1-(1-sat(x))**4, smooth=x=>sat(x)**2*(3-2*sat(x));
 const settle=x=>sat(x)<.5?8*sat(x)**4:1-8*(1-sat(x))**4;
 const center=(x,y,w,h)=>[x-w/2,y-h/2,w,h];
 const fit=(src,x,y,w,h)=>{const s=Math.min(w/src[2],h/src[3]);return center(x,y,src[2]*s,src[3]*s)};
 const project=(r,s,d)=>[d[0]+(r[0]-s[0])*d[2]/s[2],d[1]+(r[1]-s[1])*d[3]/s[3],r[2]*d[2]/s[2],r[3]*d[3]/s[3]];
 const inside=(r,s)=>r[0]>=s[0]-.05&&r[1]>=s[1]-.05&&r[0]+r[2]<=s[0]+s[2]+.05&&r[1]+r[3]<=s[1]+s[3]+.05;
 const image=async uri=>{const x=new Image();x.src=uri;await x.decode();return x};
 const luma=s=>[.21,.72,.07].reduce((a,v,i)=>a+v*parseInt(s.slice(2*i+1,2*i+3),16),0);
 window.prepareStage=async({c,uri,width,height,plate,extras={}})=>{
  const b=c.brand, canvas=document.querySelector("canvas");
  canvas.width=width;canvas.height=height;
  const g=canvas.getContext("2d",{willReadFrequently:true}),k=width/1920;
  const img=await image(uri),art=plate?await image(plate):null;
  for(const [name,style,weight,url] of extras.fonts||[]){
    const ff=new FontFace(name,"url("+url+")",{style,weight});
    document.fonts.add(await ff.load());
  }
  const second=extras.second?await image(extras.second):null;
  const mast=extras.masthead?await image(extras.masthead):null;
  if(second && Math.abs((second.naturalWidth/c.second.units[0])/(second.naturalHeight/c.second.units[1])-1)>.006)
    throw Error("The supporting extract has a mismatched aspect ratio.");
  const [W,H]=c.units, px=img.naturalWidth/W,py=img.naturalHeight/H;
  if(Math.abs(px/py-1)>.006)throw Error("Page and measurement aspect ratios differ.");
  const [lx,ly,lw,lh]=c.lines,transparent=c.background==="transparent";
  const {ink,accent,highlight,face,ground,layout}=b;
  const cues=c.cues, groups=c.groups||[],warnings=new Set();
  const markOf=(i,it=c)=>it.groups.find(m=>m.first<=i && i<m.first+m.count)||{};
  const cueOf=i=>cues[groups[i]?.first]??cues[0];
  const label=c.label||"", excerpt=groups[0]?.phrase||"";
  const travel=p=>({quiet:smooth,smooth:settle,paper:out,punch:out,direct:out}[b.motion])(p);
  const swatch=document.createElement("canvas");swatch.width=swatch.height=1;
  const scx=swatch.getContext("2d");
  scx.drawImage(img,lx*px,ly*py,Math.min(3,px),Math.min(3,py),0,0,1,1);
  const pixel=scx.getImageData(0,0,1,1).data;
  const paperTint=pixel[3]>246?"rgb("+pixel[0]+","+pixel[1]+","+pixel[2]+")":(c.dark?"#17202A":"#FFFEFC");
  const accentOnPage=(!c.dark&&luma(accent)>184)?"#21212D":(c.dark&&luma(accent)<90)?"#FFF3CF":accent;
  let seed=7163;
  const random=()=>((seed=seed*16807%2147483647)/2147483647);
  const grain=document.createElement("canvas");grain.width=grain.height=320;
  const gg=grain.getContext("2d"),bits=gg.createImageData(320,320);
  for(let i=0;i<bits.data.length;i+=4){
    const n=random()*256;bits.data[i]=bits.data[i+1]=bits.data[i+2]=n;bits.data[i+3]=255;
  }
  gg.putImageData(bits,0,0);
  const texture=g.createPattern(grain,"repeat");
  const torn=Array.from({length:281},()=>random()-.5);
  function box(r,rad=0){g.beginPath();g.roundRect(...r,Math.min(Math.max(rad,0),r[2]/2,r[3]/2))}
  function paint(r,color,rad=0,a=1){
    g.save();g.globalAlpha*=a;g.fillStyle=color;box(r,rad);g.fill();g.restore()
  }
  function line(x,y,u,v,color,size=2,a=1){
    g.save();g.strokeStyle=color;g.globalAlpha*=a;g.lineWidth=size;g.beginPath();g.moveTo(x,y);g.lineTo(u,v);g.stroke();g.restore()
  }
  function setfont(font,size,weight,tracking){
    g.font=String(weight)+" "+size+"px "+font;g.letterSpacing=tracking+"px";
  }
  function words(s,x,y,size,maxW,opt={}){
    if(!s)return;
    g.save();const font=opt.font||face,w=opt.weight||"500",tr=opt.track??-size*.025;
    setfont(font,size,w,tr);
    const f=Math.min(1,maxW/Math.max(1,g.measureText(s).width));
    if(f<.998)setfont(font,size*f,w,tr*f);
    if(size*f<24)warnings.add("The display label or excerpt is too long for this layout. Shorten or reframe.");
    g.fillStyle=opt.color||ink;g.textAlign=opt.align||"left";g.textBaseline="alphabetic";
    g.globalAlpha*=opt.a??1;g.fillText(s,x,y);g.restore()
  }
  function filmGrain(r,amt){
    if(!amt)return;g.save();g.globalAlpha*=amt;g.fillStyle=texture;g.fillRect(...r);g.restore()
  }
  function plateLayer(t,dim=0){
    if(transparent||!art)return;
    const s=Math.max(1920/art.naturalWidth,1080/art.naturalHeight)*(1.035+.065*smooth(t/c.duration));
    const w=art.naturalWidth*s,h=art.naturalHeight*s;
    const x=(1920-w)*(.2+.4*smooth(t/c.duration)),y=(1080-h)*.56;
    g.drawImage(art,x,y,w,h);
    paint([0,0,1920,1080],"#090912",0,dim);
  }
  function credit(x=108,y=1008,color=ink){
    g.save();
    if(transparent||layout==="image"||layout==="clipping"){
      g.shadowColor=luma(color)>128?"#000c":"#ffffff99";g.shadowBlur=6*k;g.shadowOffsetY=2*k;
    }
    words(c.credit,x,y,31,1640,{color,font:b.credit_face,track:.1});
    g.restore();
  }
  function drawMark(r,v,kind){
    if(v<=0||kind==="none")return;
    const [x,y,w,h]=r,pad=Math.max(2,h*.055),left=x-pad,top=y-pad*.3;
    const wid=w+pad*2,hei=h+pad*.6;
    const rtl=c.direction==="rtl", X=rtl?left+wid*(1-v):left;
    g.save();g.lineCap="round";g.lineJoin="round";
    if(["swipe","focus","bracket"].includes(kind)){
      g.save();g.globalCompositeOperation=c.dark?"screen":"multiply";
      const tint=c.dark?(luma(highlight)>145?accent:highlight):highlight;
      paint([X,top,wid*v,hei],tint,kind==="focus"?5:1,c.dark?.34:kind==="bracket"?.7:1);
      g.restore();
    }
    if(kind==="underline"||kind==="focus"){
      const high=kind==="underline"?Math.max(2.5,h*.067):Math.max(2.4,h*.045);
      const base=y+h*(mast?.977:.979);
      line(X,base,X+wid*v,base,accentOnPage,high);
    }else if(kind==="bracket"){
      const a=accentOnPage;
      for(const [pos,sign] of [[X,1],[X+wid*v,-1]]){
        const z=Math.min(h*.14,wid*v*.25);
        line(pos,top,pos,top+hei,a,2.8);
        line(pos,top,pos+z*sign,top,a,2.8);line(pos,top+hei,pos+z*sign,top+hei,a,2.8);
      }
    }else if(kind==="circle"){
      const span=Math.floor(v*104),cx=x+w*.5,cy=y+h*.5;
      g.strokeStyle=accentOnPage;g.lineWidth=Math.max(3,h*.072);g.beginPath();
      for(let j=0;j<=span;j++){
        const a=4.99-j*.065,s=1+.008*Math.sin(a*4)+.004*Math.sin(7*a);
        const X=cx+(w*.5+Math.min(w*.065,h*.16))*Math.sign(Math.cos(a))*Math.abs(Math.cos(a))**.675*s;
        const Y=cy+h*.591*Math.sign(Math.sin(a))*Math.abs(Math.sin(a))**.69*s-.003*(X-cx)+j*.006;
        if(j===0)g.moveTo(X,Y);else g.lineTo(X,Y);
      }g.stroke()
    }
    g.restore();
  }
  function source(src,dst,t,mark=true,rad=0,edge=b.border,it=c){
    const im=it===c?img:second;
    const dx=im.naturalWidth/it.units[0],dy=im.naturalHeight/it.units[1];
    g.save();box(dst,rad);g.clip();
    g.drawImage(im,src[0]*dx,src[1]*dy,src[2]*dx,src[3]*dy,...dst);
    if(mark){
      const positions=it.rects.map((r,i)=>{
        const m=markOf(i,it),u=(t-it.cues[i])/it.sweep;
        const chosen=m.marker||b.marker;
        // A single oval around wrapped text can touch the line above.
        const kind=chosen==="circle" && m.count>1 ? "swipe" : chosen;
        return {r:project(r,src,dst),v:kind==="circle"?smooth(u):out(u),kind}
      });
      const windows=positions.filter(d=>d.v>0 && d.kind==="window");
      if(windows.length){
        g.save();g.beginPath();g.rect(...dst);
        for(const {r:[x,y,w,h],v} of windows){
          const wid=(w+10)*v;g.rect(c.direction==="rtl"?x+w+5-wid:x-5,y-2,wid,h+4)
        }
        g.fillStyle="rgba(12,10,18,"+.46*windows[0].v+")";g.fill("evenodd");g.restore();
      }
      for(const p of positions)drawMark(p.r,p.v,p.kind);
    }
    g.restore();
    if(edge){box(dst,rad);g.lineWidth=edge;g.strokeStyle=accent;g.stroke()}
  }
  const excerptBox=(width=1640,height=290,x=960,y=534)=>fit(c.lines,x,y,width,height);
  const at=(t,j=0)=>travel((t-cueOf(j))/c.sweep);
  function fitCrop(w,h){
    w=Math.min(w,W);h=Math.min(h,H);
    return [Math.max(0,Math.min(W-w,lx+(lw-w)*.5)),Math.max(0,Math.min(H-h,ly+(lh-h)*.5)),w,h]
  }
  const start=c.start||fitCrop(Math.max(W*.9,lw),Math.max(Math.min(H,W*.52),lh));
  const finish=c.focus||fitCrop(Math.max(lw*1.13,W*.31),Math.max(lh*1.54,lw*.39));
  const camera=t=>{
    const crop=blend(start,finish,travel((t-c.move_start)/c.move_duration));
    const dst=c.host_space?fit(crop,790,470,1410,746):fit(crop,960,label?545:492,1716,label?724:826);
    return {crop,dst}
  };
  function page(t){
    if(mast && c.mode==="panel" && !c.host_space) {
      const progress=travel((t-c.move_start)/c.move_duration);
      g.save();
      const gain=.82+.18*progress;
      g.translate(960,530);g.scale(gain,gain);g.translate(-960,-530);
      const mw=572, mh=mw*mast.naturalHeight/mast.naturalWidth;
      if(!transparent)paint([-460,172,2800,mh+46],"#f7f7f7");
      g.drawImage(mast,114,195,mw,mh);
      line(-460,172+mh+46,2260,172+mh+46,"#e9e9e9",3);
      const rr=excerptBox(1740,340,960,579);
      source(c.lines,rr,t,true,0,0);
      credit(138,803,ink);
      g.restore();return
    }
    const {crop,dst}=camera(t);
    const f=c.mode==="lift"?settle((t-c.lift_at)/c.lift_duration):0;
    source(crop,dst,t,f===0,b.radius);
    if(f>0){
      paint(dst,"#0c0b12",b.radius,.65*f);
      const seed=project(c.lines,crop,dst);
      const goal=excerptBox(1696,c.host_space?248:570,960,c.host_space?388:500);
      const rc=blend(seed,goal,f),m=18*f;
      paint([rc[0]-m,rc[1]-m,rc[2]+2*m,rc[3]+2*m],paperTint,Math.min(12,b.radius)*f,f);
      source(c.lines,rc,t,true,0,0)
    }
    if(label)words(label,102,116,63,1610,{weight:"600"});
    line(106,948,1814,948,ink,2,.82);credit();
  }
  function archive(t){
    const earlier=c.start||fitCrop(Math.max(lw*1.31,W*.75),Math.max(lh*1.64,lw*.35));
    const later=c.focus||c.lines;
    const approach=smooth((t-c.move_start-.09)/c.move_duration);
    const crop=blend(earlier,later,approach);
    const rc=fit(crop,960,535,lerp(1620,1650,approach),452);
    const pxW=rc[2],pxH=rc[3];
    const paper=[-15,rc[1]-68,1950,pxH+136];
    if(label)words(label,126,paper[1]-65,70,1560,{weight:"500",color:ink});
    g.save();
    if(!transparent){
      g.shadowColor="#000000b3";g.shadowOffsetY=25*k;g.shadowBlur=62*k;
    }
    paint(paper,paperTint);g.restore();
    source(crop,rc,t,true,0,0);
    if(!c.dark){
      g.save();g.globalCompositeOperation="multiply";
      paint(paper,"#F7F0DE",0,.93);g.restore();
    }
    const fade=g.createLinearGradient(0,0,1920,0);
    fade.addColorStop(0,"#47381445");fade.addColorStop(.17,"#47381400");fade.addColorStop(.83,"#47381400");fade.addColorStop(1,"#47381445");
    paint(paper,fade);
    filmGrain(paper,.105);
    for(const x of [rc[0]-36,rc[0]+pxW+36]){
      for(const y of [rc[1]-20,rc[1]+pxH+20]){
        const q=x<960?-1:1,p=y<535?-1:1;
        line(x-23*q,y,x+8*q,y,"#4C3927",2,.55);line(x,y-23*p,x,y+8*p,"#4C3927",2,.55);
      }
    }
    credit(123,1002);
  }
  function clipping(t){
    const u=travel(t/b.move_duration), paper=b.motion==="paper";
    if(!transparent && art && c.plate_treatment==="subject"){
      paint([0,0,1920,1080],"#000000");
      const size=lerp(1510,1300,smooth(t/c.duration));
      g.drawImage(art,960-size/2,lerp(-196,31,smooth(t/c.duration)),size,size);
      const fade=g.createLinearGradient(0,394,0,1060);
      fade.addColorStop(0,"#0000");fade.addColorStop(.6,"#0008");fade.addColorStop(1,"#000f");
      paint([0,390,1920,690],fade);
    }else if(!transparent && art)plateLayer(t,.35);
    else if(!transparent&&paper){
      g.save();g.translate(935+32*t/c.duration,528);g.rotate(-.095);
      g.filter="blur("+4*k+"px)";
      const sc=Math.max(2350/W,1520/H);
      g.drawImage(img,-W*sc/2,-H*sc/2,W*sc,H*sc);g.restore();
      paint([0,0,1920,1080],ground,0,.87);
    }
    const z=.945+.055*u,rc=excerptBox(1490,476,0,0),w=rc[2]+72,h=rc[3]+70;
    g.save();
    const y=art?Math.min(727,885-h/2):534;
    if(art)g.globalAlpha*=out((t-.33)/.39);
    g.translate(960,y+60*(1-u));g.rotate(paper?-.022-.023*(1-u):0);g.scale(z,z);
    const path=new Path2D();
    if(paper){
      path.moveTo(-w/2,-h/2);
      for(let j=0;j<=140;j++)path.lineTo(-w/2+j*w/140,-h/2+torn[j]*10);
      for(let j=140;j>=0;j--)path.lineTo(-w/2+j*w/140,h/2+torn[j+140]*8);
      path.closePath();
    }else path.roundRect(-w/2,-h/2,w,h,Math.min(b.radius,h*.25));
    g.save();g.shadowOffsetY=18*k;g.shadowBlur=28*k;g.shadowColor="#05050484";
    g.fillStyle=paperTint;g.fill(path);g.restore();
    source(c.lines,rc,t,true,0,0);
    if(paper){g.save();g.clip(path);filmGrain([-w/2,-h/2-8,w,h+16],.086);g.restore()}
    g.restore();
    if(label)words(label,106,136,66,1660,{weight:"500"});
    credit(106,1005);
    if(c.photo_credit)words(c.photo_credit,1814,1005,27,825,{align:"right",font:b.credit_face,track:0});
  }
  const which=i=>i&&c.second?c.second:c;
  const beat=i=>i&&c.second?c.second.cues[0]:cueOf(i);
  const group=i=>i&&c.second?c.second.groups[0]:groups[i];
  function compare(t){
    const chart=c.comparison;
    if(!chart||!group(1))throw Error("No verified comparison. Use --layout page.");
    const high=Math.max(...chart.values),base=815,span=530,enter=.55+.45*out(t/.52);
    const lead=!!c.second && c.duration-beat(1)>=3.36;
    const settleAt=beat(1)+.54,transition=lead?smooth((t-settleAt)/.76):1;
    const names=chart.names||[];
    if(label)words(label,106,185+24*(1-enter),94,872,{a:enter,weight:800,track:-3.4});
    words(chart.unit,108,label?257:184,44,712,{a:enter,track:-.3,weight:500,color:accent});
    const xs=[1190,1580],start=1000,end=1774;
    line(start,base,end,base,ink,3,.64*transition);
    for(let i=0;i<2;i++){
      const onset=lead?settleAt+.64+i*.63:beat(i);
      const x=xs[i],v=chart.values[i],p=smooth((t-onset)/.73),a=out((t-onset-.33)/.4);
      const col=i?ink:accent,y=base-span*(v/high)*p;
      if(p>0)paint([x-134,y,268,base-y],col,0,i?.84:1);
      if(names[i])words(names[i],x,880,38,334,{align:"center",weight:600,a:out((t-onset+.12)/.38)});
      words(group(i).phrase.slice(0,-chart.unit.length).trim(),x,y-30+20*(1-a),114,310,
        {weight:800,track:-3.6,color:col,a,align:"center"});
    }
    for(let i=0;i<(c.second?2:1);i++){
      const it=which(i),p=out((t-(i?beat(1)-.38:-.14))/.49);
      const y=(c.second?426+i*165:546)+20*(1-p);
      const compact=fit(it.lines,515,y,790,c.second?110:249);
      const wide=fit(it.lines,960,448+i*206+32*(1-p),1648,153);
      const r=blend(wide,compact,transition);
      g.save();g.globalAlpha=p;
      if(c.second)paint([r[0]-26,r[1]-15,10,r[3]+30],i?ink:accent);
      paint([r[0]-16,r[1]-15,r[2]+32,r[3]+30],paperTint,b.radius);
      source(it.lines,r,t,true,0,0,it);
      g.restore()
    }
    credit(107,1004);
  }
  function imageLayout(t){
    const u=travel((t-.08)/b.move_duration);
    if(!transparent&&art){
      if(c.plate_treatment==="horizon"){
        const v=smooth(t/c.duration),size=lerp(2300,1995,v);
        const x=lerp(1320,1060,v),y=lerp(326,296,v);
        g.drawImage(art,x-.57*size,y-.52*size,size,size);
      }else{
        plateLayer(t,.04);
      }
      const fade=g.createLinearGradient(0,780,0,1080);
      fade.addColorStop(0,"#0000");fade.addColorStop(1,"#000d");paint([0,780,1920,300],fade);
    }
    const retreat=art?smooth((t-(c.duration-.34-1.2))/.8):0;
    const r=fit(c.lines,0,0,820,283);
    const a=out((t-.23)/.62)*(1-retreat);
    g.save();g.translate(112+r[2]/2,572+33*(1-u)+12*retreat);g.globalAlpha=a;
    if(label)words(label,r[0],r[1]-46,41,880,{weight:"italic 500",track:-1,color:ink});
    if(c.photo_title==="reverse" && art && !transparent){
      g.globalCompositeOperation="screen";
      g.filter="invert(1)";
      source(c.lines,r,t,false,0,0);
      g.filter="none";g.globalCompositeOperation="source-over";
      const v=out((t-cues[0])/c.sweep);
      for(const rect of c.rects){
        const [x,y,w,h]=project(rect,c.lines,r);
        if(v>0)line(x,y+h+9,x+w*v,y+h+9,accent,3.6,v);
      }
    }else{
      paint([r[0]-9,r[1]-7,r[2]+18,r[3]+14],paperTint,b.radius);
      source(c.lines,r,t,true,0,0);
    }
    g.restore();
    credit(111,1005);
    if(c.photo_credit)words(c.photo_credit,1809,1005,27,760,{align:"right",font:b.credit_face,track:0});
  }
  function poster(t){
    if(art)plateLayer(t,.68);
    if(c.photo_credit)words(c.photo_credit,1812,1005,27,760,{align:"right",font:b.credit_face,track:0});
    const shift=out((t+.05)/.54), first=cueOf(0);
    const two=groups.length===2,hold=two&&groups[1].phrase.length<=22;
    const tr=settle((t-first+.26)/.48);
    const rx=fit(c.lines,960,lerp(536,773,tr),1615,184);
    const r=blend(center(960,rx[1]+rx[3]*.5+45*(1-shift),rx[2]*.908,rx[3]*.908),rx,shift);
    const fade=1-smooth((t-(first+.45))/.28);
    if(fade>0){
      g.save();g.globalAlpha*=fade;
      paint([r[0]-27,r[1]-24,r[2]+54,r[3]+48],paperTint,b.radius);
      source(c.lines,r,t,true,0,0);g.restore();
    }
    const q=out((t-first-.22)/.31);
    if(label)words(label,960,272+53*(1-q),58,1600,{font:b.credit_face,weight:600,track:-1.8,align:"center",a:q});
    const next=hold?out((t-cueOf(1))/.4):0;
    let current=0;
    while(current<groups.length-1&&t>=cueOf(current+1))current++;
    const n=hold?0:current,key=groups[n].phrase.toUpperCase();
    const v=out((t-cueOf(n)-(n===0?.23:0))/.39);
    const font=key.length>13?246:299;
    setfont(face,font,800,-.014*font);
    const actual=Math.min(font,1630*font/Math.max(1,g.measureText(key).width));
    const cy=514+32*(1-v);
    const style={font:face,weight:800,align:"center",track:-font*.014,color:ink};
    g.save();g.translate(960,cy);g.scale(.94+.06*v,.94+.06*v);
    words(key,0,actual*.33,font,1630,{...style,a:v});g.restore();
    if(hold){
      const tail=groups[1].phrase.toUpperCase();
      const textcolor=luma(accent)>166?"#171313":"#120F0C";
      const sz=119;
      setfont(face,sz,800,-1.3);const tw=Math.min(1490,g.measureText(tail).width)+72;
      const x=(1920-tw)/2;
      g.save();g.translate(0,13*(1-next));g.globalAlpha=next;
      g.beginPath();g.rect(x,670,tw*next,191);g.clip();
      paint([x,696,tw,145],accent);
      words(tail,960,806,sz,tw-65,{align:"center",color:textcolor,weight:800,track:-1.3});
      g.restore();
    }
    credit();
  }
  function steps(t){
    if(!group(1))throw Error("Two actions are needed here.");
    const pivot=beat(1)-.17,i=t>=pivot?1:0,it=which(i);
    const active=group(i),first=beat(0),secondAt=beat(1),hastarget=art&&!transparent;
    const photoRight=908,left=hastarget?998:120;
    const available=hastarget?814:1650;
    const settleAt=smooth((t-first)/.74),focus=smooth((t-secondAt+.04)/.72);
    if(hastarget){
      const w=photoRight,h=1080;
      g.save();g.beginPath();g.rect(0,0,w,h);g.clip();
      paint([0,0,w,h],"#000000");
      const demo=c.plate_treatment==="focus";
      const cx=w/2+(demo?24*Math.sin(t*12)*(1-settleAt):0);
      const cy=h/2-13+(demo?16*Math.cos(t*16)*(1-settleAt):0);
      const z=demo?Math.min((w-108)/art.width,(h-150)/art.height):Math.max(w/art.width,h/art.height);
      const ww=z*art.width,hh=z*art.height;
      if(demo&&focus<1)g.filter="blur("+(7*(1-focus)*k)+"px)";
      g.drawImage(art,cx-ww/2,cy-hh/2,ww,hh);g.restore();
      if(demo){
        const ret=out((t-pivot)/.45),size=100+80*(1-ret);
        for(const sx of [-1,1])for(const sy of [-1,1]){
          const x=cx+size*sx,y=cy+size*sy;
          for(const [col,wid] of [["#00000096",9],[focus>.87?"#FFDD57":"#FFFFFF",5]]){
            line(x,y,x-sx*36,y,col,wid,ret);
            line(x,y,x,y-sy*36,col,wid,ret)
          }
        }
      }
      if(c.photo_credit)words(c.photo_credit,62,1005,25.8,w-120,{font:b.credit_face,color:"#EEEEEE",track:0});
    }
    const q=i?out((t-pivot)/.44):out(t/.53);
    const a=i?q:1-smooth((t-pivot+.18)/.18);
    if(label)words(label,left,164,39,available,{weight:700,color:accent,track:-.9});
    const parts=active.phrase.trim().split(/\s+/);
    const splits=parts.reduce((out,word,index)=>{
       if(!index)return out;
       const before=parts.slice(0,index).join(" "),after=parts.slice(index).join(" ");
       const max=Math.max(before.length,after.length);
       return max<out.max?{rows:[before,after],max}:out;
    },{rows:[active.phrase],max:active.phrase.length});
    const rows=active.phrase.length>11 && hastarget?splits.rows:[active.phrase];
    const sizes=rows.map(s=>{setfont(face,128,800,-4.15);return Math.min(128,available*128/Math.max(1,g.measureText(s).width))});
    const pt=Math.min(...sizes),base=rows.length>1?448:516;
    for(const [j,row] of rows.entries()){
      const s=j?row:row.charAt(0).toUpperCase()+row.slice(1);
      words(s,left,base+j*pt*1.08+32*(1-q),pt,available,{a,weight:800,track:-pt*.034})
    }
    const width=Math.min(available,it.lines[2]*3.46);
    const rr=fit(it.lines,left+width/2,742+14*(1-q),width,163);
    g.save();g.globalAlpha=a;
    paint([rr[0]-14,rr[1]-16,rr[2]+28,rr[3]+32],paperTint,2);
    source(it.lines,rr,t,true,0,0,it);
    g.restore();
    if(hastarget)words(c.credit,left,1005,31,available,{weight:500,font:b.credit_face,track:0});
    else credit(left);
  }
  function verify(){
    const end=camera(c.duration);
    const box=layout==="page"&&c.mode!=="lift"?end.dst:
       layout==="page"?excerptBox(1696,c.host_space?248:570):
       layout==="archive"?excerptBox(1650,460):
       layout==="clipping"?excerptBox(1490,476):
       layout==="image"?excerptBox(905,324):
       layout==="poster"?excerptBox(1615,184):
       layout==="steps"?excerptBox(art?814:1650,163):
       excerptBox(790,c.second?110:249);
    const scal=box[2]/(layout==="page"&&c.mode!=="lift"?end.crop[2]:lw);
    if(layout==="page"){
      for(const [i,r] of c.rects.entries()){
        if(!inside(r,camera(cues[i]).crop))throw Error("At its cue a mark is off screen. Adjust the crop or marker time.");
        if(c.host_space){
          const m=project(r,end.crop,end.dst);
          if(m[0]+m[2]>1396&&m[1]+m[3]>550)warnings.add("The presenter inset may cover highlighted words.");
        }
      }
      if(c.mode==="lift" && scal<end.dst[2]/end.crop[2]*1.08)warnings.add("The lift adds little scale. Show more context on the underlying page.");
    }
    if(layout==="image"&&!art&&!transparent)warnings.add("No approved image plate set. A solid ground will be used.");
    if(Math.min(...c.rects.map(r=>r[3]*scal))<32)warnings.add("Check the text size on a phone. Use fewer lines or a tighter crop.");
    if(k*scal>px*1.08)warnings.add("Increase capture density at this scale.");
    if(Math.min(...c.rects.map(r=>r[2]))<1)throw Error("Marker has no width.");
    return {scale:scal};
  }
  const info=verify();
  const styles={page,archive,compare,clipping,image:imageLayout,poster,steps};
  function frame(t){
    g.setTransform(k,0,0,k,0,0);g.clearRect(0,0,1920,1080);
    g.imageSmoothingEnabled=true;g.imageSmoothingQuality="high";
    if(!transparent)paint([0,0,1920,1080],ground);
    g.save();
    styles[layout](t);g.restore();
    if(!transparent)filmGrain([0,0,1920,1080],b.grain);
  }
  frame(c.duration-.03);
  window.drawFrame=t=>{frame(t);return canvas.toDataURL("image/png").split(",")[1]};
  return {brand:b.name,layout,marker:b.marker,sourcePixelsPerOutputPixel:+(px/(info.scale*k)).toFixed(2),warnings:[...warnings]};
 };
})()
