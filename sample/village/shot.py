import functools, http.server, threading, time
from playwright.sync_api import sync_playwright
T = '/opt/libs/node_modules/three'
class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.js': 'text/javascript'}
    def log_message(self, *a): pass
    def translate_path(self, path):
        u = path.split('?')[0].lstrip('/') or 'page.html'
        if u == 'three/module.js': return T + '/build/three.module.js'
        if u.startswith('three/addons/'): return T + '/examples/jsm/' + u[13:]
        return '/w/' + u
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8000), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    pg = b.new_page(viewport={'width':1920,'height':1080}, device_scale_factor=1.5)
    log = []
    pg.on('console', lambda m: log.append(m.text[:150])); pg.on('pageerror', lambda e: log.append('ERR ' + str(e)[:300]))
    t = time.time(); pg.goto('http://127.0.0.1:8000/')
    try:
        pg.wait_for_function('window.DONE', timeout=600000)
        print('load+first render s', round(time.time()-t))
        t = time.time(); pg.evaluate('window.draw()'); pg.screenshot(path='/o/village.jpg', type='jpeg', quality=92, scale='css', timeout=600000)
        print('one frame s', round(time.time()-t, 1))
    finally:
        print('\n'.join([x for x in log if 'THREE' not in x][:30]))
