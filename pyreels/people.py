"""Art-directed stylized proportions, interpolated in years. Not biometric measurements."""
from dataclasses import dataclass
import numpy as np

# age, overall scale, leg length, arm length, torso, head, breadth
TABLE=np.array([
    (0,.399,.57,.67,.72,1.65,1.04),
    (1,.437,.61,.70,.76,1.60,1.04),
    (3,.51,.73,.80,.83,1.48,1.01),
    (7,.677,.86,.89,.91,1.27,.965),
    (12,.828,.97,.95,.96,1.11,.955),
    (17,.96,1.,1.,.99,1.02,.98),
    (26,1.,1.,1.,1.,1.,1.),
    (55,1.,1.,1.,1.,1.,1.02),
    (80,.94,.99,1.,.96,1.025,1.02),
    (110,.90,.97,.985,.94,1.025,1.03)])
STAGES={'baby':1,'toddler':3,'child':8,'teen':15,'adult':30,'senior':74}
FABRICS=('cable','plaid','herringbone','stripe','polka','knit','twill')
MODELS={
    'woman':(28,'female','bob','cable','#bd3855','#7d243d','#ffc985','#252644','#482329','#e9a67a'),
    'man':(31,'male','swept','plaid','#247b7f','#174458','#ffc85b','#323854','#352632','#a5684b'),
    'girl':(8,'female','pigtails','stripe','#ed8236','#b64141','#ffe1a2','#473374','#392335','#bd8059'),
    'boy':(7,'male','curls','stripe','#2364c3','#143978','#ffcd4e','#243b54','#533425','#f3b980'),
    'teen':(15,'female','ponytail','plaid','#7965d5','#452d82','#d2baff','#353158','#231e33','#ae6a52'),
    'baby':(1,'neutral','tuft','polka','#32baa9','#1e868a','#ffe3a4','#287b87','#70462e','#ffc393'),
    'elder_woman':(73,'female','bun','herringbone','#8361a9','#432d68','#f6c375','#343049','#eae2dc','#e1a17d'),
    'elder_man':(76,'male','silver','cable','#cc742e','#744132','#f1bf65','#374158','#cdc9cb','#ba7b5d'),
}
PEOPLE=tuple(MODELS)

def year(value):
    if isinstance(value,str) and value in STAGES:return STAGES[value]
    if isinstance(value,bool) or not isinstance(value,(float,int)) or not 0<=value<=110:
        raise ValueError('age must be 0–110 years or one of '+', '.join(STAGES))
    return float(value)

def preset(key):
    age,gender,hair,fabric,shirt,trim,edge,jeans,hair_col,skin=MODELS[key]
    return dict(name=key.replace('_',' ').title(),age=age,gender=gender,haircut=hair,
                fabric=fabric,style='stylized_cartoon',shirt=shirt,trim=trim,edge=edge,jeans=jeans,
                shoes=edge,skin=skin,hair=hair_col,eyes=(68,41,36) if gender!='male' else (39,81,84),
                head_shape='round' if age<12 else 'oval' if gender=='female' else 'square',
                eye_size=1.1 if age<5 else 1.03 if age<13 else .89 if age>=60 else 1.,
                brow_shape='thin' if gender=='female' else 'thick',
                jaw_structure='soft' if age<16 or gender=='female' else 'balanced',
                glasses=age>60,freckles=key in ('girl','boy','woman'))

@dataclass(frozen=True)
class Shape:
    size:float=1.
    legs:float=1.
    arms:float=1.
    torso:float=1.
    head:float=1.
    width:float=1.
    depth:float=1.
    head_x:float=1.
    head_y:float=1.
    stoop:float=0.

def shape(spec):
    if spec is None:return Shape()
    age=spec.age
    size,legs,arms,torso,head,width=(np.interp(age,TABLE[:,0],c) for c in TABLE.T[1:])
    adult=np.clip((age-11)/9,0,1)
    if spec.gender=='female':
        width*=1-.10*adult
        size*=1-.055*adult
    elif spec.gender=='male':width*=1+.04*adult
    profile=spec.proportion_modifiers()
    hx,hy,_=profile['head_scale']
    head*=.955 if spec.style=='stylized_cartoon' else 1.
    w,_,d=profile['torso_scale']
    width*={'slim':.90,'athletic':1.09,'heavy':1.15}.get(spec.build,1.)
    d*={'slim':.94,'athletic':1.04,'heavy':1.15}.get(spec.build,1.)
    return Shape(size*spec.height,legs*spec.leg_length,arms*spec.arm_length,torso,head,width*w,d,
                 hx,hy,.145*np.clip((age-53)/34,0,1))

def actor_profile(age,gender):
    if age<2:return 'baby'
    if age<13:return 'girl' if gender=='female' else 'boy'
    if age>=60:return 'elder_woman' if gender=='female' else 'elder_man'
    return 'woman' if gender=='female' else 'man'