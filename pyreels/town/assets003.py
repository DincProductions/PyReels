"""Procedural set dressing, interior car, Bob and low-cost zombie rigs."""
import math
import random
from . import models3d as m

SIGN_SPECS = {
    'market': ('TOWN MART', (20, 91, 75), (255, 255, 224)),
    'checkout': ('CHECKOUT 01', (25, 39, 59), (255,255,255)),
    'mall': ('WESTVIEW MALL', (38, 47, 74), (240,225,188)),
    'fashion': ('STYLE / CO.', (35, 30, 43), (255,230,198)),
    'snacks': ('SNACKS', (155, 60, 34), (255,243,206)),
    'drinks': ('DRINKS', (29, 80, 148), (233,246,255)),
    'radio': ('EMERGENCY ALERT', (119, 23, 25), (255,220,145)),
    'shelter': ('SHELTER  2 MI', (25, 88, 66), (240,255,235)),
    'fuel': ('LOW FUEL', (46, 14, 18), (255,105,68)),
    'clock': ('6:07 PM', (15, 22, 32), (255,95,70)),
    'clockearly': ('5:30 PM', (15, 22, 32), (230,252,255)),
    'alarm': ('MISSED ALARM', (64, 21, 26), (255,199,130)),
    'gas': ('GAS', (25, 45, 63), (255,190,45)),
}
WHITE=(.89,.92,.94); DARK=(.07,.09,.13); TEAL=(.08,.45,.41)

def part(o,p,s,c,mesh='box',rot=(0,0,0),glow=0,tex=None,parent=None,rough=.65,metal=0):
    mat=m.mat4_trs(p,rot,s)
    if parent is not None: mat=parent @ mat
    o.append(m.item(mesh,mat,c,rough,metal,glow,tex))

def sign(o,key,p,s,parent=None,rot=(0,0,0),glow=.12):
    part(o,p,s,(1,1,1),tex=key,parent=parent,rot=rot,glow=glow)

def street():
    o=[]; rng=random.Random(302)
    part(o,(0,-.15,0),(60,.25,104),(.13,.15,.17))
    for x in [-1.5,1.5]:
        for z in range(-48,49,6): part(o,(x,.005,z),(.10,.012,2.8),(.83,.75,.39))
    for side in [-1,1]:
        x=side*7.7
        part(o,(x,.12,0),(3.4,.24,104),(.48,.48,.49))
        for z in range(-42,44,12):
            h=rng.uniform(7,13); col=rng.choice([(.48,.42,.35),(.43,.48,.54),(.57,.54,.49),(.36,.43,.49)])
            part(o,(side*14,h/2,z),(9,h,10.2),col)
            part(o,(side*14,h+.12,z),(9.3,.24,10.5),(.21,.25,.28))
            for y in range(3,int(h),2):
                for dz in [-3.4,0,3.4]:
                    part(o,(side*9.45,y,z+dz),(.06,1.17,1.62),(.12,.22,.30),rough=.2)
            part(o,(side*9.43,1.25,z),(.075,2.5,3.0),(.14,.22,.27))
            part(o,(side*6.6,2.5,z+4),(.12,5,.12),DARK,'cyl')
            part(o,(side*5.8,4.9,z+4),(1.75,.15,.16),DARK)
            part(o,(side*5.1,4.82,z+4),(.45,.13,.31),(.98,.82,.51),glow=.55)
    for z in [-35,-12,14,36]:
        for x in [-5.0,5.0]:
            if rng.random()<.8: o+=parked(x,z,rng.choice([(.43,.10,.13),(.22,.32,.47),(.37,.39,.42)]),rng.uniform(-.3,.3))
    return o

def parked(x,z,color,yaw=0):
    o=[]; root=m.mat4_translate(x,0,z)@m.mat4_rot_y(yaw)
    part(o,(0,.52,0),(1.8,.64,3.6),color,'rbox',parent=root)
    part(o,(0,1.02,-.12),(1.50,.65,1.85),(.10,.20,.28),'rbox',parent=root,rough=.18)
    for a in [-1,1]:
        for b in [-1,1]:
            part(o,(a*.88,.32,b*1.15),(.24,.64,.64),DARK,'cyl',(0,0,math.pi/2),parent=root)
            part(o,(a*.61,.55,b*1.8),(.35,.16,.04),(.9,.75,.55) if b==1 else (.75,.08,.07),parent=root)
    return o

