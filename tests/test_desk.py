import json
from pathlib import Path
import tempfile
import unittest

from ground.desk import build, render


class ReviewDesk(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.frame = self.folder/"v0-0001.png"
        self.frame.write_bytes(b"preview")
        self.stream = dict(lens=0, preview_px=[100, 50], gaps_s=[], tracks=[],
                           samples=[dict(image=self.frame.name, frame=0, pts_s=0,
                                         flags=[], columns=[])])
        self.write()

    def write(self):
        report = dict(status="evidence_only", streams=[self.stream],
                      review=["</script><script>example()"])
        (self.folder/"report.json").write_text(json.dumps(report))

    def test_empty_sightings_still_require_pass_review(self):
        self.assertEqual([i["kind"] for i in build(self.folder)["items"]], ["Pass"])

    def test_html_escaping(self):
        render(self.folder)
        self.assertNotIn("</script><script>", (self.folder/"index.html").read_text())

    def test_preview_bound_to_source(self):
        first = build(self.folder)["source"]
        self.frame.write_bytes(b"changed")
        self.assertNotEqual(first, build(self.folder)["source"])

    def test_invalid_reference(self):
        self.stream["samples"][0]["image"] = "../other.png"
        self.write()
        with self.assertRaises(ValueError):
            build(self.folder)

    def test_gap(self):
        self.stream["gaps_s"] = [[0,1]]
        self.stream["samples"][0]["flags"] = ["low contrast"]
        self.write()
        self.assertEqual([i["kind"] for i in build(self.folder)["items"]],
                         ["Visibility", "Timing gap", "Pass"])
