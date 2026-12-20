"""Sewn details, individual phalanges and procedural fabric swatches."""
from math import pi,sin,cos
import numpy as np
from PIL import Image
from .models3d import mat4_translate as T,mat4_rot_x as X,mat4_rot_y as Y,mat4_rot_z as Z,mat4_scale as S
from .rig_v7 import _part
from .shapes_v8 import loft
from .rig_v8 import INK,WHITE,STEEL

def fabrics(size=1024):
    """Tileable knit, denim twill, woven nylon and ribbing. Alpha carries height."""
    y,x=np.mgrid[0:size,0:size].astype('f4')*np.float32(2*pi/size)
    rng=np.random.default_rng(83)
    fuzz=rng.normal(0,.042,x.shape).astype('f4')
    for name,pattern in [
        ('knit',.52*cosine(51*x+1.48*np.sin(34*y))+.32*cosine(68*y+2*np.sin(51*x))+.17*cosine(102*x)),
        ('twill',.41*cosine(95*(x-y))+.29*cosine(122*y)+.18*cosine(122*x)),
        ('nylon',.49*cosine(78*x)*cosine(78*y)+.25*cosine(11*x)+.26*cosine(11*y)),
        ('rib',.83*cosine(37*x)+.17*cosine(87*y))]:
        relief=np.clip(.5+.40*pattern+fuzz,0,1)
        dye=np.clip(.868+.14*relief+.023*np.sin(4*y+np.cos(x))+.013*np.sin(7*x+np.sin(4*y)),0,1)
        rgba=np.stack([dye,dye,dye,relief],axis=-1)
        yield name,Image.fromarray((rgba*255+.5).astype('uint8'))

cosine=np.cos

def tailored(v,name):
    """Cylindrical unwrap, duplicate seam UVs and displace vertices into fabric folds."""
    v=v.copy()
    x,y,z=v[:,:3].T
    u=np.arctan2(x,z)/(2*pi)+.5
    groups=u.reshape(-1,3)
    seam=np.ptp(groups,axis=1)>.5
    groups[seam]=np.where(groups[seam]<.5,groups[seam]+1,groups[seam])
    v[:,6]=u*(2 if name=='hoodie' else 1)
    v[:,7]=y*(1.45 if name=='hoodie' else .78)
    if name in ('fore','sleeve','denim','hoodie'):
        amp=.007 if name=='hoodie' else .018
        a=np.arctan2(x,z)
        amount=amp*np.sin(27*y+2.2*np.sin(3*a))*np.exp(-((y+(.29 if name=='hoodie' else .71))/.23)**2)
        amount*=np.minimum(1,np.abs(x)*8) if name=='hoodie' else 1.
        v[:,0]+=amount*np.sin(a)
        v[:,2]+=amount*np.cos(a)
    return v

def fingers(part,b,hand,k,s,p,c,hammer):
    """Four 3-link fingers and a two-link opposable thumb. Local +Z is index side."""
    curl=float(p.get(k+'_curl',.95 if hammer and s==1 else .25))
    spread=float(p.get(k+'_spread',.13))
    part(hand,(0,-.031,0),(.129,.157,.183),c.skin,surface=80)
    for i,(name,length) in enumerate(zip(('little','ring','middle','index'),(.109,.134,.143,.130))):
        flex=p.get(k+'_'+name,.04 if name=='index' and p.get(k+'_point') else curl)
        flex=np.clip(flex,0,1)
        base=hand@T(.002*s,-.085,(i-1.5)*.043)@X((1.5-i)*spread*(1-flex))
        for j,(frac,angle) in enumerate(((.44,.96),(.33,1.39),(.23,.82))):
            a=p.get(f'{k}_{name}_{j+1}',angle*flex+.052)
            base=base@Z(-s*np.clip(a,-.15,1.55))
            b[f'{k}_{name}_{j+1}']=base
            L=length*frac
            width=.048-.003*j
            part(base,(0,-L*.5,0),(width,L+.019,.043-j*.002),c.skin,surface=80)
            if j==2:
                part(base,(s*.019,-L*.47,0),(.006,.023,.026),
                     tuple(min(1,x*1.045+.013) for x in c.skin),rough=.42,surface=80)
            base=base@T(0,-L,0)
        b[f'{k}_{name}_tip']=base
    thumb=hand@T(-s*.036,.005,.076)@Y(-s*(.35+.94*curl))@X(-.91+.78*curl)
    for j in (1,2):
        thumb=thumb@Z(-s*p.get(k+'_thumb_'+str(j),.34+.35*curl))
        b[f'{k}_thumb_{j}']=thumb
        part(thumb,(0,-.032,0),(.059,.081,.058),c.skin,surface=80)
        thumb=thumb@T(0,-.063,0)
    b[k+'_thumb_tip']=thumb

