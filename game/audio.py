"""Music (crossfaded loops), ambience loops and sound effects.

Native builds use SDL_mixer. In the browser, SDL's audio runs through a ScriptProcessorNode fed from the game's main
thread, so every busy frame starves it and music crackles/stutters (worst on Windows PCs and phones). The web build
therefore plays everything with the browser's own Web Audio engine (WebAudio below), which mixes on its own audio
thread: decoded buffers, gain-node crossfades and gapless loops, unaffected by frame-rate hitches.
"""
import os
import pygame
from .assets import path
from .platform_io import log, WEB

SFX = ('click', 'pop', 'coin', 'register', 'sparkle', 'levelup', 'build', 'error', 'door', 'camera', 'notify', 'meow')
AMB = ('crowd', 'rain')
MUSIC = ('day', 'night', 'studio')


class NativeAudio:
    def __init__(self, settings):
        self.settings = settings
        self.ok = False
        self.track = None; self.want = None; self.switch_t = 0.0
        self.sounds = {}; self.amb = {}; self.amb_ch = {}
        try:
            if not pygame.mixer.get_init(): pygame.mixer.init(44100, -16, 2, 1024)
            pygame.mixer.set_num_channels(16)
            for n in SFX:
                self.sounds[n] = pygame.mixer.Sound(path('audio', f'sfx_{n}.ogg'))
            for n in AMB:
                self.amb[n] = pygame.mixer.Sound(path('audio', f'amb_{n}.ogg'))
            self.ok = True
        except Exception as e:
            log('audio disabled:', e)
        self._last_sfx = {}

    def sfx(self, name, vol=1.0):
        if not self.ok or name not in self.sounds: return
        import time
        t = time.time()
        if t - self._last_sfx.get(name, 0) < 0.06: return
        self._last_sfx[name] = t
        s = self.sounds[name]; s.set_volume(max(0.0, min(1.0, vol * self.settings['sfx'])))
        s.play()

    def music(self, name):
        self.want = name

    def update(self, dt, ambience):
        if not self.ok: return
        vol = self.settings['music']
        try:
            if self.want != self.track:
                if self.track is None or not pygame.mixer.music.get_busy():
                    pygame.mixer.music.load(path('audio', f'music_{self.want}.ogg'))
                    pygame.mixer.music.set_volume(vol * 0.55)
                    pygame.mixer.music.play(-1, fade_ms=1500)
                    self.track = self.want
                elif self.switch_t <= 0:
                    pygame.mixer.music.fadeout(900); self.switch_t = 1.0
            if self.switch_t > 0:
                self.switch_t -= dt
                if self.switch_t <= 0 and self.want != self.track:
                    pygame.mixer.music.load(path('audio', f'music_{self.want}.ogg'))
                    pygame.mixer.music.set_volume(vol * 0.55)
                    pygame.mixer.music.play(-1, fade_ms=1500); self.track = self.want
            else:
                pygame.mixer.music.set_volume(vol * 0.55)
            for name, level in ambience.items():
                ch = self.amb_ch.get(name)
                target = level * self.settings['sfx'] * (1.0 if self.settings.get('ambience', True) else 0.0)
                if target > 0.01 and (ch is None or not ch.get_busy()):
                    ch = self.amb[name].play(-1); self.amb_ch[name] = ch
                    if ch: ch.set_volume(0)
                if ch:
                    cur = ch.get_volume(); nv = cur + (target - cur) * min(1, dt * 1.5)
                    ch.set_volume(nv)
                    if target <= 0.01 and nv < 0.02: ch.stop(); self.amb_ch[name] = None
        except Exception as e:
            log('audio update failed', e); self.ok = False


