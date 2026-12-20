"""Materialize a self-contained HL scene. No external Python modules needed."""
from pathlib import Path
import argparse, html, json, re, shutil, struct
BASE=Path(__file__).resolve().parents[1]/'assets'
CAT=json.loads((BASE/'catalog.json').read_text(encoding='utf8'))
def need(ok,msg):
    if not ok: raise SystemExit(msg)
def sub(h,pattern,repl):
    result,count=re.subn(pattern,lambda m:repl(m),h)
    need(count==1,f"Expected one match for {pattern}, got {count}")
    return result
def article(h,layout,file):
    data=file.read_bytes()[:24]
    need(data[:8]==b'\x89PNG\r\n\x1a\n','Use a PNG capture')
    W,H=struct.unpack('>II',data[16:24])
    x,y,w,t=layout['crop']
    need(0<=x<x+w<=W and 0<=y<y+t<=H,'Crop outside screenshot')
    s=min(2850/w,1040/t)
    height=round(t*s+250)
    top=round(1158-height/2)
    pad=125
    marks=[]
    for a,b,c,d in layout['marks']:
        need(x<=a<a+c<=x+w and y<=b<b+d<=y+t,'Highlight outside crop')
        marks.append(f'<div class="mark" style="left:{175+(a-x)*s}px;top:{pad+(b-y)*s}px;width:{c*s}px;height:{d*s}px"></div>')
    need(marks and layout['publisher'].strip() and layout['source'].strip(),'Include marks, credit and source')
    css=f'#paper{{top:{top}px;left:320px;width:3200px;height:{height}px;background:white}}#credit{{top:{top-156}px}}#crop{{left:175px;top:{pad}px;width:{w*s}px;height:{t*s}px}}#crop img{{left:{-x*s}px;top:{-y*s}px;width:{W*s}px;height:{H*s}px}}'
    h=h.replace('</style>',css+'</style>')
    h=sub(h,r'<span id="publisher">[^<]*</span>',lambda m:'<span id="publisher">'+html.escape(layout['publisher'])+'</span>')
    h=sub(h,r'(?:<div class="mark"[^>]*></div>\s*)+',lambda m:''.join(marks))
    return h
def write_scene(key,dst,cfg=None,base=None,archive=False):
    cfg=cfg or {}
    need(key in CAT,'Unknown design. Run list.')
    need(not dst.exists(),f'Choose a fresh destination. {dst} already exists')
    root=BASE/'scenes'/key
    h=(root/'index.html').read_text(encoding='utf8')
    ispage=key.startswith('W')
    allowed={'frames','article','highlight_frame'} if ispage else {'frames','text','cues','onsets'}
    need(not set(cfg)-allowed,f'Unsupported fields {set(cfg)-allowed}')
    info=CAT[key].copy()
    n=cfg.get('frames',info['frames'] if archive else info.get('delivery_frames',info['frames']))
    need(type(n)==int and n>=60,'Use integer frame counts')
    newfile=None
    if ispage:
        need("article" in cfg,"Supply a PNG and attribution via --brief. See references/tools.md")
        if 'article' in cfg:
            a=cfg['article']
            newfile=(base or Path.cwd())/a['png']
            h=article(h,a,newfile)
            info={'title':a['publisher'],'credit':a['publisher'],'source':a['source'],'rights':'Verify permission for use'}
            h=sub(h,r'<title>[^<]+</title>',lambda m:'<title>'+html.escape(a['publisher'])+'</title>')
        if 'highlight_frame' in cfg:
            at=cfg['highlight_frame']
            need(type(at)==int and at>=0,'Use whole frames')
            h=sub(h,r"(\.from\('\.mark',\{[^\n]*?\},)[0-9.]+\)",lambda m:m[1]+str(at*1001/24000)+')')
            info['mark_seconds']=at*1001/24000
        sec=info.get('mark_seconds',CAT[key]['mark_seconds'])
        need((sec+.49+.43*(h.count('class="mark"')-1))*24000/1001<n-30,'Highlights collide with exit')
        info['mark_seconds']=sec
        h=sub(h,r'const end=\d+-1;',lambda m:f'const end={n}-1;')
        info['delivery_frames']=n
    else:
        need(n>=CAT[key]['frames'],'Trim only after manually retiming all drawing and text cues')
        h=sub(h,r'const duration\s*=\s*\d+;',lambda m:f'const duration = {n};')
        if key=='03':
            ix=iter(['line1','line2','option1','option2','option3','expansion','option4'])
            h=re.sub(r'<span class="(?:line first|line second|label|expand)">',lambda m:m[0][:-1]+f' id="{next(ix)}">',h)
        for k,value in cfg.get('text',{}).items():
            need(str(value).strip(),'Empty label')
            h=sub(h,rf'(<(?:text|span)\b[^>]*\bid="{re.escape(k)}"[^>]*>)[^<]*(</(?:text|span)>)',lambda m:m[1]+html.escape(str(value))+m[2])
        for k,at in cfg.get('cues',{}).items():
            need(type(at)==int and 0<=at<n-24,'Leave time for the entrance')
            h=sub(h,rf"""(write\(['"]{re.escape(k)}['"],\s*)\d+""",lambda m:m[1]+str(at))
        if 'onsets' in cfg:
            v=cfg['onsets']
            need(key=='03' and len(v)==4 and all(type(i)==int for i in v) and v==sorted(set(v)) and v[0]>=80 and v[-1]<n-20,'Use four ordered scene 03 onsets')
            h=sub(h,r'const onsets = \[.*?\];',lambda m:'const onsets = '+json.dumps(v)+';')
    h=sub(h,r'data-duration="[^"]+"',lambda m:f'data-duration="{n*1001/24000:.9f}"')
    info.update(template=key,frames=n)
    if cfg and not ispage:
        h=sub(h,r'<title>[^<]+</title>',lambda m:'<title>'+html.escape(dst.name)+'</title>')
        info['title']=dst.name
    import os
    lib=Path(os.environ.get('GSAP_DIST','node_modules/gsap/dist'))
    deps=['gsap.min.js','CustomEase.min.js']
    need(all((lib/x).is_file() for x in deps),'Install gsap@3 in the skill folder or set GSAP_DIST to its dist directory.')
    dst.mkdir(parents=True)
    shutil.copytree(BASE/'shared',dst/'assets')
    for x in deps: shutil.copyfile(lib/x,dst/'assets'/'lib'/x)
    if (root/'assets').exists():shutil.copytree(root/'assets',dst/'assets',dirs_exist_ok=True)
    if newfile:shutil.copyfile(newfile,dst/'assets/page.png')
    shutil.copyfile(root/'DESIGN.md',dst/'DESIGN.md')
    (dst/'index.html').write_text(h,encoding='utf8')
    (dst/'scene.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('id',help='list, 01 to 15, or an article ID')
    p.add_argument('dest',nargs='?',type=Path)
    p.add_argument('--brief',type=Path)
    p.add_argument('--archive',action='store_true',help='Use original article lengths')
    a=p.parse_args()
    if a.id=='list':
        for key,item in CAT.items():print(item['title'],item.get('delivery_frames',item['frames']),'frames')
    elif not a.dest:p.error('Specify a new output directory')
    else:
        write_scene(a.id,a.dest,json.loads(a.brief.read_text(encoding='utf-8-sig')) if a.brief else {},a.brief.parent if a.brief else None,a.archive)
        print(a.dest/'index.html')
