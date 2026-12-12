"""Faster loading for the claude.ai artifact build.

1. Every large download starts in parallel the moment the page opens (instead of one after another):
   the WebAssembly runtime, the Python standard library, the game files and the pygame wheel.
2. The runtime (13.4 MB) and the standard library (6.7 MB) are fetched gzip-compressed (4.5 MB each)
   and unpacked in the browser with DecompressionStream. The upload service only stores real zip
   files, so each .gz sits uncompressed inside a one-entry zip and the page cuts out the bytes.
3. Every download has a fallback (the plain files), so a failed upload never leaves the page stuck,
   and pygbag's fetch helper now reports HTTP errors instead of waiting forever.

Usage: python tools/artifact_speed.py <artifact folder> <config.json>
config.json: {"wasm": {...}, "stdlib": {...}, "game": {...}, "wheel": {...}} with the blob ids / offsets.
"""
import json, sys, os

PREFETCH_JS = r'''
    <script id="gm-prefetch">
    window.GM_PREFETCH_LIST = %(list)s;
    (function () {
        var P = window.GM_PREFETCH = {};
        var canGz = typeof DecompressionStream === 'function' && typeof TransformStream === 'function';
        function one(key, t) {
            if (t.gz && !canGz) return Promise.reject(new Error('no DecompressionStream'));
            return fetch(t.url, { credentials: 'same-origin' }).then(function (r) {
                if (!r.ok) throw new Error('HTTP ' + r.status + ' ' + t.url);
                if (t.b64) return r.text().then(function (txt) {          // game files rendered into a script as base64
                    var bin = atob(txt.slice(txt.indexOf('"') + 1, txt.lastIndexOf('"'))), u = new Uint8Array(bin.length);
                    for (var i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
                    return u.buffer;
                });
                if (!r.body || !window.TransformStream) return r.arrayBuffer();
                var seen = 0;
                var body = r.body.pipeThrough(new TransformStream({ transform: function (c, ctl) {
                    seen += c.byteLength; if (window.GM_LOAD) GM_LOAD.track(key, seen, t.size); ctl.enqueue(c); } }));
                return new Response(body).arrayBuffer();
            }).then(function (buf) {
                if (t.off || t.len) buf = buf.slice(t.off || 0, (t.off || 0) + (t.len || buf.byteLength));
                if (!t.gz) return buf;
                var s = new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'));
                return new Response(s).arrayBuffer();
            });
        }
        GM_PREFETCH_LIST.forEach(function (e) {
            var p = Promise.reject(new Error('start'));
            e.tries.forEach(function (t) {
                p = p.catch(function (err) { if (err.message !== 'start') console.warn('[glowmall] prefetch fallback', e.key, err); return one(e.key, t); });
            });
            P[e.key] = p.then(function (b) { if (window.GM_LOAD) GM_LOAD.track(e.key, 1, 1); return b; });
            P[e.key].catch(function (err) { console.warn('[glowmall] prefetch failed', e.key, err); });
        });
    })();
    </script>
'''

CROSS_FILE_OLD = '''    fetch(url, FETCH_FLAGS)
        .then( resp => {'''
CROSS_FILE_NEW = '''    var gm_key = String(url).split('?')[0].split('#')[0]
    var gm_pre = window.GM_PREFETCH && window.GM_PREFETCH[gm_key]
    var gm_start = gm_pre
        ? gm_pre.then(b => ({ ok: true, status: 200, arrayBuffer: () => b }), () => fetch(url, FETCH_FLAGS))
        : fetch(url, FETCH_FLAGS)
    gm_start
        .then( resp => {'''

ERR_OLD = '''                else {
                    console.warn("got wrong status", response)
                }
            })
        .then( buffer => content = new Uint8Array(buffer) )'''
ERR_NEW = '''                else {
                    console.warn("got wrong status", response)
                    response = { "error" : new Error("HTTP " + resp.status + " for " + url) }
                    return null
                }
            })
        .then( buffer => { if (buffer) content = new Uint8Array(buffer) } )'''
ERR2_OLD = '''        console.warn("cross_file.error :", response.error)
        return response.error'''
ERR2_NEW = '''        console.warn("cross_file.error :", response.error)
        yield "/tmp/cross_file-failed"   // a path that does not exist: open() raises in Python
        return'''

