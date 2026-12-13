"""Render the game's art to PNGs.

    python tools/export_art.py

The art is drawn with canvas vector shapes in tools/art.js, art_more.js, art_giants.js and art_moves.js. This
script opens tools/export_art.html in headless Chrome or Edge, which draws every sprite,
tile and background layer and posts them back here; they are written to assets/gfx with
a manifest.json the game reads. Run it again after changing the art. Nothing to install
beyond a Chromium-based browser (set DAGSDASH_BROWSER to pick one).
"""
import base64
import functools
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'assets', 'gfx')
TIMEOUT = 300

BROWSERS = [
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    r'C:\Program Files\Google\Chrome\Application\chrome.exe',
    r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
]


def find_browser():
    if os.environ.get('DAGSDASH_BROWSER'):
        return os.environ['DAGSDASH_BROWSER']
    for c in BROWSERS:
        if os.path.isfile(c):
            return c
    for name in ('google-chrome', 'chromium', 'chromium-browser', 'microsoft-edge'):
        if shutil.which(name):
            return shutil.which(name)
    return None


class Handler(http.server.SimpleHTTPRequestHandler):
    out = OUT               # where the pictures go for now
    result = None
    done = threading.Event()
    written = 0

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))))
        if self.path == '/save':
            path = os.path.normpath(os.path.join(self.out, body['file']))
            if not path.startswith(self.out + os.sep):
                self.send_error(400)
                return
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'wb') as f:
                f.write(base64.b64decode(body['data'].split(',', 1)[1]))
            Handler.written += 1
        elif self.path == '/done':
            Handler.result = body
            Handler.done.set()
        self.send_response(204)
        self.end_headers()

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def log_message(self, *args):
        pass


def main():
    browser = find_browser()
    if not browser:
        print('No Chrome or Edge found; set DAGSDASH_BROWSER.')
        return 2
    # drawn beside the old art, which is only replaced once everything has worked
    Handler.out = OUT + '-new'
    shutil.rmtree(Handler.out, ignore_errors=True)
    os.makedirs(Handler.out)
    try:
        return export(browser)
    finally:
        shutil.rmtree(Handler.out, ignore_errors=True)


def export(browser):
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=HERE))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_address[1]}/export_art.html'
    profile = tempfile.mkdtemp(prefix='dagsdash-art-')
    proc = subprocess.Popen([browser, '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
                             '--disable-background-timer-throttling', '--disable-renderer-backgrounding',
                             f'--user-data-dir={profile}', url],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        finished = Handler.done.wait(TIMEOUT)
    finally:
        proc.kill()
        proc.wait()
        server.shutdown()
        shutil.rmtree(profile, ignore_errors=True)
    if not finished:
        print(f'Timed out after {TIMEOUT}s.')
        return 1
    if 'error' in Handler.result:
        print('Export failed in the browser:\n' + Handler.result['error'])
        return 1
    with open(os.path.join(Handler.out, 'manifest.json'), 'w') as f:
        json.dump(Handler.result, f, indent=1, sort_keys=True)
    shutil.rmtree(OUT, ignore_errors=True)
    os.replace(Handler.out, OUT)
    print(f'Wrote {Handler.written} images and manifest.json to {OUT}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