WEB_AUDIO_JS = r"""
(function () {
  if (window.GM_AUDIO !== undefined) return;
  var AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) { window.GM_AUDIO = null; return; }
  var ctx; try { ctx = new AC({ latencyHint: 'playback' }); } catch (e) { ctx = new AC(); }
  var master = ctx.createGain(); master.connect(ctx.destination);
  var bufs = {}, pending = {}, paths = {}, music = { name: null, src: null, gain: null }, musicVol = 0.5, amb = {}, ambWant = {};
  // browsers only start audio after a tap/click/key: resume on every user gesture (cheap when already running)
  function unlock() { if (ctx.state !== 'running') { try { ctx.resume(); } catch (e) {} } }
  ['pointerdown', 'touchstart', 'touchend', 'mousedown', 'keydown'].forEach(function (t) { document.addEventListener(t, unlock, true); });
  document.addEventListener('visibilitychange', function () { try { if (document.hidden) ctx.suspend(); else ctx.resume(); } catch (e) {} });
  // loop points: skip encoder padding (near-silent samples) at the very start/end so loops are seamless
  function loopPoints(b) {
    var n = b.length, lim = Math.min(4096, n >> 3), th = 2e-4, s0 = 0, e0 = n;
    var ch = []; for (var c = 0; c < b.numberOfChannels; c++) ch.push(b.getChannelData(c));
    function loud(i) { for (var c = 0; c < ch.length; c++) if (Math.abs(ch[c][i]) > th) return true; return false; }
    while (s0 < lim && !loud(s0)) s0++;
    while (n - e0 < lim && e0 > s0 + 1 && !loud(e0 - 1)) e0--;
    return [s0 / b.sampleRate, e0 / b.sampleRate];
  }
  function load(name) {
    if (bufs[name]) return Promise.resolve(bufs[name]);
    if (pending[name]) return pending[name];
    var p = paths[name]; if (!p) return Promise.reject(new Error('no file for ' + name));
    var data; try { data = (window.FS || Module.FS).readFile(p); } catch (e) { return Promise.reject(e); }
    var ab = data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength);
    pending[name] = new Promise(function (ok, bad) { ctx.decodeAudioData(ab, ok, bad); }).then(function (b) {
      b.gm_loop = loopPoints(b); bufs[name] = b; delete pending[name]; return b;
    }, function (e) { delete pending[name]; throw e; });
    return pending[name];
  }
  function loopSource(b, gainValue) {
    var s = ctx.createBufferSource(); s.buffer = b; s.loop = true; s.loopStart = b.gm_loop[0]; s.loopEnd = b.gm_loop[1];
    var g = ctx.createGain(); g.gain.value = gainValue; s.connect(g); g.connect(master); s.start(0, b.gm_loop[0]);
    return { src: s, gain: g };
  }
  window.GM_AUDIO = {
    ok: true,
    state: function () { return { ctx: ctx.state, rate: ctx.sampleRate, music: music.name, playing: !!music.src, decoded: Object.keys(bufs).length, amb: Object.keys(amb) }; },
    path: function (name, p) { paths[name] = p; },
    preload: function (name) { load(name).catch(function (e) { console.warn('[glowmall] audio', name, e); }); },
    sfx: function (name, vol) {
      var b = bufs[name]; if (!b) { this.preload(name); return; }
      if (ctx.state !== 'running') return;
      var s = ctx.createBufferSource(); s.buffer = b; var g = ctx.createGain(); g.gain.value = vol;
      s.connect(g); g.connect(master); s.start(0, b.gm_loop[0]);
    },
    music: function (name, vol) {
      musicVol = vol;
      if (music.name === name) { if (music.gain) music.gain.gain.setTargetAtTime(vol, ctx.currentTime, 0.15); return; }
      music.name = name; var my = name;
      load(name).then(function (b) {
        if (music.name !== my) return;
        var t = ctx.currentTime;
        if (music.src) {   // crossfade: old track out over 0.9 s
          var og = music.gain, os = music.src;
          og.gain.cancelScheduledValues(t); og.gain.setValueAtTime(og.gain.value, t); og.gain.linearRampToValueAtTime(0, t + 0.9);
          try { os.stop(t + 1.0); } catch (e) {}
        }
        var m = loopSource(b, 0);
        m.gain.gain.setValueAtTime(0, t); m.gain.gain.linearRampToValueAtTime(musicVol, t + 1.5);
        music.src = m.src; music.gain = m.gain;
      }).catch(function (e) { console.warn('[glowmall] music', name, e); });
    },
    musicVolume: function (v) { musicVol = v; if (music.gain) music.gain.gain.setTargetAtTime(v, ctx.currentTime, 0.15); },
    amb: function (name, level) {
      var a = amb[name], self = this; ambWant[name] = level;
      if (!a && level > 0.01) {
        var b = bufs[name];
        if (!b) { load(name).then(function () { if (ambWant[name] > 0.01 && !amb[name]) self.amb(name, ambWant[name]); }, function () {}); return; }
        a = amb[name] = loopSource(b, 0);
      }
      if (!a) return;
      a.gain.gain.setTargetAtTime(level, ctx.currentTime, 0.5);
      if (level <= 0.01) { try { a.src.stop(ctx.currentTime + 3); } catch (e) {} delete amb[name]; }
    }
  };
})();
"""


