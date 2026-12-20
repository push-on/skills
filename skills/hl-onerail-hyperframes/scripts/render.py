"""Check or render a local HL HyperFrames scene with a deterministic frame clock."""
from pathlib import Path
import argparse, io, json, os, re, subprocess, sys
from playwright.sync_api import sync_playwright
from PIL import Image
def require(ok,msg):
    if not ok:raise ValueError(msg)
def open_scene(page,path):
    page.goto((path/'index.html').resolve().as_uri(),wait_until='load')
    meta=page.evaluate("""async () => {
      const q=s=>document.querySelector(s), main=q('#main'), t=window.__timelines.main;
      await Promise.all([...document.images].map(a=>a.decode()));
      await Promise.all([...document.fonts].map(f=>f.load()));
      await document.fonts.ready;
      if(!t.paused()) throw Error('Expected a paused timeline');
      return [main.offsetWidth,main.offsetHeight,main.dataset.fps,+main.dataset.duration,t.duration(),!!q('#paper')];
    }""")
    w,h,rate,d,span,article=meta
    n=round(d*24000/1001)
    require((w,h,rate)==(3840,2160,'24000/1001') and abs(d-n*1001/24000)<.00001,'Invalid HL dimensions or frame duration')
    require(abs(span-d)<.001,f'Timeline duration {span} differs from {d}')
    return n,article
def grab(page,i):
    page.evaluate('i=>{window.__timelines.main.totalTime(i*1001/24000,false)}',i)
    return page.screenshot(omit_background=True,timeout=30000)
def inspect(page,n,article):
    for i in sorted(set([0,12,25,n//3,n//2,2*n//3,n-30,n-1])):
        im=Image.open(io.BytesIO(grab(page,i))).convert('RGBA')
        lo,hi=im.getchannel('A').getextrema()
        if i==0 or (article and i==n-1):require(hi==0,f'Frame {i} should be clear, alpha {hi}')
        if i==n//2 or (not article and i==n-1):require(lo==255,f'Frame {i} should be solid, alpha {lo}')
        if i in [n//2,n-1] and not (article and i==n-1):
            issues=page.evaluate("""()=>[...document.querySelectorAll('svg.art text, .label, #publisher,.line,.expand')].filter(e=>{
            let b=e.getBoundingClientRect();return b.x<0||b.y<0||b.right>3840||b.bottom>2160||
            (e.id==='publisher'&&document.querySelector('#rule').offsetWidth<100)
            }).map(e=>e.textContent)""")
            require(not issues,f'Check type fit {issues}')
def encode(page,n,out):
    alpha=out.suffix.lower()=='.mov'
    require(alpha or out.suffix.lower()=='.mp4','Choose .mov for master or .mp4 for proof')
    require(not out.exists(),f'Already exists: {out}')
    out.parent.mkdir(parents=True,exist_ok=True)
    tmp=out.with_name(out.stem+'.rendering'+out.suffix)
    args=['ffmpeg','-nostdin','-v','error','-n','-framerate','24000/1001','-f','image2pipe','-vcodec','png','-i','-','-an']
    if alpha:args+=['-vf','scale=out_color_matrix=bt709,format=yuva444p10le','-c:v','prores_ks','-profile:v','4','-alpha_bits','16']
    else:args+=['-vf','scale=1920:1080:flags=lanczos:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-crf','14','-preset','fast']
    args+=['-threads','6','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',str(tmp)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        for i in range(n):
            frame=grab(page,i)
            if not alpha:
                im=Image.open(io.BytesIO(frame)).convert('RGBA')
                bg=Image.new('RGB',im.size,(20,27,34));bg.paste(im,mask=im.getchannel('A'))
                stream=io.BytesIO();bg.save(stream,format='PNG',compress_level=1);frame=stream.getvalue()
            proc.stdin.write(frame)
        proc.stdin.close()
        require(proc.wait()==0,'FFmpeg failed')
    rows=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams',str(tmp)]))['streams']
    r=rows[0]
    require(len(rows)==1 and int(r['nb_frames'])==n and r['avg_frame_rate']=='24000/1001','Check timing or audio')
    require((r['width'],r['height'])==((3840,2160) if alpha else (1920,1080)),'Unexpected frame size')
    if alpha:require(r['codec_name']=='prores' and r['pix_fmt'].startswith('yuva444'),'Missing alpha')
    require(not out.exists(),'Destination changed')
    tmp.rename(out)
    print(out,n,'frames',r['pix_fmt'])
def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('scenes',type=Path,nargs='+')
    cli.add_argument('--out',type=Path)
    opt=cli.parse_args()
    require(not opt.out or len(opt.scenes)==1,'Render one scene per output')
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('HL_CHROMIUM') or None,args=['--allow-file-access-from-files','--hide-scrollbars'])
        failures=[]
        for path in opt.scenes:
            errors=[]
            page=browser.new_page(viewport={'width':3840,'height':2160},device_scale_factor=1 if opt.out else .25)
            page.route(re.compile('^https?://'),lambda route:route.abort())
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('requestfailed',lambda req:errors.append(req.url))
            try:
                n,article=open_scene(page,path)
                inspect(page,n,article)
                require(not errors,str(errors))
                if opt.out:
                    n,_=open_scene(page,path)
                    encode(page,n,opt.out)
                require(not errors,str(errors))
                print('OK',path,n,flush=True)
            except Exception as exc:
                print('FAIL',path,exc,errors,flush=True)
                failures.append(str(path))
            finally:page.close()
        browser.close()
        if failures:sys.exit('Check '+', '.join(failures))
if __name__=='__main__':main()
