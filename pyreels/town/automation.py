"""Local direction tools. Expanded Turkish rule-based planner + schema-constrained LLM output."""
import argparse, json, subprocess, os, sys
from pathlib import Path
from .timeline import Project, ACTIONS, SETS
from .timeline_v8 import at
from pyreels.motion import capture
import numpy as np

_TR_MAP = str.maketrans('ığşöçü', 'igsocu')

TURKISH_ACTION_RULES = [
    ('sevinsin', 'celebrate'), ('kutlasin', 'celebrate'), ('ziplasin', 'jump'),
    ('dans etsin', 'dance'), ('el sallasin', 'wave'), ('dusunsun', 'think'),
    ('uzulsun', 'cry'), ('aglasin', 'cry'), ('kossun', 'run'), ('depar', 'dash'),
    ('panik', 'panic'), ('korksun', 'flinch'), ('gulsun', 'laugh'),
    ('omuz silksin', 'shrug'), ('yorulsun', 'exhausted'), ('titresin', 'shiver'),
    ('bas don', 'dizzy'), ('egilsin', 'bow'), ('alkislasin', 'clap'),
    ('selam', 'salute'), ('telefon', 'phone'), ('ara', 'call'),
    ('dinlesin', 'listen'), ('sunum', 'present'), ('anlatsin', 'present'),
    ('kapiyi cal', 'knock'), ('yumruk', 'jab'), ('kacinsin', 'dodge'),
    ('gizlice', 'sneak'), ('topal', 'limp'), ('geri cekil', 'retreat'),
    ('squat', 'squat'), ('agirlik', 'bicep_curl'), ('basket', 'dribble'),
]

TURKISH_MOOD_RULES = [
    ('sok', 'shock'), ('sasir', 'shock'), ('kork', 'shock'),
    ('uzgun', 'worried'), ('endise', 'worried'), ('agla', 'worried'),
    ('odak', 'focus'), ('ciddi', 'focus'), ('kararli', 'focus'),
    ('mutlu', 'happy'), ('sevin', 'happy'), ('gul', 'happy'),
    ('kibir', 'smirk'), ('havali', 'smirk'), ('ozguven', 'smirk'),
    ('yorgun', 'tired'), ('bitkin', 'tired'), ('zorlan', 'exert'),
]

TURKISH_SET_RULES = [
    ('hucre', 'cell'), ('hapishane', 'pano'), ('panoptikon', 'pano'),
    ('bahce', 'yard'), ('avlu', 'yard'), ('yemekhane', 'cafe'),
    ('atolye', 'shop'), ('boru', 'pipes'), ('sokak', 'ext'),
    ('mor', 'violet'), ('studyo', 'studio'),
]

ALLOWED_PLAN_FIELDS = {'text', 'action', 'set', 'seconds', 'mood', 'camera'}


def _norm_tr(text: str) -> str:
    return text.replace('İ', 'i').replace('I', 'i').lower().translate(_TR_MAP)


def edit(shot, text):
    words = _norm_tr(text)
    for phrase, action in TURKISH_ACTION_RULES:
        if phrase in words and action in ACTIONS:
            a = shot['actors'][0]
            a['action'] = action
            a.pop('controller', None)
            if action in ('run', 'dash') and 'follow' not in shot['camera']:
                a['distance'] = 1.3
            break
    for phrase, mood in TURKISH_MOOD_RULES:
        if phrase in words:
            shot['actors'][0]['mood'] = [[0, mood]]
            break
    for phrase, sname in TURKISH_SET_RULES:
        if phrase in words and sname in SETS:
            shot['set'] = sname
            break
    if 'tepeden' in words:
        shot['camera']['eye'] = [0.0, 5.8, 1.1]
        shot['camera']['target'] = [0.0, 1.0, 0.0]
        shot['camera']['move'] = 'top-down'
    elif 'yakin' in words:
        shot['camera']['eye'] = [0.0, 1.95, 2.25]
        shot['camera']['target'] = [0.0, 1.82, 0.0]
        shot['camera']['move'] = 'close-up'
    elif 'yaklas' in words or 'uzaklas' in words:
        c = shot['camera']
        eye, target = at(c['eye'], 0), at(c.get('target', [0, 0, 0]), 0)
        factor = .78 if 'yaklas' in words else 1.25
        end = shot['duration'] * (1 if 'yavas' in words else .53)
        c['eye'] = dict(mode='bezier', keys=[[0, eye.tolist(), [.3, .03, .7, .96]], [end, (target + (eye - target) * factor).tolist()]])
    return shot


