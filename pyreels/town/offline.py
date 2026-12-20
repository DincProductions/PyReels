"""Shot-local frame cache and parallel OpenGL workers. No GPU state across processes."""
import argparse,hashlib,json,os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import cv2
import numpy as np
from pyreels.passes import Readback
from .director import old,TownRenderer,encode,overlays,ROOT
from .timeline import Project

def fingerprint(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def layout(opts):
    path=opts.project
    doc=json.loads(path.read_text('utf-8-sig'))
    core=ROOT.parents[1]/'pyreels'
    files=[p for d in (core,ROOT) for p in d.rglob('*') if p.suffix.lower() in ('.py','.glsl','.ttf','.otf')
           and p.name not in ('nle.py','physics.py','automation.py','studio.py','curves.py','make_bot.py','catalog.py','showcase.py')
           and not p.name.startswith('test_')]
    files.extend(path.parent/doc[k] for k in ('captions','voice') if doc.get(k))
    base=[fingerprint(p) for p in sorted(files)]
    base.extend([opts.width,opts.height,opts.fps,opts.samples,opts.shutter,opts.taa])
    jobs=[]
    start=0.
    for i,s in enumerate(doc['shots']):
        inputs=[s['hdri']] if s.get('hdri') else []
        inputs+=[a['bvh'] for a in s.get('actors',[]) if 'bvh' in a]
        inputs+=[a['src'] for a in s.get('assets',[])]
        refs=[]
        for f in inputs:
            p=path.parent/f
            refs.append(fingerprint(p))
            if p.suffix.lower()=='.gltf':
                d=json.loads(p.read_text('utf-8-sig'))
                from urllib.parse import unquote
                for src in d.get('images',[])+d.get('buffers',[]):
                    uri=src.get('uri')
                    if uri and not uri.startswith('data:'):
                        external=(p.parent/unquote(uri)).resolve()
                        if not external.is_relative_to(p.parent.resolve()):raise ValueError(uri)
                        refs.append(fingerprint(external))
        key=json.dumps([base,i,start,s,refs],sort_keys=True).encode()
        folder=opts.cache/hashlib.sha256(key).hexdigest()
        folder.mkdir(parents=True,exist_ok=True)
        jobs.append((start,start+s['duration'],folder))
        start+=s['duration']
    return jobs

def render_batch(spec):
    opts,items=spec
    cv2.setNumThreads(1)
    r=old.setup_engine(opts.width,opts.height,TownRenderer)
    project=Project(r,opts.project)
    q=Readback(r)
    def store(packet):
        if packet is None:return
        file,rgb=packet
        tmp=file.with_suffix('.%s.png'%os.getpid())
        if not cv2.imwrite(str(tmp),rgb[:,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1]):raise IOError(tmp)
        tmp.replace(file)
    offsets=[(-.375,-.125),(.125,-.375),(.375,.125),(-.125,.375)]
    lut=(np.arange(256,dtype=np.float32)/255)**2.2
    for i,t,lo,hi,file in items:
        acc=None
        for k in range(opts.samples):
            u=((k+.5)/opts.samples-.5)*opts.shutter
            moment=min(hi-1e-7,max(lo,t+u/opts.fps))
            objects,cam,style,post=project.evaluate(moment)
            if opts.taa or opts.samples>1:
                post['jitter']=offsets[(i+k)%len(offsets)]
            rgb=r.render_frame(objects,cam,style,post,time_s=moment,read=opts.samples>1)
            if opts.samples==1:store(q.push(file))
            else:
                if acc is None:acc=lut[rgb]
                else:acc+=lut[rgb]
        if acc is not None:
            store((file,np.rint(255*(acc/opts.samples)**(1/2.2)).astype('uint8')))
    store(q.pop())

class Temporal:
    """Reproject with half-resolution optical flow, clamp to current 3x3 neighborhood."""
    def __init__(self):self.prev=None
    def __call__(self,rgb):
        h,w=rgb.shape[:2]
        small=cv2.resize(cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY),(w//2,h//2),interpolation=cv2.INTER_AREA)
        if self.prev is not None:
            flow=cv2.calcOpticalFlowFarneback(small,self.gray,None,.5,3,13,2,5,1.1,0)
            uv=self.grid+cv2.resize(flow,(w,h))*2
            history=cv2.remap(self.prev,uv,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
            safe=np.clip(history,cv2.erode(rgb,None),cv2.dilate(rgb,None))
            rgb=cv2.addWeighted(rgb,.58,safe,.42,0)
        else:self.grid=np.indices((h,w),'f4')[::-1].transpose(1,2,0).copy()
        self.gray=small
        self.prev=rgb
        return rgb

def main():
    p=argparse.ArgumentParser()
    p.add_argument('project',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--cache',type=Path,default=Path('.frames'))
    p.add_argument('--workers',type=int,default=1)
    p.add_argument('--samples',type=int,default=1)
    p.add_argument('--shutter',type=float,default=.5)
    p.add_argument('--width',type=int,default=720)
    p.add_argument('--fps',type=int,default=30)
    p.add_argument('--crf',type=int,default=16)
    p.add_argument('--clean',action='store_true')
    p.add_argument('--taa',action='store_true')
    opts=p.parse_args()
    if min(opts.fps,opts.samples,opts.workers)<1 or opts.width%2 or opts.width<144 or not 0<=opts.shutter<=1:p.error('Invalid quality settings')
    opts.height=2*round(opts.width*8/9)
    opts.start=0.;opts.end=None
    opts.output.parent.mkdir(parents=True,exist_ok=True)
    scene=Project(None,opts.project)
    jobs=layout(opts)
    count=round(scene.duration*opts.fps)
    frames=[]
    for i in range(count):
        t=i/opts.fps
        lo,hi,folder=next(row for row in reversed(jobs) if row[0]<=t)
        frames.append((i,t,lo,hi,folder/f'{i:08}.png'))
    pending=[row for row in frames if not row[-1].is_file()]
    n=min(opts.workers,len(pending))
    print(f'{count-len(pending)}/{count} cached, {n} workers',flush=True)
    if n==1:render_batch((opts,pending))
    if n>1:
        chunks=[pending[i*len(pending)//n:(i+1)*len(pending)//n] for i in range(n)]
        with ProcessPoolExecutor(n) as pool:list(pool.map(render_batch,[(opts,part) for part in chunks]))
    cv2.setNumThreads(1)
    temporal=Temporal()
    def read(t):
        _,_,lo,_,f=frames[round(t*opts.fps)]
        if getattr(scene,'current',(None,))[0]!=lo:temporal.prev=None
        scene.current=next(row for row in scene.shots if row[0]==lo)
        rgb=cv2.cvtColor(cv2.imread(str(f)),cv2.COLOR_BGR2RGB)
        return overlays(temporal(rgb) if opts.taa else rgb,t,scene,opts.clean)
    encode(opts,scene,read)
if __name__=='__main__':main()