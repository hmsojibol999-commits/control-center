import json, pathlib, subprocess, urllib.request
from PIL import Image
W = pathlib.Path('/tmp/w'); W.mkdir(exist_ok=True)
def get(url, dst=None):
    b = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'docuvideo-sample'}), timeout=120).read()
    if dst:
        dst.parent.mkdir(parents=True, exist_ok=True); dst.write_bytes(b)
    return b
def files(a): return json.loads(get('https://api.polyhaven.com/files/' + a))
for m in ['jacaranda_tree','island_tree_02','shrub_01','fern_02','brass_pot_01','jug_01','chinese_stool']:
    try:
        g = files(m)['gltf']['1k']['gltf']; get(g['url'], W/'m'/m/'m.gltf')
        for rel, f in g['include'].items(): get(f['url'], W/'m'/m/rel)
    except Exception as e: print('skip', m, e)
for t, n in [('corrugated_iron_02','tin'),('brown_mud_02','mud'),('brown_mud_dry','yard'),('aerial_grass_rock','grass'),('brown_planks_03','wood')]:
    d = files(t)
    for k, s in [('Diffuse','d'),('nor_gl','n'),('Rough','r')]:
        try: get(d[k]['1k']['jpg']['url'], W/'t'/f'{n}_{s}.jpg')
        except Exception as e: print('skip', t, k, e)
get(files('autumn_field_puresky')['hdri']['2k']['hdr']['url'], W/'sky.hdr')
rb = pathlib.Path('/tmp/rb')
subprocess.run(['git','clone','-q','--depth','1','--filter=blob:none','--sparse','https://github.com/microsoft/Microsoft-Rocketbox.git',str(rb)], check=True)
an = 'Assets/Animations/all_animations_max_motextr_static/'
who = {'a':('Male_Adult_15','m_idle_neutral_01'), 'b':('Female_Adult_06','f_idle_neutral_01'), 'c':('Male_Adult_17','m_walk_neutral_01')}
paths = []
for n, (av, a) in who.items(): paths += [f'Assets/Avatars/Adults/{av}/', an + a + '*']
subprocess.run(['git','sparse-checkout','set','--no-cone',*paths], cwd=rb, check=True)
for n, (av, a) in who.items():
    d = rb/'Assets/Avatars/Adults'/av
    (W/'p').mkdir(exist_ok=True)
    (W/'p'/f'{n}.fbx').write_bytes((d/'Export'/f'{av}.fbx').read_bytes())
    hit = sorted((rb/an).glob(a + '*.fbx')) or sorted((rb/an).glob(a[:6] + '*.fbx'))
    print(n, av, 'anim', hit[0].name if hit else None)
    if hit: (W/'p'/f'{n}_anim.fbx').write_bytes(hit[0].read_bytes())
    for t in (d/'Textures').glob('*.tga'):
        part = t.stem.split('_', 1)[1]
        if part.endswith('specular'): continue
        im = Image.open(t); im.thumbnail((1024, 1024))
        if part.startswith('opacity'): im.save(W/'p'/f'{n}_{part}.png')
        else: im.convert('RGB').save(W/'p'/f'{n}_{part}.jpg', quality=92)
print('ok')