def constrain_plan_output(beats):
    """Schema-constrained filter for LLM or rule-generated beat lists: allowlisted keys & values only."""
    if not isinstance(beats, list) or not 1 <= len(beats) <= 128:
        raise ValueError('Invalid scene count (expected 1..128 beats)')
    cleaned = []
    for idx, b in enumerate(beats):
        if not isinstance(b, dict):
            raise ValueError(f'Beat {idx} must be an object')
        extra = set(b.keys()) - ALLOWED_PLAN_FIELDS
        if extra:
            raise ValueError(f'Disallowed fields in beat {idx}: {sorted(extra)}')
        action = b.get('action', 'idle')
        sname = b.get('set', 'studio')
        seconds = float(b.get('seconds', 3.0))
        if action not in ACTIONS:
            raise ValueError(f'Invalid action {action!r} in beat {idx}')
        if sname not in SETS:
            raise ValueError(f'Invalid set {sname!r} in beat {idx}')
        if not 0.2 <= seconds <= 300.0:
            raise ValueError(f'Invalid duration {seconds} in beat {idx}')
        cleaned.append({
            'text': str(b.get('text', '')),
            'action': action,
            'set': sname,
            'seconds': seconds,
        })
    return cleaned


def plan(script, model=None):
    if model:
        prompt = ('Convert script into one JSON array, no markdown. Each row must have keys text, action, set and seconds. '
                  'Only use actions ' + str(sorted(ACTIONS)) + ' and sets ' + str(sorted(SETS)) + '. Script:\n' + script)
        raw = subprocess.check_output(['llama-cli', '-m', str(Path(model).resolve()), '-p', prompt,
            '--no-display-prompt', '--simple-io', '-n', '1800', '--temp', '0'], text=True, encoding='utf8', timeout=300)
        beats = json.loads(raw[raw.index('['):raw.rindex(']') + 1])
    else:
        beats = [dict(text=s, action='idle', set='studio', seconds=3) for s in script.splitlines() if s.strip()]
    beats = constrain_plan_output(beats)
    shots = []
    for b in beats:
        # Reconstruct only permitted shot fields, never arbitrary paths from a generated plan.
        s = dict(set=b['set'], duration=float(b['seconds']), note=b['text'], subtitle=b['text'],
                 actors=[dict(id='josh', action=b['action'])], camera=dict(eye=[.4, 1.55, 4.6], target=[0, 1.24, 0], fov=49))
        shots.append(edit(s, b['text']))
    return {'schema_version': '1.1', 'shots': shots}


def speak(script, out):
    if os.name != 'nt':
        alt = "Use 'say -o out.aiff' + ffmpeg on macOS, 'espeak-ng -w out.wav' on Linux, or pass pre-generated audio in project JSON."
        raise RuntimeError(f"Windows SAPI TTS is unavailable on {sys.platform}. Alternative: {alt}")
    code = """$ErrorActionPreference='Stop'
    $s=New-Object -ComObject SAPI.SpVoice
    $f=New-Object -ComObject SAPI.SpFileStream
    $f.Open($env:PYREELS_WAV,3,$false)
    try {$s.AudioOutputStream=$f; [void]$s.Speak($env:PYREELS_SCRIPT,16)}
    finally {$f.Close()}"""
    subprocess.run(['powershell.exe', '-NonInteractive', '-NoProfile', '-Command', code],
        env={**os.environ, 'PYREELS_WAV': str(out.resolve()), 'PYREELS_SCRIPT': script}, check=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('task', choices=['plan', 'mocap', 'speak'])
    p.add_argument('input', type=Path); p.add_argument('output', type=Path); p.add_argument('--model', type=Path)
    a = p.parse_args()
    if a.task == 'mocap':
        if not a.model: p.error('Local .task file required')
        obj = capture(a.input, a.model)
    else:
        src = a.input.read_text('utf-8-sig')
        if a.task == 'speak':
            speak(src, a.output)
            raise SystemExit
        obj = plan(src, a.model)
    a.output.write_text(json.dumps(obj, indent=2, ensure_ascii=False), 'utf8')
    if a.task == 'plan':
        scene = Project(None, a.output)
        print(len(scene.shots), 'shots', scene.duration, 's')