def room():
    o=[]
    part(o,(0,-.12,0),(12,.24,12),(.38,.25,.17))
    part(o,(0,2.5,-4.3),(12,5,.22),(.36,.48,.58))
    part(o,(-5.3,2.5,0),(.22,5,10),(.30,.39,.48))
    part(o,(1.5,2.9,-4.16),(3.6,2.2,.06),(.48,.77,.96),glow=.4)
    for x in [-.3,1.5,3.3]: part(o,(x,2.9,-4.05),(.09,2.2,.12),WHITE)
    part(o,(1.5,2.9,-4.05),(3.6,.09,.12),WHITE)
    part(o,(-2.5,.40,-1.8),(2.2,.72,3.2),(.27,.20,.16),'rbox')
    part(o,(-2.5,.85,-1.8),(2.1,.25,3.1),(.17,.54,.65),'rbox')
    part(o,(-2.5,1.02,-2.9),(1.6,.20,.64),WHITE,'rbox')
    part(o,(-2.5,1.12,-3.37),(2.2,1.1,.13),(.28,.19,.13),'rbox')
    part(o,(-.8,.48,-2.8),(.7,.88,.75),(.30,.21,.16),'rbox')
    part(o,(-.8,1.01,-2.8),(.46,.19,.26),DARK,'rbox')
    part(o,(1.8,.015,-.8),(3.5,.03,2.1),(.56,.29,.25),'rbox')
    return o

def market():
    o=[]; rng=random.Random(9)
    part(o,(0,-.12,0),(15,.24,18),(.63,.66,.68))
    for x in range(-7,8,2): part(o,(x,.007,0),(.022,.012,18),(.32,.36,.39))
    for z in range(-8,9,2): part(o,(0,.009,z),(15,.012,.022),(.32,.36,.39))
    part(o,(0,2.5,-8),(15,5,.25),(.69,.76,.75))
    part(o,(-7.4,2.5,0),(.25,5,16),(.64,.72,.71))
    sign(o,'market',(0,3.85,-7.82),(6,1.25,.06))
    colors=[(.91,.23,.13),(.14,.55,.88),(.98,.78,.12),(.18,.69,.36),(.61,.25,.64)]
    # Two aisles flanking an unobstructed camera/actor path.
    for x in [-3.0,3.0]:
        for z in [-4,0]:
            part(o,(x,1.12,z),(.14,2.24,3.3),(.24,.33,.36))
            for y in [.34,1.02,1.70]:
                part(o,(x,y,z),(1.5,.09,3.45),(.76,.80,.81))
                for i in range(7):
                    zz=z-1.34+i*.43
                    for side in [-1,1]:
                        col=rng.choice(colors); h=rng.uniform(.25,.48)
                        part(o,(x+side*.40,y+.05+h/2,zz),(.31,h,.28),col,'box')
                        part(o,(x+side*.40,y+.05+h*.58,zz+0.145),(.23,.065,.015),WHITE)
            sign(o,'snacks' if x<0 else 'drinks',(x,2.45,z+1.73),(1.45,.34,.055))
    part(o,(3.3,.55,5.1),(2.5,1.1,1.2),TEAL,'rbox')
    part(o,(3.3,1.12,5.1),(2.6,.11,1.24),(.16,.20,.24))
    part(o,(3.8,1.38,5.0),(.6,.43,.24),DARK,'rbox')
    sign(o,'checkout',(3.3,2.9,5.1),(2.3,.56,.06))
    for z in [-6,-1,4]: part(o,(0,4.4,z),(5,.12,.24),WHITE,glow=1.2)
    return o

