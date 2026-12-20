"""Animated face paint for rounded 3D heads. Texture coordinates are in a 768px square."""
from dataclasses import dataclass,fields,replace
from functools import lru_cache
from math import sin,cos,pi
import subprocess
import numpy as np
from PIL import Image,ImageDraw
import imageio_ffmpeg
from .motion_v8 import ramp

@dataclass(frozen=True)
class Face:
    wide:float=1.
    brow:float=0.
    tilt:float=0.
    smile:float=0.
    jaw:float=0.
    roundness:float=0.
    asym:float=0.
    x:float=0.
    y:float=0.
    blink:float=0.

    def mix(self,other,u):
        return Face(**{f.name:getattr(self,f.name)*(1-u)+getattr(other,f.name)*u for f in fields(self)})

MOODS={
    'neutral':Face(), 'focus':Face(.83,-.3,.83,-.12),
    'worried':Face(1.04,.21,-.84,-.53,.07,.1,.18),
    'shock':Face(1.27,.67,-.24,-.1,.71,.86),
    'angry':Face(.76,-.38,1.,-.43,.22,.06),
    'happy':Face(.94,.15,.10,.95,.29,0,.04),
    'smirk':Face(.90,.06,.44,.65,.01,0,.74),
    'exert':Face(.79,-.25,.87,-.22,.36,.21,.22),
    'tired':Face(.62,-.32,-.46,-.26,.21,.4),
}

def acting(t,track,look=(0,0),blinks=(),seed=0):
    f=MOODS[track[0][1]]
    for (a,ma),(b,mb) in zip(track,track[1:]):
        f=MOODS[ma].mix(MOODS[mb],ramp(t,a,b))
        if t<=b: break
    closed=max((ramp(t,b-.066,b)*(1-ramp(t,b+.018,b+.128)) for b in blinks),default=0.)
    return replace(f,x=np.clip(look[0]+.036*sin(t*6+seed),-1,1),
                   y=np.clip(look[1]+.025*sin(t*5.2+seed),-1,1),blink=closed)

class Voice:
    """Energy follower on isolated VO plus a rough word-based rounding cue. No ASR."""
    def __init__(self,path,lines=()):
        pcm=subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-i',str(path),
            '-ar','16000','-ac','1','-f','f32le','-'])
        data=np.frombuffer(pcm,'<f4')
        groups=np.pad(data,(0,160-len(data)%160)).reshape(-1,160)
        amp=np.sqrt(np.mean(groups**2,axis=1))
        self.env=np.convolve(amp,[.07,.14,.18,.22,.18,.14,.07],'same')
        self.env=np.clip((self.env/(np.percentile(self.env,95)+1e-6)-.045)*1.18,0,1)
        self.words=[w for line in lines for w in line['words']]
    def apply(self,f,t):
        level=float(np.interp(t*100+1.5,np.arange(len(self.env)),self.env,left=0,right=0))
        rnd=.08
        for w in self.words:
            if w['start']<=t<w['end']:
                word=w['word'].lower()
                if any(v in word for v in ('o','u','w')): rnd=.66
                if word.startswith(('p','b','m')): level*=ramp(t,w['start']+.018,w['start']+.082)
                break
        return replace(f,jaw=min(1.,f.jaw*.4+.88*level),roundness=rnd*level+.18*f.roundness)

@lru_cache(maxsize=12)
def base(skin):
    y,x=np.mgrid[0:768,0:768].astype('f4')/768
    blush=np.exp(-((abs(x-.5)-.254)/.112)**2-((y-.644)/.069)**2)
    ao=(np.maximum(0,.36-y)*.55+np.maximum(0,y-.76)*.35)*np.clip(np.minimum.reduce([x,y,1-x,1-y])/.19,0,1)
    c=np.array(skin,dtype='f4')*(1-ao[:,:,None])+blush[:,:,None]*[6,-31,-18]
    return Image.fromarray(np.clip(c,0,255).astype('uint8'))

@lru_cache(maxsize=16)
def complexion(skin,age):
    y,x=np.mgrid[:768,:768].astype('f4')/768
    pores=np.random.default_rng(79).standard_normal(x.shape,dtype='f4')
    cheeks=np.exp(-((abs(x-.5)-.274)/.109)**2-((y-.648)/.073)**2)
    fade=np.clip((age-44)/42,0,1)
    c=np.asarray(base(skin),'f4')+(pores*(1.3+fade*1.6))[:,:,None]
    c+=cheeks[:,:,None]*np.array([7,6,3])*(1.45 if age<10 else .68)
    return Image.fromarray(np.uint8(np.clip(c,0,255)))

