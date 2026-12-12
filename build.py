"""Build Glow Mall for the web.

    python build.py            # package game into build/web (pygbag / WebAssembly)
    python build.py --assets   # also regenerate art + music first (tools/)

Only main.py, game/ and assets/ are shipped to the browser.
"""
import os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
STAGE = os.path.join(ROOT, '.stage', 'glowmall')
OUT = os.path.join(ROOT, 'build', 'web')


def main():
    if '--assets' in sys.argv:
        subprocess.run([sys.executable, 'gen_art.py'], cwd=os.path.join(ROOT, 'tools'), check=True)
        subprocess.run([sys.executable, 'gen_audio.py'], cwd=os.path.join(ROOT, 'tools'), check=True)
    shutil.rmtree(os.path.join(ROOT, '.stage'), ignore_errors=True)
    os.makedirs(STAGE)
    shutil.copy(os.path.join(ROOT, 'main.py'), STAGE)
    shutil.copytree(os.path.join(ROOT, 'game'), os.path.join(STAGE, 'game'), ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(os.path.join(ROOT, 'assets'), os.path.join(STAGE, 'assets'))
    # favicon from the heart icon
    import pygame
    pygame.init()
    misc = pygame.image.load(os.path.join(ROOT, 'assets', 'art', 'misc.png'))
    import json
    r = json.load(open(os.path.join(ROOT, 'assets', 'art', 'atlas.json')))['misc']['icon/heart']
    pygame.image.save(pygame.transform.smoothscale(misc.subsurface(r), (32, 32)), os.path.join(STAGE, 'favicon.png'))
    subprocess.run([sys.executable, '-m', 'pygbag', '--build', '--no_opt', '--title', 'Glow Mall', '--ume_block', '1', STAGE], check=True)
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(os.path.join(STAGE, 'build', 'web'), OUT)
    print('Built ->', OUT, os.listdir(OUT))


if __name__ == '__main__':
    main()
