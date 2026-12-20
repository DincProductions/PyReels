"""Regenerate the editable motion library, or a contact sheet from the shipped project."""
from pathlib import Path
from PIL import Image,ImageDraw
from .performance import GROUPS
import json,sys
ROOT=Path(__file__).resolve().parent

def generate():
    shots=[]
    for category,names in GROUPS.items():
        for i,name in enumerate(names.split()):
            player=dict(id='josh',action=name,yaw=-12,pack=name in ('sneak','dash','retreat'),
                        headphones=name in ('dance','listen','stretch'))
            camera=dict(eye=[.19,1.73,4.35],target=[0,1.44,0],fov=48)
            if name in ('walk','run','sneak','dash','retreat','limp','heavy_walk','sidestep'):
                camera.update(follow='josh',socket='hip',eye=[1.18,.69,4.17],target=[0,.51,0])
            if name in ('stretch','dance','sidestep','jumping_jack','jump','dizzy','dodge','shrug','present','celebrate','wave'): 
                camera.update(fov=57)
            if name=='toss':camera.update(eye=[0,1.48,5.1],target=[0,1.65,0])
            if name in ('squat','lunge','crouch','exhausted'):camera.update(eye=[2.05,1.45,4.36],target=[0,1.27,.34],fov=51)
            if name=='dodge':camera.update(fov=63)
            if name=='sit':player['seat']=True
            if name=='jump':player['height']=.53
            shots.append(dict(set='studio',duration=2,actors=[player],camera=camera))
    (ROOT/'motion_lab.json').write_text(json.dumps({'shots':shots},indent=2),encoding='utf8')

def sheet(path,width=180):
    from . import director as d
    from .timeline import Project
    height=round(width*16/9)
    e=d.old.setup_engine(width,height,d.TownRenderer)
    p=Project(e,ROOT/'motion_lab.json')
    output=Image.new('RGB',(width*7,7*height))
    draw=ImageDraw.Draw(output)
    for n,(t,shot) in enumerate(p.shots):
        name=shot['actors'][0]['action']
        q={'flinch':.29,'jab':.29,'dodge':.24,'dance':.21,'dribble':.41,'clap':.04,
           'jumping_jack':.48,'high_five':.5,'stretch':.25,'celebrate':.48,'sidestep':.38}.get(name,.47)
        time=t+q*shot['duration']
        rgb=e.render_frame(*p.evaluate(time),time_s=time)
        x=n%7*width
        y=n//7*height
        output.paste(Image.fromarray(rgb),(x,y))
        draw.rectangle((x,y+height-25,x+width,y+height),fill='#08141D')
        draw.text((x+8,y+height-24),name,font=d.font(14),fill='#8EF5D9')
    output.save(path,quality=93)
if __name__=='__main__':
    if '--make' in sys.argv:generate()
    else:sheet(ROOT/'motion_sheet.jpg')
