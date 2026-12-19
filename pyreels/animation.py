"""Seekable cubic curves, transition rules and blend weights."""
from bisect import bisect_right
from functools import lru_cache
from math import atan,cos,sin
import numpy as np
from scipy.interpolate import PchipInterpolator

@lru_cache(512)
def _spline(times,values):
    return PchipInterpolator(times,values,axis=0)

def sample(spec,t):
    if not isinstance(spec,dict):
        if not isinstance(spec,list) or not spec or not isinstance(spec[0],list):return np.asarray(spec)
        spec=dict(keys=spec,mode='smooth')
    rows=spec['keys']
    times=tuple(row[0] for row in rows)
    if not times or any(b<=a for a,b in zip(times,times[1:])):raise ValueError('Keys must be strictly increasing')
    if t<=times[0]:return np.asarray(rows[0][1])
    if t>=times[-1]:return np.asarray(rows[-1][1])
    j=bisect_right(times,t)
    a,b=rows[j-1:j+1]
    x,y=np.asarray(a[1]),np.asarray(b[1])
    u=(t-a[0])/(b[0]-a[0])
    mode=spec.get('mode','bezier')
    if mode=='step':return x
    if mode=='linear':return x*(1-u)+y*u
    if mode=='smooth':
        u=u*u*(3-2*u)
        return x*(1-u)+y*u
    if mode=='spline':
        return _spline(times,tuple(tuple(k[1]) if isinstance(k[1],list) else k[1] for k in rows))(t)
    if mode!='bezier':raise ValueError('Unsupported curve '+mode)
    # Each outgoing segment stores two normalized control points.
    ax,ay,bx,by=a[2] if len(a)>2 else (.33,0,.67,1)
    if not 0<=ax<=bx<=1:raise ValueError('Bezier time handles cross')
    def cubic(q,c,d):return 3*q*(1-q)**2*c+3*q*q*(1-q)*d+q**3
    lo,hi=0.,1.
    for _ in range(24):
        z=(lo+hi)*.5
        if cubic(z,ax,bx)<u:lo=z
        else:hi=z
    w=cubic((lo+hi)*.5,ay,by)
    return x*(1-w)+y*w

def weights(tree,t):
    """Linear 1D blend tree or stateless replay of ordered parameter events."""
    value=float(sample(tree.get('value',0.),t))
    if 'points' in tree:
        pts=sorted(tree['points'])
        if value<=pts[0][0]:return [(pts[0][1],1.)]
        for (a,left),(b,right) in zip(pts,pts[1:]):
            if value<=b:
                u=(value-a)/(b-a)
                return [(left,1-u),(right,u)]
        return [(pts[-1][1],1.)]
    state=tree['initial']
    current={state:1.}
    begin,fade=0.,0.
    def get(at):
        u=1. if not fade else min(1.,max(0.,(at-begin)/fade))
        u=u*u*(3-2*u)
        dist={name:v*(1-u) for name,v in current.items()}
        dist[state]=dist.get(state,0.)+u
        return {k:v for k,v in dist.items() if v>1e-7}
    params={}
    for time,changes in sorted(tree['events'],key=lambda x:x[0]):
        if time>t:break
        params.update(changes)
        for rule in tree['rules']:
            if rule.get('from','*') not in ('*',state):continue
            key,op,ref=rule['when']
            if key not in params:continue
            import operator
            if {'>':operator.gt,'>=':operator.ge,'<':operator.lt,'<=':operator.le,'==':operator.eq}[op](params[key],ref):
                if state!=rule['to']:
                    current=get(time)
                    state,begin,fade=rule['to'],time,max(0.,rule.get('fade',.25))
                break
    return list(get(t).items())

def ground(p,origin,yaw,scale,field):
    """Fit ankle height and sole pitch/roll on a sampled world heightfield."""
    c,s=cos(yaw),sin(yaw)
    for sign,side in ((-1,'l'),(1,'r')):
        if side+'_foot' not in p and not p.get('plant'):continue
        x,y,z=p.get(side+'_foot',(sign*.182,.14,0.))
        def h(dx,dz):
            return (field(origin[0]+scale*((x+dx)*c+(z+dz)*s),origin[2]+scale*((z+dz)*c-(x+dx)*s))-origin[1])/scale
        p[side+'_foot']=(x,y+h(0,0),z)
        p[side+'_pitch']=p.get(side+'_pitch',0)-atan((h(0,.1)-h(0,-.1))/.2)
        p[side+'_roll']=atan((h(.1,0)-h(-.1,0))/.2)
    return p


ACTING_PRESETS = {
    'shock_to_focus': {
        'initial': 'panic',
        'transitions': [{'at': 0.45, 'to': 'think', 'fade': 0.35}],
        'mood': [[0.0, 'shock'], [0.45, 'focus']],
    },
    'underdog_comeback': {
        'initial': 'exhausted',
        'transitions': [{'at': 0.45, 'to': 'celebrate', 'fade': 0.4}],
        'mood': [[0.0, 'tired'], [0.45, 'smirk']],
    },
    'storyteller': {
        'initial': 'present',
        'transitions': [{'at': 0.5, 'to': 'think', 'fade': 0.3}, {'at': 0.8, 'to': 'celebrate', 'fade': 0.25}],
        'mood': [[0.0, 'focus'], [0.8, 'happy']],
    },
    'alert_escape': {
        'initial': 'sneak',
        'transitions': [{'at': 0.5, 'to': 'dash', 'fade': 0.2}],
        'mood': [[0.0, 'worried'], [0.5, 'exert']],
    },
    'dialogue_react': {
        'initial': 'listen',
        'transitions': [{'at': 0.55, 'to': 'shrug', 'fade': 0.25}],
        'mood': [[0.0, 'neutral'], [0.55, 'smirk']],
    },
}


def make_state_machine(initial, transitions, duration=1.0):
    """Build a generalized stateless controller dict compatible with weights()."""
    events = []
    rules = []
    for idx, tr in enumerate(transitions):
        at_raw = float(tr.get('at', 0.5))
        t_ev = at_raw * duration if tr.get('normalized', False) else at_raw
        key = f'stage_{idx}'
        events.append([round(t_ev, 4), {key: 1}])
        rules.append({
            'from': tr.get('from', '*'),
            'when': [key, '==', 1],
            'to': tr['to'],
            'fade': float(tr.get('fade', 0.25)),
        })
    return {'initial': initial, 'events': events, 'rules': rules}


def apply_acting_preset(actor_spec, duration):
    """Expand actor 'preset' or 'transitions' into controller + mood tracks if not overridden."""
    out = dict(actor_spec)
    preset_name = out.get('preset')
    if preset_name and preset_name in ACTING_PRESETS:
        pre = ACTING_PRESETS[preset_name]
        if 'controller' not in out:
            trs = [dict(tr, normalized=True) for tr in pre['transitions']]
            out['controller'] = make_state_machine(pre['initial'], trs, duration=duration)
        if 'mood' not in out:
            out['mood'] = [[round(u * duration, 4), m] for u, m in pre['mood']]
    elif 'transitions' in out and 'controller' not in out:
        initial = out.get('action', 'idle')
        out['controller'] = make_state_machine(initial, out['transitions'], duration=duration)
    return out
