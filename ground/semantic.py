"""Optional offline ADE20K evidence screen for ground.video previews."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

import numpy as np
from PIL import Image

from .desk import build, render
from .video import contact
from .relink import suggestions

TREE = (4, 72)
BLOCKER = (12, 20, 80, 83, 102)
WEIGHTS = "0f4df97633cbedd558ecffa3ad228ace5af37e082678390b45a9d22745787c61"
CONFIG = "209caa9091e4632f7c8883c11170cd08ad29af68b23c09590aa4a5befb1a2a7f"


def predictor(folder, threads=4):
    """Use a pinned local checkpoint. Never download or run custom model code."""
    import torch
    from transformers import SegformerForSemanticSegmentation
    for file, digest in [('config.json', CONFIG), ('pytorch_model.bin', WEIGHTS)]:
        if hashlib.sha256((folder / file).read_bytes()).hexdigest() != digest:
            raise ValueError('Unexpected model file: ' + file)
    torch.set_num_threads(threads)
    model = SegformerForSemanticSegmentation.from_pretrained(
        folder, local_files_only=True, use_safetensors=False).eval()

    @torch.inference_mode()
    def predict(image):
        pixels = np.asarray(image.resize((512, 512), Image.Resampling.BILINEAR), dtype=np.float32)/255
        data = (pixels - [.485, .456, .406]) / [.229, .224, .225]
        logits = model(torch.tensor(data.transpose(2, 0, 1)[None], dtype=torch.float32)).logits
        mask = logits[0].argmax(0).numpy().astype(np.uint8)
        return np.array(Image.fromarray(mask).resize(image.size, Image.Resampling.NEAREST))
    return predict


def measure(mask, columns, wrap=False):
    """Report tree support at two heights and likely blocked image intervals."""
    h, w = mask.shape
    tree = np.isin(mask, TREE)
    # A canopy alone should not qualify a dark vertical object as a trunk.
    support = {}
    for x in columns:
        idx = np.arange(x-5, x+6)
        idx = idx % w if wrap else idx[(idx >= 0) & (idx < w)]
        strip = tree[:, idx]
        support[x] = float(min(strip[int(.52*h):int(.70*h)].mean(),
                               strip[int(.70*h):int(.83*h)].mean()))
    blocked = np.isin(mask[int(.42*h):int(.88*h)], BLOCKER).mean(axis=0) >= .28
    edges = np.flatnonzero(np.diff(np.r_[False, blocked, False]))
    spans = [[int(a), int(b)] for a, b in edges.reshape(-1, 2) if b-a >= .045*w]
    # Retain raw labels even when an indoor scene resembles a vehicle.
    outdoor = np.isin(mask, (2, 4, 6, 9, 11, 13, 52, 72)).mean()
    return support, spans if outdoor >= .03 else []


def canopy_support(mask, columns, wrap=False):
    """Foliage overhead can request review but never establishes trunk identity."""
    h, w = mask.shape
    skyward = np.isin(mask[:int(.34*h)], TREE)
    result = {}
    for x in columns:
        idx = np.arange(x-15, x+16)
        idx = idx % w if wrap else idx[(idx >= 0) & (idx < w)]
        result[x] = float(skyward[:, idx].mean())
    return result


def screen(stream, observations, overhead=None):
    records = []
    for track in stream['tracks']:
        votes = [observations[i][x] for i, x in track]
        hits = sum(v >= .5 for v in votes)
        crown = [overhead[i][x] for i, x in track] if overhead else []
        canopy_hint = sum(v >= .4 for v in crown) >= 2
        decision = 'candidate' if hits >= max(3, .6*len(track)) else (
            'review' if max(votes) >= .2 or canopy_hint else 'suppressed')
        records.append(dict(track=track, support=votes, overhead=crown, decision=decision))
    stream['tracks'] = [r['track'] for r in records if r['decision'] == 'candidate']
    stream['semantic_tracks'] = records
    # An uncertain sighting must remain accessible from the existing review UI.
    for record in records:
        if record['decision'] == 'review':
            ids = {i for i, _ in record['track']}
            for sample in stream['samples']:
                if sample['frame'] in ids and 'uncertain trunk' not in sample['flags']:
                    sample['flags'].append('uncertain trunk')
    return {d: sum(r['decision'] == d for r in records)
            for d in ['candidate', 'review', 'suppressed']}


def run(source, output, predict):
    raw = json.loads((source/'report.json').read_text())
    if raw['kind'] not in ('flat', 'erp') or 'semantic' in raw or 'stem_screen' in raw:
        raise ValueError('requires original flat or equirectangular preview')
    digest = build(source)['source']
    output.mkdir(parents=True, exist_ok=False)
    summary = []
    for stream in raw['streams']:
        observations, overhead = {}, {}
        for f in stream['samples']:
            name = f['image']
            shutil.copyfile(source/name, output/name)
            with Image.open(output/name) as img:
                mask = predict(img.convert('RGB'))
                if mask.shape != img.size[::-1] or not np.isin(mask, np.arange(150)).all():
                    raise ValueError('invalid ADE20K labels')
            score, spans = measure(mask, f['columns'], raw['kind'] == 'erp')
            observations[f['frame']] = score
            overhead[f['frame']] = canopy_support(mask, f['columns'], raw['kind'] == 'erp')
            f['possible_blockers_px'] = spans
            if spans:
                f['flags'].append('possible vehicle/person obstruction')
            Image.fromarray(mask.astype('uint8')).save(output/('labels-'+name))
        counts = screen(stream, observations, overhead)
        counts['flagged_samples'] = sum(bool(f['possible_blockers_px']) for f in stream['samples'])
        stream['possible_repeats'] = suggestions(stream, output, raw['kind'] == 'erp')
        counts['possible_repeats'] = len(stream['possible_repeats'])
        summary.append(counts)
        retained = {(i, x) for t in stream['tracks'] for i, x in t}
        for f in stream['samples']:
            f['baseline_columns'] = f['columns']
            f['columns'] = [x for x in f['columns'] if (f['frame'], x) in retained]
    raw['semantic'] = dict(source=digest, model_sha256=WEIGHTS, summary=summary)
    raw['review'].append('Semantic screening only. Inspect skipped tracks and possible blocked views.')
    contact(output, raw['streams'])
    (output/'report.json').write_text(json.dumps(raw, indent=2, allow_nan=False))
    render(output)
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'output', 'model']:
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.source, args.output, predictor(args.model))))
