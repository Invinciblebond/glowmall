import time
from PIL import Image
from multiprocessing import Pool
from engine import STYLES, Canvas
from stores_girl import STORES
st=STYLES[2]
def r(i):
    c=Canvas(st,96,80); STORES[i][1](c); return c.image()
with Pool(6) as p: ims=p.map(r, range(len(STORES)))
W=288; out=Image.new('RGBA',(W*5,240*4),'#eef1f5')
for k,im in enumerate(ims): out.alpha_composite(im,((k%5)*W,(k//5)*240))
out.save('/home/claude/stores_g.png')