WASM_OLD = 'return fetch(binaryFile,{credentials:"same-origin"}).then(response=>{var result=WebAssembly.instantiateStreaming'
WASM_NEW = ('return (window.GM_PREFETCH&&GM_PREFETCH.wasm?GM_PREFETCH.wasm.then(b=>new Response(b,{headers:{"Content-Type":"application/wasm"}}),'
            '()=>fetch(binaryFile,{credentials:"same-origin"})):fetch(binaryFile,{credentials:"same-origin"}))'
            '.then(response=>{var result=WebAssembly.instantiateStreaming')

PY_OLD_START = '    if True:\n        import zipfile\n'
PY_OLD_END = '    else:\n        import tarfile'
PY_NEW = '''    if True:
        import zipfile
        # game files: prefetched by the page; uploaded copies and the published file as backups
        sources = %(sources)s
        for attempt in range(len(sources) + 1):
            src = sources[attempt %% len(sources)]
            try:
                async with platform.fopen(src, "rb") as archive:
                    with zipfile.ZipFile(archive) as zip_ref:
                        zip_ref.extractall(appdir.as_posix())
                break
            except Exception as e:
                print("game files failed from", src, e)
                _gm(45, "Retrying the download...", 58)
                await asyncio.sleep(0.5)
        else:
            _gm(45, "Couldn't load the game files. Please refresh the page.", 45)
            return
'''


def must_replace(s, old, new, what):
    if new in s: return s
    if old not in s: raise SystemExit(f'artifact_speed: could not find {what}')
    return s.replace(old, new, 1)


def apply(folder, cfg):
    # pythons.js: use prefetched downloads, report HTTP errors
    p = os.path.join(folder, 'cdn', '0.9.3', 'pythons.js'); s = open(p, encoding='utf-8').read()
    s = must_replace(s, CROSS_FILE_OLD, CROSS_FILE_NEW, 'cross_file fetch')
    s = must_replace(s, ERR_OLD, ERR_NEW, 'cross_file status check')
    s = must_replace(s, ERR2_OLD, ERR2_NEW, 'cross_file error return')
    open(p, 'w', encoding='utf-8').write(s)

    # main.js: runtime and standard library from the prefetch
    p = os.path.join(folder, 'cdn', '0.9.3', 'cpython312', 'main.js'); s = open(p, encoding='utf-8').read()
    s = must_replace(s, WASM_OLD, WASM_NEW, 'the wasm fetch')
    std = cfg['stdlib']
    xhr_old = 'var xhr=new XMLHttpRequest;xhr.open("GET","%s",true);' % std['key']
    if 'gm_xhrGet' not in s:
        i = s.index(xhr_old); j = s.index('xhr.send(null)', i) + len('xhr.send(null)')
        pre = ('var gm_pre=window.GM_PREFETCH&&window.GM_PREFETCH["%s"];'
               'if(gm_pre){gm_pre.then(function(b){callback(b.slice(%d,%d))},function(e){console.warn(e);gm_xhrGet()});return}'
               'gm_xhrGet();function gm_xhrGet(){' % (std['key'], std['slice'][0], std['slice'][1]))
        s = s[:i] + pre + s[i:j] + '}' + s[j:]
    open(p, 'w', encoding='utf-8').write(s)

    # index.html: prefetch list + game file fallbacks
    p = os.path.join(folder, 'index.html'); h = open(p, encoding='utf-8').read()
    lst = [cfg['wasm'], cfg['stdlib'], cfg['game'], cfg['wheel']]
    lst = [{'key': e['key'], 'tries': e['tries']} for e in lst]
    if 'gm-prefetch' not in h:
        h = h.replace('</head>', PREFETCH_JS % {'list': json.dumps(lst)} + '</head>', 1)
    else:
        import re
        h = re.sub(r'window\.GM_PREFETCH_LIST = .*?;\n', lambda m: 'window.GM_PREFETCH_LIST = %s;\n' % json.dumps(lst), h, count=1)
    a = h.index(PY_OLD_START); b = h.index(PY_OLD_END, a)
    h = h[:a] + PY_NEW % {'sources': json.dumps(cfg['game']['sources'])} + h[b:]
    open(p, 'w', encoding='utf-8').write(h)
    print('artifact_speed: applied to', folder)


if __name__ == '__main__':
    apply(sys.argv[1], json.load(open(sys.argv[2])))
