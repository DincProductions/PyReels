"""IMT Shorts production runner. Run python -m pyreels.town.director --help."""
import argparse
import time
import subprocess
from pathlib import Path
from functools import lru_cache
import imageio_ffmpeg
import numpy as np
from PIL import Image,ImageDraw
from . import bootstrap as old
from .adapter import TownRenderer
from .bigeye_v9 import BigEye

ROOT=Path(__file__).resolve().parent
font=lru_cache(maxsize=36)(old.eng.load_font)

def caption(image,lines,t):
    text,hot=old.get_active_caption(lines,t)
    if not text:return
    w,h=image.size
    draw=ImageDraw.Draw(image)
    ft=font(round(w*.068))
    words=text.upper().split()
    rows=[[]]
    for i,word in enumerate(words):
        if rows[-1] and ft.getlength(' '.join([x for x,j in rows[-1]]+[word]))>w*.81:
            rows.append([])
        rows[-1].append((word,i))
    for i,row in enumerate(rows):
        s=' '.join(x for x,j in row)
        face=ft if ft.getlength(s)<=w*.85 else font(int(ft.size*w*.85/ft.getlength(s)))
        x=(w-face.getlength(s))/2
        y=h*.737+(i-(len(rows)-1)*.5)*w*.087
        for word,j in row:
            draw.text((round(x),round(y)),word,font=face,anchor='lt',stroke_width=max(2,round(w*.008)),
                      stroke_fill=(8,11,19),fill=(255,216,62) if hot==j else (250,252,255))
            x+=face.getlength(word+' ')

