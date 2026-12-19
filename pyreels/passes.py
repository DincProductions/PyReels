"""Independent AOV pass, PBO queue and clustered light assignment."""
from pathlib import Path
import numpy as np
import moderngl
from PIL import Image

class Buffers:
    def __init__(self,renderer):
        self.r=renderer
        ctx=renderer.ctx
        self.size=(renderer.width,renderer.height)
        self.program=ctx.program(vertex_shader=renderer.shaders('aov_vert'),fragment_shader=renderer.shaders('aov_frag'))
        self.fb=ctx.framebuffer([ctx.texture(self.size,4,dtype='f4'),ctx.texture(self.size,1,dtype='f4')],ctx.depth_renderbuffer(self.size))
        self.vaos={}

    def draw(self,objects,proj,view):
        from .render import to_gl
        r=self.r
        self.fb.use()
        r.ctx.viewport=(0,0,*self.size)
        self.fb.clear(0,0,0,0,depth=1.)
        r.ctx.enable_only(moderngl.DEPTH_TEST|moderngl.CULL_FACE)
        r.ctx.front_face='ccw';r.ctx.cull_face='back'
        self.program['vp'].write(to_gl(proj@view))
        self.program['view'].write(to_gl(view))
        for obj in objects:
            if obj.get('alpha',1)<.99:continue
            key=obj['mesh']
            if key not in self.vaos:
                vbo=r.meshes[key][0]
                self.vaos[key]=r.ctx.vertex_array(self.program,[(vbo,'3f 3f 8x','pos','nor')])
            self.program['model'].write(to_gl(obj['model']))
            self.program['id'].value=float(obj.get('mask',0))
            self.vaos[key].render()
        def read(i,n):
            raw=self.fb.read(components=n,attachment=i,dtype='f4')
            return np.frombuffer(raw,'f4').reshape(self.size[1],self.size[0],n)[::-1].copy()
        nd=read(0,4)
        return dict(normal=nd[:,:,:3],depth=nd[:,:,3],mask=read(1,1)[:,:,0].astype('u4'))

def save_passes(directory,passes):
    path=Path(directory);path.mkdir(exist_ok=True,parents=True)
    np.savez_compressed(path/'passes.npz',**passes)
    n,d,m=map(passes.get,('normal','depth','mask'))
    normals=np.clip((n*.5+.5)*255,0,255).astype('u1')
    normals[d==0]=0
    Image.fromarray(normals).save(path/'normal.png')
    Image.fromarray(np.stack([(m>>shift)&255 for shift in (16,8,0)],axis=2).astype('u1')).save(path/'mask.png')
    scale=np.percentile(d[d>0],98) if (d>0).any() else 1.
    Image.fromarray(np.clip(d/scale*65535,0,65535).astype('uint16')).save(path/'depth.png')

class Readback:
    """Double-buffered readback. Consumer maps the older PBO only."""
    def __init__(self,r):
        self.r=r
        self.q=[]
        self.pool=[r.ctx.buffer(reserve=r.width*r.height*3) for _ in range(2)]
    def push(self,stamp):
        b=self.pool.pop()
        self.r.fbo_out.read_into(b,components=3,alignment=1)
        self.q.append((stamp,b))
        return self.pop() if not self.pool else None
    def pop(self):
        if not self.q:return None
        key,b=self.q.pop(0)
        rgb=np.frombuffer(b.read(),np.uint8).reshape(self.r.height,self.r.width,3)
        self.pool.append(b)
        return key,np.ascontiguousarray(rgb[::-1])

class Clusters:
    """16 x 9 tiles, eight logarithmic depth bands. Up to 128 finite lights."""
    def __init__(self,ctx):
        self.table=ctx.texture((128,2),4,dtype='f4')
        self.ids=ctx.texture((129,16*9*8),1,dtype='i4')
        self.ids.filter=(moderngl.NEAREST,moderngl.NEAREST)
    def build(self,style,view,proj):
        pairs=list(zip(style.get('pt_pos',[]),style.get('pt_col',[])))
        if len(pairs)>128:raise ValueError('Max 128 point lights')
        table=np.zeros((2,128,4),'f4')
        indices=np.zeros((8,9,16,129),'i4')
        def depth(z):return min(7,max(0,int(np.log2(max(.25,z)*4))))
        for i,(pos,col) in enumerate(pairs):
            if not any(col):continue
            radius=float(style.get('radii',{}).get(str(i),48.))
            if radius<=0:continue
            table[0,i]=[*pos,radius];table[1,i,:3]=col
            x,y,z,_=view@np.r_[pos,1.]
            z=-z
            if z+radius<.14:continue
            def bounds(t,n,f):
                if z<=radius:return slice(None)
                limits=[(q*f/k*.5+.5)*n for q in (t-radius,t+radius) for k in (z-radius,z+radius)]
                return slice(max(0,int(min(limits))),max(0,min(n,int(max(limits))+1)))
            sub=indices[depth(z-radius):depth(z+radius)+1,bounds(y,9,proj[1,1]),bounds(x,16,proj[0,0])]
            sub[...,0]+=1
            np.put_along_axis(sub,sub[...,:1],i,axis=3)
        self.table.write(table.tobytes());self.ids.write(indices.tobytes())
        self.table.use(4);self.ids.use(5)
