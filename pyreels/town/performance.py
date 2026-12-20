"""Performance library. Distances are in actor space, angles in radians."""
from math import sin,cos,pi,exp,sqrt
from functools import lru_cache
import numpy as np
from scipy.interpolate import PchipInterpolator
from .motion_v8 import travel,ramp,keys
from .timeline_v8 import pose_at as classic, ACTIONS as LEGACY, at
from .rig_v8 import skeleton

GROUPS={
 'Hareket':'sneak dash limp heavy_walk sidestep retreat',
 'Duygu':'panic flinch cry laugh shrug exhausted celebrate think shiver dizzy',
 'Spor':'squat lunge stretch jumping_jack jab dodge dance dribble toss bicep_curl',
 'Günlük':'phone call carry check_watch salute clap high_five handshake listen present bow knock',
 'Eski': ' '.join(sorted(LEGACY))}
ACTIONS=set(' '.join(GROUPS.values()).split())
GEAR={'phone':'phone','call':'phone','carry':'crate','heavy_walk':'crate','dribble':'basketball',
      'toss':'basketball','bicep_curl':'dumbbells'}
MOOD={'panic':'shock','flinch':'shock','cry':'worried','laugh':'happy','shrug':'worried',
      'exhausted':'tired','celebrate':'happy','think':'focus','shiver':'worried','dizzy':'tired',
      'limp':'worried','heavy_walk':'exert','dash':'exert','sneak':'focus','dance':'happy',
      'jab':'focus','clap':'happy','squat':'exert','dodge':'focus','high_five':'happy','bow':'happy',
      'bicep_curl':'exert','carry':'exert','phone':'smirk'}

@lru_cache(maxsize=256)
def _curve(knots):
    return PchipInterpolator([v[0] for v in knots],[v[1] for v in knots],axis=0)
def curve(t,*knots):
    """Slope-limited cubic Hermite interpolation without overshoot."""
    return _curve(knots)(max(knots[0][0],min(t,knots[-1][0]))).tolist()

def bump(q,center,width):
    return (1+cos(pi*(q-center)/width))*.5 if abs(q-center)<width else 0.

def period(a,t,duration):
    return (t+a.get('phase',0))*max(.01,float(a.get('cycles',1)))/duration

def _path(a,t,duration,motion):
    cfg=dict(a,action='idle',pose={},gesture=None)
    pos,yaw,scale,p=classic(cfg,t,duration)
    u=max(0,min(1,t/duration))
    if motion in ('sneak','dash','limp','heavy_walk','retreat','sidestep'):
        run=motion=='dash'
        speed={'dash':3.4,'limp':.72,'retreat':.75,'heavy_walk':.83,'sneak':.69,'sidestep':.88}[motion]
        length=float(a.get('distance',speed*duration*scale))/scale
        if length<=0:raise ValueError('distance must be positive')
        # Trapezoidal velocity with short acceleration and braking zones.
        r=.17
        d=length*(u*u/(2*r) if u<r else (u-r/2 if u<1-r else 1-r-(1-u)**2/(2*r)))/(1-r)
        stride=1.68 if run else (.77 if motion in ('sneak','limp') else 1.1)
        n=max(1,round(2*length/stride))
        stride=2*length/n
        ph=2*pi*d/stride
        p=travel(t,d,length,float(run),stride)
        if motion=='sneak':
            p.update(hip_y=p['hip_y']-.226,spine_pitch=.43,head_pitch=-.32,
                     head_yaw=.46*sin(3*t),l_elbow=1.1,r_elbow=.96)
        if motion=='dash':
            p['spine_pitch']+=.12
            p['head_pitch']-=.11
        if motion=='limp':
            sag=.5+.5*cos(ph)
            p.update(hip_y=p['hip_y']-.113*sag,spine_roll=.22*sag,spine_pitch=.27,head_pitch=-.07)
        if motion=='retreat':
            d=-d
            for k in 'lr':
                x,y,z=p[k+'_foot']
                p[k+'_foot']=(x,y,-z)
                p[k+'_pitch']*=.4
            p.update(spine_pitch=-.13,head_pitch=.1)
        if motion=='sidestep':
            total=max(1,round(length/.50))
            step=length/total
            v=u*total
            i=min(total-1,int(v))
            q=v-i
            base=step*(i+ramp(q,.05,.95))
            for s,k in ((-1,'l'),(1,'r')):
                f=ramp(q,.49,.97) if s<0 else ramp(q,.03,.51)
                p[k+'_foot']=(s*.185+step*(i+f)-base,.14+.144*sin(pi*f),0)
                p[k+'_pitch']=0
            p.update(hip_y=-.176-.055*cos(4*pi*q),spine_roll=.11*sin(2*pi*q),l_sh_z=-.89,r_sh_z=.89)
            pos+=scale*base*np.array([cos(yaw),0,-sin(yaw)])
        else:pos+=scale*d*np.array([sin(yaw),0,cos(yaw)])
    return pos,yaw,scale,p

