"""Throwaway test: render frames on GitHub + CircleCI together. prep | circle | times"""
import base64, gzip, json, os, pathlib, shutil, subprocess, sys, time, urllib.request, urllib.error
from datetime import datetime

P = 'gh/hmsojibol999-commits/control-center'
BRANCH = 'test-circle-data'
CFG = json.loads(pathlib.Path('.circle-test.json').read_text())
GH, CC = CFG['gh'], CFG['cc']


def sh(*a):
    subprocess.run(a, check=True)


def stage(*a):
    sh(sys.executable, 'scripts/render_stages.py', *map(str, a))


def prep():
    v = json.loads(pathlib.Path('videos/owl-creek-bn.voice.json').read_text(encoding='utf-8'))
    spec = {'html': pathlib.Path('videos/owl-creek-bn.html').read_text(encoding='utf-8'), 'voiceover': v['voiceover'],
            'voice': 'bn-BD-PradeepNeural', 'rate': -6, 'engine': 'edge', 'width': 1920, 'height': 1080, 'fps': 30,
            'draft': True, 'music': 'default', 'music_volume': 0.35, 'sfx': [], 'assets': [], 'preview': False,
            'preview_times': [], 'sound_preset': 'rec_cinematic'}
    payload = base64.b64encode(gzip.compress(json.dumps(spec).encode())).decode()
    os.environ['HTML_PAYLOAD'] = payload
    out = pathlib.Path('out')
    stage('plan')
    plan = json.loads((out / 'plan.json').read_text())
    for k in range(len(plan['shards'])):
        stage('voice', k)
        (out / 'parts').mkdir(exist_ok=True)
        shutil.move(str(out / 'shard'), str(out / 'parts' / f'voice-{k}'))
    stage('timeline')
    (out / 'payload.b64').write_text(payload)
    if not CC:
        return
    data = pathlib.Path('ci-data')
    (data / 'assets').mkdir(parents=True, exist_ok=True)
    for name in ('timeline.json', 'page.html', 'payload.b64'):
        shutil.copy(out / name, data / name)
    (data / 'assets' / '.keep').write_text('')
    image = 'ghcr.io/hmsojibol999-commits/docuvideo-render:dev'
    cmd = ('mkdir -p out && cp -r ci-data/. out/ && HTML_PAYLOAD=$(cat ci-data/payload.b64) RENDER_WORKERS=4 '
           f'python3 scripts/render_stages.py frames $(({GH} + << parameters.k >>)) {GH + CC}')
    config = {'version': 2.1, 'jobs': {'frames': {'docker': [{'image': image}], 'resource_class': CFG['cls'],
              'parameters': {'k': {'type': 'integer'}},
              'steps': ['checkout', {'run': {'command': cmd, 'no_output_timeout': '20m'}},
                        {'store_artifacts': {'path': 'out/chunks', 'destination': 'chunks'}}]}},
              'workflows': {'render': {'jobs': [{'frames': {'matrix': {'parameters': {'k': list(range(CC))}}}}]}}}
    pathlib.Path('.circleci/config.yml').write_text(json.dumps(config, indent=1))
    sh('git', 'config', 'user.name', 'circle-test')
    sh('git', 'config', 'user.email', 'circle-test@users.noreply.github.com')
    sh('git', 'checkout', '-B', BRANCH)
    sh('git', 'add', '-f', 'ci-data', '.circleci/config.yml')
    sh('git', 'commit', '-qm', 'test data for CircleCI')
    sh('git', 'push', '-f', 'origin', BRANCH)


def api(path, data=None):
    req = urllib.request.Request('https://circleci.com/api/v2' + path,
                                 data=None if data is None else json.dumps(data).encode(),
                                 headers={'Circle-Token': os.environ['T'], 'Content-Type': 'application/json'})
    for attempt in range(4):
        try:
            return json.load(urllib.request.urlopen(req, timeout=60))
        except urllib.error.HTTPError as e:
            sys.exit(f'CircleCI HTTP {e.code} {path} {e.read()[:300]}')
        except OSError:
            if data is not None or attempt == 3:
                raise
            time.sleep(10)


def ts(s):
    return datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()


def circle():
    began = time.time()
    p = api(f'/project/{P}/pipeline', {'branch': BRANCH})
    jobs = []
    for _ in range(270):
        time.sleep(10)
        info = api(f"/pipeline/{p['id']}")
        if info.get('errors'):
            sys.exit(f"CircleCI config error {info['errors']}")
        wf = api(f"/pipeline/{p['id']}/workflow")['items']
        if not wf:
            continue
        jobs = api(f"/workflow/{wf[0]['id']}/job")['items']
        count = {s: sum(j['status'] == s for j in jobs) for s in {j['status'] for j in jobs}}
        print(wf[0]['status'], count, flush=True)
        if wf[0]['status'] not in ('running', 'failing'):
            break
    done = [(ts(j['started_at']), ts(j['stopped_at'])) for j in jobs if j.get('started_at') and j.get('stopped_at')]
    bad = [j['status'] for j in jobs if j['status'] != 'success']
    if bad or len(done) != CC:
        sys.exit(f'RESULT CircleCI failed: {len(done)} finished, not successful {bad[:5]}')
    folder = pathlib.Path('out/chunks')
    folder.mkdir(parents=True, exist_ok=True)
    for j in jobs:
        for a in api(f"/project/{P}/{j['job_number']}/artifacts")['items']:
            req = urllib.request.Request(a['url'], headers={'Circle-Token': os.environ['T']})
            (folder / pathlib.Path(a['path']).name).write_bytes(urllib.request.urlopen(req, timeout=120).read())
    peak = max(sum(a <= s < b for a, b in done) for s, _ in done)
    d = sorted(b - a for a, b in done)
    print(f'RESULT circle jobs={len(done)} peak={peak} wall={max(b for _, b in done) - min(a for a, _ in done):.0f}s '
          f'job_min={d[0]:.0f}s job_max={d[-1]:.0f}s job_sum={sum(d):.0f}s trigger_to_downloaded={time.time() - began:.0f}s')


def times():
    raw = subprocess.check_output(['curl', '-s', '-H', f"Authorization: Bearer {os.environ['GH_TOKEN']}",
                                   f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}/jobs?per_page=100"])
    jobs = [j for j in json.loads(raw)['jobs'] if j['name'].startswith('Frames') and j['completed_at']]
    d = sorted(ts(j['completed_at']) - ts(j['started_at']) for j in jobs)
    wall = max(ts(j['completed_at']) for j in jobs) - min(ts(j['started_at']) for j in jobs)
    print(f'RESULT github jobs={len(d)} wall={wall:.0f}s job_min={d[0]:.0f}s job_max={d[-1]:.0f}s')


{'prep': prep, 'circle': circle, 'times': times}[sys.argv[1]]()
