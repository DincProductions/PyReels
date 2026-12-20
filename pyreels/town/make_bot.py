"""Build the original PIP skinned glTF fixture, no external assets."""
import json,struct
from pathlib import Path
from math import sin,cos,radians
import numpy as np
from .models3d import make_rounded_box

def build(path):
    data=bytearray()
    views=[];access=[];parts=[]
    def put(v,kind='VEC3',short=False):
        v=np.asarray(v,dtype='<u2' if short else '<f4')
        data.extend(bytes(-len(data)%4))
        views.append(dict(buffer=0,byteOffset=len(data),byteLength=v.nbytes))
        data.extend(v.tobytes())
        a=dict(bufferView=len(views)-1,count=len(v),type=kind,componentType=5123 if short else 5126)
        if kind in ('VEC3','SCALAR'):
            a.update(min=v.reshape(len(v),-1).min(0).tolist(),max=v.reshape(len(v),-1).max(0).tolist())
        access.append(a)
        return len(access)-1
    def block(c,s,mat,j=0,mouth=False):
        raw=np.asarray(make_rounded_box(1,1,1,r=.24,segs=2)).reshape(-1,8)
        x=raw[:,:3]*s
        n=raw[:,3:6]/s
        n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
        attr=dict(POSITION=put(x+c),NORMAL=put(n),JOINTS_0=put([[j,0,0,0]]*len(x),'VEC4',True),
                  WEIGHTS_0=put([[1,0,0,0]]*len(x),'VEC4'))
        delta=[(.1,3.2,0),(-.42,2.5,0),(.55,.9,0),(.32,.25,0)]
        zero=put(x*0)
        parts.append(dict(attributes=attr,material=mat,targets=[dict(POSITION=put(x*d) if mouth else zero) for d in delta]))
    block([0,0,0],[1.13,.84,.76],0)
    block([0,.025,.31],[1.01,.65,.26],1)
    for k in (-1,1):
        block([.226*k,.075,.449],[.099,.201,.033],2)
        block([.338*k,-.065,.45],[.104,.034,.022],3)
        block([.55*k,0,0],[.16,.39,.39],3)
        block([.595*k,.02,0],[.115,.22,.22],1)
        block([.21*k,-.98,0],[.25,.175,.33],1)
        j=int(k==1)
        block([.445*k,-.59,0],[.205,.25,.24],1,j)
        block([.477*k,-.78,0],[.221,.326,.26],3,j)
        block([.49*k,-.96,0],[.19,.17,.213],0,j)
    block([0,-.65,0],[.76,.54,.54],0)
    block([0,-.636,.263],[.38,.215,.06],1)
    for i in range(3):block([.096*(i-1),-.638,.3],[.06,.12,.022],2)
    block([-.18,.52,0],[.043,.263,.05],1)
    block([-.18,.656,0],[.14,.14,.14],3)
    block([0,-.135,.453],[.172,.046,.034],2,mouth=True)
    pivot=[.445,-.59,0]
    ibm=np.stack([np.eye(4),np.eye(4)])
    ibm[1,:3,3]=-np.array(pivot)
    skin=dict(joints=[0,1],skeleton=0,inverseBindMatrices=put(ibm.transpose(0,2,1),'MAT4'))
    times=put(np.linspace(0,2,9),'SCALAR')
    quats=[[0,0,sin(radians(a/2)),cos(radians(a/2))] for a in [15,80,134,105,145,108,140,80,15]]
    anim=dict(name='Hello',samplers=[dict(input=times,output=put(quats,'VEC4')),
              dict(input=times,output=put([[0,.067*sin(i*np.pi/2),0] for i in range(9)]))],
              channels=[dict(sampler=0,target=dict(node=1,path='rotation')),dict(sampler=1,target=dict(node=0,path='translation'))])
    doc=dict(asset=dict(version='2.0',generator='PyReels PIP'),scene=0,scenes=[dict(nodes=[0,2])],
             nodes=[dict(children=[1]),dict(translation=pivot),dict(mesh=0,skin=0)],skins=[skin],animations=[anim],
             meshes=[dict(primitives=parts,weights=[0]*4,extras=dict(targetNames=['AA','OH','EE','SS']))],
             materials=[dict(pbrMetallicRoughness=dict(baseColorFactor=[*rgb,1],metallicFactor=.16,roughnessFactor=.36))
                        for rgb in [(.88,.93,1),(.007,.017,.041),(.035,.97,1),(1,.265,.016)]],
             buffers=[dict(byteLength=len(data))],bufferViews=views,accessors=access)
    def chunk(tag,raw,pad):
        raw+=pad*(-len(raw)%4)
        return struct.pack('<I4s',len(raw),tag)+raw
    blob=chunk(b'JSON',json.dumps(doc,separators=(',',':')).encode(),b' ')+chunk(b'BIN\0',data,b'\0')
    path.write_bytes(struct.pack('<4sII',b'glTF',2,len(blob)+12)+blob)
if __name__=='__main__':build(Path(__file__).with_name('pip.glb'))