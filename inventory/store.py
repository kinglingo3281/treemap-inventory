"""Local project journal. Commands are replayable, revision-checked and atomic."""
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sqlite3

from ground.desk import build


def encode(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",",":"))


def key(value):
    if not isinstance(value,str) or not re.fullmatch("[A-Za-z0-9_-]{1,64}",value):
        raise ValueError("expected a short identifier")
    return value


def note(value):
    if not isinstance(value,str) or not 1 <= len(value.strip()) <= 400:
        raise ValueError("supply a short reason")
    return value.strip()


def state():
    return dict(revision=0, sources={}, observations={}, assets={}, links={}, tasks={})


def allowed(kind, prior):
    if prior == "Submit sighting":
        return {"Approve sighting","Return for review"}
    if prior == "Request revisit":
        return {"Report return visit","Reopen"}
    if prior == "Report return visit":
        return {"Close revisit","Request revisit"}
    if prior in {"Close revisit","Approve sighting","Dismiss","Reviewed"}:
        return {"Reopen"}
    return {"Request revisit"} | ({"Submit sighting","Dismiss"} if kind=="Sighting" else {"Reviewed"})


def ingest(s, c):
    source = c["source"]
    if not re.fullmatch("[a-f0-9]{64}",source):
        raise ValueError("invalid digest")
    history = c["events"]
    if not isinstance(history,list):
        raise ValueError("invalid event array")
    old = s["sources"].get(source,[])
    if history[:len(old)] != old:
        raise ValueError("stale or conflicting review history")
    if source not in s["sources"]:
        for item in c["items"]:
            identity = source+"/"+key(item["id"])
            if identity in s["observations"]:
                raise ValueError("duplicate observation")
            s["observations"][identity] = dict(**item,action=None,reviewer=None)
    for e in history[len(old):]:
        identity = source+"/"+key(e["id"])
        obs = s["observations"].get(identity)
        if not obs or type(e["frame"]) is not int or e["frame"] not in obs["frames"]:
            raise ValueError("unknown evidence frame")
        actor = key(e["actor"])
        if actor != actor.upper() or len(actor)>16:
            raise ValueError("invalid reviewer")
        note(e["note"])
        if datetime.fromisoformat(e["at"].replace("Z","+00:00")).tzinfo is None:
            raise ValueError("missing review timezone")
        action = e["action"]
        if action not in allowed(obs["kind"],obs["action"]):
            raise ValueError("invalid review transition")
        if action in {"Approve sighting","Close revisit"} and actor==obs["reviewer"]:
            raise ValueError("independent reviewer required")
        if action=="Reopen" and identity in s["links"]:
            raise ValueError("unlink before reopening an associated sighting")
        obs.update(action=action,reviewer=actor,frame=e["frame"],reason=e["note"])
    s["sources"][source] = history


