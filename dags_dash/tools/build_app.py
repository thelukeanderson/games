"""Make Dag's Dash a program to double-click: no Python, no terminal.

    pip install pyinstaller pygame
    python3 tools/build_app.py

It builds for the computer it runs on, so run it on a Mac for the Mac app, on Windows for the
.exe and on a Raspberry Pi for the Pi. The result, and a zip of it to send to people, are put in
dist/. docs/sharing.md says what to tell them.
"""
import os
import platform
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, 'dist')
NAME = 'Dags Dash'
BUNDLE_ID = 'no.dagsdash.game'
ICON_SIZES = (16, 32, 64, 128, 256, 512, 1024)


def icon_picture(size):
    """Dag on a starry blue tile, size pixels across."""
    import json

    import pygame
    gfx = os.path.join(ROOT, 'assets', 'gfx')
    with open(os.path.join(gfx, 'manifest.json')) as f:
        m = json.load(f)['styles']['norway']['sprites']['hero_card_stand']
    strip = pygame.image.load(os.path.join(gfx, m['file']))
    dag = strip.subsurface((0, 0, m['w'], m['h']))
    s = pygame.Surface((1024, 1024), pygame.SRCALPHA)
    tile = pygame.Rect(100, 100, 824, 824)
    pygame.draw.rect(s, (24, 52, 104), tile, border_radius=185)
    pygame.draw.circle(s, (255, 214, 120), (680, 350), 92)
    snow = pygame.Surface((1024, 1024), pygame.SRCALPHA)
    pygame.draw.rect(snow, (255, 255, 255), tile, border_radius=185)
    hills = pygame.Surface((1024, 1024), pygame.SRCALPHA)
    pygame.draw.polygon(hills, (92, 124, 176), [(60, 760), (330, 380), (560, 720), (720, 500), (980, 780), (980, 1000), (60, 1000)])
    pygame.draw.polygon(hills, (244, 248, 255), [(330, 380), (250, 492), (330, 470), (400, 484)])
    pygame.draw.ellipse(hills, (244, 248, 255), (-60, 730, 1140, 500))
    hills.blit(snow, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    s.blit(hills, (0, 0))
    k = 620 / dag.get_height()
    dag = pygame.transform.smoothscale(dag, (round(dag.get_width() * k), 620))
    s.blit(dag, (500 - dag.get_width() // 2, 225))
    return pygame.transform.smoothscale(s, (size, size)) if size != 1024 else s


def make_icon(folder):
    """The icon file this kind of computer wants, or None where programs have none."""
    import pygame
    if sys.platform == 'darwin':
        pics = os.path.join(folder, 'dag.iconset')
        os.makedirs(pics)
        for n in ICON_SIZES:
            pic = icon_picture(n)
            if n < 1024:
                pygame.image.save(pic, os.path.join(pics, f'icon_{n}x{n}.png'))
            if n > 16:
                pygame.image.save(pic, os.path.join(pics, f'icon_{n // 2}x{n // 2}@2x.png'))
        out = os.path.join(folder, 'dag.icns')
        subprocess.run(['iconutil', '-c', 'icns', pics, '-o', out], check=True)
        return out
    if os.name == 'nt':
        import struct
        png = os.path.join(folder, 'dag.png')
        pygame.image.save(icon_picture(256), png)
        with open(png, 'rb') as f:
            data = f.read()
        out = os.path.join(folder, 'dag.ico')
        with open(out, 'wb') as f:      # an .ico may simply hold one PNG
            f.write(struct.pack('<HHHBBBBHHII', 0, 1, 1, 0, 0, 0, 0, 1, 32, len(data), 22) + data)
        return out
    return None


def command(work, icon):
    """What to ask PyInstaller for."""
    out = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--windowed', '--onedir', '--name', NAME,
           '--distpath', DIST, '--workpath', os.path.join(work, 'build'), '--specpath', work]
    for folder in ('assets', 'levels'):
        out += ['--add-data', os.path.join(ROOT, folder) + os.pathsep + folder]
    if icon:
        out += ['--icon', icon]
    if sys.platform == 'darwin':
        out += ['--osx-bundle-identifier', BUNDLE_ID]
    return out + [os.path.join(ROOT, 'main.py')]


def package():
    """Zip what was built, named for the kind of computer it runs on."""
    kind = {'darwin': 'mac', 'win32': 'windows'}.get(sys.platform, 'linux')
    base = os.path.join(DIST, f'Dags-Dash-{kind}-{platform.machine().lower()}')
    if sys.platform == 'darwin':
        # ditto keeps the links and the signature inside an app, which a plain zip breaks
        subprocess.run(['ditto', '-c', '-k', '--keepParent', os.path.join(DIST, NAME + '.app'), base + '.zip'], check=True)
        return base + '.zip'
    return shutil.make_archive(base, 'zip' if os.name == 'nt' else 'gztar', DIST, NAME)


def main():
    work = tempfile.mkdtemp(prefix='dagsdash-build-')
    try:
        subprocess.run(command(work, make_icon(work)), check=True, cwd=work)
        path = package()
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print(f'Built {path} ({os.path.getsize(path) / 1e6:.0f} MB)')


if __name__ == '__main__':
    main()
