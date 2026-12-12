import os, sys, time
os.environ['SDL_VIDEODRIVER']='dummy'; os.environ['SDL_AUDIODRIVER']='dummy'
sys.path.insert(0, '.')
import pygame, shutil
shutil.rmtree(os.path.expanduser('~/.glowmall'), ignore_errors=True)
from game import app as A, sim as G
app = A.App(); app.modal=None; app.S['tutorial']=5
for i,t in enumerate(['boba','nails','blindbox','bakery']): G.build_store(app.S,'rosewood',i,t)
G.open_upper(app.S,'rosewood'); app.S['cash']=1e6
for i,t in enumerate(['perfume','catcafe','florist','books']): G.build_store(app.S,'rosewood',4+i,t)
app.S['minute'] += 60*(8 if len(sys.argv)<2 else int(sys.argv[1]))
for _,_,st in G.all_stores(app.S): st['staff'] *= 2
app.speed_i = 2
if len(sys.argv)>2: app.open_panel(sys.argv[2])
def loop(n):
    for f in range(n):
        ev = pygame.event.get(); app.ui.begin(ev, 1/30); app.update(1/30); app.draw(1/30); pygame.display.flip()
loop(150)
t=time.time(); loop(300); dt=(time.time()-t)/300
print(f'{dt*1000:.2f} ms/frame agents {len(app.world.agents)} hour {G.hour(app.S):.1f}')
pygame.image.save(app.screen, '/tmp/bench.png')
