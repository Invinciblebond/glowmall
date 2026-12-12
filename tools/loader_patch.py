"""Glow Mall loading screen: a real progress bar for the pygbag index.html.

The bar is driven by real events:
  * bytes received by the large runtime downloads (XHR progress, about 5% to 45%)
  * Python milestones from custom_site(): game files fetched, unpacked, preloaded,
    waiting for the first tap, installing pygame, game started (45% to 100%)
Between milestones the bar eases toward the next stage's ceiling, so it never looks frozen
but never runs ahead of what has really loaded.

Used by build.py (GitHub Pages / own server) and build_artifact.py (claude.ai artifact).
"""
import re

CARD = '''<div id="infobox">
        <div class="gm-heart">&#9829;</div>
        <div class="gm-logo">Glow Mall</div>
        <div class="gm-sub">your dream mall is opening</div>
        <div class="gm-bar"><div id="gm-fill"></div></div>
        <div class="gm-row"><span id="gm-label">Starting up...</span><span id="gm-pct">0%</span></div>
    </div>'''

STYLE = '''
    <style id="gm-loader-style">
        #transfer { display: none !important; }
        body { background: radial-gradient(circle at 50% 35%, #fff4f8 0%, #fde4ec 55%, #f9cfe0 100%) fixed; }
        #infobox {
            position: fixed; left: 50% !important; top: 50% !important; transform: translate(-50%, -50%);
            width: min(360px, 84vw); box-sizing: border-box; padding: 26px 26px 20px; text-align: center;
            background: #ffffff; color: #c2185b; border-radius: 26px;
            font: 600 14px/1.3 Poppins, system-ui, -apple-system, "Segoe UI", sans-serif;
            box-shadow: 0 14px 40px rgba(200, 60, 130, .22); z-index: 999999;
            transition: opacity .45s ease, transform .45s ease;
        }
        #infobox.gm-done { opacity: 0; transform: translate(-50%, -46%); pointer-events: none; }
        .gm-heart { font-size: 30px; line-height: 1; color: #ff5fa2; animation: gm-beat 1.2s ease-in-out infinite; }
        .gm-logo { font-size: 26px; font-weight: 800; letter-spacing: .5px; margin-top: 6px; color: #e2427f; }
        .gm-sub { font-size: 12px; font-weight: 500; color: #b0789a; margin: 2px 0 18px; }
        .gm-bar { height: 14px; border-radius: 99px; background: #fde4ec; overflow: hidden; box-shadow: inset 0 1px 2px rgba(194, 24, 91, .15); }
        #gm-fill {
            height: 100%; width: 0%; border-radius: 99px;
            background: linear-gradient(90deg, #e2427f, #ff7bb4, #e2427f);
            background-size: 200% 100%; animation: gm-shine 1.6s linear infinite;
        }
        .gm-row { display: flex; justify-content: space-between; gap: 12px; margin-top: 10px; font-size: 12.5px; }
        #gm-label { color: #9a5a7e; font-weight: 600; text-align: left; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        #gm-pct { color: #e2427f; font-weight: 800; font-variant-numeric: tabular-nums; }
        #infobox.gm-ready #gm-label { color: #e2427f; animation: gm-pulse 1.1s ease-in-out infinite; }
        @keyframes gm-shine { from { background-position: 200% 0; } to { background-position: 0 0; } }
        @keyframes gm-beat { 0%, 100% { transform: scale(1); } 50% { transform: scale(1.18); } }
        @keyframes gm-pulse { 0%, 100% { opacity: 1; } 50% { opacity: .45; } }
    </style>
    <script id="gm-loader-script">
    (function () {
        var shown = 0, target = 2, cap = 8, label = 'Starting up...', done = false;
        var dl = {};  // big downloads: id -> [loaded, total]
        function el(id) { return document.getElementById(id); }
        function paint() {
            if (done) return;
            target += (cap - target) * 0.004;                 // slow ease toward the stage ceiling
            var big = 0, tot = 0;
            for (var k in dl) { big += dl[k][0]; tot += dl[k][1]; }
            if (tot > 0) {                                    // real bytes: up to 45%, or 62% when the game files are prefetched too
                var span = window.GM_PREFETCH_LIST ? 59 : 40;
                var byBytes = 3 + span * Math.min(1, big / tot);
                target = Math.max(target, byBytes); cap = Math.max(cap, byBytes);
            }
            shown += (Math.min(target, cap) - shown) * 0.12;
            var f = el('gm-fill'), p = el('gm-pct'), l = el('gm-label');
            if (f) f.style.width = shown.toFixed(1) + '%';
            if (p) p.textContent = Math.floor(shown) + '%';
            if (l && l.textContent !== label) l.textContent = label;
            requestAnimationFrame(paint);
        }
        window.GM_LOAD = {
            set: function (p, text, ceiling) {
                target = Math.max(target, p); cap = Math.max(cap, ceiling || p + 8, p);
                if (text) label = text;
                var b = el('infobox'); if (b) b.classList.remove('gm-ready');
            },
            track: function (id, loaded, total) { dl[id] = [loaded, Math.max(total, loaded)]; },
            ready: function (text) {
                this.set(80, text || 'Tap anywhere to start', 80);
                var b = el('infobox'); if (b) b.classList.add('gm-ready');
            },
            done: function () {
                target = cap = shown = 100; label = "Let's shop!";
                var f = el('gm-fill'), p = el('gm-pct'), l = el('gm-label'), b = el('infobox');
                if (f) f.style.width = '100%'; if (p) p.textContent = '100%'; if (l) l.textContent = label;
                done = true;
                if (b) { b.classList.remove('gm-ready'); setTimeout(function () { b.classList.add('gm-done'); }, 350);
                         setTimeout(function () { b.style.display = 'none'; }, 900); }
            }
        };
        // real byte progress of the runtime downloads (Python stdlib, wasm)
        var open = XMLHttpRequest.prototype.open, send = XMLHttpRequest.prototype.send, n = 0;
        XMLHttpRequest.prototype.open = function () { this._gmId = 'x' + (n++); return open.apply(this, arguments); };
        XMLHttpRequest.prototype.send = function () {
            var id = this._gmId;
            this.addEventListener('progress', function (e) {
                var t = e.lengthComputable ? e.total : 0;
                if (t > 400000 || dl[id]) dl[id] = [e.loaded, Math.max(t, e.loaded)];
            });
            this.addEventListener('loadend', function () { if (dl[id]) dl[id][0] = dl[id][1]; });
            return send.apply(this, arguments);
        };
        window.GM_LOAD.set(3, 'Downloading Python...', 45);
        requestAnimationFrame(paint);
    })();
    </script>
'''

