"""Creates assets/sample_portrait.png (a synthetic bust) so example 05 runs without any personal photo."""
from PIL import Image, ImageDraw, ImageFilter
import os
im = Image.new("RGB", (600, 800), (236, 238, 244)); d = ImageDraw.Draw(im)
d.polygon([(40, 800), (90, 600), (230, 540), (370, 540), (510, 600), (560, 800)], fill=(40, 44, 70))   # suit
d.polygon([(250, 545), (300, 700), (350, 545)], fill=(235, 235, 240))                                     # shirt
d.rectangle([265, 420, 335, 560], fill=(190, 140, 120))                                                 # neck
d.ellipse([190, 130, 410, 470], fill=(205, 155, 130))                                                   # head
d.pieslice([180, 100, 420, 330], 180, 360, fill=(30, 26, 30))                                           # hair
d.ellipse([240, 280, 275, 300], fill=(250, 250, 250)); d.ellipse([325, 280, 360, 300], fill=(250, 250, 250))
d.ellipse([251, 282, 265, 298], fill=(40, 30, 30)); d.ellipse([336, 282, 350, 298], fill=(40, 30, 30))
d.line([(290, 340), (285, 380), (300, 384)], fill=(150, 100, 90), width=4); d.line([(265, 420), (335, 420)], fill=(120, 60, 60), width=5)
im = im.filter(ImageFilter.GaussianBlur(1.2))
os.makedirs(os.path.join(os.path.dirname(__file__), "assets"), exist_ok=True)
im.save(os.path.join(os.path.dirname(__file__), "assets", "sample_portrait.png"))
