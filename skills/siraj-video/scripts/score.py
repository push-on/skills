"""Synthesize an original editable instrumental bed. Python + NumPy. No samples."""
import sys,wave,math
import numpy as np
profiles={'investigation':(92,[38,34,41,36],3,0.65),'build':(110,[48,43,45,41],4,1.05),'risk':(76,[35,31,38,33],3,.35),'lift':(104,[41,43,45,48],4,.88)}
if len(sys.argv)!=4 or sys.argv[1] not in profiles:sys.exit('score.py investigation|build|risk|lift SECONDS NEW.wav')
from pathlib import Path
bpm,roots,third,density=profiles[sys.argv[1]]
seconds=float(sys.argv[2]);sr=48000;beat=60/bpm;dest=Path(sys.argv[3])
if dest.exists() or not 1<=seconds<=3600:sys.exit('Choose fresh WAV and 1–3600 seconds')
rng=np.random.default_rng(71)
bank={}
def tone(note,d,kind):
 key=(note,d,kind)
 if key in bank:return bank[key]
 t=np.arange(round(sr*d))/sr;w=2*np.pi*440*2**((note-69)/12)*t
 if kind=='pad':x=(np.sin(w)+.45*np.sin(w*1.003))*np.sin(np.pi*t/d)**2
 if kind=='bell':x=(np.sin(w)+.18*np.sin(2*w)+.08*np.sin(3*w))*np.exp(-6*t/d)*(1-np.exp(-180*t))
 if kind=='kick':x=np.sin(2*np.pi*(50*t+1.3*(1-np.exp(-33*t))))*np.exp(-17*t)
 if kind=='tick':x=np.diff(rng.normal(size=len(t)+1))*np.exp(-125*t)
 bank[key]=(x*np.minimum(1,(d-t)*80)).astype('f')
 return bank[key]
tail=np.zeros((sr*12,2),'f')
with wave.open(str(dest),'wb') as out:
 out.setparams((2,2,sr,0,'NONE',''))
 for bar in range(math.ceil(seconds/(beat*4))):
  start=round(bar*4*beat*sr);n=min(round(seconds*sr),round((bar+1)*4*beat*sr))-start
  root=roots[bar%4];lift=.7+.3*math.sin(math.pi*(bar%16)/16)
  def add(offset,note,d,kind,gain,pan=0):
   x=tone(note,d,kind);i=round(offset*sr*beat)
   tail[i:i+len(x)]+=x[:,None]*np.array([1-pan,1+pan])*gain
  for j,note in enumerate([root,root+7,root+12,root+12+third if bar%4==0 else root+19]):
   add(0,note,beat*6,'pad',.073,(j-1.5)*.24)
  for j in range(8):
   if j==0 or j==4 and density>.5:add(j/2,0,.38,'kick',.12)
   if j%2 and rng.random()<density:add(j/2,0,.085,'tick',.022,(-1)**bar*.22)
   if j==0 or rng.random()<density*.43:
    note=root+[12,19,24,26,19,24,19,12][(j+bar//4)%8]
    add(j/2,note,beat*1.65,'bell',.09*lift,rng.uniform(-.32,.32))
    add(j/2+.75,note,beat*1.3,'bell',.022,.3)
  t=(np.arange(n)+start)/sr
  env=np.clip(np.minimum(t*6,(seconds-t)/min(2,seconds/3)),0,1)
  out.writeframes((np.tanh(tail[:n])*env[:,None]*32000).astype('<i2').tobytes())
  tail=np.roll(tail,-n,axis=0);tail[-n:]=0
