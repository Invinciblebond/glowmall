"""Headless native run: drives the game for N frames, scripted taps, saves screenshots."""
import os, sys, asyncio, time
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy'); os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame
from game import app as A, sim as G

def run(out, frames=120, script=None, fresh=True):
    if fresh:
        import shutil; shutil.rmtree(os.path.expanduser('~/.glowmall'), ignore_errors=True)
    app = A.App()
    t0 = time.time()
    for f in range(frames):
        evs = []
        if script:
            for act in script.get(f, []):
                if act[0] == 'tap':
                    evs += [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=act[1]), pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=act[1])]
                elif act[0] == 'call': act[1](app)
        for e in evs: pygame.event.post(e)
        events = pygame.event.get()
        app.ui.begin(events, 1 / 30)
        app.handle_keys(); app.update(1 / 30); app.draw(1 / 30)
        if script and f in script and any(a[0] == 'shot' for a in script[f]):
            name = [a[1] for a in script[f] if a[0] == 'shot'][0]
            pygame.image.save(app.screen, name)
    pygame.image.save(app.screen, out)
    print('frames', frames, 'avg ms', round((time.time() - t0) / frames * 1000, 1))
    return app

if __name__ == '__main__':
    run(sys.argv[1] if len(sys.argv) > 1 else '/tmp/g.png', int(sys.argv[2]) if len(sys.argv) > 2 else 60)
