// Run only against the local, script-disabled HTML capture.
async ({selector,quote,occurrence,marks=[]}) => {
  await document.fonts.ready;
  const scopes = Array.from(document.querySelectorAll(selector));
  if (!scopes.length) throw Error("Selector found no section: "+selector);
  if (scopes.some((s,i)=>scopes.some((t,j)=>i!==j && t.contains(s))))
    throw Error("Choose a selector without nested, overlapping scopes.");
  const norm = s => s.replace(/\s+/gu," ").trim();
  const needle = norm(quote), hits = [];
  function visible(el) {
    if (!el.checkVisibility({checkOpacity:true, checkVisibilityCSS:true})) return false;
    return !el.closest("script,style,template,noscript,svg,textarea,select,[hidden]");
  }
  for (const root of scopes) {
    const chars=[], positions=[];
    function walk(n) {
      if(n.nodeType===Node.TEXT_NODE) {
        if(!visible(n.parentElement))return;
        for(let i=0;i<n.length;i++){
          const ch=/\s/u.test(n.data[i])?" ":n.data[i];
          if(ch===" " && chars.at(-1)===" ")continue;
          chars.push(ch); positions.push([n,i]);
        }
        return;
      }
      if(n.nodeType!==Node.ELEMENT_NODE) return;
      // Do not make a quotation out of the end of one paragraph and the beginning of another.
      const block=n!==root && !["inline","contents","inline-block"].includes(getComputedStyle(n).display);
      function gap(ch) { chars.push(ch);positions.push(null); }
      if(block)gap("\u0000");
      if(n.tagName==="BR" && chars.at(-1)!==" ")gap(" ");
      for(const child of n.childNodes)walk(child);
      if(block)gap("\u0000");
    }
    walk(root);
    let text=chars.join(""),k=0;
    while((k=text.indexOf(needle,k))>=0){
      const first=positions[k],last=positions[k+needle.length-1];
      if(first && last)hits.push([first,last,root,positions.slice(k,k+needle.length)]);
      k+=needle.length;
    }
  }
  if(!hits.length)throw Error("Quote not found in one visible block. Check case, punctuation, selector or capture.");
  if(!occurrence && hits.length!==1)throw Error("Found "+hits.length+" matches. Narrow --selector or give --occurrence (1-based).");
  const hit=hits[(occurrence||1)-1];
  if(!hit)throw Error("Occurrence exceeds "+hits.length+" visible matches.");
  const [[a,i],[b,j],root,chars]=hit, range=document.createRange();
  range.setStart(a,i);range.setEnd(b,j+1);
  let block=a.parentElement;
  while(block!==root && (getComputedStyle(block).display.startsWith("inline") || !block.contains(b)))block=block.parentElement;
  const paragraph=document.createRange();paragraph.selectNodeContents(block);
  const first=range.getBoundingClientRect();
  window.scrollTo({top:scrollY+first.top+first.height/2-innerHeight*.58,left:0,behavior:"instant"});
  void document.documentElement.offsetHeight;
  function boxes(r){
    return [...r.getClientRects()].filter(x=>x.width>.1 && x.height>1)
      .map(x=>[x.left,x.top,x.width,x.height]);
  }
  const rects=boxes(range);
  if(!rects.length)throw Error("No glyphs for this selection.");
  for(const [x,y,w,h] of rects){
    for(const a of [.12,.5,.88]){
      const el=document.elementFromPoint(x+w*a,y+h/2);
      if(!el || !(block.contains(el)||el===block))
        throw Error("Selection is clipped or covered. Inspect the local page or use an image with manual boxes.");
    }
  }
  const runs=marks.map(({phrase,n})=>{
    const token=norm(phrase), found=[];
    for (let p=needle.indexOf(token);p>=0;p=needle.indexOf(token,p+token.length))found.push(p);
    if(!token||!found.length||(!n&&found.length!==1)||!found[(n||1)-1]&&found[(n||1)-1]!==0)
      throw Error("Missing or ambiguous emphasis: "+phrase);
    const pos=found[(n||1)-1], start=chars[pos],end=chars[pos+token.length-1];
    const r=document.createRange();r.setStart(...start);r.setEnd(end[0],end[1]+1);
    return boxes(r);
  });
  return {runs,rects,paragraph:boxes(paragraph),matched:norm(range.toString())||needle,
    hits:hits.length,scroll:[scrollX,scrollY],title:document.title,viewport:[innerWidth,innerHeight]};
}
