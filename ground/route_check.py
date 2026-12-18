"""Partial, fixed reference probes on selected UrbanEgo run 4 views. See docs/TRUNKS.md."""
import argparse
import json
from pathlib import Path

# Hand-marked x positions in a 288 x 162 preview, one pair per second.
# Only one visible stem and one nearby lamp per sample. Repeated objects count again.
PROBES = {
    120: ([251,180,184,205,210,214,228,180,188,206,218,210,246,181,180,180,191,216,208,199],
          [141,134,131,144,136,124,108,106,90,51,151,127,135,132,126,114,112,112,125,82]),
    280: ([201,233,172,178,173,192,210,250,157,158,153,168,171,196,201,235,178,171,183,197],
          [131,119,124,120,104,106,102,88,54,120,112,120,116,132,114,122,122,109,97,80])
}


def measure(stream, start, tolerance=6):
    trees, lamps = PROBES[start]
    frames = {s['frame']: s for s in stream['samples']}
    if len(frames) != 100 or set(frames) != set(range(0, 400, 4)):
        raise ValueError('need twenty seconds of 20 fps video sampled every fourth frame')
    scale = stream['preview_px'][0]/288
    hits = []
    for i, (tree, lamp) in enumerate(zip(trees, lamps)):
        cols = frames[20*i]['columns']
        hits.append([any(abs(x/scale-y) <= tolerance for x in cols) for y in (tree, lamp)])
    return dict(samples=len(hits), stem_hits=sum(h[0] for h in hits),
                lamp_hits=sum(h[1] for h in hits), tolerance=tolerance)


def compare(stream, start):
    result = {}
    for name, key, tracks in [('original', 'baseline_columns', 'baseline_tracks'),
                              ('experiment', 'columns', 'stem_reviews')]:
        views = stream['samples']
        def count(columns):
            frames = [dict(f, columns=columns(f)) for f in views]
            return measure(dict(stream, samples=frames), start)
        result[name] = dict(
            proposals=count(lambda f: f[key]),
            linked=count(lambda f: [x for tr in stream[tracks] for i, x in tr if i == f['frame']]),
            track_count=len(stream[tracks]))
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder', type=Path)
    cli.add_argument('start', type=int, choices=list(PROBES))
    args = cli.parse_args()
    stream = json.loads((args.folder/'report.json').read_text())['streams'][0]
    print(json.dumps(compare(stream, args.start), indent=2))
