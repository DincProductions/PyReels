"""BVH hierarchy, named retargeting, vision landmarks and local audio analysis."""
from math import atan2,acos
from pathlib import Path
import re,subprocess
import numpy as np
import imageio_ffmpeg
from scipy.spatial.transform import Rotation

def norm(x):return x/max(1e-8,np.linalg.norm(x))
def degrees_between(x,y):return acos(np.clip(norm(x)@norm(y),-1,1))

def retarget(points):
    """Anatomical names map to the legacy screen-left (l) / screen-right (r) rig."""
    result={}
    for prefix,key,sign in [('Left','r',1),('Right','l',-1)]:
        for arm in (True,False):
            labels=('Arm','ForeArm','Hand') if arm else ('UpLeg','Leg','Foot')
            names=[prefix+x for x in labels]
            if not all(k in points for k in names):continue
            a,j,b=[np.asarray(points[k]) for k in names]
            u,v=norm(j-a),norm(b-j)
            if arm:
                # Solve the two shoulder DOFs taking -Y toward u, then rotate
                # the elbow plane around this axis to match the captured forearm.
                side=atan2(u[0],-u[1])
                pitch=-np.arcsin(np.clip(u[2],-1,1))
                R=Rotation.from_euler('ZX',[side,pitch]).as_matrix()
                local=R.T@v
                twist=atan2(local[0],local[2]) if np.hypot(local[0],local[2])>1e-5 else 0.
                sh=R@Rotation.from_euler('Y',twist).as_matrix()
                z,y,x=Rotation.from_matrix(sh).as_euler('ZYX')
                result.update({key+'_sh_z':z,key+'_sh_y':y,key+'_sh_x':x,key+'_elbow':degrees_between(u,v)})
            else:
                result[key+'_hip_z']=atan2(u[0],-u[1])
                result[key+'_hip_x']=-np.arcsin(np.clip(u[2],-1,1))
                result[key+'_knee']=degrees_between(u,v)
    if 'Head' in points and 'Hips' in points:
        d=points['Head']-points['Hips']
        result.update(spine_roll=-atan2(d[0],d[1]),spine_pitch=atan2(d[2],d[1]))
    return {k:float(v) for k,v in result.items()}

class BVH:
    def __init__(self,path,aliases=None):
        text=Path(path).read_text(encoding='utf-8-sig')
        tree,body=re.split(r'\bMOTION\b',text,maxsplit=1)
        tok=iter(re.findall(r'[{}]|[^\s{}]+',tree))
        self.nodes=[]
        self.width=0
        def parse(parent,name):
            if next(tok)!='{':raise ValueError('Expected joint')
            name=(aliases or {}).get(name,name.split(':')[-1].removeprefix('mixamorig'))
            joint=dict(parent=parent,name=name,offset=np.zeros(3),channels=[])
            i=len(self.nodes)
            self.nodes.append(joint)
            while True:
                key=next(tok)
                if key=='}':return
                if key=='OFFSET':joint['offset']=np.array([float(next(tok)) for _ in range(3)])
                elif key=='CHANNELS':
                    for _ in range(int(next(tok))):
                        joint['channels'].append((next(tok),self.width))
                        self.width+=1
                elif key=='JOINT':parse(i,next(tok))
                elif key=='End':
                    next(tok);parse(i,name+'_end')
                else:raise ValueError(key)
        if next(tok)!='HIERARCHY' or next(tok)!='ROOT':raise ValueError('BVH header')
        parse(None,next(tok))
        rows=body.strip().splitlines()
        self.dt=float(rows[1].split(':')[-1])
        self.frames=np.fromstring(' '.join(rows[2:]),sep=' ').reshape(int(rows[0].split(':')[-1]),self.width)
        if self.dt<=0:raise ValueError('Invalid time step')

    def positions(self,frame):
        row=self.frames[frame]
        transforms=[];points={}
        for joint in self.nodes:
            m=np.eye(4)
            m[:3,3]=joint['offset']
            for tag,k in joint['channels']:
                if tag.endswith('position'):m['XYZ'.index(tag[0]),3]+=row[k]
                elif tag.endswith('rotation'):
                    m[:3,:3]=m[:3,:3]@Rotation.from_euler(tag[0],row[k],degrees=True).as_matrix()
            if joint['parent'] is not None:m=transforms[joint['parent']]@m
            points[joint['name']]=m[:3,3]
            transforms.append(m)
        return points

    def tracks(self):
        return to_tracks([(i*self.dt,retarget(self.positions(i))) for i in range(len(self.frames))])

