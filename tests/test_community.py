# Tests operate on temporary repository data.
import csv
import json
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from validate_contributions import ROOT, catalog, validate_pr
from generate_community_reports import aggregates, generate
from normalized_results import campaign, configuration
from campaign_macos import save
from benchmark import run_plan, plan


class CommunityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        for folder in ("data","examples","docs","machines","results"):
            shutil.copytree(ROOT/folder,self.root/folder)
        self.fixture=self.root/"examples/community/campaigns/example-fjord.json"

    def change(self, when):
        doc=json.loads(self.fixture.read_text())
        when(doc)
        save(self.fixture,doc)

    def test_examples_are_partial_separate_and_accept_new_metadata(self):
        result=catalog(self.root,example=True)
        a=result["campaigns"]["example-fjord"]
        b=result["campaigns"]["example-harbor"]
        self.assertEqual(len(a["runs"]),1)
        self.assertEqual(a["machine"],b["machine"])
        self.assertNotEqual(a["measured_by"],b["measured_by"])
        self.assertNotEqual(b["runs"][0]["artifact"],b["runs"][1]["artifact"])
        self.assertEqual(b["runs"][1]["execution"],"memory_guard")
        self.assertIsNone(b["runs"][1]["score"])
        self.assertNotIn("metrics",a["runs"][0])
        self.assertIn("example-orchid-model",result["models"])
        groups=list(aggregates([(c,r) for c in (a,b) for r in c["runs"]]))
        self.assertEqual([group[1:3] for group in groups],[(1,None),(1,None)])

    def test_invalid_or_incomplete_evidence(self):
        self.change(lambda c:c["runs"][0].update(score={"passed":6,"total":5}))
        with self.assertRaisesRegex(ValueError,"score"):
            catalog(self.root,example=True)
        self.change(lambda c:c["runs"][0].update(score={"passed":5,"total":5},evidence=[]))
        with self.assertRaisesRegex(ValueError,"needs evidence"):
            catalog(self.root,example=True)

    def test_measurement_author_required_for_all_campaigns(self):
        for value in (None, "", "invalid handle"):
            with self.assertRaisesRegex(ValueError, "measurement author"):
                campaign("sample", "bmax", "tester", value, "2026-01-01", "1"*40)
        values=catalog(self.root)
        for key in ("bmax-final","bmax-historical","mac-m2-final"):
            self.assertEqual(values["campaigns"][key]["measured_by"],"yannickameur")
        self.change(lambda c:c.update(measured_by=None))
        with self.assertRaises(ValueError):
            catalog(self.root,example=True)

    def test_bad_privacy_and_self_certification(self):
        self.change(lambda c:c["provenance"].update(reproduction="independently_reproduced"))
        with self.assertRaisesRegex(ValueError,"self-assigned"):
            catalog(self.root,example=True)
        self.change(lambda c:c["provenance"].update(reproduction="not_independently_reproduced",origin="maintainer"))
        with self.assertRaisesRegex(ValueError,"self-assigned"):
            catalog(self.root,example=True)
        self.change(lambda c:c["provenance"].update(origin="community"))
        (self.root/"examples/community/evidence/example-fjord/q4.txt").write_text("private@example.invalid")
        with self.assertRaisesRegex(ValueError,"personal identifier"):
            catalog(self.root,example=True)

    def test_protected_trust_cannot_change(self):
        with patch("validate_contributions.subprocess.check_output",return_value="data/trust.json\0"):
            with self.assertRaisesRegex(ValueError,"protected"):
                validate_pr(self.root,"base","head")

    def test_reports_use_real_catalog_and_only_repeat_within_profile(self):
        out=self.root/"output"
        generate(self.root,out)
        for file in out.glob("*.svg"):
            ElementTree.parse(file)
        with (out/"runs.csv").open() as stream:
            rows=list(csv.DictReader(stream))
        self.assertFalse(any(row["campaign"].startswith("example") for row in rows))
        self.assertIn("66.76 s · n=3",(out/"reference.en.svg").read_text())
        self.assertIn("86.75 s · n=3",(out/"reference.en.svg").read_text())
        self.assertIn("Not independently reproduced",(out/"models.en.html").read_text())
        self.assertIn("30/30",(out/"benchmarks.fr.html").read_text())
        self.assertIn("Développement autonome · niveau 3",(out/"benchmarks.fr.html").read_text())
        self.assertNotIn(" / ? / ",(out/"benchmarks.fr.html").read_text())
        self.assertIn("data-filter", (out/"benchmarks.fr.html").read_text())

    def test_new_public_catalog_entities_appear_automatically(self):
        target=self.root/"data"
        origin=self.root/"examples/community"
        for folder in ("machines","models","artifacts"):
            for file in (origin/folder).glob("*.json"):
                save(target/folder/file.name,json.loads(file.read_text()))
        c=json.loads(self.fixture.read_text())
        c.pop("example")
        c["id"]="sample-submission"
        run=c["runs"][0]
        run.update(id="sample-submission-tools",contribution=c["id"],evidence=["data/evidence/sample-submission/score.txt"])
        ev=self.root/run["evidence"][0]
        ev.parent.mkdir(parents=True)
        ev.write_text("Test-only measurement proof.")
        save(target/"campaigns/sample-submission.json",c)
        out=self.root/"output"
        generate(self.root,out)
        self.assertIn("Fictional Mini",(out/"machines.en.html").read_text())
        self.assertIn("fictional-fjord",(out/"benchmarks.en.html").read_text())
        self.assertIn("sample-submission", "\n".join(f.read_text() for f in out.glob("benchmarks.*.html")))
        self.assertGreater(len(list(out.glob("tool-calling-v1-*.svg"))),0)

    def test_runner_plan_checkpoint_and_resume_without_inference(self):
        values=catalog(self.root)
        args=SimpleNamespace(contribution="sample",machine="bmax",models=["qwen-35-4b-gguf"],benchmarks=["tool-calling-v1"],
                             repeat=2,limits={})
        config=configuration(backend="Vulkan",context_tokens=4096,kv_k="f16",kv_v="f16",flash_attention=True)
        entries=list(plan(args,values,config))
        meta=campaign("sample","bmax","tester","tester","2026-01-01","1"*40)

        def fake_attempt(_args, destination, entry):
            entry["engine_version"]="test"
            save(destination/"fake-toolcalling.json",[{"passed":True} for _ in range(5)])
            return dict(status="completed",seconds=3)

        with patch("benchmark.attempt",side_effect=fake_attempt) as inference:
            run_plan(args,values,self.root/"output",entries,config,meta)
            run_plan(args,values,self.root/"output",entries,config,meta)
            self.assertEqual(inference.call_count,2)
        records=json.loads((self.root/"output/bundle/data/campaigns/sample.json").read_text())["runs"]
        self.assertEqual([row["score"]["passed"] for row in records],[5,5])
        self.assertEqual([row["repetition"] for row in records],[1,2])


if __name__=="__main__":
    unittest.main()
