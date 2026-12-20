"""Conservative stream-copy trims for independent CFR sources in simple EDLs."""
import bisect
import hashlib
import json
import math
import shutil
import subprocess
import time
from fractions import Fraction
from pathlib import Path

from storage import Cancelled


def tool(args, pr):
    pr.poll()
    with subprocess.Popen([str(a) for a in args],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)) as p:
        try:
            while True:
                try:
                    out,err=p.communicate(timeout=.3)
                    break
                except subprocess.TimeoutExpired:
                    pr.poll()
        except BaseException:
            p.kill()
            p.communicate()
            raise
    if p.returncode or err.strip():
        raise ValueError("Media tools could not verify this format")
    return out.decode("utf8","replace")


def stamp(n):
    return f"{float(n):.9f}"


def probe(path,pr):
    doc=json.loads(tool(["ffprobe","-v","error","-protocol_whitelist","file","-f","mov","-show_streams",
                         "-show_chapters","-of","json",path],pr))
    streams=doc["streams"]
    if doc.get("chapters") or [s["codec_type"] for s in streams] not in (["video"],["video","audio"]):
        raise ValueError("Chapters, timecode or additional streams")
    v=streams[0]
    if v["codec_name"] not in {"h264","hevc","prores","dnxhd"} or v.get("disposition",{}).get("attached_pic"):
        raise ValueError("Unsupported video codec")
    if any(abs(float(s["start_time"]))>.000001 for s in streams):
        raise ValueError("Nonzero stream offsets")
    rate=Fraction(v["avg_frame_rate"])
    if rate!=Fraction(v["r_frame_rate"]) or rate<1 or rate>240:
        raise ValueError("Uncertain or variable frame rate")
    if len(streams)>1 and not (streams[1]["codec_name"]=="aac" or streams[1]["codec_name"].startswith("pcm_")):
        raise ValueError("Unsupported audio layout")
    if not 0<int(v["nb_frames"])<=1_200_000:
        raise ValueError("No reliable frame count")
    return streams,rate


def keyframes(path,v,rate,samplerate,pr):
    lines=tool(["ffprobe","-v","error","-protocol_whitelist","file","-f","mov","-select_streams","v:0",
                "-show_entries","packet=pts,duration,flags","-of","csv=p=0",path],pr)
    times=[]
    keys=[]
    unit=Fraction(v["time_base"])
    ticks=1/(unit*rate)
    if ticks.denominator!=1:
        raise ValueError("Non-integral video timebase")
    for line in lines.splitlines():
        if not line:
            continue
        pts,dur,flags,*_=line.split(",")
        pts=int(pts)
        if int(dur)!=ticks or pts%int(ticks):
            raise ValueError("Variable frame durations")
        times.append(pts)
        if "K" in flags:
            seconds=pts*unit
            if (seconds*10000).denominator==1 and (seconds*samplerate).denominator==1:
                keys.append(float(seconds))
    if len(times)!=int(v["nb_frames"]) or any(t!=j*int(ticks) for j,t in enumerate(sorted(times))):
        raise ValueError("Missing frames or uneven timestamps")
    if not keys or min(keys)!=0:
        raise ValueError("No suitable initial keyframe")
    return sorted(keys)


def intervals(rows,keys,duration,rate,handles):
    spans=[]
    pad=max(handles/float(rate),.101)
    for j,row in enumerate(rows):
        start,end=map(float,(row["start"],row["end"]))
        if end>duration+.0001:
            raise ValueError("Cut is longer than its media")
        a=max(0.,start-pad)
        b=min(duration,end+pad)
        lo=keys[max(0,bisect.bisect_right(keys,a-.32)-1)]
        k=bisect.bisect_left(keys,b+.32)
        hi=keys[k] if k<len(keys) else duration
        spans.append(dict(offset=lo,end=hi,first=a,last=b,ids=[j]))
    merged=[]
    for s in sorted(spans,key=lambda p:p["offset"]):
        if merged and merged[-1]["end"]>=s["offset"]-.001:
            tail=merged[-1]
            tail["end"]=max(tail["end"],s["end"])
            tail["first"]=min(tail["first"],s["first"])
            tail["last"]=max(tail["last"],s["last"])
            tail["ids"]+=s["ids"]
        else:
            merged.append(s)
    return merged


def decoded(path,start,length,pr):
    # Hash every decoded picture and audio sample across the requested interval.
    # Seek like render_edit.py, force the same PCM format for both inputs.
    raw=tool(["ffmpeg","-v","error","-nostdin","-xerror","-protocol_whitelist","file","-f","mov",
              "-ss",stamp(start),"-threads","3","-i",path,"-map","0:v:0","-map","0:a:0?",
              "-t",stamp(length),"-c:v","rawvideo","-threads:v","2","-fps_mode","passthrough",
              "-c:a","pcm_f32le","-f","streamhash","-hash","sha256","-"],pr)
    if not any(line.startswith("0,") for line in raw.splitlines()):
        raise ValueError("No decoded video")
    return raw


def segments(source,rows,handles,folder,pr):
    if source.suffix.lower() not in {".mov",".mp4",".m4v"}:
        return [],"Full source • unsupported container"
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        return [],"Full source • FFmpeg or FFprobe unavailable"
    try:
        streams,rate=probe(source,pr)
        video=streams[0]
        sample=int(streams[1]["sample_rate"]) if len(streams)==2 else 1
        duration=float(int(video["nb_frames"])/rate)
        keys=keyframes(source,video,rate,sample,pr)
        pieces=intervals(rows,keys,duration,rate,handles)
        if sum(c["end"]-c["offset"] for c in pieces)>=duration*.98 or len(pieces)>150:
            raise ValueError("No useful savings at safe keyframes")
        used=0
        for idx,c in enumerate(pieces):
            pr.set(f"Checking segment {idx+1} of {len(pieces)}",source.name)
            dest=folder/f"{idx:04d}{source.suffix.lower()}"
            start=c["offset"]
            tool(["ffmpeg","-v","error","-nostdin","-xerror","-n","-ss",stamp(start),
                  "-protocol_whitelist","file","-f","mov","-i",source,"-map","0","-map_metadata","0",
                  "-c","copy","-t",stamp(c["end"]-start),dest],pr)
            used+=dest.stat().st_size
            if used>=source.stat().st_size:
                raise ValueError("Segments would be larger than source")
            s2,r2=probe(dest,pr)
            fields="codec_name width height pix_fmt color_space color_range color_primaries color_transfer sample_rate channels channel_layout".split()
            if len(s2)!=len(streams) or rate!=r2 or any(a.get(k)!=b.get(k) for a,b in zip(streams,s2) for k in fields):
                raise ValueError("Stream properties changed")
            first=c["first"]
            length=c["last"]-first
            if decoded(source,first,length,pr)!=decoded(dest,first-start,length,pr):
                raise ValueError("Decoded picture or audio mismatch")
            c["path"]=dest
        return pieces,"Stream copy • decoded video and audio matched"
    except (ValueError, KeyError, ZeroDivisionError, IndexError, OverflowError) as exc:
        return [],"Full source • "+str(exc)[:180]
