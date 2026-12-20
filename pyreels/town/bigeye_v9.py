"""Shot direction for 005. The old world and extras are shared with director_v7."""
from dataclasses import replace
from math import sin,cos,pi
from pathlib import Path
import numpy as np
from . import scenes_v7 as sc
from . import rig_v7 as old
from . import anim_v7 as anim
from . import interiors_2050 as inside
from .rig_v9 import actor,JOSH,STEEL
from .motion_v8 import keys,ramp,travel,strike
from .face_v8 import acting,MOODS,Voice
from .models3d import mat4_translate as T

ROOT=Path(__file__).resolve().parent

class Ensemble:
    build_armed_guard_2050=staticmethod(old.build_armed_guard_2050)
    build_robocop_2050=staticmethod(old.build_robocop_2050)
    build_drone_2050=staticmethod(old.build_drone_2050)
    def __init__(self,engine):
        self.engine=engine
    def build_human_v7(self,pos,yaw,pose,outfit,face_tex,**kw):
        if outfit=='josh':
            return []  # replaced with the close-up rig below
        # Keep distant actors cheap. Reuse the same head maps per mood & costume.
        color={'inmate_blue':(.90,.74,.59),'inmate_white':(.58,.40,.28),
               'inmate_orange':(.86,.68,.52),'inmate_grey':(.92,.76,.62)}[outfit]
        mood=['neutral','focus','worried','tired'][int(abs(pos[0]*13+pos[2]*7))%4] if pos[1]<4 else 'neutral'
        name=outfit+mood
        self.engine.face(name,MOODS[mood],replace(JOSH,skin=color,freckles=False))
        objs=old.build_human_v7(pos,yaw,pose,outfit,name,**kw)
        for obj in objs:
            if obj['mesh']=='head_round': obj.update(surface=80,roughness=.72)
        return objs

