"""Bridge between the game and the browser (pygbag/WebAssembly) or the desktop when run natively."""
import sys, os, json, time, base64, zlib

WEB = sys.platform == 'emscripten'
if WEB:
    import platform as _platform
    window = _platform.window
else:
    window = None

SAVE_KEY = 'glowmall_save_v1'
BACKUP_KEY = 'glowmall_save_backup_v1'
_NATIVE_DIR = os.path.join(os.path.expanduser('~'), '.glowmall')


def log(*a):
    msg = ' '.join(str(x) for x in a)
    if WEB:
        try: window.console.log('[glowmall] ' + msg)
        except Exception: pass
    else:
        print('[glowmall]', msg)


# ---------------------------------------------------------------- storage
def storage_get(key):
    try:
        if WEB:
            v = window.localStorage.getItem(key)
            return None if v is None else str(v)
        p = os.path.join(_NATIVE_DIR, key + '.json')
        if os.path.exists(p):
            with open(p, 'r', encoding='utf-8') as f: return f.read()
    except Exception as e:
        log('storage_get failed', e)
    return None


def storage_set(key, value):
    try:
        if WEB:
            window.localStorage.setItem(key, value); return True
        os.makedirs(_NATIVE_DIR, exist_ok=True)
        tmp = os.path.join(_NATIVE_DIR, key + '.tmp')
        with open(tmp, 'w', encoding='utf-8') as f: f.write(value)
        os.replace(tmp, os.path.join(_NATIVE_DIR, key + '.json'))
        return True
    except Exception as e:
        log('storage_set failed', e)
        return False


def storage_remove(key):
    try:
        if WEB: window.localStorage.removeItem(key)
        else:
            p = os.path.join(_NATIVE_DIR, key + '.json')
            if os.path.exists(p): os.remove(p)
    except Exception as e: log('storage_remove failed', e)


def storage_ok():
    """False in private browsing modes that refuse storage."""
    if not WEB: return True
    try:
        window.localStorage.setItem('glowmall_probe', '1'); window.localStorage.removeItem('glowmall_probe'); return True
    except Exception:
        return False


def encode_save(state):
    raw = json.dumps(state, separators=(',', ':')).encode()
    return 'GLOW1:' + base64.urlsafe_b64encode(zlib.compress(raw, 9)).decode()


def decode_save(code):
    code = code.strip()
    if code.startswith('GLOW1:'): code = code[6:]
    return json.loads(zlib.decompress(base64.urlsafe_b64decode(code.encode())).decode())


# ---------------------------------------------------------------- device
def device_info():
    """Returns dict(css_w, css_h, dpr, touch, mobile_ua, kind, orient)."""
    if WEB:
        try:
            w, h = int(window.innerWidth), int(window.innerHeight)
            dpr = float(window.devicePixelRatio or 1)
            touch = int(window.navigator.maxTouchPoints or 0) > 0
            ua = str(window.navigator.userAgent)
        except Exception:
            w, h, dpr, touch, ua = 1280, 720, 1.0, False, ''
    else:
        size = os.environ.get('GLOW_SIZE', '1280x720')
        w, h = (int(v) for v in size.lower().split('x'))
        dpr = float(os.environ.get('GLOW_DPR', '1'))
        kind_env = os.environ.get('GLOW_DEVICE', '')
        touch = kind_env in ('phone', 'tablet'); ua = kind_env
    low = ua.lower()
    mobile_ua = any(k in low for k in ('iphone', 'android', 'mobile', 'ipod'))
    ipad = 'ipad' in low or ('macintosh' in low and touch)
    short = min(w, h)
    if mobile_ua and not ipad and short < 600: kind = 'phone'
    elif touch and short < 520: kind = 'phone'
    elif touch or ipad or 'tablet' in low: kind = 'tablet'
    else: kind = 'desktop'
    if not WEB and os.environ.get('GLOW_DEVICE'): kind = os.environ['GLOW_DEVICE']
    return dict(css_w=w, css_h=h, dpr=dpr, touch=touch or kind != 'desktop', mobile_ua=mobile_ua, kind=kind,
                orient='portrait' if h > w else 'landscape', ios=('iphone' in low or ipad))


def fit_canvas(size):
    """Fit the canvas' CSS box to the window for a new render size, at once. pygbag's own resize handler runs 100 ms
    after the browser's resize event, before the game has settled on and set its new size, so it sizes the box
    with the old aspect ratio. Same rule as pygbag's window_canvas_adjust: full width, else full height."""
    if not WEB: return
    try:
        cv = window.canvas; ar = size[0] / max(1, size[1])
        mw, mh = int(window.innerWidth), int(window.innerHeight)
        w = mw; h = int(w / ar)
        if h > mh: h = mh; w = int(h * ar)
        cv.style.width = f"{w}px"; cv.style.height = f"{h}px"
    except Exception as e:
        log('fit_canvas failed', e)


def visibility_hidden():
    if not WEB: return False
    try: return str(window.document.visibilityState) == 'hidden'
    except Exception: return False


def set_page_background(color):
    if WEB:
        try: window.document.body.style.background = color
        except Exception: pass


def set_title(t):
    if WEB:
        try: window.document.title = t
        except Exception: pass


# ---------------------------------------------------------------- browser helpers
def copy_text(text):
    if WEB:
        try: window.navigator.clipboard.writeText(text); return True
        except Exception as e: log('clipboard failed', e)
        return False
    try:
        import pygame.scrap  # noqa
    except Exception: pass
    print('SAVE CODE:', text[:80], '...')
    return True


def prompt(message, default=''):
    if WEB:
        try:
            v = window.prompt(message, default)
            return None if v is None else str(v)
        except Exception as e:
            log('prompt failed', e); return None
    return os.environ.get('GLOW_PROMPT', default) or default


