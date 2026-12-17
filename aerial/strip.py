"""Register small, equally sized overhead image chips by integer translation."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage


def register(first, second):
    """Estimate second image origin relative to first. Require majority overlap on both axes."""
    if first.shape != second.shape or first.ndim != 2:
        raise ValueError("need matching grayscale image dimensions")
    h, w = first.shape
    def highpass(image):
        a = image.astype(float)
        detail = a - ndimage.gaussian_filter(a, 2)
        if not np.isfinite(detail).all() or detail.std() < 1:
            raise ValueError("insufficient texture")
        return detail
    a, b = map(highpass, (first, second))
    cross = np.fft.fft2(a)*np.conj(np.fft.fft2(b))
    corr = np.fft.ifft2(cross / np.maximum(abs(cross), 1e-9)).real
    y, x = np.unravel_index(corr.argmax(), corr.shape)
    dx, dy = int((x+w//2)%w-w//2), int((y+h//2)%h-h//2)
    if abs(dx) >= w*.5 or abs(dy) >= h*.5:
        raise ValueError("insufficient overlap")
    region = a[max(0,dy):min(h,h+dy), max(0,dx):min(w,w+dx)]
    other = b[max(0,-dy):min(h,h-dy), max(0,-dx):min(w,w-dx)]
    if min(region.std(), other.std()) < 1:
        raise ValueError("flat overlap")
    score = float(np.corrcoef(region.ravel(), other.ravel())[0,1])
    # Resampling spreads one match over adjacent bins. Compare distinct peaks.
    peak = corr[y,x]
    offset = np.arange(-2,3)
    corr[np.ix_((y+offset)%h,(x+offset)%w)] = -np.inf
    if score < .8 or peak < .15 or peak < 2*corr.max():
        raise ValueError("weak or ambiguous image match")
    return dx, dy, score


def assemble(frames):
    if len(frames) < 2:
        raise ValueError("need overlapping frames")
    poses = [(0,0)]
    quality = []
    for a,b in zip(frames, frames[1:]):
        dx,dy,q = register(np.asarray(a.convert("L")), np.asarray(b.convert("L")))
        poses.append((poses[-1][0]+dx, poses[-1][1]+dy))
        quality.append(q)
    origin = np.array(poses)
    origin -= origin.min(axis=0)
    width,height = origin.max(axis=0)+frames[0].size
    if width*height > 12000000:
        raise ValueError("preview exceeds pixel budget")
    count = np.zeros((height,width), np.uint16)
    sums = np.zeros((height,width,3), np.float32)
    for frame,(x,y) in zip(frames,origin):
        window = np.s_[y:y+frame.height,x:x+frame.width]
        count[window] += 1
        sums[window] += np.asarray(frame.convert("RGB"))
    sums /= np.maximum(count,1)[:,:,None]
    rgba = Image.fromarray(np.rint(sums).astype('uint8'))
    rgba.putalpha(Image.fromarray(((count>0)*255).astype('uint8')))
    return rgba, count, dict(origin_px=origin.tolist(), overlap_correlation=quality,
                             uncovered_pixels=int((count==0).sum()), units="pixels")


def write(folder, frames):
    image, counts, report = assemble(frames)
    folder.mkdir(exist_ok=False, parents=True)
    image.save(folder/"mosaic.png")
    Image.fromarray(counts).save(folder/"coverage.png")
    (folder/"registration.json").write_text(json.dumps(report,indent=2))
    return image, report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_folder", type=Path)
    parser.add_argument("photos", type=Path, nargs="+")
    args = parser.parse_args()
    if len(args.photos) > 64:
        parser.error("limit the preview to 64 photos")
    frames = []
    for file in args.photos:
        with Image.open(file) as src:
            if src.width*src.height > 2000000:
                parser.error("use small preview chips")
            frames.append(src.convert("RGB"))
    write(args.new_folder, frames)
