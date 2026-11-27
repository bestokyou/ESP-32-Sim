# Stage 1: render marker GLBs at each slide's camera angle and record where each part lands.
import json, subprocess, os, sys
from PIL import Image
from views import VIEWS

S = os.path.dirname(os.path.abspath(__file__))
MK = os.environ.get('MK', os.path.join(S, 'mk'))
OUT = os.environ.get('CALIB_OUT', os.path.join(S, 'calib'))
os.makedirs(OUT, exist_ok=True)
cache_path = os.path.join(S, 'calib.json')
cache = json.load(open(cache_path)) if os.path.exists(cache_path) else {}

jobs = []
for v in VIEWS:
    for g in v.get('parts', []):
        key = f"{v['rx']}_{v['ry']}_{v['rz']}_{g}"
        if key in cache: continue
        jobs.append({'n': key, 'glb': os.path.join(MK, g + '.glb'), 'rx': v['rx'], 'ry': v['ry'], 'rz': v['rz']})
    key = f"{v['rx']}_{v['ry']}_{v['rz']}_esp32"
    if key not in cache and not any(j['n'] == key for j in jobs):
        jobs.append({'n': key, 'glb': os.path.join(MK, 'esp32.glb'), 'rx': v['rx'], 'ry': v['ry'], 'rz': v['rz']})

print(len(jobs), 'renders needed')
if jobs:
    cfg = os.path.join(S, 'calib_jobs.json')
    json.dump(jobs, open(cfg, 'w'))
    r = subprocess.run(['pwsh.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(S, 'render.ps1'),
                        '-cfg', cfg, '-outdir', OUT], capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr); sys.exit(1)
    fr = json.loads(r.stdout.strip().splitlines()[-1]); fr = fr if isinstance(fr, list) else [fr]; frames = {f['n']: f for f in fr}
    for j in jobs:
        im = Image.open(os.path.join(OUT, j['n'] + '.png')).convert('RGB')
        W, H = im.size
        px = im.load()
        xs, ys = [], []
        for y in range(0, H):
            for x in range(0, W):
                r_, g_, b_ = px[x, y]
                if r_ > 170 and b_ > 170 and g_ < 110 and r_ - g_ > 100:
                    xs.append(x); ys.append(y)
        f = frames[j['n']]
        if not xs:
            print('NO MARKER', j['n']); cache[j['n']] = {'cx': None, 'fl': f['fl'], 'ft': f['ft'], 'fw': f['fw'], 'fh': f['fh']}; continue
        xs.sort(); ys.sort()
        cache[j['n']] = {'cx': sum(xs) / len(xs), 'cy': sum(ys) / len(ys),
                         'x0': xs[int(len(xs) * .02)], 'x1': xs[int(len(xs) * .98) - 1],
                         'y0': ys[int(len(ys) * .02)], 'y1': ys[int(len(ys) * .98) - 1],
                         'n': len(xs), 'fl': f['fl'], 'ft': f['ft'], 'fw': f['fw'], 'fh': f['fh']}
    json.dump(cache, open(cache_path, 'w'), indent=1)
print('done')
