"""Reusable shot lists. Key times are shot-local seconds, audio and captions are global."""
import json
from dataclasses import replace
from math import sin,cos,pi,radians
import numpy as np
from . import scenes_v7 as sc
from . import interiors_2050 as interiors
from . import anim_v7 as anim
from . import rig_v7 as props
from .rig_v8 import JOSH,NIGHT,actor,skeleton
from .motion_v8 import keys,travel,ramp,strike
from .face_v8 import acting,Voice,MOODS

SETS={k.lower():(getattr(sc,k+'_2050'),getattr(sc,'STYLE_'+k+'_2050'))
      for k in ['EXT','PANO','YARD','CAFE','SHOP','CELL','PIPES']}
COSTUMES={'josh':JOSH,'night':NIGHT}
ACTIONS={'idle','walk','run','wave','point','guard','hammer','crouch','sit','jump','reach'}
def outfit(data):
    values={}
    for key,value in data.get('colors',{}).items():
        if key not in ('shirt','trim','edge','jeans','shoes','hair','skin','eyes'):
            raise ValueError('Unknown color '+key)
        rgb=tuple(bytes.fromhex(value.lstrip('#')))
        if len(rgb)!=3:raise ValueError('Use #RRGGBB')
        values[key]=rgb if key=='eyes' else tuple(x/255 for x in rgb)
    for key in ('haircut','glasses','freckles'):
        if key in data:values[key]=data[key]
    return replace(COSTUMES[data.get('costume','josh')],**values)

def at(value,t):
    if isinstance(value,dict):
        from pyreels.animation import sample
        return sample(value,t)
    if isinstance(value,list) and value and isinstance(value[0],list):return keys(t,value)
    return np.asarray(value)

def pose_at(a,t,duration):
    """Separate the root path, lower body, gesture layer and explicit overrides."""
    motion=a.get('action','idle')
    pos=np.array(a.get('pos',[0,0,0]),dtype=float)
    scale=float(a.get('scale',1))
    yaw=radians(float(at(a.get('yaw',0),t)))
    local=t+a.get('phase',0)
    p=anim.clip_idle(local,nervous=a.get('nervous',0))
    p.update(plant=True)
    if motion in ('walk','run'):
        length=a.get('distance',duration*(2.6 if motion=='run' else 1.1))
        if length<=0:raise ValueError('Distance must be positive')
        d=length*ramp(t,0,duration)
        ideal=1.68 if motion=='run' else 1.11
        steps=max(1,round(2*length/(scale*ideal)))
        p=travel(local,d/scale,length/scale,run=float(motion=='run'),stride=2*length/(scale*steps))
        pos+=np.array([sin(yaw),0,cos(yaw)])*d
    elif motion=='hammer':
        p=strike(local,(local/a.get('period',.75))%1,a.get('height',1.29))
        p.update(plant=True)
    elif motion=='sit':
        p=anim.clip_seated_eat(local)
        p['hip_y']=-.337
    elif motion=='guard':
        p=anim.clip_panic_freeze(local)
        p.update(plant=True)
    elif motion=='crouch':
        p.update(hip_y=-.39,spine_pitch=.51,head_pitch=-.32,l_sh_x=-.62,r_sh_x=-.67)
    elif motion=='jump':
        # Constant gravity in flight. Bend on takeoff and compress at landing.
        u=t/duration
        f=max(0.,min(1.,(u-.24)/.52))
        air=4*f*(1-f)
        dip=float(keys(u,[(0,0),(.16,1),(.24,0),(.76,0),(.85,.88),(1,0)]))
        pos[1]+=air*a.get('height',9.81*(duration*.52)**2/8)
        p.update(hip_y=-.32*dip,spine_pitch=.41*dip,head_pitch=-.28*dip)
        for s,k in ((-1,'l'),(1,'r')):
            p[k+'_foot']=(s*.174,.14+.23*air,-.16*air)
            p[k+'_sh_z']=s*(.12+2.18*air)
            p[k+'_sh_x']=.76*dip-.28*air
    gesture=a.get('gesture',motion)
    weight=float(at(a.get('weight',1.),t))
    if gesture in ('wave','point','reach'):
        arm=a.get('arm','r')
        s=1 if arm=='r' else -1
        if gesture=='wave':
            p.update({arm+'_sh_z':s*(.15+1.91*weight),arm+'_sh_x':-.21*weight,
                      arm+'_elbow':.26+1.01*weight,arm+'_sh_y':s*(1.35+.39*sin(local*9.4))*weight,
                      arm+'_wrist':.27*weight*sin(local*9.4-.46),arm+'_curl':0})
        else:
            neutral=skeleton(p)[arm+'_hand'][:3,3]
            target=at(a.get('goal',[s*.38,1.65,.812]),t)
            p[arm+'_goal']=neutral+(target-neutral)*weight
            p[arm+'_curl']=.79 if gesture=='point' else .1
            p[arm+'_point']=gesture=='point'
    for channel,track in a.get('pose',{}).items():
        p[channel]=at(track,t).tolist()
    return pos,yaw,scale,p