def apply(s,c):
    kind = c["type"]
    if kind == "import":
        ingest(s,c)
        return
    actor = key(c["actor"]).upper()
    reason = note(c["reason"])
    assets, links, tasks = s["assets"],s["links"],s["tasks"]
    if kind in ("link","unlink","assign"):
        ref = c["observation"]
        obs = s["observations"].get(ref)
        if not obs:
            raise ValueError("unknown observation")
        if kind=="assign":
            task = key(c["task"])
            if task in tasks or obs["action"]!="Request revisit" or any(
                    t["observation"]==ref and t["status"]!="closed" for t in tasks.values()):
                raise ValueError("expected a unique open revisit request")
            tasks[task] = dict(observation=ref,crew=key(c["crew"]).upper(),status="assigned",
                               instructions=reason,history=[])
            return
        asset = key(c["asset"])
        if kind=="unlink":
            if links.get(ref)!=asset:
                raise ValueError("association does not exist")
            del links[ref]
            return
        if obs["action"]!="Approve sighting" or ref in links:
            raise ValueError("sighting must be approved and unlinked")
        if asset not in assets:
            assets[asset] = dict(inspections=[],active=True)
        if not assets[asset]["active"]:
            raise ValueError("retired asset")
        links[ref] = asset
    elif kind in ("inspect","retire"):
        asset = key(c["asset"])
        if asset not in assets or not assets[asset]["active"]:
            raise ValueError("inactive or missing asset")
        if kind=="retire":
            assets[asset]["active"]=False
            return
        if asset not in links.values():
            raise ValueError("inspection requires evidence")
        stems = c["stem_count"]
        if type(stems) is not int or stems < 1:
            raise ValueError("positive stem count required")
        dbh = c.get("dbh_cm")
        if dbh is not None and (stems!=1 or type(dbh) not in (int,float) or not 0<dbh<10000
                                or not note(c.get("protocol"))):
            raise ValueError("diameter requires a single stem and measurement protocol")
        assets[asset]["inspections"].append(dict(actor=actor,revision=s["revision"]+1,
            note=reason,stem_count=stems,dbh_cm=dbh,protocol=c.get("protocol") if dbh else None))
    elif kind in ("return","accept","send_back"):
        task = tasks.get(key(c["task"]))
        if not task:
            raise ValueError("unknown task")
        if kind=="return":
            if task["status"]!="assigned" or actor!=task["crew"]:
                raise ValueError("return requires assigned crew")
            evidence = c["evidence"]
            if (evidence not in s["observations"] or
                    task["observation"].split("/")[0]==evidence.split("/")[0]):
                raise ValueError("separate return pass required")
            task.update(status="pending",evidence=evidence)
        else:
            if task["status"]!="pending" or actor==task["crew"]:
                raise ValueError("independent review required")
            if kind=="accept" and s["observations"][task["evidence"]]["action"] not in (
                    "Reviewed","Approve sighting"):
                raise ValueError("return evidence requires review")
            task["status"] = "closed" if kind=="accept" else "assigned"
        task["history"].append(dict(action=kind,actor=actor,reason=reason,
                                    revision=s["revision"]+1,evidence=task["evidence"]))
    else:
        raise ValueError("unknown command")


def review(folder,file):
    package = build(Path(folder))
    data = json.loads(Path(file).read_text())
    if data["version"]!=1 or data["source"]!=package["source"]:
        raise ValueError("review and evidence differ")
    items = [dict(id=i["id"],kind=i["kind"],frames=[v["frame"] for v in i["views"]])
             for i in package["items"]]
    return dict(type="import",source=package["source"],items=items,events=data["events"])


class Journal:
    def __init__(self,path,tenant,project):
        self.path = Path(path)
        self.scope = key(tenant),key(project)
        with closing(sqlite3.connect(path)) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS events(
                tenant TEXT, project TEXT, revision INTEGER, request TEXT, created TEXT,
                payload TEXT, PRIMARY KEY(tenant,project,revision), UNIQUE(tenant,project,request)
            )""")

    def rebuild(self,db):
        s = state()
        for rev,payload in db.execute("""SELECT revision,payload FROM events
                WHERE tenant=? AND project=? ORDER BY revision""",self.scope):
            if rev!=s["revision"]+1:
                raise ValueError("missing journal event")
            apply(s,json.loads(payload))
            s["revision"]=rev
        return s

    def read(self):
        with closing(sqlite3.connect(self.path)) as db:
            return self.rebuild(db)

    def commit(self,request,revision,command):
        payload = encode(command)
        with closing(sqlite3.connect(self.path,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute("""SELECT revision,payload FROM events
                WHERE tenant=? AND project=? AND request=?""",(*self.scope,key(request))).fetchone()
            if prior:
                if prior[1]!=payload:
                    raise ValueError("request key reused for different content")
                return prior[0]
            s = self.rebuild(db)
            if revision!=s["revision"]:
                raise ValueError("stale project revision")
            apply(s,json.loads(payload))
            db.execute("INSERT INTO events VALUES (?,?,?,?,?,?)",
                       (*self.scope,revision+1,request,datetime.now(timezone.utc).isoformat(),payload))
            return revision+1
