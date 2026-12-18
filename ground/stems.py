"""Experimental multi-height stem proposals on level perspective previews."""
import numpy as np
from scipy.ndimage import uniform_filter1d, maximum_filter1d


def propose(image):
    """Find vertically persistent dark ridges with broader, textured support above."""
    a = np.asarray(image.convert('RGB'), dtype=np.float32)
    h, w = a.shape[:2]
    if (w, h) != (768, 432):
        raise ValueError('use a flat ground.video preview')
    gray = a.mean(2)
    strength = np.zeros(w)
    for gap in (7, 13, 22, 34):
        mid = uniform_filter1d(gray, max(3, gap//2), axis=1)
        contrast = np.minimum(np.roll(mid, gap, 1), np.roll(mid, -gap, 1)) - mid
        votes = (contrast > 24) & (mid < 145)
        votes[:, :gap] = votes[:, -gap:] = False
        for top in (.31, .37, .41, .45, .49, .55, .63):
            support = votes[int(h*top):int(h*(top+.11))].mean(0)
            strength = np.maximum(strength, support)
    # A single thin pole against the sky lacks broad overhead cover.
    upper = a[:int(h*.36)]
    dark = (upper.mean(2) < 105) & (upper[..., 1] >= upper[..., 2]*.9)
    cover = uniform_filter1d(dark.mean(0), 65)
    peaks = (strength >= .72) & (strength == maximum_filter1d(strength, 29)) & (cover >= .32)
    indices = np.flatnonzero(peaks)
    return [int(np.median(g)) for g in np.split(indices, np.where(np.diff(indices)>12)[0]+1) if len(g)]


def link(samples):
    """Mutual nearest observations, allowing one missing preview and no interpolated hits."""
    result, live = [], []
    for j, sample in enumerate(samples):
        if sample['flags']:
            live = []
            continue
        live = [(last, t) for last, t in live if j-last <= 2]
        cols = sample['columns']
        edges = []
        for k, (last, track) in enumerate(live):
            delta = j-last
            for x in cols:
                dist = abs(track[-1][1]-x)
                if dist <= 30*delta:
                    edges.append((dist+8*(delta-1), k, x))
        for x in cols:
            nearby = sorted((d, k) for d,k,c in edges if c == x)
            if nearby:
                dist, k = nearby[0]
                # Both endpoints must prefer this association by a clear margin.
                if not any(d < dist+6 and (a == k or b == x) and (a,b) != (k,x)
                           for d,a,b in edges):
                    track = live[k][1]
                    track.append([sample['frame'], x])
                    live[k] = (j, track)
                    continue
            track = [[sample['frame'], x]]
            result.append(track)
            live.append((j, track))
    return [t for t in result if len(t) >= 3]


def run(source, output, semantic=None):
    """Preserve original evidence and surface only persistent proposals for review."""
    import hashlib
    import json
    import shutil
    from PIL import Image
    from .desk import build, render
    from .video import contact

    digest = build(source)['source']
    report = json.loads((source/'report.json').read_text())
    if (report['kind'] != 'flat' or 'semantic' in report or 'stem_screen' in report
            or len(report['streams']) != 1):
        raise ValueError('requires original flat preview')
    stream = report['streams'][0]
    if semantic:
        semantic_digest = build(semantic)['source']
        side = json.loads((semantic/'report.json').read_text())
        if (side.get('semantic', {}).get('source') != digest or
                [s['image'] for s in side['streams'][0]['samples']] !=
                [s['image'] for s in stream['samples']]):
            raise ValueError('semantic evidence belongs to another preview')
    output.mkdir(parents=True, exist_ok=False)
    stream['baseline_tracks'] = stream['tracks']
    for sample in stream['samples']:
        name = sample['image']
        shutil.copyfile(source/name, output/name)
        sample['baseline_columns'] = sample['columns']
        with Image.open(output/name) as im:
            sample['columns'] = [] if sample['flags'] else propose(im)
        if semantic:
            from .semantic import canopy_support
            file = semantic/('labels-'+name)
            sample['label_sha256'] = hashlib.sha256(file.read_bytes()).hexdigest()
            with Image.open(file) as im:
                if im.size != (768, 432) or im.mode != 'L':
                    raise ValueError('invalid label dimensions or encoding')
                overhead = canopy_support(np.asarray(im), sample['columns'])
            sample['raw_ridges'] = sample['columns']
            sample['columns'] = [x for x, value in overhead.items() if value >= .30]
    stream['tracks'] = []
    found = [] if stream['gaps_s'] else link(stream['samples'])
    stream['stem_reviews'] = found
    report['stem_screen'] = dict(source=digest, tracks=len(found), method='ridge-cover-v2', semantic=bool(semantic))
    report['review'].append('Unverified dark stems. Check poles, missing views and repeated trees.')
    if semantic:
        # Preserve the first pass. Different detectors can miss different trees.
        prior = side['streams'][0]
        report['stem_screen']['prior_evidence'] = semantic_digest
        stream['prior_reviews'] = [r['track'] for r in prior['semantic_tracks']
                                   if r['decision'] in ('candidate', 'review')]
        stream['possible_repeats'] = prior.get('possible_repeats', [])
        for f, prev in zip(stream['samples'], prior['samples']):
            f['possible_blockers_px'] = prev['possible_blockers_px']
            f['flags'] = sorted(set(f['flags'] + prev['flags']))
        report['review'].append('Both passes shown. Compare repeated sightings before counting.')
    contact(output, report['streams'])
    (output/'report.json').write_text(json.dumps(report, allow_nan=False, indent=2))
    render(output)
    return report['stem_screen']


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source', type=Path)
    cli.add_argument('output', type=Path)
    cli.add_argument('--semantic', type=Path)
    args = cli.parse_args()
    print(run(args.source, args.output, args.semantic))