PY_HELPER = ('    def _gm(p, text, cap=None):\n'
             '        try:\n'
             '            platform.window.GM_LOAD.set(p, text, cap or p + 8)\n'
             '        except Exception:\n'
             '            pass\n\n')


GAME_JS = '''
    <script id="gm-game-fetch">
    // Download the game files ourselves (pygbag's fetch helper waits forever on any error, and some
    // browsers' shields interfere with .apk files): retries, real progress, and a visible error message.
    (function () {
        var url = %(url)s, size = %(size)d;
        window.GM_GAME_READY = false; window.GM_GAME_ERR = ''; window.GM_GAME_BYTES = null;
        function get(n) {
            return fetch(url, { cache: 'no-cache' }).then(function (r) {
                if (!r.ok) throw new Error('HTTP ' + r.status);
                if (!r.body || !window.TransformStream) return r.arrayBuffer();
                var seen = 0;
                return new Response(r.body.pipeThrough(new TransformStream({ transform: function (c, ctl) {
                    seen += c.byteLength; if (window.GM_LOAD) GM_LOAD.track('game', seen, size); ctl.enqueue(c); } }))).arrayBuffer();
            }).catch(function (e) {
                if (n > 0) return new Promise(function (ok) { setTimeout(ok, 800); }).then(function () { return get(n - 1); });
                throw e;
            });
        }
        get(2).then(function (buf) {
            window.GM_GAME_BYTES = new Uint8Array(buf); window.GM_GAME_READY = true;
            if (window.GM_LOAD) GM_LOAD.track('game', size, size);
        }, function (e) {
            window.GM_GAME_ERR = String(e && e.message || e || 'network error');
            console.error('[glowmall] game files failed', e);
        });
        window.GM_GAME_WRITE = function (path) {
            var fs = window.FS || (window.Module && Module.FS);
            fs.writeFile(path, window.GM_GAME_BYTES); window.GM_GAME_BYTES = null; return path;
        };
    })();
    </script>
'''