def download_png(surface, filename='glowmall-photo.png'):
    import pygame
    path = '/tmp/' + filename if WEB else os.path.join(_NATIVE_DIR, filename)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pygame.image.save(surface, path)
    if not WEB: return path
    try:
        with open(path, 'rb') as f: b64 = base64.b64encode(f.read()).decode()
        a = window.document.createElement('a')
        a.href = 'data:image/png;base64,' + b64
        a.download = filename
        window.document.body.appendChild(a); a.click(); window.document.body.removeChild(a)
        return filename
    except Exception as e:
        log('download failed', e); return None


def http_json(method, url, payload=None):
    """Small synchronous JSON request (used for optional cloud backups)."""
    body = json.dumps(payload) if payload is not None else ''
    if WEB:
        js = ("(function(){try{var x=new XMLHttpRequest();x.open(%s,%s,false);x.setRequestHeader('Content-Type','application/json');"
              "x.send(%s);return x.status+'\\n'+x.responseText}catch(e){return '0\\n'+e}})()") % (json.dumps(method), json.dumps(url), json.dumps(body))
        res = str(window.eval(js))
    else:
        import urllib.request
        base = os.environ.get('GLOW_SERVER', 'http://localhost:8000')
        try:
            req = urllib.request.Request(base + url, data=body.encode() if method == 'POST' else None, method=method,
                                         headers={'Content-Type': 'application/json'})
            with urllib.request.urlopen(req, timeout=10) as r: res = f"{r.status}\n{r.read().decode()}"
        except Exception as e: res = f"0\n{e}"
    status, _, text = res.partition('\n')
    try: data = json.loads(text)
    except Exception: data = {'error': text[:200]}
    return int(status or 0), data


def now(): return time.time()


# ---------------------------------------------------------------- in-page text fields (prompt() is blocked in sandboxed pages)
class DomField:
    """A real HTML <input>/<textarea> laid over the canvas, so phones show their keyboard and paste works."""
    def __init__(self, value='', multiline=False, readonly=False, placeholder=''):
        self.native_value = value; self.el = None
        if not WEB: return
        try:
            doc = window.document
            el = doc.createElement('textarea' if multiline else 'input')
            el.value = value; el.placeholder = placeholder
            if readonly: el.readOnly = True
            if not multiline: el.maxLength = 22
            st = el.style
            for k, v in (('position', 'fixed'), ('zIndex', '2147483000'), ('fontSize', '16px'), ('boxSizing', 'border-box'),
                         ('border', '2px solid #ff69a0'), ('borderRadius', '12px'), ('padding', '8px 12px'), ('background', '#ffffff'),
                         ('color', '#4e2a48'), ('fontFamily', 'system-ui, sans-serif'), ('outline', 'none'), ('resize', 'none'),
                         ('left', '-9999px'), ('top', '0px'), ('width', '10px'), ('height', '10px')):
                setattr(st, k, v)
            doc.body.appendChild(el); self.el = el
            # the game's keyboard handler (SDL) swallows keys at window level, so Backspace and typing never reached
            # the field: stop key events at the field itself (Enter/Escape still reach the game for submit/cancel)
            fid = f"gm-field-{id(self)}"; el.id = fid
            window.eval("(function(){var el=document.getElementById('%s');if(!el)return;"
                        "['keydown','keyup','keypress'].forEach(function(t){el.addEventListener(t,function(e){"
                        "if(e.key!=='Enter'&&e.key!=='Escape')e.stopPropagation();});});})()" % fid)
        except Exception as e:
            log('DomField failed', e); self.el = None

    def place(self, rect, screen_size):
        """rect in logical canvas pixels -> CSS pixels using the canvas' on-page box."""
        if not self.el: return
        try:
            cv = window.canvas.getBoundingClientRect()
            sx = float(cv.width) / screen_size[0]; sy = float(cv.height) / screen_size[1]
            st = self.el.style
            st.left = f"{float(cv.left) + rect[0] * sx:.0f}px"; st.top = f"{float(cv.top) + rect[1] * sy:.0f}px"
            st.width = f"{rect[2] * sx:.0f}px"; st.height = f"{rect[3] * sy:.0f}px"
        except Exception as e:
            log('DomField place failed', e)

    def focus_select(self):
        if self.el:
            try: self.el.focus(); self.el.select()
            except Exception: pass

    def value(self):
        if not self.el: return self.native_value
        try: return str(self.el.value)
        except Exception: return ''

    def close(self):
        if self.el:
            try: self.el.remove()
            except Exception: pass
            self.el = None


class DomImage:
    """Shows a pygame surface as a real <img>, so people can long-press / right-click to save it (downloads are blocked in artifacts)."""
    def __init__(self, surface):
        self.el = None
        if not WEB: return
        try:
            import pygame
            pygame.image.save(surface, '/tmp/glowmall_photo.png')
            with open('/tmp/glowmall_photo.png', 'rb') as f: b64 = base64.b64encode(f.read()).decode()
            el = window.document.createElement('img'); el.src = 'data:image/png;base64,' + b64
            st = el.style
            for k, v in (('position', 'fixed'), ('zIndex', '2147483000'), ('objectFit', 'contain'), ('borderRadius', '14px'),
                         ('boxShadow', '0 10px 40px rgba(120,40,90,.35)'), ('background', '#fff'), ('left', '-9999px'), ('top', '0px')):
                setattr(st, k, v)
            window.document.body.appendChild(el); self.el = el
        except Exception as e:
            log('DomImage failed', e)

    place = DomField.place

    def close(self):
        if self.el:
            try: self.el.remove()
            except Exception: pass
            self.el = None
