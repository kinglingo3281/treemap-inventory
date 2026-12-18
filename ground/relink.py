"""Conservative review hints for interrupted preview tracks. Never merge records."""
from functools import lru_cache

import numpy as np
from PIL import Image


def suggestions(stream, folder, wrap=False):
    samples = stream['samples']
    index = {f['frame']: j for j, f in enumerate(samples)}
    width = stream['preview_px'][0]
    records = [r for r in stream['semantic_tracks'] if r['decision'] != 'suppressed']
    tracks = [r['track'] for r in records]

    def dx(a, b):
        return (b-a+width/2) % width-width/2 if wrap else b-a

    @lru_cache(maxsize=64)
    def patch(i, x):
        with Image.open(folder/samples[index[i]]['image']) as im:
            gray = np.asarray(im.convert('L'), dtype=float)
        cols = np.arange(x-12, x+13)
        if not wrap and (cols[0] < 0 or cols[-1] >= width):
            return None
        region = gray[int(.50*len(gray)):int(.80*len(gray)), cols % width]
        if region.std() < 10:
            return None
        region -= region.mean()
        return region / np.linalg.norm(region)

    pairs = []
    for a, first in enumerate(tracks):
        i, x = first[-1]
        for b, second in enumerate(tracks):
            j, y = second[0]
            gap = index[j]-index[i]
            if not 1 <= gap <= 4 or samples[index[j]]['pts_s']-samples[index[i]]['pts_s'] > 1.5:
                continue
            speed = dx(first[-2][1], x)
            reverse = dx(y, second[1][1])
            if max(abs(dx(x,y)-gap*v) for v in (speed, reverse)) > 12:
                continue
            left, right = patch(i, x), patch(j, y)
            if left is None or right is None:
                continue
            score = float(np.sum(left*right))
            if score >= .85:
                pairs.append((a, b, score))
    return [dict(views=tracks[a][-2:]+tracks[b][:2], correlation=score)
            for a, b, score in pairs
            if sum(i == a or j == b for i, j, _ in pairs) == 1]
