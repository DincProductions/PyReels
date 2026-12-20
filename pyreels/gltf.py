"""glTF 2.0 / GLB reader. Column-major file matrices; internal column vectors.
Morph deltas are applied before skinning. Resources stay under the asset folder.
"""
from pathlib import Path
import os
from .accelerate import skin_matrices
import io,json,base64,struct
from urllib.parse import unquote
import numpy as np
from scipy.spatial.transform import Rotation
from PIL import Image
from .shaders import Material
TYPES={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
SIZE={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}

def trs(pos,quat,scale):
    m=np.eye(4)
    m[:3,:3]=Rotation.from_quat(quat).as_matrix()*scale
    m[:3,3]=pos
    return m

def interpolate(times,values,t,method,rotation=False):
    j=int(np.searchsorted(times,t,side='right'))
    if method=='CUBICSPLINE':
        v=values.reshape(len(times),3,-1)
        if j==0 or j==len(times):out=v[0 if not j else -1,1]
        else:
            dt=times[j]-times[j-1]
            u=(t-times[j-1])/dt
            out=(1+2*u)*(1-u)**2*v[j-1,1]+u*(1-u)**2*dt*v[j-1,2]+u*u*(3-2*u)*v[j,1]+u*u*(u-1)*dt*v[j,0]
    elif method=='STEP' or not j or j==len(times):out=values[max(0,j-1)]
    elif method=='LINEAR':
        a,b=values[j-1],values[j]
        u=(t-times[j-1])/(times[j]-times[j-1])
        if rotation:
            if a@b<0:b=-b
            theta=np.arccos(np.clip(a@b,-1,1))
            if theta>.001:
                return (np.sin((1-u)*theta)*a+np.sin(u*theta)*b)/np.sin(theta)
        out=(1-u)*a+u*b
    else:raise ValueError(method)
    return out/max(1e-10,np.linalg.norm(out)) if rotation else out

class Asset:
    def __init__(self,path):
        path=Path(path).resolve()
        self.folder=path.parent
        data=path.read_bytes()
        binary=None
        if data[:4]==b'glTF':
            _,ver,length=struct.unpack_from('<4sII',data)
            if ver!=2 or length!=len(data):raise ValueError('Bad GLB header')
            off=12
            while off<length:
                size,tag=struct.unpack_from('<I4s',data,off)
                block=data[off+8:off+8+size]
                if len(block)!=size:raise ValueError('Short chunk')
                if tag==b'JSON':self.doc=json.loads(block)
                elif tag==b'BIN\0':binary=block
                off+=8+size
        else:self.doc=json.loads(data)
        d=self.doc
        unsupported_req=[e for e in d.get('extensionsRequired',[]) if e not in SUPPORTED_KHR_EXTENSIONS]
        if d['asset']['version']!='2.0' or unsupported_req:
            raise ValueError('Expected glTF 2.0 with supported extensions only; unsupported: '+str(unsupported_req))
        self.buffers=[]
        for spec in d.get('buffers',[]):
            buf=self.uri(spec['uri']) if 'uri' in spec else binary
            if buf is None or len(buf)<spec['byteLength']:raise ValueError('Short buffer')
            self.buffers.append(buf)
        self.arrays={}
        self.nodes=d['nodes']
        self.parent={}
        for i,node in enumerate(self.nodes):
            for j in node.get('children',[]):
                if j in self.parent:raise ValueError('Node has two parents')
                self.parent[j]=i
        self.order=[]
        roots=d['scenes'][d.get('scene',0)]['nodes'] if d.get('scenes') else [i for i in range(len(self.nodes)) if i not in self.parent]
        def visit(i):
            if i in self.order:raise ValueError('Cyclic node hierarchy')
            self.order.append(i)
            for j in self.nodes[i].get('children',[]):visit(j)
        for i in roots:visit(i)
        self.images={}
        self.mounted=set()
        self.clips=[]
        for clip in d.get('animations',[]):
            channels=[]
            for channel in clip['channels']:
                sampler=clip['samplers'][channel['sampler']]
                target=channel['target']
                ts=self.access(sampler['input']).ravel()
                if not len(ts) or np.any(np.diff(ts)<=0):raise ValueError('Animation times are not increasing')
                values=self.access(sampler['output']).reshape(len(ts),-1)
                channels.append((target['node'],target['path'],ts,values,sampler.get('interpolation','LINEAR')))
            self.clips.append(channels)
        self.duration=[max((c[2][-1] for c in clip),default=0) for clip in self.clips]

    def uri(self,name):
        if name.startswith('data:'):return base64.b64decode(name.split(',',1)[1],validate=True)
        path=(self.folder/unquote(name)).resolve()
        if not path.is_relative_to(self.folder):raise ValueError('External path outside model folder')
        return path.read_bytes()

    def view(self,i):
        spec=self.doc['bufferViews'][i]
        start=spec.get('byteOffset',0)
        return memoryview(self.buffers[spec['buffer']])[start:start+spec['byteLength']]

    def access(self,i):
        if i in self.arrays:return self.arrays[i]
        a=self.doc['accessors'][i]
        dt=np.dtype(TYPES[a['componentType']])
        n=a['count'];w=SIZE[a['type']]
        if n<1 or n*w*dt.itemsize>256*1024**2:raise ValueError('Invalid accessor size')
        if 'bufferView' in a:
            idx=a['bufferView']
            stride=self.doc['bufferViews'][idx].get('byteStride',dt.itemsize*w)
            v=np.ndarray((n,w),dt,self.view(idx),a.get('byteOffset',0),strides=(stride,dt.itemsize))
        else:v=np.zeros((n,w),dt)
        if 'sparse' in a:
            sp=a['sparse'];ids=sp['indices'];vals=sp['values']
            ix=np.frombuffer(self.view(ids['bufferView']),TYPES[ids['componentType']],sp['count'],ids.get('byteOffset',0))
            v=v.copy()
            v[ix]=np.frombuffer(self.view(vals['bufferView']),dt,sp['count']*w,vals.get('byteOffset',0)).reshape(-1,w)
        if a.get('normalized'):
            v=np.maximum(-1.,v.astype('f4')/np.iinfo(dt).max)
        self.arrays[i]=v
        return v

    def pose(self,t,clip=0,loop=True):
        state=[dict(n) for n in self.nodes]
        if self.clips and clip is not None:
            if loop and self.duration[clip]>0:t=t%self.duration[clip]
            for i,key,ts,v,mode in self.clips[clip]:
                state[i][key]=interpolate(ts,v,t,mode,key=='rotation')
        world={}
        for i in self.order:
            n=state[i]
            local=np.array(n['matrix']).reshape(4,4).T if 'matrix' in n else trs(n.get('translation',[0]*3),n.get('rotation',[0,0,0,1]),n.get('scale',[1]*3))
            world[i]=world[self.parent[i]]@local if i in self.parent else local
        return state,world

    def geometry(self,t,clip=0,loop=True,morph=None):
        state,world=self.pose(t,clip,loop)
        for i in self.order:
            node=state[i]
            if 'mesh' not in node:continue
            mesh=self.doc['meshes'][node['mesh']]
            names=mesh.get('extras',{}).get('targetNames',[])
            palette=None
            if 'skin' in node:
                skin=self.doc['skins'][node['skin']]
                palette=np.stack([world[j] for j in skin['joints']])
                if 'inverseBindMatrices' in skin:
                    palette=palette@self.access(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
            for j,prim in enumerate(mesh['primitives']):
                if prim.get('mode',4)!=4:raise ValueError('Only TRIANGLES supported')
                attr=prim['attributes']
                if any(k.startswith('JOINTS_') and k!='JOINTS_0' for k in attr):raise ValueError('Use four influences per vertex')
                points=self.access(attr['POSITION']).astype('f4',copy=True)
                normals=self.access(attr['NORMAL']).astype('f4',copy=True) if 'NORMAL' in attr else None
                texcoord_key='TEXCOORD_0'
                uv_transform=None
                if 'material' in prim:
                    mspec=self.doc.get('materials',[])[prim['material']]
                    bct=mspec.get('pbrMetallicRoughness',{}).get('baseColorTexture',{})
                    if isinstance(bct,dict):
                        tc=int(bct.get('texCoord',0))
                        if f'TEXCOORD_{tc}' in attr:texcoord_key=f'TEXCOORD_{tc}'
                        uv_transform=bct.get('extensions',{}).get('KHR_texture_transform')
                uv=self.access(attr[texcoord_key]).astype('f4',copy=True) if texcoord_key in attr else np.zeros((len(points),2),dtype='f4')
                if uv_transform:
                    off=np.asarray(uv_transform.get('offset',[0.,0.]),dtype='f4')
                    sc=np.asarray(uv_transform.get('scale',[1.,1.]),dtype='f4')
                    rot=float(uv_transform.get('rotation',0.))
                    c,s=np.cos(rot),np.sin(rot)
                    uv=uv*sc
                    if rot:
                        uv=np.column_stack([uv[:,0]*c+uv[:,1]*s,-uv[:,0]*s+uv[:,1]*c]).astype('f4')
                    uv=uv+off
                targets=prim.get('targets',[])
                weights=node.get('weights',mesh.get('weights',[0]*len(targets)))
                for k,target in enumerate(targets):
                    key=names[k] if k<len(names) else str(k)
                    w=float((morph or {}).get(key,weights[k]))
                    if w and 'POSITION' in target:points+=self.access(target['POSITION'])*w
                    if w and normals is not None and 'NORMAL' in target:normals+=self.access(target['NORMAL'])*w
                transform=world[i]
                if palette is not None:
                    indices=self.access(attr['JOINTS_0'])
                    ws=self.access(attr['WEIGHTS_0']).astype('f4')
                    ws/=np.maximum(ws.sum(1,keepdims=True),1e-8)
                    # Avoid allocating (V,4,4,4) for all four influences.
                    mat=skin_matrices(palette,indices,ws,os.getenv('PYREELS_NUMBA')=='1')
                    points=np.einsum('nij,nj->ni',mat[:,:3,:3],points)+mat[:,:3,3]
                    if normals is not None:
                        axes=mat[:,:3,:3]
                        try:normal_mat=np.linalg.inv(axes)
                        except np.linalg.LinAlgError:normal_mat=np.linalg.pinv(axes)
                        normals=np.einsum('nji,nj->ni',normal_mat,normals)
                    transform=np.eye(4)
                ix=self.access(prim['indices']).ravel() if 'indices' in prim else np.arange(len(points))
                if len(ix)%3:raise ValueError('Bad triangle list')
                if normals is None:
                    tri=points[ix].reshape(-1,3,3)
                    normals=np.repeat(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),3,axis=0)
                else:normals=normals[ix]
                normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-9)
                yield (i,j),np.ascontiguousarray(np.c_[points[ix],normals,uv[ix]],dtype='f4'),transform,prim

    def submit(self,engine,name,t,root,**kwargs):
        objects=[]
        for (i,j),v,matrix,prim in self.geometry(t,**kwargs):
            key=f'glb/{name}/{i}/{j}'
            engine.update_mesh(key,v)
            spec=self.doc['materials'][prim['material']] if 'material' in prim else {}
            pbr=spec.get('pbrMetallicRoughness',{})
            def _reg_tex(info,slot):
                if not isinstance(info,dict) or 'index' not in info:return None
                k=info['index']
                tname=f'glb/{name}/{slot}/{k}'
                if tname not in engine.textures:
                    im=self.doc['images'][self.doc['textures'][k]['source']]
                    data=self.uri(im['uri']) if 'uri' in im else self.view(im['bufferView'])
                    engine.register_texture_pil(tname,Image.open(io.BytesIO(data)))
                return tname
            tex=_reg_tex(pbr.get('baseColorTexture'),'image')
            norm_tex=_reg_tex(spec.get('normalTexture'),'normal')
            orm_tex=_reg_tex(pbr.get('metallicRoughnessTexture'),'orm')
            occ_tex=_reg_tex(spec.get('occlusionTexture'),'occ')
            bcf=pbr.get('baseColorFactor',[1,1,1,1])
            col=np.power(bcf[:3],1/2.2)
            alpha_mode=spec.get('alphaMode','OPAQUE')
            alpha=float(bcf[3]) if alpha_mode=='BLEND' else 1.0
            unlit='KHR_materials_unlit' in spec.get('extensions',{})
            emission=1.0 if unlit else float(max(spec.get('emissiveFactor',[0,0,0])))
            mat=Material(tuple(col),pbr.get('roughnessFactor',1.),pbr.get('metallicFactor',1.),emission=emission,texture=tex)
            rec=mat.draw(key,np.asarray(root@matrix,'f4'))
            if alpha<0.999:rec['alpha']=alpha
            if norm_tex or orm_tex or occ_tex or alpha_mode!='OPAQUE':
                rec['gltf_maps']={'normal':norm_tex,'orm':orm_tex,'occlusion':occ_tex,'alpha_mode':alpha_mode,'alpha_cutoff':spec.get('alphaCutoff',0.5)}
            objects.append(rec)
        return objects


