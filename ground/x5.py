"""Local read-only check for a specific X5 v3 indexed trailer layout. Python 3.10+."""
import csv
import argparse, json, math, os, statistics as st, struct, subprocess, sys
from pathlib import Path

MAGIC = b'8db42d694ccc418790edff439fe026bf'


def records(f):
    length = f.seek(0, 2)
    if length < 388:
        raise ValueError('too short')
    f.seek(-388, 2)
    tail = f.read(388)
    size, version = struct.unpack_from('<II', tail, 348)
    if tail[-32:] != MAGIC or version != 3 or not 388 <= size <= length:
        raise ValueError('unrecognized trailer, trimmed file, or unsupported firmware')
    if struct.unpack_from('<I', tail, 312)[0] != 310:
        raise ValueError('different index layout')
    entries = {}
    for rid, fmt, n, pos in struct.iter_unpack('<BBII',tail[:310]):
        if rid in (1,3,4) and n:
            if rid in entries or pos+n > size-388:
                raise ValueError('invalid offsets or duplicate record')
            entries[rid] = (length-size+pos,n)
    ranges = sorted(entries.values())
    if any(pos+n > other for (pos,n),(other,_) in zip(ranges,ranges[1:])):
        raise ValueError('overlapping records')
    return entries


def scan(f, entry, row, exposure=False):
    """Scan the full record with bounded working memory. Estimate cadence on prefix."""
    pos, n = entry
    if n < 2*row.size or n % row.size:
        raise ValueError("unexpected sample width or missing samples")
    f.seek(pos)
    first = last = None
    prefix, norms = [], []
    longest = 0
    for _ in range(n // row.size):
        t, *values = row.unpack(f.read(row.size))
        if exposure and (not math.isfinite(values[0]) or values[0] <= 0):
            raise ValueError("invalid exposure value")
        if first is None:
            first = t
        else:
            if t <= last:
                raise ValueError("nonmonotonic sample times")
            longest = max(longest, t-last)
            if len(prefix) < 3000:
                prefix.append(t-last)
                if not exposure:
                    norms.append(math.hypot(*(x-32768 for x in values[:3]))/1024)
        last = t
    result = dict(total_rows=n//row.size, first_us=first, last_us=last,
                  span_s=(last-first)/1e6, max_interval_us=longest,
                  rate_hz=round(1e6/st.median(prefix), 3))
    if norms:
        result["mean_norm_g_assuming_32g"] = round(st.mean(norms), 4)
    return result


def export_raw(path, folder):
    """Preserve raw words and device clock. No assumed IMU range or time offset."""
    with path.open("rb") as src:
        entries = records(src)
        for rid, layout, name, fields in (
            (3, "<Q6H", "motion", ["raw%d" % i for i in range(6)]),
            (4, "<Qd", "exposure", ["raw_exposure"]),
        ):
            pos, n = entries[rid]
            row = struct.Struct(layout)
            src.seek(pos)
            with (folder / (name+".csv")).open("x", newline="") as dst:
                writer = csv.writer(dst)
                writer.writerow(["device_us", *fields])
                for _ in range(n//row.size):
                    writer.writerow(row.unpack(src.read(row.size)))


def inspect(path):
    out = {'bytes':os.path.getsize(path)}
    flags = []
    with path.open('rb') as f:
        rec = records(f)
        out['record_bytes']={k:v[1] for k,v in rec.items()}
        if not all(i in rec for i in (1,3,4)):
            raise ValueError('expected camera, motion and exposure records')
        for name,i,layout in [('imu',3,'<Q6H'),('exposure',4,'<Qd')]:
            c = scan(f, rec[i], struct.Struct(layout), exposure=i==4)
            if i == 3 and not (950 <= c['rate_hz'] <= 1050 and c['max_interval_us'] <= 5000):
                flags.append('check motion timing or encoding')
            if i == 4 and c["max_interval_us"] * c["rate_hz"] > 1.6e6:
                flags.append("exposure timing gap")
            out[name] = c
    if (out["imu"]["first_us"] > out["exposure"]["first_us"] or
            out["imu"]["last_us"] < out["exposure"]["last_us"]):
        flags.append("motion does not bracket exposures on assumed shared clock")
    data=subprocess.run(['ffprobe','-v','error','-protocol_whitelist','file',
                         '-show_entries','stream=codec_type,codec_name,width,height,nb_frames,duration',
                         '-of','json',str(path.resolve())],capture_output=True,timeout=60)
    if data.returncode: raise ValueError('ffprobe failed to identify video')
    streams=json.loads(data.stdout).get('streams',[])
    vid=[s for s in streams if s.get('codec_type')=='video']
    out['video']=vid
    out['audio_track']=any(s.get('codec_type')=='audio' for s in streams)
    if len(vid)!=2: flags.append('inspect stream packing, expected two lens streams')
    if len(vid)==2 and any(vid[0].get(k)!=vid[1].get(k) for k in ('nb_frames','width','height')):
        flags.append('lens stream mismatch')
    for s in vid:
        if s.get('width',0)<2000: flags.append('small image, check proxy or test file')
        if abs(float(s.get('duration',0))-out['exposure']['span_s'])>0.5:
            flags.append('exposure span and video length differ or duration unknown')
        if abs(int(s.get('nb_frames',0))-out['exposure']['total_rows'])>0:
            flags.append('verify frame count and exposure alignment')
    if out['imu']['span_s']+0.1<out['exposure']['span_s']: flags.append('short motion record')
    out['review']=sorted(set(flags))
    out['result']='review' if flags else 'structure plausible only'
    return out


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('recording', type=Path)
    try:
        r=inspect(a.parse_args().recording)
        print(json.dumps(r,indent=2))
        sys.exit(2 if r['review'] else 0)
    except (ValueError, OSError, struct.error, subprocess.TimeoutExpired) as err:
        print(json.dumps(dict(result='unsupported or incomplete',reason=str(err))))
        sys.exit(1)
