"""Offline regression against locally supplied, hash-checked walking fixtures."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from zipfile import ZipFile

from .replay import FILES
from .semantic import predictor, run as screen
from .video import run as decode


def sources(folder, work, urban):
    for name, kind, stride in [('pano.mp4', 'erp', 10), ('sample-5s.mp4', 'flat', 10)]:
        path = folder/name
        blob = path.read_bytes()
        if hashlib.sha1(f'blob {len(blob)}\0'.encode()+blob).hexdigest() != FILES[name][0]:
            raise ValueError('wrong fixture: '+name)
        yield path, kind, stride
    if urban is None:
        return
    with urban.open('rb') as fh:
        if hashlib.file_digest(fh, 'md5').hexdigest() != '98fc2cd3b807ac3b89816b67c129ee5e':
            raise ValueError('expected UrbanEgo run 8')
    with ZipFile(urban) as archive, archive.open('run8_20260714_174138/rgb.mp4') as src:
        with (work/'rgb.mp4').open('wb') as dest:
            shutil.copyfileobj(src, dest)
    for start in [26, 98, 106, 204]:
        path = work/f'u{start}.mp4'
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', str(start),
                        '-i', str(work/'rgb.mp4'), '-t', '8', '-an', '-threads', '2',
                        '-c:v', 'libx264', '-crf', '17', str(path)], check=True, timeout=180)
        yield path, 'flat', 4


def checks(name, records):
    if name == 'pano':
        return len(records) == 8 and all(t['decision'] == 'suppressed' for t in records)
    if name == 'sample-5s':
        return all(any(t['decision'] == 'candidate' and len(t['track']) == 18
                       and abs(t['track'][0][1]-x) <= 6 for t in records) for x in [369, 423])
    if name == 'u106':
        return any(t['decision'] != 'suppressed' and any(
            i == 8 and abs(x-310) <= 10 for i, x in t['track']) for t in records)
    return None


def benchmark(folder, model, work, urban=None):
    predict = predictor(model)
    work.mkdir(parents=True, exist_ok=False)
    results = {}
    for clip, mode, stride in sources(folder, work, urban):
        name = clip.stem
        baseline, gated = work/(name+'-raw'), work/(name+'-screen')
        stream = decode(clip, baseline, mode, stride)['streams'][0]
        counts = screen(baseline, gated, predict)[0]
        records = json.loads((gated/'report.json').read_text())['streams'][0]['semantic_tracks']
        results[name] = dict(baseline=len(stream['tracks']), samples=len(stream['samples']),
                             **counts, regression=checks(name, records))
        print(name, results[name], flush=True)
    (work/'benchmark.json').write_text(json.dumps(results, indent=2))
    return all(row['regression'] is not False for row in results.values())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['fixtures', 'model', 'output']:
        parser.add_argument(key, type=Path)
    parser.add_argument('--urban', type=Path, help='optional original UrbanEgo run 8 zip')
    args = parser.parse_args()
    raise SystemExit(0 if benchmark(args.fixtures, args.model, args.output, args.urban) else 1)