SUPPORTED_KHR_EXTENSIONS = {'KHR_texture_transform', 'KHR_materials_unlit'}


def inspect_gltf(path):
    """Inspect a glTF/GLB file and report supported/unsupported extensions and features without crashing."""
    p = Path(path).resolve()
    errors = []
    warnings = []
    try:
        data = p.read_bytes()
        if data[:4] == b'glTF':
            _, ver, length = struct.unpack_from('<4sII', data)
            if ver != 2 or length != len(data):
                return {'valid': False, 'errors': ['Invalid GLB header or length mismatch.'], 'warnings': []}
            off = 12
            doc = None
            while off < length:
                size, tag = struct.unpack_from('<I4s', data, off)
                block = data[off + 8:off + 8 + size]
                if tag == b'JSON':
                    doc = json.loads(block)
                    break
                off += 8 + size
            if doc is None:
                return {'valid': False, 'errors': ['GLB file has no JSON chunk.'], 'warnings': []}
        else:
            doc = json.loads(data)
    except Exception as exc:  # noqa: BLE001
        return {'valid': False, 'errors': [f'Failed to parse glTF/GLB: {exc}'], 'warnings': []}

    if doc.get('asset', {}).get('version') != '2.0':
        errors.append(f"Unsupported glTF version: {doc.get('asset', {}).get('version')}. Expected 2.0.")

    for ext in doc.get('extensionsRequired', []):
        if ext not in SUPPORTED_KHR_EXTENSIONS:
            errors.append(f"Unsupported required glTF extension: '{ext}'.")
    for ext in doc.get('extensionsUsed', []):
        if ext not in SUPPORTED_KHR_EXTENSIONS:
            warnings.append(f"Optional glTF extension '{ext}' is not natively rendered and will be ignored.")

    return {
        'valid': len(errors) == 0,
        'errors': errors,
        'warnings': warnings,
        'extensions_used': doc.get('extensionsUsed', []),
        'extensions_required': doc.get('extensionsRequired', []),
        'mesh_count': len(doc.get('meshes', [])),
        'skin_count': len(doc.get('skins', [])),
        'animation_count': len(doc.get('animations', [])),
    }
