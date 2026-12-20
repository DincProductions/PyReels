"""Deterministic lock simulation and body-specific garment cuts."""
import numpy as np
from .tailor import tailored

def hair_motion(a,t,duration):
    """Replay the last 0.6 s in head space. Columns are lateral and fore/aft displacement."""
    from .layers import primary
    dt=1/30
    history=[]
    for k in range(18,-1,-1):
        pos,yaw,_,p=primary(a,max(t-k*dt,0),duration)
        history.append([pos[0]+.26*(yaw+p['head_yaw'])-.54*p['spine_roll'],
                        pos[2]+.36*p['head_pitch']+.54*p['spine_pitch']])
    acc=np.clip(np.diff(history,n=2,axis=0)/dt**2,-18,18)
    wind=float(a.get('wind',.34))
    rest=np.arange(6)*.14
    x=np.zeros((6,3));x[:,1]=-rest
    old=x.copy()
    for k,force in enumerate(acc):
        now=t-(16-k)*dt
        gust=np.array([np.sin(5.4*now)+.44*np.sin(9*now),.45*np.cos(6*now)])
        speed=(x-old)*.887
        old=x.copy()
        x[1:]+=speed[1:]
        x[1:,1]-=9.81*dt**2
        x[:,::2]+=dt**2*(gust*wind*rest[:,None]*6-force-24*x[:,::2])
        for _ in range(4):
            for i in range(1,6):
                diff=x[i]-x[i-1]
                adjust=diff*(1-.14/max(1e-8,np.linalg.norm(diff)))
                if i>1:x[i-1]+=.5*adjust
                x[i]-=adjust*(1. if i==1 else .5)
            # Keep long strands behind the shoulder line.
            x[:,2]=np.minimum(x[:,2],.066*rest)
            x[0]=0
    return (x[:,::2]*np.clip(a.get('secondary',1.),0,2)).astype('f4')

def bend(base,motion,ratio):
    v=base.copy()
    d=np.clip(-base[:,1]/ratio,0,1)
    for i in (0,1):
        offset=np.interp(d,np.linspace(0,1,6),motion[:,i])*ratio/.7
        v[:,i*2]+=offset
        slope=np.interp(d,np.linspace(0,1,6),np.gradient(motion[:,i],.14))
        v[:,4]+=slope*base[:,3+2*i]
    v[:,3:6]/=np.maximum(1e-7,np.linalg.norm(v[:,3:6],axis=1,keepdims=True))
    return v

def garment(base,kind,build,weight,muscle):
    """Re-fit transverse rings, preserve cuff positions and transform their normals."""
    v=base.copy()
    x,y,z=base[:,:3].T
    slim=build=='slim'
    bulk=build=='heavy'
    fit=build=='athletic'
    def gaussian(center,radius):
        g=np.exp(-((y-center)/radius)**2)
        return g,-2*(y-center)/radius**2*g
    if kind=='hoodie':
        mid,dm=gaussian(-.115,.19)
        top,dt=gaussian(.224,.117)
        belly=.125*bulk-.092*slim-.086*fit+.14*(weight-1.)
        shoulder=.093*fit+.071*(muscle-.35)
        sx=1+belly*mid+shoulder*top
        sz=1+max(0,belly)*mid*.58
        dx=belly*dm+shoulder*dt
        dz=max(0,belly)*dm*.58
    else:
        ring,dr=gaussian(-.39,.34)
        ease=.14*bulk-.107*slim+(.138 if kind=='sleeve' else .072)*fit+.13*(muscle-.35)
        sx=sz=1+ease*ring
        dx=dz=ease*dr
    v[:,0]*=sx;v[:,2]*=sz
    v[:,3]/=sx;v[:,5]/=sz
    v[:,4]-=v[:,3]*x*dx+v[:,5]*z*dz
    v[:,3:6]/=np.maximum(1e-7,np.linalg.norm(v[:,3:6],axis=1,keepdims=True))
    return tailored(v,kind)

def dress(engine,parts,spec,name,motion):
    for part in parts:
        key=part['mesh']
        if key in ('wave13','curl13') and motion is not None:
            asset='flow/'+name+'/'+key
            if asset not in engine.frame_geometry:
                engine.update_mesh(asset,bend(engine.patterns[key],motion,.73 if key=='wave13' else .47))
                engine.frame_geometry.add(asset)
            part['mesh']=asset
        if key in ('cut_hoodie','cut_sleeve','cut_fore','cut_denim'):
            kind=key[4:]
            asset=f'fit/{kind}/{spec.build}/{spec.weight}/{spec.muscle_density}'
            if asset not in engine.meshes:
                engine.register_mesh(asset,garment(engine.patterns[kind],kind,spec.build,spec.weight,spec.muscle_density))
            part['mesh']=asset
