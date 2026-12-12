"""Shrink the game's assets inside a build stage folder (sources in assets/ are left untouched).

  * music / ambience: re-encoded with libvorbis at a lower bitrate (music ~64 kbps, ambience mono ~45 kbps)
  * fonts: subset to Latin characters the game draws (pyftsubset)
  * PNG atlases: re-saved losslessly with maximum zlib compression

Usage: python tools/slim_assets.py <stage>/assets
"""
import os, subprocess, sys, shutil


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def slim_audio(folder):
    if not shutil.which('ffmpeg'):
        print('slim_assets: ffmpeg not found, audio left as is'); return
    for name in os.listdir(folder):
        if not name.endswith('.ogg'): continue
        src = os.path.join(folder, name); tmp = src + '.tmp.ogg'
        if name.startswith('music_'): args = ['-q:a', '0']
        elif name.startswith('amb_'): args = ['-ac', '1', '-q:a', '-1']
        else: continue   # short sound effects are already tiny
        run(['ffmpeg', '-y', '-i', src, '-c:a', 'libvorbis', *args, '-map_metadata', '-1', tmp])
        if os.path.getsize(tmp) < os.path.getsize(src): os.replace(tmp, src)
        else: os.remove(tmp)


def slim_fonts(folder):
    try:
        from fontTools import subset
    except ImportError:
        print('slim_assets: fonttools not installed, fonts left as is'); return
    for name in os.listdir(folder):
        if not name.endswith('.ttf'): continue
        src = os.path.join(folder, name); tmp = src + '.tmp.ttf'
        subset.main([src, '--unicodes=U+0020-007E,U+00A0-00FF,U+2013-2026,U+2030,U+20AC,U+2122,U+2190-2193,U+2022',
                     '--layout-features=kern,liga', '--no-hinting', '--desubroutinize', f'--output-file={tmp}'])
        if os.path.getsize(tmp) < os.path.getsize(src): os.replace(tmp, src)
        else: os.remove(tmp)


def slim_png(folder):
    from PIL import Image
    for name in os.listdir(folder):
        if not name.endswith('.png'): continue
        src = os.path.join(folder, name); tmp = src + '.tmp.png'
        Image.open(src).save(tmp, optimize=True, compress_level=9)
        if os.path.getsize(tmp) < os.path.getsize(src): os.replace(tmp, src)
        else: os.remove(tmp)


def slim(assets_dir):
    before = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(assets_dir) for f in fs)
    slim_audio(os.path.join(assets_dir, 'audio'))
    slim_fonts(os.path.join(assets_dir, 'fonts'))
    slim_png(os.path.join(assets_dir, 'art'))
    after = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(assets_dir) for f in fs)
    print(f'slim_assets: {before / 1e6:.2f} MB -> {after / 1e6:.2f} MB')


if __name__ == '__main__':
    slim(sys.argv[1])
