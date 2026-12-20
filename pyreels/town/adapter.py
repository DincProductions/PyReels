import numpy as np
from pathlib import Path
from pyreels import Renderer,ShaderLibrary
from .shapes_v8 import meshes
from .face_v8 import paint
from .tailor import fabrics,tailored

class TownRenderer:
    def __init__(self,**kwargs):
        if 'shaders' not in kwargs:
            modules={f.stem:f.read_text('utf8') for f in Path(__file__).with_name('glsl').glob('*.glsl')}
            kwargs['shaders']=ShaderLibrary(modules)
        self.renderer=Renderer(**kwargs)
        self.last_face={}
        from .human_detail import textiles,locks
        self.patterns=locks()
        self.frame_geometry=set()
        for k,v in self.patterns.items():self.register_mesh(k,v)
        for k,im in textiles():self.register_texture_pil(k,im)
        for name,img in fabrics(): self.register_texture_pil(name,img)
        for key,verts in meshes().items():
            self.patterns[key]=verts
            self.register_mesh(key,verts)
            if key=='face8':self.base_face=np.asarray(verts,'f4').reshape(-1,8)
            if key in ('hoodie','hood','pouch','sleeve','fore','denim'):
                self.register_mesh('cut_'+key,tailored(verts,key))

    def __getattr__(self,key):
        return getattr(self.renderer,key)

    def morph_face(self,name,f,spec=None):
        v=self.base_face.copy()
        lower=np.clip((-v[:,1]-.06)/.40,0,1)
        front=np.clip(v[:,2]*2,0,1)
        if spec:
            from .portrait14 import facial_field
            facial_field(v,f,spec)
            jaw={'soft':.155,'balanced':.083,'strong':.025}[spec.jaw_structure]
            v[:,0]*=1-jaw*lower**1.35
            v[:,2]+=front*.046*spec.nose_size*np.exp(-((v[:,1]+.105)/.056)**2-(v[:,0]/.068)**2)
        v[:,1]-=.078*f.jaw*lower
        v[:,2]+=.04*f.roundness*lower*front
        v[:,0]*=1-.045*f.roundness*lower
        key='morph/'+name
        self.update_mesh(key,v)
        return key

    def face(self,name,expression,costume):
        return self.portrait(name,expression,costume,None)

    def portrait(self,name,expression,costume,spec):
        signature=(expression,costume,spec)
        if self.last_face.get(name)==signature:
            return
        img=paint(expression,tuple(round(v*255) for v in costume.skin),costume.eyes,costume.freckles,spec)
        if name not in self.last_face:
            self.register_texture_pil(name,img)
            tex=self.textures[name]
            tex.repeat_x=tex.repeat_y=False
        else:
            tex=self.textures[name]
            tex.write(img.convert('RGBA').tobytes())
            tex.build_mipmaps()
        self.last_face[name]=signature
