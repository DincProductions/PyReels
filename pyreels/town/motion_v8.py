"""Stateless animation. Y up, +Z forward, radians. All IK targets in actor space."""
from math import sin, cos, pi, sqrt, floor
import numpy as np
from . import anim_v7 as legacy

def unit(v):
    return v/max(1e-9, np.linalg.norm(v))

def smooth(x):
    x=min(1.,max(0.,x))
    return x*x*(3.-2.*x)

def ramp(t,a,b):
    return smooth((t-a)/(b-a))

def keys(t,points):
    """Ease between sparse scalar or vector keys. Hold outside the track."""
    for (a,x),(b,y) in zip(points,points[1:]):
        if t<=b:
            u=ramp(t,a,b)
            return np.asarray(x)*(1-u)+np.asarray(y)*u
    return np.asarray(points[-1][1])

def bone(a,b,side=(1,0,0)):
    """Rigid frame with local -Y along the segment. No scaling of attachments."""
    y=unit(a-b)
    z=np.cross(side,y)
    if np.linalg.norm(z)<1e-5:
        z=np.cross((0,0,1),y)
    z=unit(z)
    mat=np.eye(4,dtype='f4')
    mat[:3,:3]=np.column_stack((np.cross(y,z),y,z))
    mat[:3,3]=a
    return mat

def solve(a,b,pole,l1,l2):
    """Two rigid links, projected pole; unreachable goals saturate at full reach."""
    a,b,pole=map(lambda v:np.asarray(v,dtype=float),(a,b,pole))
    d=np.linalg.norm(b-a)
    n=(b-a)/d if d>1e-7 else np.array([0.,-1.,0.])
    d=min(l1+l2-1e-6,max(abs(l1-l2)+1e-6,d))
    along=(l1*l1-l2*l2+d*d)/(2*d)
    bend=pole-np.dot(pole,n)*n
    if np.linalg.norm(bend)<1e-5:
        bend=np.cross(n,np.eye(3)[np.argmin(abs(n))])
    mid=a+n*along+unit(bend)*sqrt(max(0.,l1*l1-along*along))
    return mid,a+n*d

def step(distance,side,stride=1.68,run=1.,length=None):
    """Return ankle, pitch, contact. Support remains fixed in world coordinates."""
    q=distance/stride
    offset=0. if side<0 else .5
    a=floor(q-offset)+offset
    b=a+1.
    hold=.285-.11*run
    start,end=a+hold,b-hold
    if length is not None:
        last=length/stride
        if a<0: start=0.
        if b>last: end=last
        a=max(0.,a)
        b=min(b,last)
    u=min(1.,max(0.,(q-start)/max(1e-6,end-start)))
    arc=sin(pi*u)**2 if b>a else 0.
    z=(a+(b-a)*smooth(u)-q)*stride
    pitch=(.28+.65*run)*arc*cos(pi*(u-.22))
    lift=arc*(.17+.21*run)*min(1.,max(0.,(b-a)*1.7))
    # Toe roll compensation for tilted soles
    lift+=max(0.,.255*sin(pitch),-.115*sin(pitch))
    return (side*(.176+.018*arc),.14+lift,z),pitch,arc<1e-7

def travel(t,distance,length=None,run=1.,stride=None):
    """Use the same distance for the root and the feet, even during speed ramps."""
    stride=stride or (1.11+.57*run)
    ph=2*pi*distance/stride
    power=1. if length is None else smooth(distance/.55)*smooth((length-distance)/.68)
    wave=cos(ph)
    p=legacy.clip_idle(t)
    p.update(hip_x=.034*wave*(1-.55*run)*power,
             hip_y=power*(-.073-.061*run-(.035+.032*run)*cos(2*ph)),
             pelvis_yaw=.135*sin(ph)*power, pelvis_roll=.053*wave*power,
             spine_yaw=-.32*sin(ph)*power,spine_roll=-.09*wave*power,
             spine_pitch=.04+power*(.10+.21*run+.035*sin(2*ph)),
             head_pitch=-power*(.11+.15*run+.034*sin(2*ph-.5)),
             head_yaw=.16*sin(ph-.28)*power+.06*sin(t*2.7),
             head_roll=.052*wave*power, breath=.52+.45*sin(t*4.1),
             bounce=power*sin(2*ph-.6),speed=power*run)
    for s,k in ((-1,'l'),(1,'r')):
        target,pitch,_=step(distance,s,stride,run,length)
        p[k+'_foot']=target
        p[k+'_pitch']=pitch
        arm=s*sin(ph-.18)
        p[k+'_sh_x']=.08+power*(.30*run+(.50+.49*run)*arm)
        p[k+'_sh_z']=s*(.09+.085*power)
        p[k+'_elbow']=.23+power*(.20+run*.92-.18*arm)
        p[k+'_curl']=.22+.69*power
        p[k+'_wrist']=.12*arm*power
    return p

def strike(t,cycle,nail_y):
    """Plan the hammer in task space. The face is (0,-.190,.56) relative to the grip."""
    u=cycle%1
    lift=float(keys(u,[(0,0),(.09,.085),(.18,.028),(.62,.89),(.73,1),(.82,.94)]))
    if u>.82: lift=.94*(1-((u-.82)/.18)**2)
    shock=sin(pi*u/.16) if u<.16 else 0.
    p=legacy.make_pose(hip_y=-.052-.052*shock+.037*lift,spine_yaw=.19*lift-.09,
        spine_pitch=.19-.16*lift,head_pitch=.19+.11*lift+.07*shock,head_yaw=.21-.13*lift,
        breath=.45+.35*sin(t*3.8),spine_roll=-.065*lift,bounce=-shock+.38*lift)
    p.update(r_goal=(.44+.105*lift,nail_y+.19+.54*lift,.46-.21*lift),
             r_tool=-1.28*lift, r_curl=1., l_goal=(-.46,1.245,.749),l_curl=.12)
    return p
