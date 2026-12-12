from PIL import Image
from engine import STYLES, Canvas
from layered import *
st=STYLES[2]
import random
rnd=random.Random(3)
def tint(im,col):
    from engine import hx
    c=hx(col); r,g,b,a=im.split()
    import numpy as np
    arr=np.asarray(im).astype(float)/255; arr[...,:3]*=np.array(c); return Image.fromarray((arr*255).astype('uint8'))
def render(O,colors,frame):
    view,pose,f,t,H=FRAMES[frame]; order=FRONT_ORDER if view=='front' else SIDE_ORDER
    out=Image.new('RGBA',(96,144))
    for part in order:
        cat=PART_CAT[part]
        if cat=='bottom' and O['top']=='dress' and part!='shoes': continue
        c=Canvas(st,32,48); c.only={part}
        if view=='front': draw_front(c,st,O,pose,f,t,H)
        else: draw_side(c,st,O,f,pose=='run',H)
        im=c.image()
        if cat in TINTED: im=tint(im,colors[cat])
        out.alpha_composite(im)
    return out
row=Image.new('RGBA',(96*10,144*3),'#eef1f5')
for r in range(3):
    O=dict(skin=rnd.choice(SKINS),hair=rnd.choice(HAIRS),top=rnd.choice(TOPS),bottom=rnd.choice(BOTTOMS),shoes=rnd.choice(SHOES),acc=rnd.choice(ACCS))
    cols=dict(hair=rnd.choice(['#3b2417','#f2c46d','#f9a8d4','#c4b5fd','#1c1c1c']),top=rnd.choice(['#fbcfe8','#fde68a','#a7f3d0','#c4b5fd','#fca5a5','#ffffff']),bottom=rnd.choice(['#93c5fd','#f9a8d4','#374151','#fef3c7']),shoes=rnd.choice(['#ffffff','#f472b6','#1f2937']))
    print(O)
    for k,fr in enumerate(['idle0','walk0','walk1','walk2','wave','pilates2','curl2','yoga2','run0','idle1']):
        row.alpha_composite(render(O,cols,fr),(k*96,r*144))
row.save('/home/claude/layer.png')