def paint(f,skin=(249,194,147),iris=(131,65,24),freckles=True,spec=None):
    im=(complexion(skin,int(spec.age)) if spec else base(skin)).copy()
    if spec:
        from .portrait14 import age_detail
        age_detail(im,spec,f)
    factor=spec.eye_size if spec else 1.
    if spec and spec.age<3:factor*=1.025
    d=ImageDraw.Draw(im)
    def oval(x,y,a,b,col,ctx=d):
        ctx.ellipse((x-a,y-b,x+a,y+b),fill=col)
    ink=(41,20,24)
    for s in (-1,1):
        x=384+s*round(139*(spec.eye_spacing if spec else 1))
        cy=405+(18 if spec and spec.age<4 else 0)+15*(1-f.wide)+16*f.blink
        h=max(0,65*f.wide*(1-f.blink))
        if freckles:
            for dx,dy,r in ((37,92,4),(59,86,3),(50,105,3),(24,103,2)):
                oval(x+s*dx,cy+dy-16*f.blink,r,r,(193,115,75))
        # A clipped iris stays behind the lids, including on half blinks.
        if spec:pass  # eyes are drawn as spherical surfaces
        elif h>3:
            w=76
            mask=Image.new('L',(164,192))
            md=ImageDraw.Draw(mask)
            oval(82,96,w,h,255,md)
            eye=Image.new('RGB',mask.size,(255,249,234))
            ed=ImageDraw.Draw(eye)
            ix=82+f.x*27-s*6
            iy=97+f.y*24-12*f.blink
            oval(ix,iy,53,62,(40,20,23),ed)
            oval(ix,iy,46,55,iris,ed)
            oval(ix,iy+13,41,39,(min(255,iris[0]+63),min(255,iris[1]+41),iris[2]+12),ed)
            oval(ix,iy-4,35,45,(22,14,25),ed)
            oval(ix-17,iy-26,15,15,(255,255,255),ed)
            oval(ix+20,iy+18,6,6,(255,238,180),ed)

            if spec:
                for j in range(40):
                    a=j*pi/20
                    if sin(a)>.23:
                        ed.line((ix+37*cos(a),iy+47*sin(a),ix+43*cos(a),iy+52*sin(a)),
                                fill=tuple(min(255,int(v*1.32+14)) for v in iris),width=2)
                if spec.gender=='female' and spec.age>=12:
                    d.polygon([(x+s*54,cy-h*.83),(x+s*100,cy-h*.86),(x+s*73,cy-h*.22)],ink)
                if spec.age>=55:
                    shade=tuple(int(v*.79) for v in skin)
                    d.arc((x-77,cy+8,x+77,cy+96),25,155,fill=shade,width=4)
                    for j in range(2):
                        d.line((x+s*89,cy+6+j*11,x+s*111,cy+j*22),shade,width=4)
            oval(x,cy-3,81*factor,(h+8)*factor,ink)
            if factor!=1:
                sz=(round(164*factor),round(192*factor))
                eye=eye.resize(sz,Image.Resampling.LANCZOS)
                mask=mask.resize(sz,Image.Resampling.LANCZOS)
            im.paste(eye,(int(x-eye.width/2),int(cy-eye.height/2)),mask)
        else:
            d.line([(x+j,cy+9*(1-(j/76)**2)) for j in range(-76,77)],ink,width=12)
        # Variable-width arched eyebrow, drawn from its inner edge.
        edge=[]; back=[]
        for i in range(25):
            u=i/24
            bx=x+s*(170*u-84)
            by=299-41*f.brow+f.tilt*(.5-u)*65-15*sin(pi*u)-s*18*f.asym
            r=(.85+.26*sin(pi*u)-.73*u**4)*({"thin":10,"thick":18}.get(spec.brow_shape,15) if spec else 15)
            edge.append((bx,by-r));back.append((bx,by+r))
        brow=(102,84,83) if spec and spec.age>=58 else (65,30,22)
        d.polygon(edge+back[::-1],brow)
        oval(edge[0][0],(edge[0][1]+back[0][1])/2,7,12,brow)
    # Quadratic lip lines, teeth and tongue clipped to the same aperture.
    width=(76+25*max(0,f.smile))*(1-.49*f.roundness)
    if spec:
        width*=spec.mouth_width
        shade=tuple(round(v*.78) for v in skin)
        d.arc((364,463,404,491),36,143,fill=shade,width=5)

    jaw=77*f.jaw
    top=[];bottom=[]
    for j in range(-40,41):
        u=j/40
        x=384+u*width
        y=567-(u*u-.36)*36*f.smile-15*f.asym*u-.30*jaw
        top.append((x,y-.22*jaw*(1-u*u)))
        bottom.append((x,y+jaw*max(0.,1-u*u)**.65))
    outline=top+bottom[::-1]
    if jaw>6:
        d.polygon(outline,(69,22,37))
        for i in range(80):
            x,y=top[i]; low=bottom[i][1]
            if f.roundness<.54:
                d.line((x,y,x,min(low,y+min(16,jaw*.48))),fill=(255,248,224),width=4)
            if jaw>21 and abs(i-39)<30:
                d.line((x,low,x,low-(1-((i-39)/30)**2)*jaw*.34),fill=(238,93,103),width=4)
    d.line(outline+[outline[0]],fill=ink,width=8,joint='curve')
    for x,y in (top[0],top[-1]): oval(x,y,5,5,ink)
    return im