class WebAudio:
    """Browser build: all sound through the Web Audio API (see module docstring)."""
    def __init__(self, settings):
        self.settings = settings
        self.ok = False; self.want = None; self._sent = (None, None); self._amb = {}
        self._last_sfx = {}
        try:
            # no SDL audio in the browser: its ScriptProcessorNode is what crackled (pygame.init() may have opened it)
            try:
                if pygame.mixer.get_init(): pygame.mixer.quit()
            except Exception:
                pass
            from platform import window
            window.eval(WEB_AUDIO_JS)
            A = window.GM_AUDIO
            if not A: raise RuntimeError('Web Audio not available')
            def file(stem):   # web builds ship MP3 (decodes in every browser, incl. iPhone Safari); OGG as a fallback
                for ext in ('mp3', 'ogg'):
                    p = path('audio', f'{stem}.{ext}')
                    if os.path.exists(p): return os.path.abspath(p)
                return None
            for kind, names in (('sfx', SFX), ('amb', AMB), ('music', MUSIC)):
                for n in names:
                    f = file(f'{kind}_{n}')
                    if f: A.path(f'{kind}:{n}', f)
            for n in SFX: A.preload(f'sfx:{n}')
            for n in AMB: A.preload(f'amb:{n}')
            A.preload('music:day')
            self.A = A; self.ok = True
        except Exception as e:
            log('web audio disabled:', e)

    def sfx(self, name, vol=1.0):
        if not self.ok: return
        import time
        t = time.time()
        if t - self._last_sfx.get(name, 0) < 0.06: return
        self._last_sfx[name] = t
        self.A.sfx(f'sfx:{name}', max(0.0, min(1.0, vol * self.settings['sfx'])))

    def music(self, name):
        self.want = name

    def update(self, dt, ambience):
        if not self.ok: return
        try:
            vol = round(self.settings['music'] * 0.55, 3)
            if self.want and (self.want, vol) != self._sent:   # only talk to JS when something changed
                if self.want != self._sent[0]: self.A.music(f'music:{self.want}', vol)
                else: self.A.musicVolume(vol)
                self._sent = (self.want, vol)
            on = 1.0 if self.settings.get('ambience', True) else 0.0
            for name, level in ambience.items():
                target = round(level * self.settings['sfx'] * on, 2)
                if abs(target - self._amb.get(name, -1)) >= 0.02 or (target <= 0.01 < self._amb.get(name, 0)):
                    self.A.amb(f'amb:{name}', target); self._amb[name] = target
        except Exception as e:
            log('web audio update failed', e); self.ok = False


Audio = WebAudio if WEB else NativeAudio