def raw(a,t,duration):
    m=a.get('action','idle')
    if m in LEGACY:
        return classic({**a,'pose':{}},t,duration)
    if m not in ACTIONS:raise ValueError(f'Unknown action {m}')
    pos,yaw,scale,p=_path(a,t,duration,m)
    q=period(a,t,duration)%1.
    h=2*pi*q
    x=sin(h)
    y=cos(h)
    rise=.5-.5*y
    w=sin(2*h)
    p['plant']=True
    if m=='panic':
        p.update(spine_pitch=-.14,hip_y=-.17+.035*w,head_pitch=.14,head_yaw=.46*sin(h*2),
                 spine_roll=.08*x,breath=.8+.7*w)
    elif m=='flinch':
        v=curve(q,(0,0),(.19,0),(.29,1),(.44,.72),(.7,.22),(1,0))
        p.update(spine_pitch=-.28*v,hip_y=-.28*v,head_pitch=.43*v,head_yaw=.42*v,spine_roll=-.14*v)
    elif m=='cry':
        p.update(hip_y=-.09,spine_pitch=.27+.04*cos(h*4),head_pitch=.23+.045*sin(h*4),
                 breath=.7+.55*cos(h*4),head_roll=.09*x)
    elif m=='laugh':
        p.update(spine_pitch=.11+.20*x,head_pitch=-.18+.17*x+.07*cos(h*5),
                 hip_y=-.076+.032*cos(5*h),breath=.8+.44*sin(5*h),head_roll=.11*y)
    elif m=='shrug':
        p.update(head_roll=-.21*rise,head_pitch=-.08*rise,spine_roll=.081*rise)
    elif m=='exhausted':
        p.update(hip_y=-.21,spine_pitch=.76+.069*y,head_pitch=-.19+.087*x,breath=.89+.7*y)
    elif m=='celebrate':
        p.update(hip_y=-.154*bump(q,.17,.155)-.137*bump(q,.74,.13),spine_pitch=-.086*rise,
                 l_sh_z=-.11-2.53*rise,r_sh_z=.1+2.60*rise,head_pitch=-.32*rise,l_curl=.93,r_curl=.93)
        pos[1]+=scale*.37*max(0,1-((q-.46)/.22)**2)
    elif m=='think':
        p.update(head_roll=.14+.06*x,head_yaw=-.21+.16*y,head_pitch=.06+.07*x,hip_x=.056)
    elif m=='shiver':
        p.update(spine_pitch=.20,spine_yaw=.049*sin(9*h),hip_y=-.125+.018*cos(10*h),
                 head_roll=.049*sin(8*h),head_pitch=.13)
    elif m=='dizzy':
        p.update(hip_x=.135*x,spine_roll=.26*x,spine_pitch=.22*y,head_roll=-.24*sin(h-.5),
                 head_yaw=.42*cos(h-.8),l_sh_z=-.91+.38*y,r_sh_z=.94+.38*x,hip_y=-.16)
    elif m=='squat':
        p.update(hip_y=-.48*rise,hip_z=-.24*rise,spine_pitch=.62*rise,head_pitch=-.53*rise,
                 l_foot=(-.29,.14,0),r_foot=(.29,.14,0),l_sh_x=-1.98*rise,r_sh_x=-1.98*rise)
    elif m=='lunge':
        p.update(l_foot=(-.21,.14,.49),r_foot=(.21,.14,-.49),hip_z=.15*rise,
                 hip_y=-.19-.29*rise,spine_pitch=.15,head_pitch=-.09,l_elbow=1.28,r_elbow=1.24)
    elif m=='stretch':
        p.update(spine_roll=.49*x,head_roll=-.11*x,l_sh_z=-2.75,r_sh_z=2.75,
                 l_foot=(-.285,.14,0),r_foot=(.285,.14,0),l_elbow=.14,r_elbow=.14)
    elif m=='jumping_jack':
        f=ramp(q,.1,.4)*(1-ramp(q,.6,.9))
        p.update(l_foot=(-.17-.32*f,.14,0),r_foot=(.17+.32*f,.14,0),
                 hip_y=-.12*(.5+.5*cos(2*h)),l_sh_z=-.10-2.52*f,r_sh_z=.1+2.52*f)
        pos[1]+=scale*.22*max(0.,1.-((q% .5-.25)/.15)**2)
    elif m=='jab':
        hit=bump(q,.29,.16)-bump(q,.65,.18)
        p.update(l_foot=(-.22,.14,.22),r_foot=(.22,.14,-.22),hip_y=-.14+.04*w,
                 spine_yaw=.54*hit,pelvis_yaw=.16*hit,head_yaw=-.63*hit,spine_pitch=.134+.10*abs(hit))
    elif m=='dodge':
        p.update(spine_roll=.39*x,hip_x=-.128*x,hip_y=-.16-.24*abs(x),head_roll=-.29*x,spine_pitch=.26)
    elif m=='dance':
        p.update(hip_x=.14*x,hip_y=-.14+.072*cos(2*h),spine_yaw=.37*y,spine_roll=.22*x,
                 head_roll=-.28*sin(h-.25),head_yaw=-.28*y,head_pitch=.125*w,
                 l_sh_z=-1.15-.79*x,r_sh_z=1.15-.79*x,l_sh_x=-.57*w,r_sh_x=.57*w,
                 l_elbow=1.05+.6*y,r_elbow=1.05-.6*y,l_wrist=.53*x,r_wrist=-.53*x,
                 l_foot=(-.27,.14+.15*max(0,x)**2,0),r_foot=(.27,.14+.15*max(0,-x)**2,0))
    elif m=='dribble':
        p.update(spine_pitch=.28+.076*y,hip_y=-.22+.069*y,head_pitch=-.10,spine_roll=-.105,
                 l_sh_z=-.89,l_elbow=.83,r_foot=(.26,.14,.18),l_foot=(-.26,.14,-.19))
    elif m=='toss':
        p.update(spine_pitch=.09+.11*y,head_pitch=.12-.45*rise,hip_y=-.16+.14*rise)
    elif m=='bicep_curl':
        p.update(l_elbow=.14+2.12*rise,r_elbow=.14+2.12*rise,spine_pitch=-.09*rise,
                 l_sh_z=-.20,r_sh_z=.20,r_curl=1.,l_curl=1.,l_twist=1.57,r_twist=-1.57)
    elif m=='bow':
        p.update(spine_pitch=.96*rise,head_pitch=.19*rise,hip_z=-.17*rise,hip_y=-.07*rise,
                 l_sh_x=-.81*rise,r_sh_x=-.81*rise,l_elbow=.09,r_elbow=.09)
    elif m in ('call','listen','phone','check_watch'):
        p.update(head_roll=.14*(m in ('call','listen')),head_pitch=.41 if m in ('phone','check_watch') else .053,
                 head_yaw=(-.25 if m=='check_watch' else .05)+.07*x)
    elif m in ('carry','heavy_walk'):
        p.update(spine_pitch=-.067+.035*w,head_pitch=.16,breath=.92+.58*w)
    elif m=='knock':p.update(head_yaw=.24,spine_pitch=.08+.04*sin(h*3))
    elif m=='present':p.update(spine_yaw=.29*x,head_yaw=-.22*x,head_roll=.1*y)
    # Shoulder girdle moves with raised arms. Explicit body-space elbow pole
    # directions keep a bent wrist on the desired side of the ribcage.
    for s,k in ((-1,'l'),(1,'r')):
        right=s==1
        def reach(goal,curl=.25,pole=None,tool=None,twist=0):
            p[k+'_goal']=goal
            p[k+'_pole']=pole or (s*.80,-1,-.53)
            p[k+'_curl']=curl
            if tool is not None:p[k+'_tool']=tool
            p[k+'_twist']=twist
        if m=='limp':
            if right:reach((.28,1.27,.33),.51)
        elif m=='retreat':reach((s*.39,1.57+.08*x,.56),.095,tool=pi,twist=s*pi/2)
        elif m=='panic':reach((s*.417,2.05+.065*w,.224),.11,(s*.85,-1,.46),pi)
        elif m=='flinch':
            reach((s*(.46-.24*v),1.04+.72*v,.37+.07*v),.42)
        elif m=='cry':reach((s*.188,1.843+.033*sin(4*h+s),.721),.72)
        elif m=='laugh':reach((s*.122,1.32+.046*cos(5*h),.33+.125*x),.38)
        elif m=='shrug':
            p[k+'_lift']=.094*rise
            reach((s*(.57+.24*rise),1.14+.63*rise,.28),.092,tool=-1.55,twist=-s*1.48)
        elif m=='exhausted':reach((s*.234,.566+.045*y,.397),.30)
        elif m=='think':reach((.045,1.891,.421),.61) if right else reach((.187,1.39,.372),.28)
        elif m=='shiver':reach((-s*.229,1.53+s*.073,.407+.03*x),.41)
        elif m in ('jab','dodge'):
            punch=(bump(q,.65,.18) if right else bump(q,.29,.16)) if m=='jab' else 0.
            reach((s*(.268-.17*punch)-(.245*x if m=='dodge' else 0),1.845+.039*w-.24*(abs(x) if m=='dodge' else 0),
                   .52+.62*punch),1.,tool=-1.57)
        elif m=='dribble' and right:reach((.608,1.31+.211*y,.51),.16,tool=-1.50,twist=-1.42)
        elif m=='toss':
            launch=bump(q,.193,.164)+bump(q,.807,.164)
            reach((s*.196,1.25+.38*launch+.077*rise,.61+.129*launch),.18,tool=-1.44,twist=-s*1.42)
        elif m in ('heavy_walk','carry'):reach((s*.422,1.33+.03*w,.495),.47,tool=-1.53)
        elif m=='phone':
            reach((s*.138,1.666+.021*y,.533),.45,tool=-.95)
        elif m=='call' and right:reach((.419,2.109+.018*x,.119),.49,(1,-1,.28),pi)
        elif m=='listen' and right:reach((.437,2.204,.047),.21,(1,-.8,.3),pi)
        elif m=='check_watch':
            reach((-.132,1.56+.046*x,.526),.63) if right else reach((-.065,1.48+.046*x,.43),.27)
        elif m=='salute' and right:
            reach((.293,2.285,.354),.08,(1,-.1,.51),pi)
        elif m=='clap':
            reach((s*(.062+.42*rise),1.567+.071*x,.548),.09,tool=-1.79)
        elif m=='high_five':
            if right:reach((.405,1.46+.64*rise,.212+.295*rise),.06,tool=-2.85,twist=s*1.57)
        elif m=='handshake' and right:reach((.329,1.358+.066*w,.674),.57,tool=-1.54)
        elif m=='present':
            reach((s*(.589+.14*s*x),1.39+.22*s*x,.371),.16,tool=-1.25,twist=-s*1.57)
        elif m=='knock' and right:reach((.38,1.92,.43+.275*(.5-.5*cos(3*h))),.97,tool=-2.09)
    return pos,yaw,scale,p
