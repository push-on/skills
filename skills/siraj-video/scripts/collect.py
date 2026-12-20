"""Search public YouTube metadata, trim a cleared clip, or record a public article locally."""
import sys,subprocess as sp,json,tempfile,shutil,time
from pathlib import Path
from urllib.parse import urlsplit
def yt(*args):
 sp.run([sys.executable,'-m','yt_dlp','--ignore-config','--no-playlist',*args],check=True)
def public(url):
 if urlsplit(url).scheme!='https' or not urlsplit(url).hostname:raise ValueError('Use public HTTPS URL')
def capture(url,phrase,d):
 from playwright.sync_api import sync_playwright
 with sync_playwright() as pw:
  b=pw.chromium.launch()
  ctx=b.new_context(viewport={'width':1920,'height':1080},record_video_dir=str(d),record_video_size={'width':1920,'height':1080})
  page=ctx.new_page()
  try:
   page.goto(url,wait_until='domcontentloaded',timeout=45000)
   page.wait_for_timeout(1800)
   page.evaluate('document.fonts.ready')
   page.screenshot(path=str(d/'context.png'))
   loc=page.get_by_text(phrase,exact=False).first
   loc.wait_for(state='visible',timeout=10000)
   loc.evaluate("el=>el.scrollIntoView({behavior:'smooth',block:'center'})")
   page.wait_for_timeout(2300)
   page.screenshot(path=str(d/'passage.png'))
   (d/'source.json').write_text(json.dumps(dict(url=page.url,title=page.title(),phrase=phrase,context=loc.inner_text(),retrieved=time.strftime('%Y-%m-%d')),indent=2),encoding='utf8')
   page.wait_for_timeout(2200)
  finally:ctx.close();b.close()
  raw=next(d.glob('*.webm'))
  sp.run(['ffmpeg','-v','error','-n','-i',str(raw),'-an','-c:v','libx264','-crf','16','-pix_fmt','yuv420p',str(d/'capture.mp4')],check=True)
match sys.argv[1:]:
 case ['search',q]:yt('--flat-playlist','--print','%(id)s | %(channel)s | %(duration_string)s | %(title)s','ytsearch8:'+q)
 case ['youtube',url,a,b,proof,out]:
  public(url)
  if urlsplit(url).hostname not in ('youtube.com','www.youtube.com','youtu.be','m.youtube.com') or not 0<=float(a)<float(b) or not Path(proof).is_file() or not Path(proof).stat().st_size:sys.exit('Check URL, times in seconds and rights evidence')
  d=Path(out);d.mkdir(parents=True)
  shutil.copy2(proof,d/('rights'+Path(proof).suffix))
  yt('--download-sections',f'*{a}-{b}','--force-keyframes-at-cuts','--write-info-json','-f','bv*[height<=2160]+ba/b','--merge-output-format','mp4','-o',str(d/'clip.%(ext)s'),url)
 case ['article',url,phrase,out]:
  public(url);d=Path(out);d.mkdir(parents=True);capture(url,phrase,d)
 case _:sys.exit('collect.py search QUERY | youtube URL START END RIGHTS_FILE NEW_DIR | article URL PHRASE NEW_DIR')
