"""Swept hair locks, textile relief maps and age-specific accessories."""
from math import sin,cos,pi
import numpy as np
from PIL import Image

def strand(points,radii,depth=.78,steps=19,sides=14):
    """Cubic centerline with a parallel-transport frame and tapered fluted cross-section."""
    u=np.linspace(0.,1.,steps+1)[:,None]
    P=np.array(points)
    curve=np.hstack([(1-u)**3,3*u*(1-u)**2,3*u*u*(1-u),u**3])
    centers=curve@P
    radius=curve@np.asarray(radii)
    def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
    tangents=unit(np.gradient(centers,axis=0))
    n=np.eye(3)[np.argmin(abs(tangents[0]))]
    grid=[];normals=[]
    angles=np.linspace(0,2*pi,sides+1)[:,None]
    for i,t in enumerate(tangents):
        n=unit(n-t*(t@n))
        b=np.cross(t,n)
        angle=angles+i*.018
        q=n*np.cos(angle)+b*depth*np.sin(angle)
        grid.append(centers[i]+q*radius[i]*(1+.049*np.cos(5*angles)))
        normals.append(unit(n*np.cos(angle)+b*np.sin(angle)/depth))
    g=np.array(grid)
    du=np.gradient(g,axis=0)
    dv=np.roll(g[:,:-1],-1,axis=1)-np.roll(g[:,:-1],1,axis=1)
    dv=np.concatenate([dv,dv[:,:1]],axis=1)
    normals=unit(np.cross(dv,du))
    uv=np.stack(np.meshgrid(np.linspace(0,1,sides+1),u[:,0]),axis=-1)
    v=np.concatenate([g,normals,uv],axis=-1)
    v00,v01,v10,v11=v[:-1,:-1],v[:-1,1:],v[1:,:-1],v[1:,1:]
    return np.ascontiguousarray(np.stack([v00,v01,v10,v10,v01,v11],axis=2).reshape(-1,8),'f4')

def locks():
    return {
      'curl13':strand([(0,0,0),(.06,-.12,.07),(-.068,-.32,.08),(.036,-.47,.042)],[.047,.103,.066,.001]),
      'wave13':strand([(0,0,0),(.15,-.21,-.13),(-.045,-.53,-.09),(.11,-.73,-.06)],[.035,.141,.066,.002]),
      'swoop13':strand([(0,0,0),(.13,.10,.15),(.35,-.038,.12),(.405,-.21,-.015)],[.026,.103,.066,.001]),
      'left13':strand([(0,0,0),(-.14,.096,.15),(-.35,-.048,.12),(-.398,-.22,-.015)],[.026,.12,.082,.002]),
      'tuft13':strand([(0,0,0),(-.14,.18,.008),(.11,.21,.121),(.101,.091,.151)],[.067,.068,.024,.001])}

def textiles(n=512):
    y,x=np.mgrid[0:n,0:n].astype('f4')/n
    rng=np.random.default_rng(913)
    a=2*pi*x;b=2*pi*y
    yarn=np.sin(95*a+1.5*np.sin(55*b))*np.cos(55*b)
    fuzz=rng.normal(0,.037,x.shape)
    def band(phase,w):return np.clip((np.cos(phase)-w)*20,0,1)
    for name,pattern in {
      'cable':.38*np.sin(15*a+.9*np.sin(10*b))+.34*np.sin(30*a-1.3*np.cos(15*b))+.15*np.sin(60*b),
      'plaid':.72*band(6*a,.34)+.57*band(6*b,.3)-.65+.32*band(12*a,.94)+.27*band(12*b,.94),
      'herringbone':.5*np.sin(39*b+5*np.abs(2*np.mod(x*12,1)-1))+.35*np.sin(12*a),
      'stripe':.92*band(6*b,-.05)-.5+.36*band(12*b,.88),
      'polka':1.52*np.exp(-38*((x*8%1-.5)**2+(y*8%1-.5)**2))-.32,
      'fiber13':.54*np.cos(31*a+2*np.sin(3*b))+.34*np.cos(84*a+.91*np.cos(b))}.items():
        amp=.44 if name in ('plaid','polka','stripe') else .19
        h=np.clip(.48+.29*pattern+.12*yarn+fuzz,0,1)
        v=np.clip(.826+amp*pattern+.049*yarn+.42*fuzz,0,1)
        yield name,Image.fromarray((np.stack([v,v,v,h],axis=-1)*255).astype('uint8'))

def style_hair(part,hair,c,t,lag):
    light=lambda gain:tuple(min(1,v*gain) for v in c.hair)
    def lock(key,p,sz,rot,gain):
        part(hair,p,sz,light(gain),key,rot=rot,surface=82,tex='fiber13',rough=.48)
    cut=c.haircut
    if cut=='tuft':
        lock('tuft13',(-.03,.295,.07),(1,1,1),(-.18,0,0),1.15)
        lock('tuft13',(.028,.308,.02),(.68,.64,.65),(.04,.16,-.33),.94)
        return
    part(hair,(0,.19,-.066),(.759,.403,.665),c.hair,rough=.62,surface=82)
    part(hair,(0,-.002,-.24),(.749,.581,.26),light(.87),surface=82)
    if cut=='buzz':return
    if cut=='bun':
        part(hair,(0,.384,-.171),(.361,.31,.32),c.hair,'sphere',tex='fiber13',surface=82)
        part(hair,(0,.298,-.162),(.342,.055,.33),c.edge,'cyl')
    if cut in ('ponytail','pigtails'):
        for side in ((-1,1) if cut=='pigtails' else (0,)):
            x=side*.355;z=-.14 if side else -.28
            part(hair,(x,.192,z),(.14,.154,.16),c.edge,'sphere')
            for k in (-1,0,1):
                lock('wave13',(x,.196,z),(.81,.75 if side else 1.12,.91),
                     (.18+.15*lag[0],k*.65,side*.35+.16*k+.087*sin(t*4+k)),1.16+.14*k)
    if cut=='bob':
        for i in range(13):
            a=pi*i/12
            lock('curl13',(.376*cos(a),.201,-.275*sin(a)),(1.43,1.42+.12*sin(a),1.59),
                 (.06,a,.09*cos(a)),.91+.18*sin(i*3.7))
    for side in (-1,1):
        part(hair,(side*.315,.128,.013),(.144,.391,.438),light(.92),surface=82)
        for k in range(4):
            lock('swoop13' if side==1 else 'left13',(-.035*side,.318+.021*k,.217-.078*k),
                  (1.,.89+.11*k,1.),(.13,0,-.13*side),1.28-.12*k)
        if cut!='silver':
            lock('curl13',(side*.312,.204,.145),(1.18,1.35 if cut=='bob' else .8,1.14),
                 (.02,0 if side==1 else pi,.073*side),1.14)