def accessories(part,b,chest,p,c):
    """Small silhouette details and seams follow the respective bone, never the world."""
    def box(node,xyz,dims,col,**kw):
        part(node,xyz,dims,col,mesh='rbox',**kw)
    accent=(1.,.64,.156)
    # Zip tape with alternating metal teeth and articulated tab
    box(chest,(0,.145,.215),(.041,.352,.014),c.trim)
    for i in range(18):
        box(chest,((i%2-.5)*.008,.287-.017*i,.225),(.018,.009,.007),STEEL,metal=.48)
    tab=chest@T(0,.11,.235)@Z(.13+.27*p['lag'][1])
    box(tab,(0,-.023,0),(.03,.068,.014),INK)
    box(tab,(0,-.032,.008),(.013,.022,.008),accent)
    # Embroidered number patch on kangaroo pocket.
    box(chest,(-.126,-.204,.235),(.126,.061,.011),INK)
    for j in range(3):
        box(chest,(-.156+j*.03,-.204,.243),(.015,.034,.005),accent if j==0 else WHITE,rot=(0,0,-.3))
    for s,k in ((-1,'l'),(1,'r')):
        arm=b[k+'_arm']
        box(arm,(s*.125,-.062,.0),(.019,.118,.116),c.trim)
        box(arm,(s*.138,-.064,.0),(.011,.063,.081),accent)
        thigh=b[k+'_thigh']
        for n in range(6):
            box(thigh,(s*.121,-.067-n*.044,.125),(.009,.024,.012),(.40,.44,.51))
        box(thigh,(s*.165,-.135,0),(.015,.034,.043),STEEL,metal=.7)
        shoe=b[k+'_foot']
        for i in range(6):
            box(shoe,(s*.143,-.091,-.057+i*.051),(.021,.022,.015),(.41,.45,.52))
        for j in range(3):
            box(shoe,(s*.077,.073-.021*j,.133+.032*j),(.03,.023,.026),INK)
        part(shoe,(0,.095,-.13),(.058,.116,.027),c.trim,rot=(.17,0,0))
    # Watch body and two raised hands
    watch=b['l_el']@T(0,-.307,0)
    box(watch,(0,0,0),(.249,.076,.253),INK)
    dial=watch@T(-.121,0,.022)@Z(pi/2)
    for off,width,col in ((0,.128,STEEL),(.013,.104,INK)):
        part(dial,(0,off,0),(width,.026,width),col,'cyl',metal=.38)
    box(dial,(0,.031,.016),(.009,.009,.04),WHITE)
    box(dial,(.012,.032,0),(.029,.009,.008),c.edge,glow=.46)
    if p.get('pack'):
        back=chest@T(0,-.033,-.313)@X(.07*p['lag'][0])
        part(back,(0,0,0),(.654,.74,.289),c.trim,tex='nylon',surface=81)
        part(back,(0,-.109,-.149),(.539,.348,.119),INK,tex='nylon',surface=81)
        box(back,(0,-.047,-.21),(.49,.02,.023),accent)
        box(back,(0,.152,-.153),(.199,.087,.034),WHITE)
        for s in (-1,1):
            box(chest,(s*.292,.091,.183),(.086,.593,.052),INK,rot=(0,0,s*.081))
            box(chest,(s*.286,.023,.213),(.099,.063,.022),STEEL,metal=.6)
            box(chest,(s*.299,.357,.028),(.092,.106,.379),INK)
    if p.get('headphones'):
        for s in (-1,1):
            side=b['head']@T(s*.388,-.035,-.009)@Z(pi/2)
            for offset,width,col in ((0,.278,INK),(-s*.035,.231,c.trim),(-s*.067,.174,c.edge),(-s*.074,.144,INK)):
                part(side,(0,offset,0),(width,.064,width),col,'cyl',rough=.38)
        for i in range(22):
            a=pi*(i+.5)/22
            part(b['head'],(.416*cos(a),.573*sin(a),-.029),(.056,.098,.107),INK,rot=(0,0,a))
