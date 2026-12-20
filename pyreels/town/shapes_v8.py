"""Rounded rectangular cross-sections for clothing. Each ring is (y, half-width, half-depth, z)."""
import numpy as np
from . import models3d as m
from . import geometry

def loft(rings,power=.55,n=32):
    t=np.arange(n)*2*np.pi/n
    def warp(x):return np.sign(x)*np.abs(x)**power
    x,z=warp(np.sin(t)),warp(np.cos(t))
    grid=np.array([np.stack([a*x,0*x+y,b*z+c],axis=1) for y,a,b,c in rings])
    tang=np.roll(grid,-1,axis=1)-np.roll(grid,1,axis=1)
    norm=np.cross(tang,np.gradient(grid,axis=0))
    norm/=np.maximum(1e-9,np.linalg.norm(norm,axis=2,keepdims=True))
    uv=np.stack([grid[:,:,0]+.5,grid[:,:,1]+.5],axis=2)
    v=np.concatenate([grid,norm,uv],axis=2)
    out=[]
    for row in range(len(v)-1):
        a,b=v[row:row+2]
        for j in range(n):
            k=(j+1)%n
            out.extend((a[j],a[k],b[k],a[j],b[k],b[j]))
    for idx,sgn in ((0,-1),(-1,1)):
        ring=v[idx].copy()
        ring[:,3:6]=(0,sgn,0)
        center=ring.mean(axis=0)
        for j in range(n):
            out.extend((center,ring[j],ring[(j+sgn)%n]))
    return np.asarray(out,'f4')

def meshes():
    # Normalized sleeve segments, scaled to each solved bone.
    return {
      'hoodie':loft([(-.396,.29,.165,0),(-.36,.336,.194,0),(-.32,.35,.205,0),
         (-.265,.338,.192,0),(-.18,.333,.196,.003),(.02,.34,.205,.002),
         (.21,.36,.211,0),(.29,.36,.2,0),(.35,.329,.176,0),(.395,.24,.142,0)]),
      'hood':loft([(-.19,.145,.058,0),(-.13,.247,.095,0),(.01,.31,.135,0),
         (.115,.34,.161,.035),(.18,.33,.171,.082),(.208,.27,.152,.12)],.72),
      'pouch':loft([(-.11,.227,.018,0),(-.086,.25,.028,0),(-.045,.246,.038,0),
          (.061,.173,.032,0),(.106,.165,.022,0)],.38),
      'sleeve':loft([(-1.13,.37,.38,0),(-1.04,.49,.48,0),(-.95,.51,.50,0),
          (-.88,.475,.48,0),(-.80,.51,.53,0),(-.55,.492,.52,0),
          (-.13,.55,.56,0),(.015,.55,.55,0),(.17,.478,.48,0),(.255,.32,.31,0),(.282,.218,.218,0),(.294,.086,.086,0),(.297,.028,.028,0)],.64),
      'fore':loft([(-.87,.395,.405,0),(-.81,.485,.5,0),(-.765,.49,.52,0),
          (-.70,.45,.47,0),(-.63,.49,.5,0),(-.52,.458,.48,0),
          (-.15,.49,.5,0),(-.05,.48,.50,0),(.12,.4,.42,0),(.21,.28,.30,0)],.72),
      'denim':loft([(-1.105,.4,.43,0),(-1.03,.466,.485,0),(-.92,.477,.5,0),
          (-.83,.452,.49,0),(-.71,.475,.51,0),(-.48,.471,.52,0),(-.06,.51,.535,0),(.12,.48,.49,0)],.50),
      'trainer':loft([(-.074,.147,.211,.068),(-.045,.147,.212,.066),(-.004,.14,.205,.064),
          (.026,.137,.177,.04),(.054,.134,.15,.018),(.091,.131,.125,-.004),(.115,.123,.118,-.006)],.55),
      'sole':loft([(-.14,.135,.202,.067),(-.13,.149,.217,.066),(-.105,.154,.22,.067),(-.064,.152,.218,.066)],.52),
      'soft':m.make_rounded_box(1,1,1,r=.285,segs=3),
      'face8':m.make_rounded_box(1,1,1,r=.284,segs=10),
      'fringe8':np.concatenate([geometry.lock(*args) for args in [
          ((.166,.335,.245),(-.04,.382,.428),(-.304,.074,.319),.062),
          ((.115,.338,.267),(.301,.34,.378),(.339,.041,.253),.057),
          ((.265,.202,.207),(.359,.104,.234),(.321,-.011,.188),.05),
          ((-.265,.198,.22),(-.365,.106,.226),(-.326,-.025,.18),.052)]]),
    }
