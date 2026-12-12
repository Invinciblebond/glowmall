"""Music (streamed with crossfades), ambience loops and sound effects."""
import pygame
from .assets import path
from .platform_io import log


class Audio:
    def __init__(self, settings):
        self.settings = settings
        self.ok = False
        self.track = None; self.want = None; self.switch_t = 0.0
        self.sounds = {}; self.amb = {}; self.amb_ch = {}
        try:
            if not pygame.mixer.get_init(): pygame.mixer.init(44100, -16, 2, 1024)
            pygame.mixer.set_num_channels(16)
            for n in ('click', 'pop', 'coin', 'register', 'sparkle', 'levelup', 'build', 'error', 'door', 'camera', 'notify', 'meow'):
                self.sounds[n] = pygame.mixer.Sound(path('audio', f'sfx_{n}.ogg'))
            for n in ('crowd', 'rain'):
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
