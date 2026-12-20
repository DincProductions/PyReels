"""Spherical eyes, muscle fields, beard fibers and age-dependent facial lines."""
import numpy as np
from functools import lru_cache
from PIL import ImageDraw
from .models3d import mat4_translate as T,mat4_scale as S,mat4_rot_x as X,mat4_rot_y as Y
from pyreels.people import shape
from pyreels import Material

def surface(grid):
    a,b,c,d=grid[:-1,:-1],grid[:-1,1:],grid[1:,:-1],grid[1:,1:]
    return np.stack((a,b,d,a,d,c),2).reshape(-1,8).astype('f4')

def shell(normal,radius):
    return surface(np.concatenate([normal*radius,normal,normal[:,:,:2]*.5+.5],axis=-1))

def lids(f):
    # Interpolate upper/lower margins on meridians of the eye sphere.
    u=np.linspace(-1.57,1.57,33)[None,:]
    v=np.linspace(0,1,12)[:,None]
    opening=np.clip((1-f.blink)*f.wide,0,1.22)
    seam=-.14*np.cos(u)+.045*f.smile
    top=seam+opening*(.98-.22*np.sin(u)**2)
    low=seam-opening*(.68-.19*np.sin(u)**2)
    def strip(lo,hi,r):
        lat=lo+(hi-lo)*v
        return shell(np.stack(np.broadcast_arrays(np.sin(u),np.cos(u)*np.sin(lat),np.cos(u)*np.cos(lat)),axis=2),r)
    return (np.vstack([strip(top,1.57,1.059),strip(-1.57,low,1.059)]),
            np.vstack([strip(top-.052,top+.075,1.067),strip(low-.028,low+.02,1.066)]))

@lru_cache(None)
def lens(angle,radius):
    # Radial spherical cap. Polar angle and azimuth form a right-handed tangent frame.
    a=np.linspace(0,angle,13)[None,:]
    b=np.linspace(0,2*np.pi,41)[:,None]
    return shell(np.stack(np.broadcast_arrays(np.sin(a)*np.cos(b),np.sin(a)*np.sin(b),np.cos(a)),axis=-1),radius)

def eyes(engine,parts,b,spec,name,f):
    form=shape(spec)
    head=b['head']@S(form.head*form.head_x,form.head*form.head_y,form.head)
    ink=(.115,.06,.081)
    iris=tuple(v/255 for v in spec.costume.eyes)
    caps=[('globe',1.78,1.,(.997,.978,.933)),('rim',.672,1.008,ink),
          ('iris',.60,1.014,iris),('pupil',.406,1.022,(.046,.026,.062))]
    for key,a,r,_ in caps:
        if 'eye14/'+key not in engine.meshes:engine.register_mesh('eye14/'+key,lens(a,r))
    if 'eye14/glint' not in engine.meshes:
        engine.register_mesh('eye14/glint',lens(.13,1.031))
        engine.register_mesh('eye14/spark',lens(.057,1.032))
    skin,edge=lids(f)
    engine.update_mesh('lids/'+name,skin)
    engine.update_mesh('lash/'+name,edge)
    def draw(key,mat,color,shine=.48,surf=0,emit=0):
        parts.append(Material(color,shine,emission=emit,surface=surf).draw(key,mat,no_shadow=True))
    for side in (-1,1):
        size=.082*min(spec.eye_size,1.19)
        base=head@T(side*.126*spec.eye_spacing,-.036 if spec.age<4 else -.018,.299)@S(size,size,size*.55)
        gaze=base@Y(.32*f.x-.035*side)@X(.27*f.y)
        for key,_,_,col in caps:draw('eye14/'+key,base if key=='globe' else gaze,col,.34)
        draw('lids/'+name,base,spec.costume.skin,.98,80)
        draw('lash/'+name,base,ink)
        draw('eye14/glint',gaze@Y(-.205)@X(-.236),(1.,1.,1.),.23,emit=.8)
        draw('eye14/spark',gaze@Y(.19)@X(.16),(1.,1.,1.),.23,emit=.8)