def overlays(frame,t,scene,clean):
    if clean:return frame
    if isinstance(scene,BigEye) and t>=51.05:
        im=Image.fromarray(frame)
        draw=ImageDraw.Draw(im,'RGBA')
        w,h=im.size
        fade=min(1.,(t-51.05)/.47)
        y=.674*h
        draw.rectangle((0,y-.061*h,w,y+.061*h),fill=(5,10,22,round(196*fade)))
        draw.line((.36*w,y-.061*h,.64*w,y-.061*h),fill=(49,235,218,round(255*fade)),width=max(1,w//200))
        draw.text((w*.5,y-.013*h),'TO BE CONTINUED',font=font(round(w*.097)),anchor='mm',fill=(255,231,142,round(255*fade)))
        draw.text((w*.5,y+.028*h),'BIG EYE    /    EPISODE 2',font=font(round(w*.034)),anchor='mm',fill=(225,248,255,round(255*fade)))
        return np.asarray(im)
    im=Image.fromarray(frame)
    if isinstance(scene,BigEye):
        for a,b,label in [(3.92,6.7,'BIG EYE   /   2050'),(7.86,10.44,'THE PANOPTICON'),(13.8,16.18,'EXERCISE YARD'),
                          (19.74,21.94,'MESS HALL'),(24.57,26.55,'WOODSHOP'),(30.,32.65,'NIGHT  01'),(38.43,40.74,'NIGHT  14')]:
            if a<=t<b:
                w,h=im.size
                ft=font(round(.034*w))
                d=ImageDraw.Draw(im,'RGBA')
                x=w*.5
                y=h*.11
                size=ft.getlength(label)/2+.034*w
                d.rounded_rectangle((x-size,y-.035*w,x+size,y+.035*w),radius=.014*w,fill=(6,12,22,213))
                d.text((x,y),label,anchor='mm',fill=(239,249,255),font=ft)
                d.line((x-w*.047,y+.035*w,x+w*.047,y+.035*w),fill=(41,238,224),width=max(2,w//220))
                break
    if getattr(scene,'current',None):
        start,shot=scene.current
        show_branding=bool(getattr(scene,'data',{}).get('branding',True))
        if shot.get('title') and show_branding:
            import pyreels
            draw=ImageDraw.Draw(im,'RGBA')
            w,h=im.size
            tx=round(w*.066)
            cy=round(h*.848)
            for iy in range(round(h*.77),h):
                alpha=int(159*max(0,min(1,(iy/h-.77)*6))**1.35)
                draw.line((0,iy,w,iy),fill=(4,11,23,alpha))
            num=shot.get('index','01')
            accent=(112,249,214) if shot['set']!='violet' else (255,187,98)
            draw.rounded_rectangle((tx,cy,tx+w*.046,cy+w*.046),radius=w*.009,fill=accent)
            draw.text((tx+w*.023,cy+w*.022),num,font=font(round(w*.026)),fill=(8,18,28),anchor='mm')
            draw.text((tx+w*.064,cy+w*.022),f'PYREELS    /    {pyreels.__version__}',font=font(round(w*.029)),fill=(245,248,251),anchor='lm',
                      stroke_width=max(1,w//700),stroke_fill=(10,14,24,130))
            draw.text((tx,cy+w*.068),shot['title'].upper(),font=font(round(w*.066)),fill=(252,252,250),anchor='lt',
                      stroke_width=max(1,w//480),stroke_fill=(10,14,24,165))
            line=round(h*.946)
            draw.rectangle((tx,line,w-tx,line+max(2,w//300)),fill=(245,249,254,76))
            draw.rectangle((tx,line,tx+(w-2*tx)*(t-start)/shot['duration'],line+max(2,w//300)),fill=accent)
    caption(im,scene.lines,t)
    return np.asarray(im)

def encode(args,scene,frame):
    fps=args.fps
    start=args.start
    stop=scene.duration if args.end is None else min(scene.duration,args.end)
    count=round((stop-start)*fps)
    if count<=0 or start<0:raise ValueError('Invalid time range')
    out=args.output
    tmp=out.with_suffix('.rendering.mp4')
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-f','rawvideo',
         '-s',f'{args.width}x{args.height}','-pix_fmt','rgb24','-r',str(fps),'-i','pipe:0']
    if scene.audio:
        cmd+=['-ss',str(start),'-i',str(scene.audio),'-map','0:v','-map','1:a:0','-af','apad','-c:a','aac','-b:a','224k']
    cmd+=['-t',str(count/fps),'-c:v','libx264','-preset','veryfast','-crf',str(args.crf),
          '-pix_fmt','yuv420p','-movflags','+faststart',str(tmp)]
    begin=time.perf_counter()
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(count):
            rgb=frame(start+i/fps)
            proc.stdin.write(rgb.tobytes())
            if (i+1)%90==0 or i+1==count:
                print(f'{i+1}/{count} frames | {time.perf_counter()-begin:.1f}s',flush=True)
    finally:
        proc.stdin.close()
        status=proc.wait()
    if status: raise RuntimeError(f'FFmpeg {status}')
    tmp.replace(out)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--project',type=Path,help='JSON shot list. Default is Big Eye 005.')
    ap.add_argument('--width',type=int,default=1080)
    ap.add_argument('--fps',type=int,default=30)
    ap.add_argument('--crf',type=int,default=17)
    ap.add_argument('--start',type=float,default=0.)
    ap.add_argument('--end',type=float)
    ap.add_argument('--clean',action='store_true',help='Omit text, badges and end title')
    ap.add_argument('--passes',type=Path,help='AOV folder for --frame')
    mode=ap.add_mutually_exclusive_group()
    mode.add_argument('--frame',type=float)
    mode.add_argument('--storyboard',action='store_true')
    ap.add_argument('--output',type=Path)
    args=ap.parse_args()
    if args.passes and args.frame is None:ap.error('--passes requires --frame')
    if args.width<144 or args.width%2 or args.fps<1:ap.error('Use an even width >= 144 and fps >= 1')
    args.height=2*round(args.width*8/9)
    ext='.jpg' if args.storyboard else '.png' if args.frame is not None else '.mp4'
    args.output=args.output or ROOT/((args.project.stem if args.project else 'BigEye')+'_v10'+ext)
    if args.output.suffix.lower()!=ext:ap.error('Expected '+ext+' output')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    engine=old.setup_engine(args.width,args.height,TownRenderer)
    if args.project:
        from .timeline import Project
        scene=Project(engine,args.project)
    else:
        scene=BigEye(engine,old.load_subtitles())
    def frame(t):
        rgb=engine.render_frame(*scene.evaluate(t),time_s=t)
        return overlays(rgb,t,scene,args.clean)
    if args.frame is not None:
        if not 0<=args.frame<scene.duration:ap.error('Frame outside timeline')
        Image.fromarray(frame(args.frame)).save(args.output)
        if args.passes:
            from pyreels.passes import save_passes
            save_passes(args.passes,engine.passes(*scene.evaluate(args.frame)[:2]))
    elif args.storyboard:
        old.save_storyboard([(t,frame(t)) for t in scene.samples],args.output)
    else:
        encode(args,scene,frame)
    print(args.output)

if __name__=='__main__':
    main()
