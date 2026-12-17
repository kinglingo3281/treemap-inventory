import csv
import json
from pathlib import Path
import tempfile
import unittest

from ground.desk import build
from inventory.store import Journal,review
from inventory.__main__ import export


def event(item,action,actor="R1"):
    return dict(id=item,action=action,actor=actor,frame=0,note="fixture",
                at="2026-12-17T12:00:00Z")


def sample():
    return dict(type="import",source="a"*64,items=[
        dict(id="A",kind="Sighting",frames=[0]),dict(id="B",kind="Visibility",frames=[0])],
        events=[event("A","Submit sighting"),event("A","Approve sighting","R2"),
                event("B","Request revisit")])


class Records(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root/"main.sqlite"
        self.db = Journal(self.path,"OAK","North")
        self.db.commit("first",0,sample())
        self.ref = "a"*64+"/A"

    def act(self,kind,actor="P1",**kwargs):
        n = self.db.read()["revision"]
        return self.db.commit(f"op{n}",n,dict(type=kind,actor=actor,reason="fixture",**kwargs))

    def test_identity(self):
        self.act("link",observation=self.ref,asset="T1")
        with self.assertRaises(ValueError):
            self.act("link",observation=self.ref,asset="T2")
        self.act("inspect",asset="T1",stem_count=1,dbh_cm=18,protocol="test")
        self.assertEqual(self.db.read(),Journal(self.path,"OAK","North").read())
        self.assertFalse(Journal(self.path,"ELM","North").read()["assets"])
        self.assertFalse(Journal(self.path,"OAK","South").read()["assets"])
        export(self.db.read(),self.root/"release")
        with (self.root/"release/assets.csv").open() as f:
            self.assertEqual(list(csv.DictReader(f))[0]["dbh_cm"],"18")
        self.act("unlink",asset="T1",observation=self.ref)
        self.act("retire",asset="T1")
        with self.assertRaises(ValueError):
            self.act("link",asset="T1",observation=self.ref)

    def test_retry_and_conflict(self):
        self.assertEqual(self.db.commit("first",0,sample()),1)
        with self.assertRaises(ValueError):
            self.db.commit("first",1,dict(sample(),events=[]))
        with self.assertRaises(ValueError):
            self.db.commit("second",0,sample())
        with self.assertRaises(ValueError):
            self.db.commit("second",1,dict(sample(),events=[]))
        self.assertEqual(self.db.read()["revision"],1)

    def test_no_partial_write(self):
        other = dict(sample(),source="b"*64)
        other["events"][1]["actor"]="R1"
        with self.assertRaises(ValueError):
            self.db.commit("new",1,other)
        self.assertEqual(len(self.db.read()["observations"]),2)

    def test_evidence_required(self):
        with self.assertRaises(ValueError):
            self.act("link",asset="T1",observation="a"*64+"/B")
        self.act("link",asset="T1",observation=self.ref)
        with self.assertRaises(ValueError):
            self.act("inspect",asset="T1",stem_count=2,dbh_cm=30)
        with self.assertRaises(ValueError):
            self.act("inspect",asset="T1",stem_count=1,dbh_cm=30)

    def test_return(self):
        self.act("assign",observation="a"*64+"/B",task="W1",crew="C1")
        with self.assertRaises(ValueError):
            self.act("return","C1",task="W1",evidence=self.ref)
        self.db.commit("pass2",2,dict(sample(),source="b"*64))
        self.act("return","C1",task="W1",evidence="b"*64+"/A")
        with self.assertRaises(ValueError):
            self.act("accept","C1",task="W1")
        self.act("send_back",task="W1")
        self.act("return","C1",task="W1",evidence="b"*64+"/A")
        self.act("accept",task="W1")
        self.assertEqual(self.db.read()["tasks"]["W1"]["status"],"closed")

    def test_export_integrity(self):
        report = dict(status="evidence_only",review=[],streams=[dict(lens=0,preview_px=[10,10],
            tracks=[],gaps_s=[],samples=[dict(frame=0,pts_s=0,image="v0-0001.png",flags=[])])])
        (self.root/"report.json").write_text(json.dumps(report))
        image = self.root/"v0-0001.png"
        image.write_bytes(b"test")
        f = self.root/"review.json"
        f.write_text(json.dumps(dict(version=1,source=build(self.root)["source"],
                                     events=[event("L0-001","Reviewed")])))
        self.db.commit("other",1,review(self.root,f))
        image.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            review(self.root,f)
