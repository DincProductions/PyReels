"""Generate the 120 BPM demo and its original synth loop with no external samples."""
import json
from pathlib import Path
from math import pi
import numpy as np
from scipy.io.wavfile import write

ROOT=Path(__file__).resolve().parent
shots=[]
def add(title,action,env='studio',duration=2.,eye=(.26,1.6,4.8),target=(0,1.39,0),fov=49,follow=None,others=None,**cfg):
    cam=dict(eye=eye,target=target,fov=fov)
    if follow:cam.update(follow='josh',socket=follow)
    a=dict(id='josh',action=action,**cfg)
    shots.append(dict(index=f'{len(shots)+1:02}',title=title,set=env,duration=duration,camera=cam,
                      actors=[a]+(others or []),post=dict(dof_str=1.12,bloom=.148)))
    return shots[-1]

def build():
    shots.clear()
    add('CHARACTER STUDY','think',eye=[[0,[-1.52,1.92,2.46]],[2,[.65,2.21,2.44]]],target=[0,2.,0],fov=46,
        pack=True,look=[[0,[-.48,-.45]],[.65,[-.31,-.42]],[.8,[.29,.02]],[1.72,[.25,.04]]],
        blinks=[.74],mood=[[0,'worried'],[.85,'focus'],[1.58,'smirk']])
    add('FULL SPRINT','dash','pipes',eye=[[0,[.35,.21,-4.57]],[2,[1.57,.63,-4.24]]],target=[0,.43,0],
        follow='hip',yaw=180,pack=True,pos=[0,.04,3],distance=6.72)
    add('STEALTH','sneak','yard',eye=[[0,[2.66,1.17,3.48]],[2,[1.44,.69,3.79]]],target=[0,.31,.18],
        follow='hip',pos=[0,0,5.4],distance=1.92,pack=True,look=[[0,[-.55,-.22]],[1,[.54,.14]]])
    add('STARTLE','flinch','cell',eye=[[0,[.77,1.92,2.45]],[.54,[.28,1.92,2.17]],[2,[.45,2.12,1.61]]],
        target=[0,1.88,-.9],pos=[0,0,-.9],blinks=[.54],mood=[[0,'neutral'],[.28,'neutral'],[.48,'shock'],[1.5,'worried']])
    add('JAB COMBO','jab','violet',cycles=2,eye=[[0,[-1.48,1.58,3.86]],[2,[1.22,1.65,4.37]]],target=[0,1.30,.09],fov=53)
    add('REBOUND','dribble',cycles=3,eye=[[0,[2.32,1.14,3.64]],[2,[.23,1.41,4.67]]],target=[.09,1.29,.19],yaw=-9)
    add('CATCH','toss',eye=[[0,[-4.97,1.55,1.34]],[2,[-4.63,1.75,1.93]]],target=[0,1.55,.39],mood=[[0,'focus'],[1.53,'smirk']])
    add('CARRY','heavy_walk','shop',pos=[0,0,1.17],distance=1.57,follow='hip',eye=[1.87,.99,4.25],target=[0,.40,.19],fov=48)
    add('REACTION','phone','violet',costume='night',eye=[[0,[1.49,2.06,2.17]],[2,[.41,1.91,2.38]]],
        target=[0,1.94,.17],mood=[[0,'neutral'],[.82,'neutral'],[1.1,'shock'],[1.88,'happy']],
        pose={'head_pitch':[[0,.435],[.9,.426],[1.24,.036]]},look=[[0,[0,.42]],[.86,[0,.44]],[1.3,[0,-.15]]])
    add('LAYERED MOTION','walk',distance=1.93,eye=[.48,.8,4.34],target=[0,.39,0],follow='hip',mood=[[0,'happy']],
        layers=[dict(action='wave',mask='r',start=.12,end=1.9,fade=.37)],pack=True)
    hand=add('SHARED TARGET','handshake','violet',pos=[-.641,0,.32],yaw=90,pose={'head_yaw':-.30},pins={'r':'leftGrip'},
        eye=[[0,[-.17,1.65,5.47]],[2,[.08,1.8,4.94]]],target=[0,1.26,0],fov=51,mood=[[0,'happy']],
        others=[dict(id='nova',costume='night',pos=[.641,0,-.32],yaw=-90,pose={'head_yaw':.27},action='handshake',
            pins={'r':'rightGrip'},mood=[[0,'smirk']])])
    hand['handles']={name:[[t,[x,y,z]] for t,y in [(0,1.32),(.48,1.51),(.87,1.39),(1.33,1.52),(2,1.35)]]
                     for name,x,z in [('leftGrip',-.075,-.044),('rightGrip',.075,.044)]}
    add('GROOVE','dance','violet',cycles=2,headphones=True,eye=[[0,[-.71,1.38,4.9]],[2,[.64,1.44,4.96]]],
        target=[0,1.28,0],fov=52,colors=dict(shirt='#633ED3',trim='#392484',edge='#FFBE39'))
    add('LIFT OFF','celebrate',eye=[[0,[.86,1.51,5.47]],[.84,[.04,1.56,5.45]],[2,[-.58,1.63,5.26]]],
        target=[0,1.42,0],fov=53,mood=[[0,'focus'],[.69,'happy'],[1.8,'smirk']])
    (ROOT/'showcase.json').write_text(json.dumps(dict(audio='motion_score.wav',shots=shots),indent=2),encoding='utf8')
    score(2*len(shots))