class BigEye:
    duration=54.
    audio=ROOT/'master_audio_v7.wav'
    def __init__(self,engine,lines):
        self.engine=engine
        self.ensemble=Ensemble(engine)
        self.lines=lines
        self.voice=Voice(ROOT/'elevenlabs_vo.mp3',lines)
        self.samples=[.45,2.88,5.6,9.6,14.4,17.87,20.2,23.,24.75,26.7,28.94,31.02,
                      34.92,37.41,40.22,43.23,45.31,46.74,47.96,49.94]

    def evaluate(self,t):
        o,c,style,post=sc.evaluate(t,self.ensemble,impact=24.75)
        p=anim.clip_idle(t)
        p['plant']=True
        mood=[(0,'focus')]
        look=(0,0)
        yaw=0
        blink=()
        talk=tool=False
        focus=None
        if t<1.86 or 2.42<=t<3.70:
            # Open on Josh, cut to the watchtower, then back to the question.
            o=sc.CELL_2050.copy()+inside.dynamic_cell_dig_2050(t,0,False)
            style=dict(sc.STYLE_CELL_2050)
            pos=(.12,0,-1.12)
            wake=ramp(t,.26,1.82)
            p.update(head_yaw=float(keys(t,[(0,-.24),(1.1,-.13),(1.8,.23),(2.5,.29),(3.22,-.22),(3.7,-.12)])),
                     head_pitch=.23-.42*wake,head_roll=-.13+.16*wake,
                     spine_pitch=.14-.09*wake,l_goal=(-.427,2.102-.73*ramp(t,1.22,2.7),.255))
            mood=[(0,'tired'),(1.08,'tired'),(1.73,'worried'),(2.48,'worried'),(2.8,'shock'),(3.34,'worried')]
            look=keys(t,[(0,(0,.4)),(1.05,(.12,.23)),(1.26,(.48,-.57)),(2.6,(.5,-.48)),(2.79,(-.69,-.44)),(3.45,(-.14,-.3))])
            blink=(.16,.97,2.72)
            talk=True
            eye=sc.mix3((-.69,2.28,1.47),(-.37,2.21,.91),wake) if t<2 else (.92,2.52,.99)
            c=sc.cam(eye,(.1,2.17,-.95),44)
            post.update(blink=0,blur=0,bloom=.19)
        elif 16.5<=t<19.50:
            d=(t-16.5)*1.23
            pos=(0,0,-.25+d)
            p=travel(t,d,run=0)
            p.update(head_pitch=-.22-.2*ramp(t,16.87,17.35),head_yaw=.52*sin((t-16.91)*1.59))
            mood=[(16.5,'focus'),(17.34,'worried'),(18.6,'focus')]
            look=(.75*sin((t-16.77)*1.59),-.67)
            blink=(17.15,18.84)
            c=sc.cam((-.46+.84*ramp(t,16.5,19.5),1.55,pos[2]+3.8),(0,1.43,pos[2]),50)
        elif 19.50<=t<24.25:
            pos=(3.3,.0,1.2)
            p=anim.clip_seated_eat(t,focused=True)
            bite=ramp(t,20.28,21.26)*(1-ramp(t,21.74,22.57))
            p.update(hip_y=-.337,head_pitch=.16-.29*ramp(t,22.37,23.4),head_yaw=-.13-.24*ramp(t,22.5,23.2),
                     l_goal=(-.35,1.015,.53),r_goal=(.23-.083*bite,1.02+.587*bite,.602-.156*bite),
                     r_tool=0,r_curl=.94)
            mood=[(19.5,'tired'),(21.15,'neutral'),(22.6,'tired'),(23.15,'focus')]
            look=(-.1-.48*ramp(t,22.6,22.74),.61-.84*ramp(t,22.35,22.6))
            blink=(20.54,21.72,22.54)
            u=ramp(t,19.5,22.41)
            c=sc.cam(sc.mix3((1.45,2.91,6.16),(2.49,2.17,4.04),u),(3.27,1.43,1.36),49) if t<22.46 else sc.cam((2.34,1.73,3.26),(3.29,1.85,1.39),46)
        elif 24.25<=t<29.8:
            pos=(-.36,0,-2.02)
            cycle=((t-24.75)/.75)%1
            p=strike(t,cycle,1.354-(.03+.07*(t-24.25)/5.5))
            p['plant']=True
            tool=True
            look=(.23,.71)
            mood=[(24,'focus'),(27.95,'focus'),(28.48,'smirk')]
            blink=(24.77,26.27,27.78,29.26)
            if t<27.75:
                u=ramp(t,24.25,27.75)
                c=sc.cam(sc.mix3((2.65,2.35,2.28),(1.48,1.98,1.63),u),(-.23,1.67,-1.52),47,shake=.015*max(0,1-cycle*6),t=t)
            else:
                c=sc.cam((-1.38,2.23,.96),(-.22,1.82,-1.55),43)
        elif 29.8<=t<33.85 or 38.2<=t<41.25:
            period,hit=(.72,30.25) if t<34 else (.56,38.45)
            u=((t-hit)/period)%1
            o=[obj for obj in o if not (obj['mesh']=='sphere' and obj.get('emission')==2.6)]
            if u<.29:
                for i in range(7):
                    ang=2*pi*i/7+t*2
                    old._part(o,T(.37,1.45,-2.94),(u*cos(ang),u*sin(ang)-u*u*3,u*1.4),
                              (.028,.033,.032),(.99,.58,.19),glow=1.9)
            p=strike(t,u,1.31)
            a=-p['r_tool']/1.28
            p.update(r_goal=(.44,1.365+.42*a,.51-.25*a),r_tool=-.415-1.05*a,
                     l_goal=(-.39,1.57,.69),plant=True,head_yaw=.26+.76*ramp(t,32.65,33.67))
            yaw=pi
            pos=(.81,0,-1.89)
            tool=True
            c=sc.cam((-1.78,1.94,1.31),(.51,1.41,-2.15),47,shake=.022*max(0,1-u*6),t=t)
        elif 33.85<=t<38.2:
            pos=(.35,0,-2.55)
            gx=-2.9+5.8*ramp(t,33.85,38.2)
            p=anim.clip_panic_freeze(t,gx)
            p.update(plant=True,head_yaw=gx*.115,head_pitch=-.066)
            mood=[(33.85,'worried'),(34.33,'shock'),(36.47,'shock'),(37.04,'worried'),(38.16,'focus')]
            look=(gx*.25,-.15)
            blink=(34.17,37.12)
            if t<36.43:
                c=sc.cam((-1.72,2.51,7.56),(.16,1.56,-.52),55)
            if t>=36.43:
                c=sc.cam((.1+.57*ramp(t,36.43,38.2),2.21,-.48),(.35,2.22,-2.58),44)
        elif 41.25<=t<44.6:
            yaw=pi
            f=ramp(t,41.85,44.50)
            pos=(.35,0,-1.85-2.45*f)
            duck=ramp(t,41.61,42.57)
            p=travel(t,2.45*f,2.45,run=0,stride=.98)
            # Remove the two overhanging corner bricks and the cylindrical light proxy.
            o=[obj for obj in o if not (obj.get('surface')==20 and abs(obj['model'][1,3]-1.74)<.01 and abs(obj['model'][2,3]+3.2)<.01)
               and obj.get('alpha')!=.085]
            p.update(spine_pitch=.12+1.04*duck,hip_y=-.39*duck,head_pitch=-.38*duck,
                     l_sh_x=-.79,l_elbow=.75,r_sh_x=-.96,r_elbow=.72)
            for k in ('l_foot','r_foot'):
                x,y,z=p[k]
                passage=ramp(f,.26,.43)*(1-ramp(f,.66,.88))
                p[k]=(x,y+.33*passage,z)
            c=sc.cam((-1.05,1.76,1.92),(.35,1.22,-3.26),46)
        elif t>=44.6:
            yaw=pi
            # The root travels 9.24 units. Hermite brake ends at a double plant.
            d=min(1,(t-44.60)/4.12)
            k=.76
            dist=9.24*(d-max(0,d-k)**2/(2*(1-k)))/((1+k)/2)
            pos=(0,.04,4.4-dist)
            p=travel(t,dist,9.24)
            p.update(head_yaw=p['head_yaw']+.32*sin(3.6*(t-48.64))*ramp(t,48.3,48.84)*(1-ramp(t,49.04,49.72)),
                     head_pitch=p['head_pitch']-.062*ramp(t,48.65,49.5))
            z=pos[2]
            if t<46.16:
                c=sc.cam((.27,1.04,z-4.48+.51*ramp(t,44.6,46.16)),(0,1.46,z),49)
            elif t<47.42:
                c=sc.cam((1.78,1.18,z-3.13),(0,1.4,z),51)
            elif t<48.88:
                c=sc.cam((.41,2.12,z-2.82),(0,1.92,z),48)
            elif t<50.93:
                u=ramp(t,48.88,50.93)
                c=sc.cam((.56-.47*u,2.13,z-2.56+.45*u),(0,2.24,z),43)
            else:
                c=sc.cam((0,1.5,z-4.88-1.3*ramp(t,50.93,54)),(0,1.44,z),47)
            talk=48.87<t<50.94
            blink=(45.55,47.85,48.95,50.78)
            look=(.59*sin(4*(t-48.46))*(1-ramp(t,48.98,49.53)),-.05)
            mood=[(44.6,'exert'),(47.42,'exert'),(48.54,'worried'),(49.23,'focus'),(50.37,'smirk')]
        else:
            return o,c,style,post
        face=acting(t,mood,look,blink)
        if talk: face=self.voice.apply(face,t)
        if 19.50<=t<24.25: face=replace(face,jaw=.39*bite)
        self.engine.face('lead',face,JOSH)
        parts,b=actor(pos,yaw,p,t,hammer=tool)
        o+=parts
        if 19.50<=t<24.25:
            spoon=b['r_hand']
            old._part(o,spoon,(-.057,0,.041),(.286,.024,.034),STEEL,metal=.78)
            old._part(o,spoon,(-.218,.006,.041),(.127,.033,.082),STEEL,mesh='sphere',metal=.8)
        h=b['head'][:3,3]
        dist=np.linalg.norm(h-c['eye'])
        style.update(shadow_center=tuple(h),shadow_span=5.8,pt_pos=list(style['pt_pos']),pt_col=list(style['pt_col']))
        style['pt_pos'][-1]=tuple(h+np.array((-.95,.72,1.52*cos(yaw))))
        style['pt_col'][-1]=(.54,.35,.23)
        post.update(dof_focus=dist-.25,dof_str=1.62 if dist<3.3 else .91,bloom=min(post['bloom'],.22),
                    ssao=.61,contrast=1.045)
        return o,c,style,post
