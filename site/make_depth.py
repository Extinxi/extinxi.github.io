"""Draws site/assets/spatium-depth.png, the depth map for the 3D Spatium picture (bright = near).
Run by hand from the repo folder, with Pillow, only when the picture changes. Positions are pixels in the
1600 x 1000 picture. Near areas are about 26 px wider than the objects, so their edges do not smear."""
from PIL import Image,ImageDraw,ImageFilter
W,H=1600,1000;g=26
im=Image.new('L',(W,H),0);d=ImageDraw.Draw(im);v=lambda x:int(x*255)
def disc(x,y,r,z): d.ellipse((x-r,y-r,x+r,y+r),fill=v(z))
def pl(x,y,r,ly,z):
    d.rounded_rectangle((x-72,min(y,ly)-14,x+72,ly+30),14,fill=v(z)); disc(x,y,r+g,z)
for a in [(865,157,18,196,.12),(559,189,21,231,.18),(289,286,26,333,.24),(1402,300,27,347,.3),(158,456,37,514,.46),(1413,494,47,562,.52),(380,648,72,740,.72)]: pl(*a)
disc(471,596,34,.72); disc(1161,534,32,.8)
d.ellipse((1100,125,1233,255),fill=v(.2)); d.rounded_rectangle((1105,215,1230,264),14,fill=v(.2))
r=Image.new('L',(W,H),0);ImageDraw.Draw(r).ellipse((986-222,678-135,986+222,678+135),fill=255)
im.paste(v(.8),mask=r.rotate(32,center=(986,678)))
d.rounded_rectangle((915,790,1050,838),14,fill=v(.8))
R=929+g;disc(1480,1699,R,1)
d.rounded_rectangle((495,255,1105,540),30,fill=v(.35))
im.filter(ImageFilter.GaussianBlur(6)).resize((800,500),Image.LANCZOS).save('site/assets/spatium-depth.png',optimize=True)
