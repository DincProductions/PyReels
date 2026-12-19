"""Deterministic XPBD constraints. Units are meters, kilograms, seconds."""
import numpy as np

class XPBD:
    def __init__(self,points,edges,pins=(),compliance=1e-6):
        self.x=np.array(points,dtype=float)
        self.v=np.zeros_like(self.x)
        self.w=np.ones(len(self.x))
        self.w[list(pins)]=0
        self.edges=np.asarray(edges,dtype=int).reshape(-1,2)
        self.rest=np.linalg.norm(self.x[self.edges[:,0]]-self.x[self.edges[:,1]],axis=1)
        self.soft=np.broadcast_to(compliance,len(self.edges))
        if np.any(self.soft<0):raise ValueError('Negative compliance')
        # Greedy coloring for vectorized Gauss-Seidel updates with independent endpoints.
        groups=[];used=[]
        for i,(a,b) in enumerate(self.edges):
            for k,u in enumerate(used):
                if a not in u and b not in u:break
            else:
                k=len(used);used.append(set());groups.append([])
            used[k].update((a,b));groups[k].append(i)
        self.groups=[np.array(row) for row in groups]
    @classmethod
    def strand(cls,n=12,step=.04):
        return cls([[0,-i*step,0] for i in range(n)],[(i,i+1) for i in range(n-1)],pins=[0])
    @classmethod
    def cloth(cls,cols=8,rows=9,step=.047):
        p=[];e=[];soft=[]
        for j in range(rows):
            for i in range(cols):
                p.append([step*i,0,step*j])
                for a,b,c in [(1,0,1e-7),(0,1,1e-7),(1,1,1e-5),(-1,1,1e-5),(0,2,2e-3),(2,0,2e-3)]:
                    if 0<=i+a<cols and j+b<rows:
                        e.append((j*cols+i,(j+b)*cols+i+a));soft.append(c)
        return cls(p,e,range(cols),soft)
    def step(self,dt,accel=(0,-9.81,0),iterations=6,spheres=(),floor=None):
        if dt<=0 or iterations<1:raise ValueError('Invalid step')
        active=self.w>0
        x=self.x
        old=x.copy()
        x[active]+=self.v[active]*dt+np.broadcast_to(accel,x.shape)[active]*dt**2
        lag=np.zeros(len(self.edges));alpha=self.soft/dt**2
        for _ in range(iterations):
            for g in self.groups:
                a,b=self.edges[g].T
                delta=x[a]-x[b]
                length=np.linalg.norm(delta,axis=1)
                dl=(self.rest[g]-length-alpha[g]*lag[g])/np.maximum(1e-12,self.w[a]+self.w[b]+alpha[g])
                lag[g]+=dl
                correction=delta*(dl/np.maximum(length,1e-10))[:,None]
                x[a]+=self.w[a,None]*correction
                x[b]-=self.w[b,None]*correction
            for center,radius in spheres:
                delta=x-center
                length=np.linalg.norm(delta,axis=1)
                inside=(length<radius)&active
                delta[length<1e-9]=[0,1,0]
                length[length<1e-9]=1.
                x[inside]=np.asarray(center)+delta[inside]*(radius/length[inside,None])
            if floor is not None:x[active,1]=np.maximum(x[active,1],floor)
        self.v=(x-old)*np.exp(-1.35*dt)/dt
        return x.copy()

def rigid_boxes(boxes,frames,fps=30,substeps=4):
    """Bake pybullet boxes to per-frame world transforms with a static Y-up floor."""
    try:
        import pybullet as pb
    except ImportError as exc:
        raise RuntimeError("Optional dependency 'pybullet' is not installed. Install with: pip install pybullet") from exc
    from scipy.spatial.transform import Rotation
    client=pb.connect(pb.DIRECT)
    try:
        pb.setGravity(0,-9.81,0,physicsClientId=client)
        pb.setTimeStep(1/(fps*substeps),physicsClientId=client)
        plane=pb.createCollisionShape(pb.GEOM_PLANE,planeNormal=[0,1,0],physicsClientId=client)
        pb.createMultiBody(0,plane,physicsClientId=client)
        ids=[]
        for row in boxes:
            shape=pb.createCollisionShape(pb.GEOM_BOX,halfExtents=np.array(row['size'])/2,physicsClientId=client)
            ids.append(pb.createMultiBody(row.get('mass',1.),shape,basePosition=row['pos'],physicsClientId=client))
        mats=np.tile(np.eye(4),(frames,len(ids),1,1))
        for t in range(frames):
            for i,key in enumerate(ids):
                pos,q=pb.getBasePositionAndOrientation(key,physicsClientId=client)
                mats[t,i,:3,3]=pos
                mats[t,i,:3,:3]=Rotation.from_quat(q).as_matrix()
            for _ in range(substeps):pb.stepSimulation(physicsClientId=client)
        return mats
    finally:pb.disconnect(client)


class XPBDCache:
    """Seekable baked XPBD trajectory cache that supports pinning to rig sockets."""

    def __init__(self, frames, fps=30.0, socket=None):
        self.frames = np.asarray(frames, dtype='f4')  # shape (N, V, 3)
        self.fps = float(fps)
        self.socket = socket

    @classmethod
    def bake(cls, sim, num_frames, fps=30.0, *, substeps=2, accel=(0, -9.81, 0),
             iterations=6, spheres=(), floor=None, pin_indices=(), pin_fn=None, socket=None):
        """Run deterministic XPBD forward once and store per-frame vertex positions."""
        if num_frames < 1 or fps <= 0:
            raise ValueError('num_frames and fps must be positive')
        dt = 1.0 / (float(fps) * max(1, int(substeps)))
        out = np.zeros((num_frames, len(sim.x), 3), dtype='f4')
        pin_idx = list(pin_indices)
        for f in range(num_frames):
            t = f / float(fps)
            for s in range(max(1, int(substeps))):
                if pin_fn is not None and pin_idx:
                    targets = np.asarray(pin_fn(t + s * dt), dtype=float)
                    sim.x[pin_idx] = targets
                    sim.v[pin_idx] = 0.0
                sim.step(dt, accel=accel, iterations=iterations, spheres=spheres, floor=floor)
            out[f] = sim.x.astype('f4')
        return cls(out, fps=fps, socket=socket)

    @property
    def duration(self):
        return max(0.0, (len(self.frames) - 1) / self.fps)

    def sample(self, t, socket_matrix=None):
        """Arbitrary-time seekable lookup with linear frame interpolation + optional rig socket transform."""
        if len(self.frames) == 0:
            return np.zeros((0, 3), dtype='f4')
        f = max(0.0, min(float(t) * self.fps, float(len(self.frames) - 1)))
        i0 = int(f)
        i1 = min(len(self.frames) - 1, i0 + 1)
        u = f - i0
        pts = self.frames[i0] * (1.0 - u) + self.frames[i1] * u
        if socket_matrix is not None:
            m = np.asarray(socket_matrix, dtype='f4')
            pts = (pts @ m[:3, :3].T) + m[:3, 3]
        return pts

    def save(self, path):
        np.savez_compressed(path, frames=self.frames, fps=np.array([self.fps]), socket=np.array([self.socket or '']))

    @classmethod
    def load(cls, path):
        d = np.load(path)
        sock = str(d['socket'][0]) if 'socket' in d else ''
        return cls(d['frames'], fps=float(d['fps'][0]), socket=sock or None)