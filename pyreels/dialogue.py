"""Automatic isolated voice -> speaking actor. All times in seconds."""
from dataclasses import replace
from pathlib import Path
import json,math,hashlib,shutil
from .lipsync import generate_lipsync
from .limits import MAX_SECONDS
from .people import PEOPLE,shape

def speaking(project,shot,a,t):
    # A local time range always takes priority for hand-authored turns.
    if 'speech' in a:return any(lo<=t<hi for lo,hi in a['speech'])
    if 'speak' in a:return bool(a['speak'])
    target=shot.get('speaker',project.get('speaker'))
    if target is not None:return target==a['id']
    if any('speech' in other or 'speak' in other for other in shot.get('actors',[])):return False
    if any(item.get('speak') for item in shot.get('assets',[])):return False
    return bool(shot.get('actors')) and shot['actors'][0]['id']==a['id']

def drive(face,sample):
    ch=sample['channels']
    energy=min(1.,max(0.,(sample['intensity']-.035)*2.7))**.56
    aperture=energy*min(1.,ch['jaw_open']*1.15+.16*sample['intensity'])
    closure=1-sample['weights'].get('MBP',0.)
    return replace(face,jaw=aperture*closure,
        roundness=min(1.,energy*(ch['lip_round']+.23*ch['lip_pucker']+.14*ch['lip_funnel'])),
        smile=max(-1.,min(1.,face.smile*(1-.43*energy)+.56*energy*ch['smile'])))

def audio_copy(path,folder):
    path=Path(path).resolve()
    if path.suffix.lower() not in ('.wav','.mp3','.ogg','.m4a','.flac','.aac'):
        raise ValueError('Choose an MP3, WAV, OGG, M4A, FLAC or AAC file')
    with path.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()[:16]
    out=folder/('voice_'+digest+path.suffix.lower())
    if not out.exists():shutil.copyfile(path,out)
    return out.name

def voice_project(path,out,model='woman',transcript=None):
    from .character import build_character
    from .schema import validate_project
    if model not in PEOPLE:raise ValueError('Unknown human preset')
    track=generate_lipsync(path,fps=30,transcript=transcript)
    if not 0<track.duration_s<=MAX_SECONDS:raise ValueError('Choose a voice recording up to 300 seconds.')
    out=Path(out).resolve()
    if out.suffix.lower()!='.json':raise ValueError('Choose a .json output')
    out.parent.mkdir(parents=True,exist_ok=True)
    spec=build_character({'character':{'preset':model}})
    form=shape(spec)
    k=float(form.size*form.head)
    seconds=math.ceil(track.duration_s*30)/30
    # Camera follows the head rather than assuming adult eye height.
    shot={'set':'studio','duration':seconds,'actors':[dict(id='lead',character={'preset':model},
          action='idle',mood='happy',look=[0,0])],
          'camera':dict(follow='lead',socket='head',eye=[.15*k,.09*k,2.35*k],target=[0,-.18*k,0],fov=49)}
    doc=dict(schema_version='1.1',mode='3d',width=1080,height=1920,fps=30,branding=False,
             voice=audio_copy(path,out.parent),speaker='lead',shots=[shot])
    if transcript:doc['transcript']=transcript
    report=validate_project(doc,out.parent)
    if not report['valid']:raise ValueError(str(report['errors']))
    out.write_text(json.dumps(doc,indent=2,ensure_ascii=False),'utf8')
    return dict(project=str(out),duration=seconds,speaker='lead',model=model,analysis=track.mode,
                warnings=report['warnings'])