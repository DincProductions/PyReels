import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import cv2
from pyreels.nle import export,waveform
from pyreels.town.director import ROOT

DEMO_DIR = (ROOT / "../../assets-demo").resolve()
HAS_DEMO_MEDIA = all((DEMO_DIR / f).is_file() for f in ("demo.mp4", "proxy.mp4", "motion_score.wav"))

class Cutting(unittest.TestCase):
    @unittest.skipUnless(HAS_DEMO_MEDIA, "assets-demo media not present in lite package")
    def test_export_and_proxy(self):
        with TemporaryDirectory() as d:
            folder=Path(d)
            (folder/'test.cube').write_text('LUT_3D_SIZE 2\n'+'\n'.join(f'{x} {y} {z}' for z in (0,1) for y in (0,1) for x in (0,1)))
            spec=json.loads((ROOT/'edit.json').read_text())
            spec['size']=[180,320]
            spec['fx']['look']={'op':'lut','path':'test.cube'}
            spec['clips'][0]['fx']='look'
            for clip in spec['clips']:
                clip['at']=min(clip.get('at',0),.3)
                clip['duration']=.5
                for key in ('src','proxy'):
                    if key in clip:clip[key]=str(ROOT/clip[key])
            path=folder/'test.json'
            path.write_text(json.dumps(spec),'utf8')
            for low in (True,False):
                out=folder/'render.mp4'
                export(path,out,low)
                video=cv2.VideoCapture(str(out))
                try:
                    self.assertEqual(int(video.get(cv2.CAP_PROP_FRAME_WIDTH)),360 if low else 180)
                    self.assertEqual(int(video.get(cv2.CAP_PROP_FRAME_COUNT)),24)
                    self.assertGreater(video.read()[1].std(),10)
                finally:video.release()
                self.assertTrue(any(lo<0<hi for lo,hi in waveform(out,20)))