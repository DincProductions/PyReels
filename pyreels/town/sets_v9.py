"""A compact motion stage and props placed from evaluated sockets."""
from math import sin,cos,pi
from functools import lru_cache
import numpy as np
from .models3d import mat4_translate as T,mat4_rot_y as Y,mat4_rot_z as Z,mat4_rot_x as X,mat4_scale as S
from .rig_v7 import _part
from .rig_v8 import WHITE,INK,STEEL
from .performance import period,GEAR
from .scenes_v7 import STYLE_PIPES_2050

CYAN=(.13,.85,.92)
AMBER=(1.,.385,.097)

def arc(o,mat,radius,thickness,col,n=48,glow=0,ratio=1.):
    for i in range(n):
        angle=2*pi*i/n
        _part(o,mat@Z(angle),(0,radius,0),(radius*2*pi/n*1.012,thickness,thickness*ratio),col,
              mesh='box',glow=glow)

@lru_cache(maxsize=3)
def stage(theme='lagoon'):
    cyan,amber=(CYAN,AMBER) if theme=='lagoon' else ((.53,.36,1.),(.98,.34,.46))
    o=[]
    R=T(0,0,0)
    def box(pos,size,color,**kw):_part(o,R,pos,size,color,mesh='box',**kw)
    box((0,-.138,0),(27,.18,27),(.097,.134,.18),rough=.49)
    box((0,4,-5.5),(30,10,.31),(.105,.15,.21))
    _part(o,R,(0,-.049,0),(7.4,.096,7.4),(.18,.23,.29),mesh='cyl',rough=.66)
    arc(o,X(pi/2)@T(0,0,-.003),2.93,.024,cyan,88,.45,.22)
    for i in range(48):
        a=2*pi*i/48
        _part(o,Y(a),(0,.003,2.81),(.021,.005,.174 if i%4==0 else .064),(.5,.61,.63),mesh='box')
    for i in range(-15,16):
        shade=.085+.023*(i%3)
        box((i*.615,3,-5.27),(.589,6,.104),(shade,shade*1.46,shade*1.9))
    for s in (-1,1):
        col=cyan if s<0 else amber
        box((s*2.21,2.75,-5.14),(.054,6,.04),col,glow=1.68)
        box((s*2.36,2.75,-5.14),(.017,6,.04),col,glow=.65)
        for n in range(9):
            box((s*1.95,.46+.11*n,-5.16),(.19 if n%4==0 else .105,.014,.025),col,glow=.48)
    box((0,.086,-5.17),(18,.062,.06),cyan,glow=1.06)
    arc(o,T(0,2.5,-5.112),1.73,.048,cyan,112,.72)
    arc(o,T(0,2.5,-5.11),1.58,.011,cyan,112,.44)
    style=dict(STYLE_PIPES_2050,light_color=(.93,.85,.77),light_dir=(-.48,-.69,-.64),
           sky_ambient=(.43,.47,.53),ground_ambient=(.23,.22,.29),rim_color=cyan,
           pt_pos=[(-2.9,2.67,-1.6),(2.4,2.32,-1.48),(-1.3,3,2.2),(0,2.9,-4.35)],
           pt_col=[tuple(3*x for x in cyan),tuple(3.25*x for x in amber),(.68,.68,.82),tuple(.95*x for x in cyan)],
           fog_density=.009)
    return o,style

def props_for(o,a,p,b,t,duration,pos,yaw,scale):
    mode=a.get('action','idle')
    kind=a.get('prop',GEAR.get(mode))
    if a.get('seat') and mode=='sit':
        chair=T(*pos)@Y(yaw)@S(scale,scale,scale)
        _part(o,chair,(0,.45,-.04),(.82,.105,.67),(.145,.2,.27))
        for sx in (-.314,.314):
            for sz in (-.266,.193):
                _part(o,chair,(sx,.214,sz),(.058,.429,.058),STEEL,metal=.56)
    if not kind or kind in ('light','none','flashlight'):return
    q=period(a,t,duration)%1
    center=(b['l_hand'][:3,3]+b['r_hand'][:3,3])/2
    root=T(*pos)@Y(yaw)@S(scale,scale,scale)
    carry=T(*center)@Y(yaw)@S(scale,scale,scale)
    right=b['l_hand'] if a.get('mirror') else b['r_hand']
    if kind=='basketball':
        if mode=='dribble':
            # Parabolic free fall and rebound. Radius puts the bottom on y=0.
            d=abs(2*q-1)
            start=root@T(-.607 if a.get('mirror') else .607,.219+1.013*(2*d-d*d),.575)
        else:
            u=min(1,max(0,(q-.172)/.656))
            flight=4*u*(1-u)
            # Ball center is stationary in XZ while airborne. The release/catch
            # ramp separates it from the wrists just before the ballistic arc.
            gate=min(1.,q/.172,(1.-q)/.172)
            gate=gate*gate*(3-2*gate)
            start=carry@T(0,.122,.066)
            release=root@T(0,1.734+1.35*flight,.836)
            start[:3,3]=start[:3,3]*(1-gate)+release[:3,3]*gate
        ball=start@Z(q*2*pi)@Y(.75)
        _part(o,ball,(0,0,0),(.438,.438,.438),(.966,.37,.063),mesh='sphere',rough=.86)
        o[-1]['anchor']=(*map(float,(start@[0,-.219,0,1])[:3]),float(.27*scale))
        for mat in (ball,ball@X(pi/2),ball@Y(pi/2)):
            arc(o,mat,.218,.011,(.135,.074,.054),40)
    elif kind=='crate':
        _part(o,carry,(0,0,.037),(.735,.453,.461),(.98,.52,.112),surface=17)
        for s in (-1,1):
            _part(o,carry,(s*.306,0,.037),(.061,.474,.486),INK)
            _part(o,carry,(0,s*.192,.272),(.736,.039,.038),(.49,.21,.062))
        _part(o,carry,(0,0,.272),(.325,.166,.014),WHITE)
        for i in range(12):
            _part(o,carry,(-.108+i*.019,0,.282),(.006+.003*(i%3),.091,.008),INK,mesh='box')
    elif kind=='phone':
        phone=carry@T(0,.06,.026)@X(.16) if mode=='phone' else right@T(0,.032,.064)@Y(pi/2)
        _part(o,phone,(0,0,0),(.211,.347,.038),(.064,.09,.15),metal=.48)
        _part(o,phone,(0,0,-.021),(.191,.316,.008),CYAN,glow=.94)
        _part(o,phone,(-.047,.103,.023),(.082,.108,.018),STEEL)
        for dy in (.079,.129):
            _part(o,phone,(-.047,dy,.035),(.04,.04,.02),INK,mesh='sphere')
    elif kind=='dumbbells':
        for k in 'lr':
            mat=b[k+'_hand']@X(pi/2)
            _part(o,mat,(0,0,0),(.055,.486,.055),STEEL,mesh='cyl',metal=.84)
            for s in (-1,1):
                _part(o,mat,(0,s*.176,0),(.299,.109,.299),INK,mesh='cyl')
                _part(o,mat,(0,s*.23,0),(.19,.018,.19),AMBER,mesh='cyl')
    else:raise ValueError(f'Unknown prop {kind}')
