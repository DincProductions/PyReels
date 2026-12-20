"""Actor rig. Local transforms are computed once; props and geometry use identical sockets."""
from dataclasses import dataclass
from math import sin,cos,pi,sqrt
import numpy as np
from . import models3d as m
from .models3d import mat4_translate as T,mat4_rot_x as X,mat4_rot_y as Y,mat4_rot_z as Z,mat4_scale as S
from .rig_v7 import _part
from .anim_v7 import make_pose
from .motion_v8 import solve,bone

@dataclass(frozen=True)
class Costume:
    shirt:tuple=(.033,.624,.656)
    trim:tuple=(.021,.32,.39)
    edge:tuple=(.14,.83,.79)
    jeans:tuple=(.095,.125,.195)
    shoes:tuple=(.89,.10,.14)
    hair:tuple=(.365,.155,.085)
    skin:tuple=(.97,.76,.575)
    eyes:tuple=(131,65,24)
    freckles:bool=True
    haircut:str='swept'
    glasses:bool=False

JOSH=Costume()
NIGHT=Costume((.21,.17,.46),(.094,.083,.26),(.83,.61,1.),(.12,.105,.19),
              (.34,.24,.61),(.155,.085,.082),(.72,.45,.32),(44,87,98),False,"curls",True)
WHITE=(.94,.96,.96)
INK=(.05,.067,.11)
STEEL=(.64,.73,.78)

def skeleton(p):
    """Build transforms in unscaled actor space. Foot targets are ankle centers."""
    pelvis=Y(p['pelvis_yaw'])@Z(p['pelvis_roll'])@X(p['pelvis_pitch'])
    origin=np.array([p['hip_x'],.986+p['hip_y'],p['hip_z']])
    legs={}
    for s,k in ((-1,'l'),(1,'r')):
        if k+'_foot' in p or p.get('plant',False):
            target=np.array(p.get(k+'_foot',(s*.182,.14,0)))
            offset=pelvis[:3,:3]@np.array([s*.172,-.04,0])
            delta=target-origin-offset
            # Lower the pelvis to keep both planted legs inside the reach sphere.
            top=sqrt(max(0.,.839**2-delta[0]**2-delta[2]**2))
            origin[1]=min(origin[1],target[1]+top-offset[1])
            legs[k]=target
    hip=T(*origin)@pelvis
    spine=hip@T(0,.10,0)@Y(p['spine_yaw'])@Z(p['spine_roll'])@X(p['spine_pitch'])
    neck=spine@T(0,.863,0)
    head=neck@T(0,.1,0)@Y(p['head_yaw'])@X(p['head_pitch'])@Z(p['head_roll'])@T(0,.258,.008)
    b=dict(hip=hip,spine=spine,chest=spine@T(0,.36,0),neck=neck,head=head)
    for s,k in ((-1,'l'),(1,'r')):
        A=hip@T(s*.172,-.04,0)
        if k in legs:
            a=A[:3,3]
            j,end=solve(a,legs[k],(s*.12,0,1),.42,.42)
            upper,lower=bone(a,j),bone(j,end)
            foot=T(*end)@X(p.get(k+'_pitch',0))
        else:
            upper=A@Z(p[k+'_hip_z'])@X(p[k+'_hip_x'])
            lower=upper@T(0,-.42,0)@X(p[k+'_knee'])
            foot=lower@T(0,-.42,0)@X(p[k+'_ankle'])
        sh=spine@T(s*.435,.661+.019*p['breath'],0)
        if k+'_goal' in p:
            a=sh[:3,3]
            j,end=solve(a,p[k+'_goal'],(s*.51,-1,-.39),.38,.39)
            arm,el=bone(a,j),bone(j,end)
            hand=T(*end)@X(p[k+'_tool']) if k+'_tool' in p else el@T(0,-.39,0)
        else:
            arm=sh@Z(p[k+'_sh_z'])@Y(p[k+'_sh_y'])@X(p[k+'_sh_x'])
            el=arm@T(0,-.38,0)@X(-p[k+'_elbow'])
            hand=el@T(0,-.39,0)
        hand=hand@X(p.get(k+'_wrist',0))@Y(p.get(k+'_twist',0))
        for name,mat in zip(('thigh','shin','foot','arm','el','hand'),(upper,lower,foot,arm,el,hand)):
            b[k+'_'+name]=mat
    return b