def cart(pos=(0,0,0),full=True):
    o=[]; root=m.mat4_translate(*pos); metal=(.55,.61,.67)
    for y in [.55,1.06]:
        for x in [-.42,.42]: part(o,(x,y,0),(.045,.045,1.08),metal,parent=root,metal=.5)
        for z in [-.52,.52]: part(o,(0,y,z),(.87,.045,.045),metal,parent=root,metal=.5)
    for x in [-.42,.42]:
        for i in range(7): part(o,(x,.8,-.51+i*.17),(.035,.52,.035),metal,parent=root)
    for z in [-.52,.52]:
        for i in range(5): part(o,(-.4+i*.2,.8,z),(.035,.52,.035),metal,parent=root)
    part(o,(0,.57,0),(.83,.06,1.05),metal,parent=root)
    part(o,(0,1.12,-.71),(.92,.10,.10),(.85,.12,.13),'rbox',parent=root)
    for x in [-.36,.36]:
        for z in [-.42,.42]:
            part(o,(x,.33,z),(.06,.43,.06),metal,parent=root)
            part(o,(x,.12,z),(.13,.24,.24),DARK,'cyl',(0,0,math.pi/2),parent=root)
    if full:
        for i,c in enumerate([(.96,.18,.11),(.14,.61,.9),(.95,.74,.13),(.64,.25,.18),(.19,.7,.3),(.75,.12,.4)]):
            part(o,((i%2-.5)*.39,.79+(i%3)*.1,(i//2-1)*.31),(.35,.42,.30),c,'rbox',rot=(.13*i,0,.12),parent=root)
    return o

def mall():
    o=[]
    part(o,(0,-.12,0),(15,.24,13),(.56,.57,.59))
    part(o,(0,2.4,-5.5),(15,5,.25),(.31,.27,.32))
    sign(o,'fashion',(0,3.5,-5.32),(5.5,1.1,.09))
    for x in [-5,5]:
        part(o,(x,1.4,-3.6),(3,.12,.18),(.64,.64,.67))
        for i in range(6):
            part(o,(x-1.15+i*.45,1.1,-3.6),(.31,.68,.39),[(.15,.31,.57),(.73,.23,.34),(.85,.71,.43)][i%3],'rbox')
        part(o,(x,.17,-2), (2.4,.34,2.0),(.22,.22,.25),'rbox')
    for x in [-4,4]:
        part(o,(x,4.4,-1),(3.4,.12,.22),WHITE,glow=1)
    # Cafe table and seats.
    part(o,(0,.72,0),(1.85,.15,1.2),(.54,.34,.20),'rbox')
    part(o,(0,.36,0),(.22,.68,.22),DARK,'cyl')
    for x in [-1.15,1.15]:
        part(o,(x,.43,0),(.75,.12,.75),(.19,.23,.27),'rbox')
        part(o,(x,.78,-.34),(.75,.62,.12),(.19,.23,.27),'rbox')
        part(o,(x,.19,0),(.10,.38,.10),DARK,'cyl')
    for x in [-.55,.55]:
        part(o,(x,.91,.06),(.20,.30,.20),(.89,.24,.17),'cyl')
        part(o,(x,1.08,.06),(.22,.055,.22),WHITE,'cyl')
    return o

def radio_prop(pos=(0,0,0)):
    o=[]; root=m.mat4_translate(*pos)
    part(o,(0,.29,0),(1.18,.58,.43),(.12,.14,.17),'rbox',parent=root)
    for i in range(7): part(o,(-.37,.17+i*.035,.224),(.27,.014,.018),(.40,.43,.46),parent=root)
    sign(o,'radio',(.18,.38,.225),(.66,.18,.022),parent=root,glow=.7)
    part(o,(.44,.14,.24),(.13,.13,.06),(.65,.67,.68),'cyl',(math.pi/2,0,0),parent=root)
    part(o,(-.39,.81,0),(.045,.62,.045),(.60,.63,.67),'cyl',rot=(0,0,.24),parent=root)
    return o

def phone(key='clock',pos=(0,0,0),yaw=0):
    o=[]; root=m.mat4_translate(*pos) @ m.mat4_rot_y(yaw)
    part(o,(0,0,0),(.71,1.19,.075),DARK,'rbox',parent=root)
    part(o,(0,0,.044),(.63,1.07,.014),(.13,.22,.36),'rbox',parent=root,glow=.28)
    sign(o,key,(0,.16,.057),(.60,.26,.01),parent=root,glow=.65)
    if key=='clock': sign(o,'alarm',(0,-.18,.057),(.59,.18,.01),parent=root,glow=.55)
    return o

def bob(pos=(0,0,0),yaw=0,seated=False,scale=1):
    o=[]; root=m.mat4_translate(*pos)@m.mat4_rot_y(yaw)@m.mat4_scale(scale,scale,scale)
    skin=(.90,.90,.85); cloth=(.75,.77,.74)
    hip=.58 if seated else .94
    for s in [-1,1]:
        if seated:
            part(o,(s*.17,hip-.06,.25),(.26,.28,.63),cloth,'rbox',parent=root)
            part(o,(s*.17,hip-.35,.49),(.25,.55,.25),cloth,'rbox',parent=root)
        else: part(o,(s*.17,.5,0),(.27,.84,.28),cloth,'rbox',parent=root)
        part(o,(s*.17,.10,.52 if seated else .08),(.28,.20,.40),skin,'rbox',parent=root)
    part(o,(0,hip+.41,0),(.67,.79,.37),cloth,'rbox',parent=root)
    for s in [-1,1]:
        part(o,(s*.47,hip+.39,.06),(.23,.73,.24),skin,'rbox',rot=(-.24 if seated else 0,0,s*.08),parent=root)
    part(o,(0,hip+.84,0),(.28,.24,.28),skin,'cyl',parent=root)
    part(o,(0,hip+1.12,0),(.63,.66,.61),skin,'head_round',parent=root)
    for s in [-1,1]: part(o,(s*.15,hip+1.16,.294),(.26,.145,.075),DARK,'rbox',parent=root,rough=.15)
    part(o,(0,hip+1.16,.322),(.12,.035,.04),DARK,parent=root)
    return o

def zombie(pos,yaw,t,idx=0):
    o=[]; root=m.mat4_translate(*pos)@m.mat4_rot_y(yaw)
    skin=[(.34,.57,.31),(.47,.61,.35),(.28,.48,.29)][idx%3]
    shirt=[(.37,.25,.25),(.24,.32,.49),(.49,.43,.24)][idx%3]
    step=math.sin(t*8+idx*1.43)
    for s in [-1,1]:
        leg=root@m.mat4_translate(s*.17,.95,0)@m.mat4_rot_x(s*step*.58)
        part(o,(0,-.39,0),(.27,.78,.29),(.16,.19,.24),'rbox',parent=leg)
        part(o,(0,-.80,.09),(.29,.21,.41),DARK,'rbox',parent=leg)
    torso=root@m.mat4_translate(0,1.32,0)@m.mat4_rot_x(.14)
    part(o,(0,0,0),(.70,.80,.39),shirt,'rbox',parent=torso)
    for s in [-1,1]:
        arm=torso@m.mat4_translate(s*.46,.25,0)@m.mat4_rot_x(-1.22+s*step*.15)
        part(o,(0,-.25,0),(.24,.51,.26),shirt,'rbox',parent=arm)
        part(o,(0,-.62,0),(.22,.32,.23),skin,'rbox',parent=arm)
    head=torso@m.mat4_translate(0,.72,0)@m.mat4_rot_z(.10*math.sin(t*3+idx))
    part(o,(0,0,0),(.65,.66,.61),skin,'head_round',parent=head)
    part(o,(0,.28,-.05),(.60,.19,.53),(.16,.20,.15),'rbox',parent=head)
    for s in [-1,1]:
        part(o,(s*.147,.035,.297),(.17,.15,.054),DARK,'rbox',parent=head)
        part(o,(s*.147,.035,.33),(.075,.075,.025),(.98,.77,.24),'sphere',parent=head,glow=1.3)
    part(o,(0,-.16,.292),(.26,.12,.05),(.09,.13,.09),'rbox',parent=head)
    for s in [-1,1]: part(o,(s*.063,-.123,.324),(.05,.046,.02),(.79,.83,.70),parent=head)
    return o

def cabin(t=0,low=False):
    """Separate interior set; avoids original opaque windshield hiding actors."""
    o=[]
    part(o,(0,-.10,0),(4,.22,5),DARK)
    for x in [-.88,.88]:
        part(o,(x,.46,-.45),(.85,.26,1.05),(.18,.19,.23),'rbox')
        part(o,(x,1.04,-.96),(.83,1.32,.22),(.19,.21,.25),'rbox',rot=(-.12,0,0))
        part(o,(x,1.68,-.96),(.57,.35,.23),(.18,.20,.23),'rbox')
    part(o,(0,.87,1.25),(3.7,.48,.76),(.10,.12,.16),'rbox')
    part(o,(0,.43,.21),(.48,.48,1.75),(.12,.14,.19),'rbox')
    for x in [-1.85,1.85]:
        part(o,(x,.72,0),(.22,.85,3.8),(.11,.13,.17),'rbox')
        part(o,(x,1.8,1.5),(.15,1.9,.17),DARK,rot=(.35,0,0))
    # Segmented steering wheel in vertical plane.
    for i in range(16):
        a=i*math.tau/16 + .24*math.sin(t*3)
        part(o,(-.88+.34*math.cos(a),1.23+.34*math.sin(a),.92),(.15,.085,.09),DARK,'rbox',rot=(0,0,a+math.pi/2))
    part(o,(-.88,1.23,.94),(.40,.11,.10),(.26,.28,.32),'rbox')
    part(o,(-.88,1.23,.94),(.16,.16,.13),DARK,'rbox')
    if low: sign(o,'fuel',(-.86,1.06,1.04),(.70,.25,.025),glow=1.0)
    return o
SIGN_SPECS['free']=('$0.00',(10,36,44),(110,255,187))
