"""Reusable shot lists. Key times are shot-local seconds, audio and captions are global."""
import json
from dataclasses import replace
from math import sin,cos
import numpy as np
from . import scenes_v7 as sc
from . import interiors_2050 as interiors
from . import rig_v7 as props
from .rig_v9 import actor
from .face_v8 import acting,MOODS

SETS={k.lower():(getattr(sc,k+'_2050'),getattr(sc,'STYLE_'+k+'_2050'))
      for k in ['EXT','PANO','YARD','CAFE','SHOP','CELL','PIPES']}
from .timeline_v8 import outfit,at
from .layers import pose_at
from .performance import ACTIONS,MOOD
from pyreels.actions_v12 import V12_ACTION_CATALOG
ALL_ACTIONS=ACTIONS|set(V12_ACTION_CATALOG.keys())
from .sets_v9 import stage,props_for
from pyreels.set_builder import general_sets,build_set_from_spec
SETS.update(studio=stage(),violet=stage('violet'))
SETS.update(general_sets())

class Project:
    def __init__(self,engine,path):
        self.engine=engine
        self.data=json.loads(path.read_text(encoding='utf-8-sig'))
        def media(key):
            if not self.data.get(key):return None
            file=path.parent/self.data[key]
            if not file.is_file():raise FileNotFoundError(file)
            return file
        self.audio=media('audio') or media('voice')
        meta=media('captions')
        self.lines=json.loads(meta.read_text('utf-8-sig'))['lines'] if meta else []
        from pyreels.limits import duration
        from pyreels.lipsync import generate_lipsync
        duration(self.data['shots'])
        self.voice=generate_lipsync(media('voice'),fps=60,transcript=self.data.get('transcript')) if media('voice') and self.data.get('lip_sync',True) else None
        from pyreels.scene import Graph
        from pyreels.gltf import Asset
        from pyreels.motion import BVH
        self.visemes=self.voice
        self.assets={}
        self.tracks={}
        self.hdr=None
        self.root=path.parent
        self.graph=Graph.shots(self.data)
        self.shots=[]
        self.samples=[]
        self.sockets={}
        self.duration=0.
        self.custom_sets={k:build_set_from_spec(v) for k,v in (self.data.get('custom_sets') or {}).items()}
        from pyreels.modeling3d import ENVIRONMENT_KITS_3D, build_3d_environment_kit, register_3d_asset
        from pyreels.materials_v2 import PBR_MATERIAL_KINDS, generate_pbr_material
        self.assets3d={}
        for n,shot in enumerate(self.data['shots']):
            length=shot['duration']
            env=shot['set']
            if env in ENVIRONMENT_KITS_3D and env not in self.custom_sets:
                kit=build_3d_environment_kit(env)
                kmesh=f'kit_{env}'
                self.engine.register_mesh(kmesh,kit['mesh'])
                floor_objs,st_style=SETS['studio']
                kit_obj={'mesh':kmesh,'model':np.eye(4,dtype='f4'),'color':(0.76,0.74,0.70),'roughness':0.62,'metallic':0.05}
                self.custom_sets[env]=(list(floor_objs)+[kit_obj],dict(st_style))
            if length<=0 or (env not in SETS and env not in self.custom_sets):raise ValueError(f'Invalid shot {n+1}')
            names=set()
            for item in shot.get('assets',[]):
                if 'asset3d' in item:
                    mname=register_3d_asset(self.engine,str(item['asset3d']))
                    mat_name=str(item.get('material','')).strip().lower()
                    tex_name=None
                    if mat_name in PBR_MATERIAL_KINDS:
                        tex_name=f'pbr_{mat_name}'
                        if tex_name not in self.engine.textures:
                            pbr=generate_pbr_material(mat_name,size=256,seed=int(item.get('seed',42)))
                            self.engine.register_texture_pil(tex_name,pbr['albedo'])
                    self.assets3d[item['uuid']]=(mname,tex_name,mat_name)
                else:
                    self.assets[item['uuid']]=Asset(path.parent/item['src'])
            for a in shot.setdefault('actors',[]):
                if a.get('bvh'):
                    self.tracks[a['uuid']]=BVH(path.parent/a['bvh'],a.get('aliases')).tracks()
                if a['id'] in names:raise ValueError('Duplicate actor ID')
                names.add(a['id'])
                for pin in a.get('pins',{}).values():
                    if isinstance(pin,str) and pin not in shot.get('handles',{}):raise ValueError(f'Unknown handle {pin}')
                for layer in a.get('layers',[]):
                    if layer.get('action') not in ALL_ACTIONS or not 0<=layer['start']<layer['end']<=length:
                        raise ValueError('Invalid layer in shot '+str(n+1))
                    if layer.get('mask','upper') not in ('l','r','head','upper','body','upper_body','lower_body','left_arm','right_arm','full_body'):
                        raise ValueError('Unknown layer mask')
                from pyreels.people import PEOPLE,shape
                if a.get('hair') and not a.get('character') and a['hair'] not in ('crop','swept','curls'):
                    a['character']={'haircut':a['hair']}
                if 'character' in a or a.get('costume') in PEOPLE or isinstance(a.get('costume'),dict) or a.get('costume') in ('athletic','formal','streetwear','survivor'):
                    from pyreels.character import build_character
                    cspec=build_character(a)
                    a['_style']=cspec.costume
                    a['_spec']=cspec
                    if cspec.pack:a.setdefault('pack',True)
                    if cspec.headphones:a.setdefault('headphones',True)
                else:
                    a['_style']=outfit(dict(a,haircut=a['hair']) if 'hair' in a else a)
                if a.get('action','idle') not in ALL_ACTIONS:raise ValueError('Unknown action')
                if a.get('scale',1)<=0:raise ValueError('Scale must be positive')
                if isinstance(a.get('mood'),str):a['mood']=[[0,a['mood']]]
                for _,m in a.get('mood',[]):
                    if m not in MOODS:raise ValueError('Unknown mood '+m)
            self.samples.extend([self.duration+length*u for u in (.28,.72)])
            self.shots.append((self.duration,shot))
            self.duration+=length
        if not self.shots:raise ValueError('No shots')

    def evaluate(self,time):
        start,shot=next((pair for pair in reversed(self.shots) if pair[0]<=time),self.shots[0])
        self.current=start,shot
        t=time-start
        env=shot['set']
        objects,style=self.custom_sets[env] if env in self.custom_sets else SETS[env]
        style=dict(style)
        o=objects.copy()
        if shot.get('hdri') and shot['hdri']!=self.hdr:
            self.engine.environment(self.root/shot['hdri'])
            self.hdr=shot['hdri']
        style['ibl']=float(shot.get('ibl',1)) if shot.get('hdri') else 0.
        if 'lights' in shot:
            lights=shot['lights']
            style.update(pt_pos=[at(k['pos'],t) for k in lights],pt_col=[at(k['color'],t) for k in lights],
                         radii={str(i):k.get('radius',48) for i,k in enumerate(lights)})
        if env=='cell':o+=interiors.dynamic_cell_dig_2050(time,shot.get('hole',0))
        if env=='pipes':o+=interiors.dynamic_pipe_lights_2050(time)
        ev_state=None
        if shot.get('events') or shot.get('props'):
            from pyreels.timeline_events import evaluate_timeline_events
            ev_state=evaluate_timeline_events(shot.get('events'),t,initial_props=shot.get('props'))
        sockets={}
        for i,a in enumerate(shot['actors']):
            from pyreels.animation import apply_acting_preset
            a=apply_acting_preset(a,shot['duration'])
            if a['uuid'] in self.tracks:
                a=dict(a,pose={**self.tracks[a['uuid']],**a.get('pose',{})})
            first=len(o)
            spec=a.get('_spec')
            if spec:
                from pyreels.people import shape
                a=dict(a,scale=a.get('scale',1)*shape(spec).size)
            pos,yaw,scale,p=pose_at(a,t,shot['duration'])
            p['infant_seated']=a.get('infant_seated',True)
            p.update(pack=a.get('pack',False),headphones=a.get('headphones',False))
            # Shared world-space handles can drive both actors independently.
            for side,handle in a.get('pins',{}).items():
                if side not in ('l','r'):raise ValueError('Invalid pinned arm')
                track=shot['handles'][handle] if isinstance(handle,str) else handle
                world=np.asarray(at(track,t),dtype=float)
                from .models3d import mat4_rot_y
                local=mat4_rot_y(-yaw)[:3,:3]@(world-pos)/scale
                p[side+'_goal']=local
            name='actor_'+a['id']
            look=at(a.get('look',[0,0]),t)
            blink=a.get('blinks',[1.11+i*.36+k*3.45 for k in range(int(shot['duration']/3.45)+1)])
            mood_spec=a.get('mood',[[0,MOOD.get(a.get('action'),'neutral')]])
            if isinstance(mood_spec,str):mood_spec=[[0,mood_spec]]
            f=acting(t,mood_spec,look,blink,i*2.35)
            from pyreels.dialogue import drive,speaking
            if a.get('action')=='laugh':f=replace(f,jaw=.6+.29*sin(t*18))
            if a.get('action')=='cry':f=replace(f,blink=.76+.22*cos(t*11))
            if self.voice and speaking(self.data,shot,a,t):
                f=drive(f,self.voice.sample(time,speech_intensity=a.get('speech_intensity',1.)))
            if 'jaw' in a:f=replace(f,jaw=float(at(a['jaw'],t)))
            if spec and hasattr(self.engine,'portrait'):self.engine.portrait(name,f,a['_style'],spec)
            else:self.engine.face(name,f,a['_style'])
            parts,b=actor(pos,yaw,p,time,scale,a['_style'],name,a.get('action')=='hammer',spec)
            if hasattr(self.engine,'morph_face'):
                for part in parts:
                    if part['mesh']=='face8':part['mesh']=self.engine.morph_face(name,f,spec)
            if spec and hasattr(self.engine,'update_mesh'):
                from .portrait14 import eyes
                eyes(self.engine,parts,b,spec,name,f)
                if hasattr(self.engine,'patterns'):
                    from .dynamics14 import dress,hair_motion
                    self.engine.frame_geometry.clear()
                    motion=hair_motion(a,t,shot['duration']) if spec.haircut in ('bob','ponytail','pigtails','bun') else None
                    dress(self.engine,parts,spec,name,motion)
            sockets[a['id']]=b
            o+=parts
            props_for(o,a,p,b,t,shot['duration'],pos,yaw,scale)
            if a.get('prop')=='light':
                hand=b[a.get('arm','r')+'_hand'].copy()
                hand[:3,:3]=np.eye(3)*scale
                props._part(o,hand,(0,0,.04),(.102,.42,.102),(.09,.11,.16),mesh='cyl',metal=.68)
                props._part(o,hand,(0,.214,.04),(.15,.15,.15),(.18,.91,1),mesh='sphere',glow=3.2)
                style.update(pt_pos=list(style['pt_pos']),pt_col=list(style['pt_col']))
                style['pt_pos'][-1]=tuple((hand@[0,.214,.04,1])[:3])
                style['pt_col'][-1]=(.06,.99,1.2)
            if a.get('prop')=='flashlight':
                from pyreels.interaction import build_flashlight_prop
                fl_objs,fl_pos=build_flashlight_prop(b[a.get('arm','r')+'_hand'])
                o.extend(fl_objs)
                style.update(pt_pos=list(style['pt_pos']),pt_col=list(style['pt_col']))
                style['pt_pos'].append(fl_pos)
                style['pt_col'].append((1.45,1.35,1.05))
            world=self.graph.world(a['uuid'])
            for obj in o[first:]:
                obj['model']=world@obj['model']
                if 'anchor' in obj:
                    x,y,z,r=obj['anchor']
                    obj['anchor']=(*(world@[x,y,z,1])[:3],r*np.linalg.norm(world[:3,0]))
                obj['mask']=self.graph.mask(a['uuid'])
            sockets[a['id']]={k:world@v for k,v in b.items()}
        for item in shot.get('assets',[]):
            from .models3d import mat4_translate,mat4_rot_y,mat4_scale
            key=item['uuid']
            root=self.graph.world(key)@mat4_translate(*at(item.get('pos',[0,0,0]),t))
            root=root@mat4_rot_y(np.deg2rad(float(at(item.get('yaw',0),t))))
            root=root@mat4_scale(*np.broadcast_to(at(item.get('scale',1),t),(3,)))
            if 'asset3d' in item:
                mname,tex_name,mat_name=self.assets3d[key]
                col=tuple(float(c) for c in item.get('color',(1.0,1.0,1.0) if tex_name else (0.78,0.72,0.64)))
                rough=float(item.get('roughness',0.28 if mat_name=='brushed_metal' else 0.72))
                metal=float(item.get('metallic',0.85 if mat_name=='brushed_metal' else 0.05))
                obj={'mesh':mname,'model':np.asarray(root,dtype='f4'),'color':col,'roughness':rough,'metallic':metal,'mask':self.graph.mask(key)}
                if tex_name:
                    obj['texture']=tex_name
                o.append(obj)
                continue
            shapes={}
            if item.get('speak') and self.visemes:
                from pyreels.lipsync import VISEMES
                sample=self.visemes.sample(time)
                weights=sample['weights']
                shapes={k:weights.get(k,0.) for k in VISEMES}
                shapes['SS']=weights.get('SZ',0.)
                names={n for m in self.assets[key].doc.get('meshes',[]) for n in m.get('extras',{}).get('targetNames',[])}
                if 'OU' not in names:shapes['OH']+=shapes['OU']+shapes['WQ']
                if 'IH' not in names:shapes['EE']+=shapes['IH']
            shapes.update({k:float(at(v,t)) for k,v in item.get('morph',{}).items()})
            parts=self.assets[key].submit(self.engine,key+str((self.root/item['src']).resolve()),t*item.get('speed',1),root,
                      clip=item.get('clip',0),loop=item.get('loop',True),morph=shapes)
            for obj in parts:obj['mask']=self.graph.mask(key)
            o.extend(parts)
        if shot.get('voxel_actors'):
            from pyreels.engine2d import eval_prop, eval_str_prop
            from pyreels.voxel_char3d import build_voxel_actor_objects
            for vi, va in enumerate(shot['voxel_actors']):
                va_eval = dict(va)
                va_eval['action'] = eval_str_prop(va.get('action'), t, 'idle')
                va_eval['expression'] = eval_str_prop(va.get('expression'), t, 'happy')
                va_eval['yaw'] = eval_prop(va.get('yaw'), t, 0.0)
                va_eval['scale'] = eval_prop(va.get('scale'), t, 1.0)
                vis = eval_str_prop(va.get('viseme'), t, 'sil')
                if vis == 'sil' and self.voice and va.get('speaking'):
                    sample = self.voice.sample(time)
                    vis = str(sample.get('viseme', 'sil'))
                o.extend(build_voxel_actor_objects(self.engine, va_eval, t, viseme=vis, mask_id=200 + vi))
        self.sockets=sockets
        if ev_state is not None:
            o.extend(ev_state.interactions.draw_objects(sockets))
        if shot.get('debug_skeleton'):
            from pyreels.rig import UniversalSkeleton,build_skeleton_debug_objects
            for aid,smap in sockets.items():
                o.extend(build_skeleton_debug_objects(smap,UniversalSkeleton()))
        from pyreels.camera_moves import resolve_shot_camera
        cfg=resolve_shot_camera(shot)
        eye=at(cfg['eye'],t).astype(float)
        target=at(cfg.get('target',[0,0,0]),t).astype(float)
        if 'follow' in cfg:
            b=sockets[cfg['follow']]
            anchor=b[cfg.get('socket','head')][:3,3]
            target+=anchor
            if cfg.get('relative',True):eye+=anchor
        view_root=self.graph.world(cfg['uuid'])
        if 'follow' in cfg:
            # Follow sockets already include the shot transform.
            view_root=np.asarray(cfg.get('matrix',np.eye(4))).reshape(4,4)
        eye=(view_root@np.r_[eye,1])[:3]
        target=(view_root@np.r_[target,1])[:3]
        dist=np.linalg.norm(eye-target)
        if dist<.15:raise ValueError('Camera too close to target')
        c=sc.cam(eye,target,float(at(cfg.get('fov',47),t)),shake=cfg.get('shake',0),t=time)
        style.update(shadow_center=tuple(target),shadow_span=shot.get('span',7.))
        post={'dof_focus':max(.2,dist-.23),'dof_str':1.3,'bloom':.17,'contrast':1.05,'ssao':.65}
        post.update({k:float(at(v,t)) for k,v in shot.get('post',{}).items()})
        return o,c,style,post
