import os
from PIL import ImageFont
FONT_DIR=os.path.join(os.path.dirname(__file__),'fonts')
def load_font(size):
    for name in ("Oswald_700Bold.ttf", "arialbd.ttf"):
        p = os.path.join(FONT_DIR, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    for win_p in (r"C:\Windows\Fonts\impact.ttf", r"C:\Windows\Fonts\arialbd.ttf"):
        if os.path.exists(win_p):
            return ImageFont.truetype(win_p, size)
    return ImageFont.load_default()
