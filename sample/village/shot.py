import mimetypes, pathlib, time
from playwright.sync_api import sync_playwright
W = pathlib.Path('/w'); T = pathlib.Path('/opt/libs/node_modules/three'); O = 'http://v.test/'
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    pg = b.new_page(viewport={'width':1920,'height':1080}, device_scale_factor=1.5)
    log = []
    pg.on('console', lambda m: log.append(m.text[:150])); pg.on('pageerror', lambda e: log.append('ERR ' + str(e)[:300]))
    def route(r):
        u = r.request.url[len(O):].split('?')[0] or 'page.html'
        if u.startswith('three/'): f = T/'build/three.module.js' if u == 'three/module.js' else T/'examples/jsm'/u[len('three/addons/'):]
        else: f = W/u
        if not f.is_file(): return r.fulfill(status=404, body='')
        k = 'text/javascript' if f.suffix == '.js' else mimetypes.guess_type(str(f))[0] or 'application/octet-stream'
        r.fulfill(path=str(f), content_type=k)
    pg.route('**/*', route)
    t = time.time(); pg.goto(O)
    try: pg.wait_for_function('window.DONE', timeout=600000)
    except Exception as e: print('timeout', str(e)[:100])
    print('load+first render s', round(time.time()-t))
    t = time.time(); pg.evaluate('window.draw && window.draw()'); pg.screenshot(path='/o/village.jpg', type='jpeg', quality=92, scale='css', timeout=600000)
    print('one frame s', round(time.time()-t, 1))
    print('\n'.join([x for x in log if 'THREE' not in x][:25]))