def actor(pos=(0,0,0),yaw=0,pose=None,t=0,scale=1.,costume=JOSH,texture='lead',hammer=False):
    p=make_pose(**(pose or {}))
    root=T(*pos)@Y(yaw)@S(scale,scale,scale)
    b={k:root@v for k,v in skeleton(p).items()}
    o=[]
    c=costume
    def part(parent,xyz,size,col,mesh='soft',rot=(0,0,0),rough=.59,metal=0,glow=0,surface=0,tex=None):
        _part(o,parent,xyz,size,col,rot,mesh,rough,metal,glow,tex,surface)
    def panel(parent,xyz,size,col,**kw):
        part(parent,xyz,size,col,mesh='rbox',**kw)
    def cloth(mat,mesh,col,size=(1,1,1)):
        part(mat,(0,0,0),size,col,mesh,rough=.78,surface=81)
    br=p['breath']
    bounce=p.get('bounce',0)
    speed=p.get('speed',0)
    chest=b['chest']@S(1+.012*br,1,1+.039*br)
    part(b['hip'],(0,-.045,0),(.628,.22,.327),c.jeans)
    cloth(chest,'hoodie',c.shirt)
    cloth(chest@T(0,.21,-.19)@X(-.18+.05*bounce),'hood',c.trim)
    part(chest,(0,-.371,0),(.65,.088,.381),c.trim,rough=.79)
    part(chest,(0,.336,-.046),(.721,.204,.525),c.trim)
    part(chest,(0,.39,-.05),(.68,.145,.51),c.shirt)
    cloth(chest@T(0,-.202,.192),'pouch',c.trim)
    # Raised seams, metal eyelets, cord lag, toggle tips and stitched sleeve tabs.
    for s in (-1,1):
        panel(chest,(s*.209,-.19,.223),(.016,.149,.012),c.edge,rot=(0,0,s*.56))
        part(chest,(s*.105,.279,.203),(.061,.065,.021),INK)
        part(chest,(s*.105,.279,.215),(.042,.046,.012),STEEL,metal=.7)
        cord=chest@T(s*.105,.28,.223)@Z(s*.076+.075*sin(t*4.7+s)+.11*p['spine_yaw'])@X(-.05-.17*speed-.08*bounce)
        length=.25+s*.019
        part(cord,(0,-length/2,0),(.018,length,.018),WHITE,'cyl')
        part(cord,(0,-length,0),(.024,.051,.024),INK,'cyl',metal=.36)
    # Small geometric double-chevron crest
    for y,col in ((.149,WHITE),(.10,c.edge)):
        for s in (-1,1):
            panel(chest,(.231+s*.024,y,.205),(.066,.024,.016),col,rot=(0,0,s*.56))
    part(b['neck'],(0,.006,0),(.276,.228,.26),c.skin,'cyl')
    head=b['head']
    part(head,(0,0,0),(.696,.675,.635),(1,1,1),'face8',rough=.71,tex=texture,surface=80)
    for s in (-1,1):
        part(head,(s*.341,-.058,.008),(.104,.164,.112),c.skin,'sphere',surface=80)
        part(head,(s*.367,-.058,.046),(.049,.083,.04),tuple(x*.81 for x in c.skin),'sphere')
    hair=head@T(0,.014,-.008)@X(.026*bounce-.044*speed)@Z(.02*sin(4*t)+.025*bounce)
    part(hair,(0,.16,-.109),(.711,.448,.519),c.hair)
    part(hair,(0,.038,-.242),(.682,.455,.25),tuple(x*.80 for x in c.hair))
    for sx in (-.24,-.12,0,.12,.24):
        part(hair,(sx,.005,-.31+.85*sx*sx),(.177,.32-.42*abs(sx),.106),tuple(x*.91 for x in c.hair),rot=(.1,0,.23))
    if c.haircut=='curls':
        for row in range(3):
            for i in range(7-row):
                x=(i-(6-row)/2)*.105
                y=.26+row*.079-.95*x*x+.032*sin(7*i+row)
                z=.225-.124*row-.5*x*x
                tone=.92+.14*sin(i*4.3+row)
                part(hair,(x,y,z),(.225,.223,.249),tuple(x* tone for x in c.hair),'sphere',surface=82)
    elif c.haircut=='crop':
        for i in range(-2,3):
            part(hair,(i*.127,.289-i*i*.009,.067),(.205,.191,.463),c.hair,rot=(.11,0,-.24),surface=82)
    elif c.haircut!='swept':
        raise ValueError('Unknown haircut '+c.haircut)
    if c.glasses:
        for side in (-1,1):
            for i in range(20):
                angle=i*pi/10
                part(head,(side*.136+.111*cos(angle),-.019+.095*sin(angle),.33),
                     (.014,.039,.016),INK,rot=(0,0,angle),rough=.28)
            panel(head,(side*.301,-.004,.196),(.016,.019,.30),INK,rot=(0,-side*.34,0))
        panel(head,(0,-.017,.329),(.066,.016,.018),INK)
    for i,factor in enumerate((.91,1.17,1.4,1.06) if c.haircut=='swept' else ()):
        h=hair@Z(.012*bounce*i)@S(1.018,.935,1.005)
        cloth_name='hair'+str(i) if i<3 else 'fringe8'
        part(h,(0,0,0),(1,1,1),tuple(x*factor for x in c.hair),cloth_name,rough=.52,surface=82)
    for s,k in ((-1,'l'),(1,'r')):
        arm,el,hand,thigh,shin,foot=[b[k+'_'+j] for j in ('arm','el','hand','thigh','shin','foot')]
        cloth(arm,'sleeve',c.shirt,(.235,.38,.237))
        part(arm,(0,-.164,0),(.264,.048,.274),c.trim)
        part(arm,(0,-.204,0),(.260,.021,.272),c.edge)
        part(el,(0,0,0),(.216,.211,.219),c.shirt,'sphere')
        cloth(el,'fore',c.shirt,(.237,.39,.231))
        part(el,(0,-.344,0),(.228,.101,.23),c.trim)
        part(el,(0,-.375,0),(.232,.019,.232),c.edge)
        # Palm, grouped fingers, articulated thumb; grip closes toward the palm.
        curl=p.get(k+'_curl',.96 if hammer and k=='r' else .29)
        part(hand,(0,-.026,0),(.175,.169,.177),c.skin,surface=80)
        for j in range(3):
            if j==2 and p.get(k+'_point',False):
                part(hand,(-s*.025,-.146,.051),(.069,.203,.054),c.skin,surface=80)
                continue
            knuckle=hand@T(-s*.018,-.067,(j-1)*.051)@Z(-s*(.22+curl*1.21))
            part(knuckle,(0,-.036,0),(.099,.105,.057),c.skin,surface=80)
        part(hand,(-s*.071,-.019,.078),(.088,.12,.084),c.skin,rot=(.51,-s*.12,s*.36),surface=80)
        cloth(thigh,'denim',c.jeans,(.297,.42,.286))
        part(thigh,(s*.141,-.196,0),(.038,.17,.209),tuple(x*1.31 for x in c.jeans))
        part(thigh,(s*.152,-.13,0),(.034,.049,.21),INK)
        part(shin,(0,0,0),(.251,.227,.26),c.jeans,'sphere')
        cloth(shin,'denim',c.jeans,(.267,.409,.267))
        part(shin,(0,-.327,0),(.262,.086,.265),INK)
        part(foot,(0,0,0),(1,1,1),WHITE,'sole',rough=.68)
        part(foot,(0,0,0),(1,1,1),c.shoes,'trainer')
        part(foot,(0,.071,-.103),(.201,.085,.049),WHITE)
        for n in range(3):
            part(foot,(0,.075-.021*n,.132+.033*n),(.144,.022,.028),WHITE,rot=(.42,0,0))
        panel(foot,(s*.141,-.01,.034),(.019,.046,.186),WHITE,rot=(-.34,0,0))
    if hammer:
        grip=b['r_hand'] if 'r_tool' in p else b['r_hand']@X(.72)
        part(grip,(0,0,.21),(.069,.743,.073),(.78,.45,.21),'cyl',rot=(pi/2,0,0),surface=17)
        part(grip,(0,0,-.019),(.082,.291,.084),INK,'cyl',rot=(pi/2,0,0))
        for z in (-.152,.112,.425):
            part(grip,(0,0,z),(.087,.024,.086),STEEL,'cyl',rot=(pi/2,0,0),metal=.75)
        panel(grip,(0,.018,.56),(.139,.31,.163),(.91,.043,.048),metal=.52,rough=.29)
        part(grip,(0,-.15,.56),(.147,.080,.161),STEEL,'cyl',metal=.83,rough=.28)
        panel(grip,(0,.167,.564),(.141,.059,.132),(.57,.044,.071),metal=.63)
        b['strike']=grip@T(0,-.19,.56)
    return o,b
