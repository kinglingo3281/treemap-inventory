"""Build a reproducible, species-disjoint sample from local VOC trunk photo pairs."""
import argparse
import hashlib
import json
from pathlib import Path
import random

import numpy as np
from PIL import Image


def select(images):
    groups = {}
    for path in sorted(images.glob('*.jpg')):
        name, sep, suffix = path.stem.partition('_trunk')
        if not sep or not name:
            raise ValueError(f'unexpected name: {path.name}')
        groups.setdefault(name, []).append(path)
    if len(groups) != 29 or min(map(len, groups.values())) < 10:
        raise ValueError('need 29 groups with at least ten photos each')
    for i, (group, paths) in enumerate(sorted(groups.items())):
        split = ('test', 'validation', 'train', 'train', 'train', 'train')[i % 6]
        for path in random.Random(group).sample(paths, 10):
            yield split, group, path


def read_pair(path, mask):
    with Image.open(path) as src, Image.open(mask) as labels:
        if src.size != labels.size or labels.mode not in ('P', 'L'):
            raise ValueError(f'expected aligned indexed annotation for {path.name}')
        src.draft('RGB', (256, 256))
        rgb = src.convert('RGB').resize((128, 128), Image.Resampling.BILINEAR)
        ids = np.asarray(labels.resize(rgb.size, Image.Resampling.NEAREST))
        if ids.max() > 29 or not ids.any():
            raise ValueError(f'invalid annotation: {mask.name}')
        return np.dstack([np.asarray(rgb), (ids > 0).astype(np.uint8)])


def prepare(images, masks, out):
    out.mkdir(parents=True, exist_ok=False)
    seen, manifest = set(), []
    for split, group, path in select(images):
        mask = masks/(path.stem+'.png')
        sample = read_pair(path, mask)
        fingerprint = hashlib.sha256(sample[:, :, :3].tobytes()).hexdigest()
        if fingerprint in seen:
            raise ValueError('duplicate image '+path.name)
        seen.add(fingerprint)
        np.save(out/(fingerprint+'.npy'), sample, allow_pickle=False)
        manifest.append(dict(split=split, species=group, file=path.name, key=fingerprint,
                             mask_sha256=hashlib.sha256(mask.read_bytes()).hexdigest()))
    (out/'manifest.json').write_text(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('images', 'masks', 'output'):
        cli.add_argument(key, type=Path)
    args = cli.parse_args()
    prepare(args.images, args.masks, args.output)
