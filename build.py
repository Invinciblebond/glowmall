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
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from slim_assets import slim  # smaller music/fonts/PNGs in the build only: faster loading
    slim(os.path.join(STAGE, 'assets'))
    # --pages: static build for GitHub Pages (no backend, so cloud backup is hidden)
    if '--pages' in sys.argv:
        with open(os.path.join(STAGE, 'game', 'target.py'), 'w') as f:
            f.write("TARGET = 'pages'\n")
    # favicon from the heart icon
    import pygame
    pygame.init()
    misc = pygame.image.load(os.path.join(ROOT, 'assets', 'art', 'misc.png'))
    import json
    r = json.load(open(os.path.join(ROOT, 'assets', 'art', 'atlas.json')))['misc']['icon/heart']
    pygame.image.save(pygame.transform.smoothscale(misc.subsurface(r), (32, 32)), os.path.join(STAGE, 'favicon.png'))
    subprocess.run([sys.executable, '-m', 'pygbag', '--build', '--no_opt', '--title', 'Glow Mall', '--ume_block', '1', '--disable-sound-format-error', STAGE], check=True)
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(os.path.join(STAGE, 'build', 'web'), OUT)
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from loader_patch import patch  # pink loading screen with a real progress bar
    idx = os.path.join(OUT, 'index.html')
    html = patch(open(idx, encoding='utf-8').read())
    open(idx, 'w', encoding='utf-8').write(html)
    if '--pages' in sys.argv:
        # the game zip under a neutral name, fetched by the page itself (cache-busted per build)
        import hashlib
        from loader_patch import patch_game_fetch
        apk = os.path.join(OUT, 'glowmall.apk')
        tag = hashlib.sha1(open(apk, 'rb').read()).hexdigest()[:10]
        shutil.copy(apk, os.path.join(OUT, 'glowmall-game.zip'))
        html = patch_game_fetch(open(idx, encoding='utf-8').read(), 'glowmall-game.zip?v=' + tag, os.path.getsize(apk))
        open(idx, 'w', encoding='utf-8').write(html)
        docs = os.path.join(ROOT, 'docs')
        shutil.rmtree(docs, ignore_errors=True)
        shutil.copytree(OUT, docs, ignore=shutil.ignore_patterns('*.tar.gz'))
        open(os.path.join(docs, '.nojekyll'), 'w').close()
        print('GitHub Pages copy ->', docs)
    print('Built ->', OUT, os.listdir(OUT))


if __name__ == '__main__':
    main()
