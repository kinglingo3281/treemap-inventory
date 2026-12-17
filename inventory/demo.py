"""Assemble a local, synthetic survey and portable visual inspection report."""
import argparse
import base64
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

from aerial.demo import demo as flight
from aerial.segment import segment
from ground.desk import build
from ground.coverage import scenario,plan
from ground.motion_demo import demo as motion
from ground.sandbox import demo as walk
from inventory.store import Journal,review
from inventory.__main__ import export


def preview(file,width):
    with Image.open(file) as source:
        image=source.convert("RGB")
    image.thumbnail((width,width))
    out=io.BytesIO()
    image.save(out,"JPEG",quality=85)
    return "data:image/jpeg;base64,"+base64.b64encode(out.getvalue()).decode()


def decisions(folder,items):
    package=build(folder)
    events=[]
    for index,actor,action,note in items:
        item=package["items"][index]
        events.append(dict(id=item["id"],actor=actor,action=action,note=note,
                           frame=item["views"][0]["frame"],at="2026-12-17T12:00:00Z"))
    file=folder/"example-decisions.json"
    file.write_text(json.dumps(dict(source=package["source"],version=1,events=events)))
    return review(folder,file)


def operations(root):
    # A deliberately scripted example. No cross-modal identity is inferred.
    folder=root/"street/review"
    command=decisions(folder,[
        (0,"R1","Submit sighting","Check vertical object"),
        (0,"R2","Approve sighting","Example reviewed sighting"),
        (6,"R1","Request revisit","No usable image during frames 26–29")])
    db=Journal(root/"example.sqlite","TEST","BLOCK01")
    db.commit("load",0,command)
    source=command["source"]
    def record(n,kind,reason,**kwargs):
        db.commit(f"event{n}",n,dict(type=kind,actor="R1",reason=reason,**kwargs))
    record(1,"link","Example association",asset="T001",observation=source+"/L0-001")
    record(2,"inspect","Illustration only. No diameter available.",asset="T001",stem_count=1)
    record(3,"assign","Return from a different angle",task="W001",crew="CREW2",
           observation=source+"/L0-007")
    state=db.read()
    export(state,root/"release")
    return state


def make(root):
    root.mkdir(parents=True)
    folder=root/"flight"
    boxes=flight(folder)
    surface=np.load(folder/"synthetic_chm.npy")
    labels,regions=segment(surface,(.1,.1))
    peaks=[]
    for item in boxes:
        x,y=item["peak_px"]
        ident=int(labels[y,x])
        region=regions[ident]
        peaks.append(dict(id=ident,**item,**region))
    solution,score=walk(root/"street")
    error=motion(root/"motion")
    db=operations(root)
    frames=build(root/"street/review")["items"][-1]["views"]
    samples=[dict(frame=f["frame"],image=preview(root/"street/review"/f["file"],360))
             for f in frames if f["frame"] in (0,18,26,29,32,48,60)]
    coverage=plan(scenario(),6.)
    (root/"coverage.json").write_text(json.dumps(coverage,indent=2))
    payload=dict(coverage=coverage,geometry=scenario(),peaks=peaks,overview=preview(folder/"mosaic.png",768),
                 labels=labels[::3,::3].tolist(),heights=np.round(surface[::3,::3],2).tolist(),
                 photos=[preview(p,320) for p in sorted(folder.glob("frame-*.png"))],
                 positions=json.loads((folder/"registration.json").read_text())["origin_px"],
                 street=samples,score=score,flags=solution["inspect_frames"],
                 tasks=db["tasks"],assets=db["assets"],revision=db["revision"],
                 motion=json.loads((root/"motion/path.json").read_text()),errors=error)
    template=(Path(__file__).resolve().parents[1]/"frontend/survey.html").read_text()
    data=json.dumps(payload,allow_nan=False,separators=(",",":")).replace("<","\\u003c")
    (root/"survey.html").write_text(template.replace("/*SURVEY*/null",data))
    return payload


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("new_folder",type=Path)
    print(len(make(p.parse_args().new_folder)["peaks"]),"synthetic regions")