PY_GAME = '''        import zipfile
        # game files come from the page's own download (see gm-game-fetch), not pygbag's fopen
        while not platform.window.GM_GAME_READY:
            err = str(platform.window.GM_GAME_ERR or "")
            if err:
                _gm(45, "Couldn't download the game (" + err + "). Please refresh.", 45)
                return
            await asyncio.sleep(0.05)
        local = platform.window.GM_GAME_WRITE("/tmp/glowmall-game.zip")
        with zipfile.ZipFile(str(local)) as zip_ref:
            zip_ref.extractall(appdir.as_posix())
'''


def patch_game_fetch(html, url, size):
    """Pages build: fetch the game zip from JS instead of platform.fopen("glowmall.apk")."""
    import json
    html = _sub(html, r'        import zipfile\n        async with platform\.fopen\("glowmall\.apk", "rb"\) as archive:\n'
                      r'            with zipfile\.ZipFile\(archive\) as zip_ref:\n                zip_ref\.extractall\(appdir\.as_posix\(\)\)\n',
                lambda m: PY_GAME, 'the glowmall.apk unpack step')
    html = _sub(html, r'</head>', lambda m: GAME_JS % {'url': json.dumps(url), 'size': size} + '</head>', 'the </head> tag')
    return html


def _sub(html, pat, repl, what, flags=0):
    new, n = re.subn(pat, repl, html, count=1, flags=flags)
    if not n:
        raise SystemExit(f'loader_patch: could not find {what} in index.html')
    return new


def patch(html):
    if 'gm-loader-script' in html:
        return html
    # --- pink look for the default pygbag page (no-ops if already applied) ---
    html = html.replace('platform.document.body.style.background = "#7f7f7f"', 'platform.document.body.style.background = "#fde4ec"')
    html = html.replace('msg  = "Ready to start ! Please click/touch page"', 'msg  = "Tap anywhere to open Glow Mall"')
    html = html.replace("background-color:powderblue;", "background-color:#fde4ec;")
    html = html.replace("color: rgb(120, 120, 120);", "color: #c2185b;")
    # always unpack the .apk (a zip, shipped in docs/) instead of the .tar.gz that pygbag picks off itch.io
    html = html.replace("    if platform.window.location.host.find('.itch.zone')>0:\n", "    if True:\n")
    # --- loader card + style/script ---
    html = _sub(html, r'<div id="infobox">[^<]*</div>', lambda m: CARD, 'the infobox element')
    html = _sub(html, r'</head>', lambda m: STYLE + '</head>', 'the </head> tag')
    # --- Python milestones inside custom_site() ---
    html = _sub(html, r'(async def custom_site\(\):\n    import embed[^\n]*\n)', lambda m: m.group(1) + PY_HELPER, 'custom_site()')
    html = _sub(html, r'(\n    appdir\.mkdir\(\)\n)', lambda m: m.group(1) + '    _gm(45, "Fetching the shops...", 58)\n', 'appdir.mkdir()')
    html = _sub(html, r'(\n    # preloader will change to work dir)', lambda m: '\n    _gm(60, "Decorating the mall...", 76)' + m.group(1), 'the preloader step')
    html = _sub(html, r'platform\.window\.infobox\.innerText = msg', lambda m: 'platform.window.GM_LOAD.ready(msg)', 'the tap prompt')
    html = _sub(html, r'platform\.window\.infobox\.innerText = f"installing \{pkg\}"',
                lambda m: '_gm(86, f"Installing {pkg}...", 97)', 'the install callback')
    html = _sub(html, r'(\n    # start async top level machinery)', lambda m: '\n    _gm(82, "Opening the doors...", 97)' + m.group(1), 'the top level start')
    html = _sub(html, r'platform\.window\.infobox\.style\.display = "none"', lambda m: 'platform.window.GM_LOAD.done()', 'the loader hide step')
    return html


if __name__ == '__main__':
    import sys
    for path in sys.argv[1:]:
        src = open(path, encoding='utf-8').read()
        open(path, 'w', encoding='utf-8').write(patch(src))
        print('patched', path)
