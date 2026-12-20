"""Blended clips, symmetric poses and deterministic secondary dynamics."""
from math import sin,cos,pi,exp,sqrt
import numpy as np
from .performance import raw,ACTIONS
from .motion_v8 import ramp
from .timeline_v8 import at
from .rig_v8 import skeleton

def mirror(p):
    out={}
    for k,v in p.items():
        name=('r_'+k[2:] if k.startswith('l_') else 'l_'+k[2:] if k.startswith('r_') else k)
        if name.endswith(('_goal','_foot','_pole')):v=(-v[0],v[1],v[2])
        elif name.endswith(('_yaw','_roll','_sh_z','_sh_y','_twist','_hip_z','_bank')) or name=='hip_x':v=-v
        out[name]=v
    return out

def blend(a,b,u):
    """Crossfade two poses in target space. Angles stay unwrapped across pi."""
    if u<=0:return dict(a)
    if u>=1:return dict(b)
    a,b=dict(a),dict(b)
    for side in ('l','r'):
        for joint,key in (('hand','goal'),('foot','foot')):
            ch=side+'_'+key
            if (ch in a)!=(ch in b):
                dest=b if ch in a else a
                dest[ch]=skeleton(dest)[side+'_'+joint][:3,3]
    out={}
    for k in a.keys()|b.keys():
        if k.endswith('_pole'):
            default=(.8 if k.startswith('r') else -.8,-1,-.53)
        elif k.endswith('_curl'):default=.26
        elif k.endswith('_tool'):
            # Preserve wrist direction as IK takes over from the free arm.
            default=-1.4
        else:default=0.
        x,y=a.get(k,default),b.get(k,default)
        if isinstance(x,bool) or isinstance(y,bool):out[k]=x if u<.5 else y
        elif isinstance(x,(tuple,list,np.ndarray)) or isinstance(y,(tuple,list,np.ndarray)):
            out[k]=(np.asarray(x)*(1-u)+np.asarray(y)*u).tolist()
        else:out[k]=x+(y-x)*u
    return out

def _eval_action(a,t,duration):
    from pyreels.actions_v12 import is_v12_action,evaluate_v12_action
    if is_v12_action(a.get('action','idle')):
        return evaluate_v12_action(a,t,duration)
    return raw(a,t,duration)

def primary(a,t,duration):
    if 'controller' in a:
        from pyreels.animation import weights
        states=weights(a['controller'],t)
        total=0
        for name,weight in states:
            q,angle,size,pose=_eval_action(dict(a,action=name),t,duration)
            if not total:pos,yaw,scale,p=q,angle,size,pose
            else:
                alpha=weight/(weight+total)
                p=blend(p,pose,alpha)
                pos=pos*(1-alpha)+q*alpha
            total+=weight
    else:pos,yaw,scale,p=_eval_action(a,t,duration)
    for layer in a.get('layers',[]):
        start,end=layer['start'],layer['end']
        if t<start or t>end:continue
        fade=min(layer.get('fade',.16),(end-start)/2)
        weight=1 if fade<=0 else ramp(t,start,start+fade)*(1-ramp(t,end-fade,end))
        v=min(1.,max(0.,weight*layer.get('weight',1.)))
        if not v:continue
        alt=_eval_action(layer,t-start,end-start)[3]
        if layer.get('mirror'):alt=mirror(alt)
        mixed=blend(p,alt,v)
        mask=layer.get('mask','upper')
        def accept(k):
            if mask=='body':return True
            if mask=='head':return k.startswith('head_')
            if mask in ('l','r') and not k.startswith(mask+'_'):return False
            return not (k.startswith(('hip_','pelvis_')) or k.endswith(('_foot','_pitch','_knee','_ankle','_hip_x','_hip_z')) and k[1:2]=='_')
        p.update({k:x for k,x in mixed.items() if accept(k)})
    if a.get('mirror'):
        p=mirror(p)
        if a.get('action')=='sidestep':pos=2*np.array(a.get('pos',[0,0,0]))-pos
    for key,track in a.get('pose',{}).items():p[key]=at(track,t).tolist()
    return pos,yaw,scale,p

def driver(p,pos):
    return np.array([p['spine_pitch']+.5*p['head_pitch']+p.get('bounce',0)*.19,
                     p['spine_roll']+.45*p['head_roll']+.32*p['head_yaw'],
                     p['hip_y']+pos[1]+.11*p['breath']])

def spring(a,t,duration,now):
    """Analytic solution for piecewise constant targets, using the last 0.5s.
    Fixed sample interval and no mutable state allow arbitrary frame seeking.
    x'' + 2*zeta*omega*x' + omega^2*(x-target) = 0.
    """
    dt=1/30
    omega=19.
    damping=.56
    z=damping*omega
    wd=omega*sqrt(1-damping*damping)
    decay=exp(-z*dt)
    C,S=cos(wd*dt),sin(wd*dt)/wd
    x=None
    v=np.zeros(3)
    for i in range(15,0,-1):
        pos,_,_,p=primary(a,max(0.,t-i*dt),duration)
        target=driver(p,pos)
        if x is None:x=target
        d=x-target
        x,v=target+decay*((C+z*S)*d+S*v),decay*((C-z*S)*v-omega*omega*S*d)
    return np.clip(x-now,-.5,.5)

def pose_at(a,t,duration):
    pos,yaw,scale,p=primary(a,t,duration)
    if 'terrain' in a:
        from pyreels.animation import ground
        h,dx,dz=a['terrain']
        ground(p,pos,yaw,scale,lambda x,z:h+dx*x+dz*z)
    p['v9']=True
    amp=float(a.get('secondary',1.))
    p['lag']=spring(a,t,duration,driver(p,pos))*amp if amp else np.zeros(3)
    for side in 'lr':
        p[side+'_elbow']=np.clip(p[side+'_elbow'],0.,2.7)
        p[side+'_knee']=np.clip(p[side+'_knee'],0.,2.79)
        p[side+'_wrist']=np.clip(p.get(side+'_wrist',0.),-1.35,1.35)
        p[side+'_lift']=p.get(side+'_lift',0.)+.061*ramp(abs(p[side+'_sh_z']),1.,2.7)
    return pos,yaw,scale,p