def score(length):
    sr=44100
    rng=np.random.default_rng(937)
    mix=np.zeros((int(length*sr),2))
    def add(t,v,pan=0):
        i=round(t*sr)
        k=min(len(v),len(mix)-i)
        if k>0:mix[i:i+k]+=v[:k,None]*np.sqrt([.5-.45*pan,.5+.45*pan])
    def axis(sec):return np.arange(round(sr*sec))/sr
    for i in range(2*length):
        pos=i/2
        a=axis(.45)
        if i%4!=3 or i%8==7:
            add(pos,.57*np.sin(2*pi*(49*a+2.86*(1-np.exp(-37*a))))*np.exp(-10*a))
        if i%2:
            noise=rng.normal(size=len(a))
            add(pos,.129*(noise-np.roll(noise,1))*np.exp(-23*a)+.16*np.sin(a*1192)*np.exp(-29*a))
        for k in (0,.25,.375):
            h=axis(.091)
            add(pos+k,.049*np.diff(rng.normal(size=len(h)+1))*np.exp(-55*h),.35*sinus(i+k*5))
        root=[38,34,41,36][i//4%4]
        f=440*2**((root-69)/12)
        if i%4!=3:
            add(pos,.36*np.tanh(1.45*np.sin(2*pi*f*a))*np.minimum(a*72,1)*np.exp(-6.3*a))
        for j in (0,1):
            z=axis(.72)
            note=[12,19,22,26,24,19,15,22][(2*i+j)%8]
            freq=f*2**(note/12)
            sound=.123*np.sin(2*pi*freq*z+1.38*np.sin(4*pi*freq*z)*np.exp(-8*z))*np.exp(-7*z)*np.minimum(z*260,1)
            add(pos+j*.25,sound,(-1)**j*.39)
            add(pos+j*.25+.375,sound*.26,(-1)**(j+1)*.61)
        if i%4==3:
            h=axis(.48)
            add(pos,.027*np.convolve(rng.normal(size=len(h)),np.ones(11)/4,'same')*(h/.48)**2)
    mix[-sr//2:]*=np.linspace(1,0,sr//2)[:,None]
    write(ROOT/'motion_score.wav',sr,(np.tanh(mix*1.26)*29700).astype('<i2'))

sinus=np.sin
if __name__=='__main__':build()
