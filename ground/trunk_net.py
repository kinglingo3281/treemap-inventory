"""Optional small convolutional trunk experiment. CPU-only, no external weights."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import torch
from torch import nn
import torch.nn.functional as F


def block(a, b):
    return nn.Sequential(nn.Conv2d(a, b, 3, padding=1, bias=False),
                         nn.BatchNorm2d(b), nn.ReLU(),
                         nn.Conv2d(b, b, 3, padding=1, bias=False),
                         nn.BatchNorm2d(b), nn.ReLU())


class Trunks(nn.Module):
    def __init__(self):
        super().__init__()
        self.small = block(3, 8)
        self.medium = block(8, 16)
        self.large = block(16, 24)
        self.decode = block(40, 16)
        self.head = nn.Conv2d(24, 1, 1)

    def forward(self, x):
        a = self.small(x)
        b = self.medium(F.avg_pool2d(a, 2))
        c = self.large(F.avg_pool2d(b, 2))
        d = self.decode(torch.cat([b, F.interpolate(c, size=b.shape[-2:])], 1))
        return self.head(torch.cat([a, F.interpolate(d, size=a.shape[-2:])], 1))[:, 0]


def scores(mask, target):
    tp = int((mask & target).sum())
    fp = int((mask & ~target).sum())
    fn = int((~mask & target).sum())
    def ratio(n, d):
        return n/d if d else None
    return dict(tp=tp, fp=fp, fn=fn, iou=ratio(tp, tp+fp+fn),
                precision=ratio(tp, tp+fp), recall=ratio(tp, tp+fn))


def load(folder):
    rows = json.loads((folder/'manifest.json').read_text())
    seen, groups, sets = set(), {}, {}
    for row in rows:
        key, group, split = row['key'], row['species'], row['split']
        if key in seen or groups.setdefault(group, split) != split:
            raise ValueError('split leakage')
        if len(key) != 64 or not all(c in '0123456789abcdef' for c in key):
            raise ValueError('invalid sample key')
        seen.add(key)
        sample = np.load(folder/(key+'.npy'), allow_pickle=False)
        if sample.shape != (128, 128, 4) or sample.dtype != np.uint8 or sample[..., 3].max() != 1:
            raise ValueError('bad sample')
        if hashlib.sha256(sample[..., :3].tobytes()).hexdigest() != key:
            raise ValueError('changed pixels')
        sets.setdefault(split, []).append(sample)
    result = {}
    for split, data in sets.items():
        t = torch.tensor(np.stack(data)).float()
        result[split] = (t[..., :3].permute(0, 3, 1, 2)/127.5-1, t[..., 3])
    return result


def augment(x, y):
    # Joint random crop, flip and photometric jitter. No coordinate channels.
    z = torch.cat([x, y[:, None]], dim=1)
    size = int(torch.randint(56, 129, ()).item())
    start = torch.randint(129-size, (len(x), 2)).tolist()
    z = torch.stack([v[:, j:j+size, i:i+size] for v, (i, j) in zip(z, start)])
    if torch.rand(()) < .5:
        z = z.flip(3)
    x = F.interpolate(z[:, :3], (96, 96), mode='bilinear', align_corners=False)
    y = F.interpolate(z[:, 3:], (96, 96))[:, 0]
    level = torch.rand(len(x), 1, 1, 1)
    return (x*(.6+.8*level) + .17*torch.randn_like(level)).clamp(-1, 1), y


@torch.no_grad()
def predict(model, x):
    model.eval()
    return torch.cat([model(batch).sigmoid() for batch in x.split(10)])


def train(folder, output, epochs=16, negatives=None):
    if epochs < 1:
        raise ValueError('need positive epochs')
    torch.set_num_threads(4)
    torch.manual_seed(171)
    sets = load(folder)
    output.mkdir(parents=True, exist_ok=False)
    x, y = sets['train']
    negative_files = sorted(negatives.glob('*.png')) if negatives else []
    if negatives and not negative_files:
        raise ValueError('expected reviewed negative PNGs')
    if negative_files:
        from PIL import Image
        extra = []
        for path in negative_files:
            with Image.open(path) as im:
                extra.append(np.asarray(im.convert('RGB').resize((128, 128))))
        bg = torch.tensor(np.stack(extra)).permute(0, 3, 1, 2).float()/127.5-1
        x = torch.cat((x, bg))
        y = torch.cat((y, torch.zeros(len(bg), 128, 128)))
    vx, vy = sets['validation']
    model = Trunks().to(memory_format=torch.channels_last)
    optim = torch.optim.AdamW(model.parameters(), lr=.003)
    best = -1
    history = []
    for epoch in range(epochs):
        model.train()
        for ids in torch.randperm(len(x)).split(16):
            images, labels = augment(x[ids], y[ids])
            optim.zero_grad()
            loss = F.binary_cross_entropy_with_logits(model(images), labels)
            loss.backward()
            optim.step()
        p = predict(model, vx)
        options = [(scores(p >= t, vy.bool())['iou'], t) for t in (.3, .4, .5, .6, .7)]
        quality, threshold = max(options)
        history.append(dict(epoch=epoch+1, iou=quality, threshold=threshold))
        print(history[-1], flush=True)
        if quality > best:
            best = quality
            torch.save(dict(state=model.state_dict(), **history[-1]), output/'best.pt')
    checkpoint = torch.load(output/'best.pt', weights_only=True, map_location='cpu')
    model.load_state_dict(checkpoint['state'])
    tx, ty = sets['test']
    target = ty.bool()
    chosen = predict(model, tx) >= checkpoint['threshold']
    prior = (y.mean(0) >= .5).expand_as(target)
    stats = dict(negative_crops=len(negative_files), history=history, chosen_epoch=checkpoint['epoch'],
                 threshold=checkpoint['threshold'], torch_version=str(torch.__version__),
                 split={k:len(v[0]) for k,v in sets.items()},
                 manifest_sha256=hashlib.sha256((folder/'manifest.json').read_bytes()).hexdigest(),
                 spatial_prior=scores(prior, target), test=scores(chosen, target))
    (output/'results.json').write_text(json.dumps(stats, indent=2, allow_nan=False))
    print(stats['spatial_prior'], stats['test'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--epochs', type=int, default=16)
    parser.add_argument('--negatives', type=Path)
    args = parser.parse_args()
    train(args.data, args.output, args.epochs, args.negatives)
