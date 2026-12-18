"""Evaluate a local trunk checkpoint on candidate tracks without changing the review queue."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
import torch

from .desk import build
from .trunk_net import Trunks, predict


def crops(folder, middle_only=False):
    digest = build(folder)['source']
    report = json.loads((folder/'report.json').read_text())
    if report['kind'] not in ('flat', 'erp') or 'semantic' in report or 'stem_screen' in report:
        raise ValueError('expected raw preview')
    stream = report['streams'][0]
    frames = {s['frame']: s['image'] for s in stream['samples']}
    for index, track in enumerate(stream['tracks']):
        for i, x in ([track[len(track)//2]] if middle_only else track):
            with Image.open(folder/frames[i]) as im:
                rgb = np.asarray(im.convert('RGB'))
            h, w = rgb.shape[:2]
            y = int(.62*h)
            for size in (48, 96):
                r = size//2
                cols = np.arange(x-r, x+r)
                cols = cols % w if report['kind'] == 'erp' else cols.clip(0, w-1)
                crop = rgb[y-r:y+r, cols]
                yield digest, index, i, x, size, Image.fromarray(crop).resize((96, 96))


def negatives(folders, output):
    """Use only reviewed negative tracks. All middle views must be clear of trunks."""
    output.mkdir(parents=True, exist_ok=False)
    provenance = []
    for folder in folders:
        for digest, index, i, x, size, crop in crops(folder, True):
            file = f'{digest}-{index:04}-{size}.png'
            crop.save(output/file)
            provenance.append(dict(file=file, frame=i, x=x))
    (output/'sources.json').write_text(json.dumps(provenance, indent=2))


def assess(folder, checkpoint):
    torch.set_num_threads(4)
    model = Trunks()
    model.load_state_dict(torch.load(checkpoint, weights_only=True, map_location='cpu')['state'])
    rows, batch = {}, []

    def flush():
        if not batch:
            return
        x = torch.tensor(np.stack([np.asarray(c[-1]) for c in batch]))
        p = predict(model, x.permute(0, 3, 1, 2).float()/127.5-1)
        for (_, index, i, col, size, _), score in zip(batch, p[:, :, 40:56].mean((1, 2))):
            rows.setdefault(index, []).append([i, col, size, float(score)])
        batch.clear()

    for item in crops(folder):
        batch.append(item)
        if len(batch) >= 32:
            flush()
    flush()
    tracks = []
    for index, values in rows.items():
        # A stress-test rule, not a calibrated probability or an inventory decision.
        support = float(np.median([r[3] for r in values]))
        tracks.append(dict(index=index, support=support, passes=support >= .5, views=values))
    return dict(source=build(folder)['source'], model=hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
                tracks=tracks, passed=sum(t['passes'] for t in tracks))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folders', type=Path, nargs='+')
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--reviewed-negatives', type=Path)
    mode.add_argument('--checkpoint', type=Path)
    args = cli.parse_args()
    if args.reviewed_negatives:
        negatives(args.folders, args.reviewed_negatives)
    else:
        print(json.dumps([assess(p, args.checkpoint) for p in args.folders], allow_nan=False))
