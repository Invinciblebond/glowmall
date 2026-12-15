"""Package Glow Mall as a fully self-contained web page (no outside servers):
the pygbag WebAssembly runtime and the pygame-ce wheel are bundled next to the game.

    python build_artifact.py      ->  artifact/  (index.html + runtime + game archive)
"""
import json, os, re, shutil, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
STAGE = os.path.join(ROOT, '.stage', 'glowmall')
OUT = os.path.join(ROOT, 'artifact')
CACHE = os.path.join(ROOT, 'tools', '.runtime_cache')
CDN = 'https://pygame-web.github.io'
RUNTIME = ['/cdn/0.9.3/pythons.js', '/cdn/0.9.3/empty.html', '/cdn/0.9.3/empty.ogg',
           '/cdn/0.9.3/cpythonrc.py', '/cdn/0.9.3/cpython312/main.js', '/cdn/0.9.3/cpython312/main.wasm',
           '/cdn/0.9.3/cpython312/main.data', '/cdn/vt/xterm.js', '/cdn/vt/xterm.css', '/cdn/vt/xterm-addon-image.js', '/cdn/vtx.js',
           '/cdn/cp312/pygame_ce-2.5.7-cp312-cp312-wasm32_bi_emscripten.whl']
WHEEL = 'cp312/pygame_ce-2.5.7-<abi>-<abi>-<api>.whl'


def fetch(path):
    dst = os.path.join(CACHE, path.lstrip('/'))
    if not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with urllib.request.urlopen(CDN + path, timeout=120) as r, open(dst + '.part', 'wb') as f: f.write(r.read())
        os.replace(dst + '.part', dst)
    return dst


def main():
    shutil.rmtree(os.path.join(ROOT, '.stage'), ignore_errors=True)
    os.makedirs(STAGE)
    shutil.copy(os.path.join(ROOT, 'main.py'), STAGE)
    shutil.copytree(os.path.join(ROOT, 'game'), os.path.join(STAGE, 'game'), ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(os.path.join(ROOT, 'assets'), os.path.join(STAGE, 'assets'))
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from slim_assets import slim  # smaller music/fonts/PNGs in the build only: faster loading
    slim(os.path.join(STAGE, 'assets'))
    with open(os.path.join(STAGE, 'game', 'target.py'), 'w') as f: f.write("TARGET = 'artifact'\n")
    subprocess.run([sys.executable, '-m', 'pygbag', '--build', '--no_opt', '--title', 'Glow Mall', '--ume_block', '1', '--disable-sound-format-error', STAGE],
                   check=True, stdout=subprocess.DEVNULL)
    web = os.path.join(STAGE, 'build', 'web')
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
    shutil.copy(os.path.join(web, 'glowmall.tar.gz'), OUT)
    for p in RUNTIME:
        src = fetch(p)
        rel = p.lstrip('/')
        if rel.startswith('cdn/cp312/'): rel = 'pkg/' + rel[4:]
        os.makedirs(os.path.dirname(os.path.join(OUT, rel)), exist_ok=True); shutil.copy(src, os.path.join(OUT, rel))
    rc = os.path.join(OUT, 'cdn', '0.9.3', 'cpythonrc.py')
    code = open(rc, encoding='utf-8').read()
    inject = ("\n    try:\n        import platform as _pf\n"
              "        _base = str(_pf.window.location.href).split('#')[0].split('?')[0].rsplit('/', 1)[0] + '/pkg/'\n"
              "        os.environ['PYGPI'] = _base\n"
              "        import aio.pep0723 as _p7\n        _p7.Config.PKG_INDEXES = [_base]\n"
              "        _pf.window.console.log('[glowmall] packages from ' + _base)\n"
              "    except Exception as _e:\n        print('PYGPI setup failed', _e)\n")
    anchor = '    os.environ["APPDATA"] = home\n'
    assert anchor in code
    code = code.replace(anchor, anchor + inject, 1)
    open(rc, 'w', encoding='utf-8').write(code)
    shutil.copytree(os.path.join(OUT, 'cdn', 'vt'), os.path.join(OUT, 'cdn', 'cdn', 'vt'))  # vtx.js resolves ./cdn/.. from its own folder
    with open(os.path.join(OUT, 'pkg', 'index-0.9.3-cp312.json'), 'w') as f:
        json.dump({'-CDN-': '', 'pygame': WHEEL}, f)
    html = open(os.path.join(web, 'index.html'), encoding='utf-8').read()
    html = html.replace('<script src="' + CDN + '/cdn/0.9.3//browserfs.min.js"></script>', '').replace(CDN + '/cdn/0.9.3/', './cdn/0.9.3/')
    assert CDN not in html, 'outside URL left in index.html'
    # Python side: install pygame-ce from the bundled wheel (pygbag reads PYGPI for its package index)
    html = html.replace("async def custom_site():\n    import embed\n",
        "async def custom_site():\n    import embed, os\n"
        "    os.environ['PYGPI'] = str(platform.window.location.href).split('#')[0].split('?')[0].rsplit('/', 1)[0] + '/pkg/'\n", 1)
    html = html.replace('platform.document.body.style.background = "#7f7f7f"', 'platform.document.body.style.background = "#fde4ec"')
    html = html.replace('msg  = "Ready to start ! Please click/touch page"', 'msg  = "Tap anywhere to open Glow Mall"')
    html = html.replace('<div id="infobox">Loading, please wait ...</div>', '<div id="infobox">Loading Glow Mall...</div>')
    # loading screen look
    html = html.replace("""            background: green;
            color: blue;
            font-weight: bold;
            padding: 12px 24px;""", """            background: #ffffff;
            color: #c2185b;
            font: 700 18px/1.3 system-ui, sans-serif;
            padding: 16px 28px;
            border-radius: 999px;
            box-shadow: 0 8px 30px rgba(200, 60, 130, .25);""")
    html = html.replace("background-color:powderblue;", "background-color:#fde4ec;")
    html = html.replace("color: rgb(120, 120, 120);", "color: #c2185b;")
    html = html.replace('<title>Glow Mall</title>', '<title>Glow Mall</title>\n    <meta name="claude:search" content="Glow Mall is a cozy, girl-themed mall tycoon game written in Python. You open cute shops like a boba bar, nail studio and cat cafe, set prices, hire staff, manage loans and savings, work out at a pilates studio and grow malls across five cities. Pastel pixel-free storefronts, dress-up avatar, day and night cycle. Like a shop simulator or tycoon game.">', 1)
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from loader_patch import patch  # loading screen with a real progress bar
    html = patch(html)
    open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(html)
    shutil.copy(os.path.join(web, 'favicon.png'), OUT)
    total = 0
    for dp, dn, fn in os.walk(OUT):
        for n in fn: total += os.path.getsize(os.path.join(dp, n)); print(os.path.relpath(os.path.join(dp, n), OUT), os.path.getsize(os.path.join(dp, n)))
    print('total MB', round(total / 1e6, 1))


if __name__ == '__main__':
    main()