def to_tracks(samples):
    if not samples:raise ValueError('No poses detected')
    out={}
    for key in set.intersection(*(set(p) for _,p in samples)):
        values=np.unwrap([p[key] for _,p in samples])
        out[key]={'mode':'linear','keys':[[float(t),float(v)] for (t,_),v in zip(samples,values)]}
    if not out:raise ValueError('No matching limbs, provide a joint map')
    out['plant']=False
    return out

def capture(video,model):
    """Optional MediaPipe Tasks backend. No network, explicit local model."""
    import cv2
    try:
        import mediapipe as mp
    except ImportError as exc:
        raise RuntimeError("Optional dependency 'mediapipe' is not installed. Install with: pip install mediapipe") from exc
    vision=mp.tasks.vision
    cfg=vision.PoseLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=str(model)),
        running_mode=vision.RunningMode.VIDEO,num_poses=1)
    cap=cv2.VideoCapture(str(video))
    fps=cap.get(cv2.CAP_PROP_FPS)
    if not cap.isOpened() or fps<=0:raise ValueError('Unreadable video')
    frames=[];i=0
    try:
        with vision.PoseLandmarker.create_from_options(cfg) as detector:
            while True:
                ok,im=cap.read()
                if not ok:break
                t=i/fps;i+=1
                result=detector.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(im,cv2.COLOR_BGR2RGB)),round(t*1000))
                if not result.pose_world_landmarks:continue
                p=np.array([[v.x,-v.y,-v.z] for v in result.pose_world_landmarks[0]])
                points={'Hips':(p[23]+p[24])/2,'Head':p[0]}
                for side,d in [('Left',0),('Right',1)]:
                    for name,k in zip(('Arm','ForeArm','Hand','UpLeg','Leg','Foot'),(11,13,15,23,25,27)):
                        points[side+name]=p[k+d]
                frames.append((t,retarget(points)))
    finally:cap.release()
    return to_tracks(frames)

class Visemes:
    """Frame-local spectral approximation of four mouth shapes, for isolated voice."""
    def __init__(self,path):
        pcm=subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-i',str(path),'-ac','1','-ar','16000','-f','f32le','-'])
        x=np.frombuffer(pcm,'<f4')
        frames=np.lib.stride_tricks.sliding_window_view(np.pad(x,(320,320)),640)[::160]
        rms=np.sqrt(np.mean(frames**2,axis=1))
        loud=np.clip((rms/(np.percentile(rms,95)+1e-6)-.055)*1.25,0,1)
        freq=np.fft.rfftfreq(640,1/16000)
        energy=abs(np.fft.rfft(frames*np.hanning(640)))**2
        def band(lo,hi):return energy[:,(freq>=lo)&(freq<hi)].sum(1)
        raw=np.stack([band(520,1120),band(115,520),band(1120,3100),band(3100,7600)],axis=1)**.56
        proportions=raw/(raw.sum(1,keepdims=True)+1e-9)
        self.track=np.column_stack([np.convolve(np.pad(v,(3,3)),[.05,.12,.2,.26,.2,.12,.05],'valid') for v in (proportions*loud[:,None]).T])
    def at(self,t):
        f=round(t*100)
        return dict(zip(('AA','OH','EE','SS'),map(float,self.track[f] if 0<=f<len(self.track) else [0]*4)))


def retarget_gltf(gltf_path, t=0.0, clip=0):
    """Retarget any glTF 2.0 skeleton at time t using GenericSkeleton."""
    from .gltf import Asset
    from .skeleton import GenericSkeleton

    asset = Asset(gltf_path)
    skel = GenericSkeleton.from_gltf(gltf_path)
    pts = skel.sample_world_positions(asset, t, clip=clip)
    return retarget(pts)