def facial_field(v,f,spec):
    x,y,z=v[:,:3].copy().T
    front=np.clip((z-.16)*3,0,1)
    def zone(cx,cy,sx,sy):
        return np.exp(-((abs(x)-cx)/sx)**2-((y-cy)/sy)**2)*front
    cheek=zone(.266,-.152,.13,.115)
    lip=zone(.105,-.243,.12,.076)
    brow=zone(.17,.137,.142,.083)
    v[:,1]+=.033*cheek*(f.smile+.34*f.blink)+brow*(.045*f.brow-.023*f.tilt*np.sign(x))
    v[:,2]+=.031*cheek*max(0,f.smile)+.041*lip*f.roundness+.017*brow*(1+abs(f.brow))
    v[:,0]+=np.sign(x)*(.024*f.smile-.039*f.roundness)*lip
    if beard(spec) in ('short','full'):
        amount=.067 if beard(spec)=='full' else .025
        chin=zone(0,-.402,.36,.103)
        v[:,1]-=amount*chin
        v[:,2]+=amount*(chin+.44*zone(.33,-.258,.083,.145))

def beard(spec):
    if spec.age<18:return 'none'
    if spec.beard!='auto':return spec.beard
    if spec.gender!='male':return 'none'
    return 'stubble' if spec.age<26 else 'short' if spec.age<55 else 'full'

@lru_cache(24)
def fibers(kind,age,hair):
    from PIL import Image
    img=Image.new('RGBA',(768,768))
    d=ImageDraw.Draw(img)
    rng=np.random.default_rng(74)
    grey=np.clip((age-32)/41,0,.95)
    tone=np.minimum(np.asarray(hair)*190,90)
    for x,y,shade,coin,bend in rng.random((23000,5)):
        x*=768;y=350+418*y;a=abs(x-384)/384
        border=634-254*a**2.8+9*np.sin(a*10)
        mustache=kind!='stubble' and .009<a<.251 and 493+72*a<y<512+75*a
        if not mustache and (y<border or (a<.36 and y<662-125*a)):continue
        if kind=='stubble' and shade<.63:continue
        color=(np.array([226,220,207]) if coin<grey else tone)*(.68+.43*shade)
        length=4 if kind=='stubble' else 12 if kind=='short' or mustache else 23
        dx=(2*bend-1)*1.6+np.sign(x-384)*length*(.59 if mustache else -.21)
        d.line((x,y,x+dx,y+length),tuple(map(int,color))+(135 if kind=='stubble' else 248,),width=2 if kind=='stubble' else 5)
    return img

def age_detail(im,spec,f):
    kind=beard(spec)
    if kind!='none':
        beard_img=fibers(kind,int(spec.age),spec.costume.hair)
        im.paste(beard_img,(0,0),beard_img)
    strength=spec.wrinkles if spec.wrinkles is not None else np.clip((spec.age-29)/49,0,1)
    if strength<=0:return
    d=ImageDraw.Draw(im,'RGBA')
    def crease(x,y,span,h,gain):
        u=np.linspace(-1,1,39)
        pts=[(x+span*q,y+h*(1-q*q)+1.5*np.sin(5*q)) for q in u]
        d.line([(a,b+3) for a,b in pts],(255,240,206,int(86*gain*strength)),width=3)
        d.line(pts,(77,38,32,int(158*gain*strength)),width=4)
    for j in range(3):crease(384,177+22*j-13*f.brow,108+18*j,10,.62+.26*abs(f.brow))
    for sign in (-1,1):
        x=384+sign*139*spec.eye_spacing
        for j in range(3):crease(x+sign*111,406+15*j,23,3-j*3,.59+.23*f.blink)
        crease(x,478,65,14,.78)
        crease(x,496,46,8,.49)
        d.arc((384+sign*76-43,501,384+sign*76+43,620),272 if sign>0 else 124,387 if sign>0 else 263,
              fill=(79,44,34,int(96*strength)),width=4)
