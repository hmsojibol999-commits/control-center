"""Throwaway A/B: same 40 s, 4 jobs, chunk length 2.5 s vs 1.25 s. run SIZE K | circle | report"""
import json, os, pathlib, sys, time, urllib.request

P = 'gh/hmsojibol999-commits/control-center'
JOBS = 4


def run(size, k):
    sys.path.insert(0, 'scripts')
    os.environ['HTML_PAYLOAD'] = pathlib.Path('ci-data/payload.b64').read_text()
    os.environ['RENDER_WORKERS'] = '4'
    import render_stages as rs
    spec = rs.load()
    tl = json.loads(pathlib.Path('ci-data/timeline.json').read_text(encoding='utf-8'))
    html = pathlib.Path('ci-data/page.html').read_text(encoding='utf-8')
    rs.rh.CHUNK_SECONDS = float(size)
    began = time.time()
    rs.rh.render_frames(html, rs.page_libs(), rs.OUT / 'assets', set(), spec, 40 * tl['fps'], tl['fps'],
                        tl['duration'], rs.OUT / 'silent.mp4', tl['draft'], part=(int(k), JOBS))
    cpu = next((l.split(':', 1)[1].strip() for l in open('/proc/cpuinfo') if l.startswith('model name')), '?')
    res = pathlib.Path('result')
    res.mkdir(exist_ok=True)
    where = 'circle' if os.environ.get('CIRCLECI') else 'github'
    (res / f'{where}_{size}_{k}.json').write_text(json.dumps(
        {'where': where, 'size': size, 'k': int(k), 'seconds': round(time.time() - began), 'cpu': cpu}))


def api(path, data=None):
    req = urllib.request.Request('https://circleci.com/api/v2' + path,
                                 data=None if data is None else json.dumps(data).encode(),
                                 headers={'Circle-Token': os.environ['T'], 'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(req, timeout=60))


def circle():
    p = api(f'/project/{P}/pipeline', {'branch': 'test-circle-chunk'})
    jobs = []
    for _ in range(90):
        time.sleep(10)
        wf = api(f"/pipeline/{p['id']}/workflow")['items']
        if not wf:
            continue
        jobs = api(f"/workflow/{wf[0]['id']}/job")['items']
        if wf[0]['status'] not in ('running', 'failing'):
            break
    print('CircleCI jobs', [j['status'] for j in jobs])
    pathlib.Path('result').mkdir(exist_ok=True)
    for j in jobs:
        for a in api(f"/project/{P}/{j['job_number']}/artifacts")['items']:
            req = urllib.request.Request(a['url'], headers={'Circle-Token': os.environ['T']})
            (pathlib.Path('result') / pathlib.Path(a['path']).name).write_bytes(urllib.request.urlopen(req, timeout=60).read())


def report():
    rows = [json.loads(f.read_text()) for f in pathlib.Path('result').glob('*.json')]
    for where in ('github', 'circle'):
        for size in ('2.5', '1.25'):
            g = [r for r in rows if r['where'] == where and r['size'] == size]
            if g:
                s = sorted(r['seconds'] for r in g)
                print(f"RESULT {where} chunk={size} jobs={len(g)} avg={sum(s)/len(s):.0f}s max={s[-1]}s cpu={sorted({r['cpu'] for r in g})}")


if __name__ == '__main__':
    {'run': run, 'circle': circle, 'report': report}[sys.argv[1]](*sys.argv[2:])
