"""Non-destructive FFmpeg timeline. All times in seconds, higher track overlays lower."""
from pathlib import Path
import argparse,json,subprocess,shutil,tempfile,math
import numpy as np
import imageio_ffmpeg

def ff(*args,output=False,cwd=None):
    return subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-nostdin','-y',*map(str,args)],
        stdout=subprocess.PIPE if output else None,cwd=cwd,check=True).stdout

def waveform(path,bins=800):
    x=np.frombuffer(ff('-i',path,'-ar',16000,'-ac',1,'-f','f32le','-',output=True),'<f4')
    return [[float(block.min()),float(block.max())] for block in np.array_split(x,min(len(x),bins))]

def proxy(path,out,width=360):
    ff('-i',path,'-vf',f'scale={int(width)}:-2','-c:v','libx264','-preset','veryfast','-crf',24,
       '-pix_fmt','yuv420p','-c:a','aac',out)

def transcribe(path,model,language=None):
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError("Optional dependency 'faster-whisper' is not installed. Install with: pip install faster-whisper") from exc
    engine=WhisperModel(str(model),device='cpu',compute_type='int8',local_files_only=True)
    segments,_=engine.transcribe(str(path),language=language,word_timestamps=True)
    rows=[]
    for seg in segments:
        words=[dict(word=w.word.strip(),start=w.start,end=w.end) for w in seg.words or []]
        for i in range(0,len(words),5):
            group=words[i:i+5]
            rows.append(dict(text=' '.join(w['word'] for w in group),words=group,start=group[0]['start'],end=group[-1]['end']))
    return {'lines':rows}

def effects(nodes,tip,base,tmp):
    """Follow the input edges from an output node. Multiple clips may share subchains."""
    seen=set();stack=[]
    while tip:
        if tip in seen:raise ValueError('FX graph cycle')
        seen.add(tip)
        node=nodes[tip];stack.append(node)
        tip=node.get('input')
    for spec in reversed(stack):
        op=spec['op']
        if op=='lut':
            target=tmp/('lut%d.cube'%len(list(tmp.glob('*.cube'))))
            shutil.copyfile(base/spec['path'],target)
            yield 'lut3d=file='+target.name
        elif op=='grade':
            yield 'eq='+':'.join(k+'='+str(float(spec[k])) for k in ('contrast','brightness','saturation','gamma') if k in spec)
        elif op=='blur':yield 'gblur=sigma='+str(float(spec['sigma']))
        elif op=='flip':yield 'hflip'
        else:raise ValueError('Unknown effect '+op)

def export(path,out,preview=False):
    path=Path(path).resolve()
    data=json.loads(path.read_text('utf-8-sig'))
    base=path.parent
    width,height=data.get('size',[1080,1920])
    if preview:height=2*round(180*height/width);width=360
    fps=int(data.get('fps',30))
    rows=sorted(data['clips'],key=lambda k:k.get('track',0))
    duration=max(float(c.get('at',0))+float(c['duration']) for c in rows)
    if duration<=0 or not math.isfinite(duration):raise ValueError('Duration')
    with tempfile.TemporaryDirectory() as folder:
        args=[]
        g=[f'color=black:s={width}x{height}:r={fps}:d={duration}[base]']
        last='base';audio=[]
        for i,c in enumerate(rows):
            t=float(c.get('at',0));d=float(c['duration']);src=float(c.get('in',0))
            if t<0 or src<0 or d<=0:raise ValueError('Clip time')
            file=base/c['src']
            if preview and c.get('proxy') and (base/c['proxy']).is_file():file=base/c['proxy']
            args+=['-ss',src,'-t',d,'-i',file]
            fades=[]
            for name,start in [('in',0),('out',d)]:
                length=float(c.get('fade_'+name,0))
                if length<0 or length>d:raise ValueError('Fade length')
                if length:fades.append(f'fade=t={name}:st={max(0,start-length)}:d={length}')
            if c.get('video',True):
                chain=[f'fps={fps}',f'scale={width}:{height}:force_original_aspect_ratio=decrease',
                       f'pad={width}:{height}:(ow-iw)/2:(oh-ih)/2','setsar=1']
                chain+=list(effects(data.get('fx',{}),c.get('fx'),base,Path(folder)))
                chain+=['format=yuva420p']+[f+':alpha=1' for f in fades]+[f'setpts=PTS-STARTPTS+{t}/TB']
                g.append(f'[{i}:v]'+','.join(chain)+f'[c{i}]')
                g.append(f'[{last}][c{i}]overlay=eof_action=pass:repeatlast=0:enable=between(t\\,{t}\\,{t+d})[v{i}]')
                last=f'v{i}'
            if c.get('audio',False):
                chain=['asetpts=PTS-STARTPTS','volume='+str(float(c.get('gain',1)))]+['a'+f for f in fades]
                chain.append(f'adelay={round(t*1000)}:all=1')
                g.append(f'[{i}:a]'+','.join(chain)+f'[a{i}]')
                audio.append(f'[a{i}]')
        maps=['-map',f'[{last}]']
        if audio:
            normalize='' if data.get('lufs',-16) is None else ',loudnorm=I='+str(float(data.get('lufs',-16)))+':TP=-1.5:LRA=11'
            g.append(''.join(audio)+f'amix=inputs={len(audio)}:normalize=0'+normalize+',aresample=48000[audio]')
            maps+=['-map','[audio]','-c:a','aac']
        ff(*args,'-filter_complex',';'.join(g),*maps,'-t',duration,'-c:v','libx264','-crf',23 if preview else 16,
           '-pix_fmt','yuv420p','-movflags','+faststart',Path(out).resolve(),cwd=folder)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('task',choices=['proxy','waveform','whisper','export','preview'])
    p.add_argument('src');p.add_argument('out');p.add_argument('--model')
    arg=p.parse_args()
    if arg.task=='proxy':proxy(arg.src,arg.out)
    elif arg.task in ('export','preview'):export(arg.src,arg.out,arg.task=='preview')
    else:
        obj=waveform(arg.src) if arg.task=='waveform' else transcribe(arg.src,arg.model)
        Path(arg.out).write_text(json.dumps(obj,ensure_ascii=False,indent=2),'utf8')