class Project:
    def __init__(self,engine,path):
        self.engine=engine
        self.data=json.loads(path.read_text(encoding='utf-8-sig'))
        def media(key):
            if not self.data.get(key):return None
            file=path.parent/self.data[key]
            if not file.is_file():raise FileNotFoundError(file)
            return file
        self.audio=media('audio') or media('voice')
        meta=media('captions')
        self.lines=json.loads(meta.read_text('utf-8-sig'))['lines'] if meta else []
        self.voice=Voice(media('voice'),self.lines) if media('voice') else None
        self.shots=[]
        self.samples=[]
        self.duration=0.
        for n,shot in enumerate(self.data['shots']):
            length=shot['duration']
            if length<=0 or shot['set'] not in SETS:raise ValueError(f'Invalid shot {n+1}')
            names=set()
            for a in shot['actors']:
                if a['id'] in names:raise ValueError('Duplicate actor ID')
                names.add(a['id'])
                a['_style']=outfit(a)
                if a.get('action','idle') not in ACTIONS:raise ValueError('Unknown action')
                if a.get('scale',1)<=0:raise ValueError('Scale must be positive')
                for _,m in a.get('mood',[]):
                    if m not in MOODS:raise ValueError('Unknown mood '+m)
            self.samples.extend([self.duration+length*u for u in (.28,.72)])
            self.shots.append((self.duration,shot))
            self.duration+=length
        if not self.shots:raise ValueError('No shots')

    def evaluate(self,time):
        start,shot=next((pair for pair in reversed(self.shots) if pair[0]<=time),self.shots[0])
        t=time-start
        env=shot['set']
        objects,style=SETS[env]
        style=dict(style)
        o=objects.copy()
        if env=='cell':o+=interiors.dynamic_cell_dig_2050(time,shot.get('hole',0))
        if env=='pipes':o+=interiors.dynamic_pipe_lights_2050(time)
        sockets={}
        for i,a in enumerate(shot['actors']):
            pos,yaw,scale,p=pose_at(a,t,shot['duration'])
            name='actor_'+a['id']
            look=at(a.get('look',[0,0]),t)
            blink=a.get('blinks',[1.11+i*.36+k*3.45 for k in range(int(shot['duration']/3.45)+1)])
            f=acting(t,a.get('mood',[[0,'neutral']]),look,blink,i*2.35)
            if self.voice and any(lo<=t<hi for lo,hi in a.get('speech',[])):
                f=self.voice.apply(f,time)
            if 'jaw' in a:f=replace(f,jaw=float(at(a['jaw'],t)))
            self.engine.face(name,f,a['_style'])
            parts,b=actor(pos,yaw,p,time,scale,a['_style'],name,a.get('action')=='hammer')
            sockets[a['id']]=b
            o+=parts
            if a.get('prop')=='light':
                hand=b[a.get('arm','r')+'_hand'].copy()
                hand[:3,:3]=np.eye(3)*scale
                props._part(o,hand,(0,0,.04),(.102,.42,.102),(.09,.11,.16),mesh='cyl',metal=.68)
                props._part(o,hand,(0,.214,.04),(.15,.15,.15),(.18,.91,1),mesh='sphere',glow=3.2)
                style.update(pt_pos=list(style['pt_pos']),pt_col=list(style['pt_col']))
                style['pt_pos'][-1]=tuple((hand@[0,.214,.04,1])[:3])
                style['pt_col'][-1]=(.06,.99,1.2)
        cfg=shot['camera']
        eye=at(cfg['eye'],t).astype(float)
        target=at(cfg.get('target',[0,0,0]),t).astype(float)
        if 'follow' in cfg:
            b=sockets[cfg['follow']]
            anchor=b[cfg.get('socket','head')][:3,3]
            target+=anchor
            if cfg.get('relative',True):eye+=anchor
        dist=np.linalg.norm(eye-target)
        if dist<.15:raise ValueError('Camera too close to target')
        c=sc.cam(eye,target,float(at(cfg.get('fov',47),t)),shake=cfg.get('shake',0),t=time)
        style.update(shadow_center=tuple(target),shadow_span=shot.get('span',7.))
        post={'dof_focus':max(.2,dist-.23),'dof_str':1.3,'bloom':.17,'contrast':1.05,'ssao':.65}
        post.update({k:float(at(v,t)) for k,v in shot.get('post',{}).items()})
        return o,c,style,post
