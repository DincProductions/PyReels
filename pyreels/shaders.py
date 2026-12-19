"""Explicit shader assembly, no source rewriting or evaluation."""
from pathlib import Path
from dataclasses import dataclass,asdict
@dataclass(frozen=True)
class Material:
    color:tuple=(1.,1.,1.)
    roughness:float=.55
    metallic:float=0.
    emission:float=0.
    surface:int=0
    texture:str|None=None
    def draw(self,mesh,model,**extras):
        return dict(asdict(self),mesh=mesh,model=model,**extras)

class ShaderLibrary:
    def __init__(self,overrides=None):
        self.modules={p.stem:p.read_text('utf8') for p in Path(__file__).with_name('glsl').glob('*.glsl')}
        self.modules.update(overrides or {})
        self.pipelines={'main_shader':('inputs','brdf','shadow','surface','materials','lighting','finish','style','atmosphere'),
                        'post_shader':('post_inputs','lens','grade')}
    def __call__(self,key):
        names=self.pipelines.get(key,(key,))
        return '\n'.join(self.modules[name] for name in names)
