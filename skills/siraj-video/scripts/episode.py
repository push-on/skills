"""Local Siraj project utilities. Python 3.10+, FFmpeg and FFprobe."""
import json,sys,subprocess as sp,shutil,re,math
from pathlib import Path
from fractions import Fraction
def run(*args):
 return sp.check_output(list(map(str,args)),text=True,encoding='utf8')
def probe(f):
 return json.loads(run('ffprobe','-v','error','-show_streams','-show_format','-of','json',f))
def write(f,data):f.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf8')
def info(f):
 m=probe(f);v=next(s for s in m['streams'] if s['codec_type']=='video')
 return dict(path=str(f.resolve()),duration=float(m['format']['duration']),video={k:v.get(k) for k in ('codec_name','width','height','avg_frame_rate','r_frame_rate','color_space','color_transfer','start_time','duration','nb_frames')},audio=[{k:a.get(k) for k in ('codec_name','channels','sample_rate','start_time','duration')} for a in m['streams'] if a['codec_type']=='audio'])
def start(root,cam,screen):
 if cam.samefile(screen):raise ValueError('Supply two distinct recordings')
 m={'camera':info(cam),'screen':info(screen)}
 root.mkdir(parents=True,exist_ok=True)
 if (root/'inputs.json').exists():raise FileExistsError('Resume existing project. Do not overwrite.')
 for n in ['edit','research','audio','hyperframes','qc','export']:(root/n).mkdir(exist_ok=True)
 write(root/'inputs.json',m)
 for name in m:
  v=m[name];print(name,v['duration'],v['video']['avg_frame_rate'],len(v['audio']))
  run('ffmpeg','-nostdin','-v','error','-n','-i',v['path'],'-vf',f"fps=12/{v['duration']},scale=384:-2,tile=3x4",'-frames:v','1',root/'qc'/(name+'.jpg'))
 shutil.copyfile(Path(__file__).resolve().parents[1]/'references/brand.md',root/'hyperframes/DESIGN.md')
 (root/'edit/beats.csv').write_text('start,end,source_in,source_out,spoken_cue,intent,eye_line,visual,screen_pts,evidence_id,music,sfx,review\n')
 (root/'research/ledger.csv').write_text('id,claim,url,author,date,excerpt,source_in,source_out,local_file,license,proof,credit,verified\n')
def check(f):
 m=info(f);v=m['video'];a=m['audio']
 if not a:raise ValueError('Missing audio')
 log=sp.run(['ffmpeg','-v','info','-nostdin','-xerror','-i',str(f),'-vf','blackdetect=d=0.10:pix_th=0.08,freezedetect=n=-55dB:d=0.7','-af','silencedetect=n=-48dB:d=0.35,loudnorm=I=-14.5:TP=-1.4:LRA=10:print_format=json','-f','null','-'],capture_output=True,text=True,errors='replace',check=True).stderr
 stats=json.loads(log[log.rindex('{'):log.rindex('}')+1])
 flags=re.findall(r'(?:black_start|freeze_start|silence_start)[:= ]+[\d.]+',log)
 if abs(float(stats['input_i'])+14.5)>1 or float(stats['input_tp'])>-1:flags.append('Check loudness/peak')
 if v['duration'] and a[0]['duration'] and abs(float(v['duration'])-float(a[0]['duration']))>1/float(Fraction(v['avg_frame_rate'])):flags.append('Track duration mismatch')
 print(json.dumps(dict(media=m,levels=stats,inspect=flags),indent=2))
if __name__=='__main__':
 match sys.argv[1:]:
  case ['start',folder,camera,screen]:start(*map(Path,[folder,camera,screen]))
  case ['check',file]:check(Path(file))
  case _:sys.exit('episode.py start NEW_FOLDER CAMERA SCREEN | check VIDEO')
