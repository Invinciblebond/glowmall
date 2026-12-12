"""Glow Mall web server (FastAPI).

Serves the pygbag WebAssembly build, proxies + caches the pygame-web runtime CDN
(needed when the game is opened on localhost), and offers an optional cloud
backup API for save codes.

Run:  python -m uvicorn server.server:app --host 0.0.0.0 --port 8000
"""
import hashlib, json, os, secrets, sqlite3, time, urllib.request
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response, RedirectResponse

ROOT = Path(__file__).resolve().parent.parent
BUILD = Path(os.environ.get('GLOW_BUILD', ROOT / 'build' / 'web'))
CACHE = Path(os.environ.get('GLOW_CDN_CACHE', ROOT / 'server' / 'cdn_cache'))
DB = Path(os.environ.get('GLOW_DB', ROOT / 'server' / 'backups.sqlite3'))
CDN = os.environ.get('GLOW_CDN', 'https://pygame-web.github.io')
MAX_BACKUP = 2_000_000

app = FastAPI(title='Glow Mall', docs_url=None, redoc_url=None)
app.add_middleware(GZipMiddleware, minimum_size=1024)
CACHE.mkdir(parents=True, exist_ok=True)


def db():
    con = sqlite3.connect(DB)
    con.execute('CREATE TABLE IF NOT EXISTS backups (id TEXT PRIMARY KEY, code TEXT, created REAL)')
    return con


@app.get('/api/health')
def health():
    return {'ok': True, 'build': BUILD.exists(), 'time': time.time()}


@app.post('/api/backup')
async def backup(request: Request):
    body = await request.body()
    if len(body) > MAX_BACKUP: raise HTTPException(413, 'Save too large')
    try: code = json.loads(body)['code']
    except Exception: raise HTTPException(400, 'Expected {"code": "..."}')
    bid = secrets.token_hex(3).upper()
    with db() as con: con.execute('INSERT INTO backups VALUES (?,?,?)', (bid, code, time.time()))
    return {'id': bid}


@app.get('/api/backup/{bid}')
def restore(bid: str):
    with db() as con:
        row = con.execute('SELECT code FROM backups WHERE id=?', (bid.upper(),)).fetchone()
    if not row: raise HTTPException(404, 'Backup not found')
    return {'code': row[0]}


def _fetch_cdn(path: str):
    key = hashlib.md5(path.encode()).hexdigest()
    data, meta = CACHE / (key + '.data'), CACHE / (key + '.json')
    if not data.exists():
        req = urllib.request.Request(CDN + path, headers={'User-Agent': 'glowmall-server'})
        with urllib.request.urlopen(req, timeout=60) as r:
            data.write_bytes(r.read())
            meta.write_text(json.dumps({'type': r.headers.get('Content-Type', 'application/octet-stream'), 'path': path}))
    return data.read_bytes(), json.loads(meta.read_text())['type']


TYPES = {'.apk': 'application/octet-stream', '.gz': 'application/gzip', '.wasm': 'application/wasm', '.js': 'text/javascript',
         '.html': 'text/html; charset=utf-8', '.png': 'image/png', '.json': 'application/json', '.ogg': 'audio/ogg'}


@app.get('/')
def index():
    if not (BUILD / 'index.html').exists():
        return Response('<h1>Glow Mall</h1><p>No build found. Run <code>python build.py</code> first.</p>', media_type='text/html')
    return FileResponse(BUILD / 'index.html', media_type=TYPES['.html'], headers={'Cache-Control': 'no-cache'})


@app.get('/{path:path}')
async def files(path: str):
    local = (BUILD / path).resolve()
    if str(local).startswith(str(BUILD.resolve())) and local.is_file():
        ext = local.suffix
        cache = 'no-cache' if ext in ('.html', '.apk', '.gz') else 'public, max-age=86400'
        return FileResponse(local, media_type=TYPES.get(ext), headers={'Cache-Control': cache})
    # pygame-web runtime (only requested from this server when playing on localhost)
    if path.startswith(('cdn/', 'archives/', 'pygbag/')) or path.endswith(('.whl', '.js', '.wasm', '.data', '.json', '.py', '.tmpl')):
        try:
            body, ctype = await run_in_threadpool(_fetch_cdn, '/' + path)
        except Exception as e:
            raise HTTPException(502, f'CDN fetch failed: {e}')
        return Response(body, media_type=ctype, headers={'Cache-Control': 'public, max-age=604800', 'Access-Control-Allow-Origin': '*'})
    raise HTTPException(404, 'Not found')
