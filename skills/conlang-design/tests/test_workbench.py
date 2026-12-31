import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import workbench as w


class Toolkit(unittest.TestCase):
    def setUp(self):
        self.d = json.loads((ROOT / "examples/pier.json").read_text(encoding="utf8"))
        self.p = self.d["phonology"]

    def test_demo(self):
        w.schema_check(self.d)
        report = w.report(self.d)
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["lexemes"], dict(used=7, total=8, unused=["L-0007"]))

    def test_cli(self):
        for tool in "generate_words apply_sound_changes generate_paradigms compare_languages validate_etymology validate_phonology validate_glosses audit_lexicon audit_corpus run_regression_tests export_dictionary generate_language_report validate_language_bundle audit_conlang".split():
            with self.subTest(tool=tool):
                args = ["examples/pier.json"]
                if tool == "audit_conlang":
                    args = ["examples/pier.csv", "--config", "templates/phonology-audit-config.json", "--strict", "--json"]
                if tool == "validate_language_bundle":
                    args.append("--strict")
                out = self.cli(tool, args)
                if tool == "export_dictionary":
                    self.assertIn("small ferry", out)
                else:
                    self.assertTrue(json.loads(out))

    def cli(self, tool, args, expected=0):
        p = subprocess.run([sys.executable, "-B", "scripts/"+tool+".py", *args],
                           cwd=ROOT, capture_output=True, encoding="utf8", timeout=20)
        self.assertEqual(p.returncode, expected, p.stdout+p.stderr)
        return p.stdout

    def test_legacy(self):
        self.d["schema_version"] = "1.1"
        self.d["lexicon"][0]["status"] = "exception"
        self.bundle_cli("validate_language_bundle", 0)

    def bundle_cli(self, tool, expected):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"bundle.json"
            path.write_text(json.dumps(self.d), encoding="utf8")
            return self.cli(tool, [str(path)], expected)

    def test_bad_cli(self):
        self.d["tests"][0]["expected"] = False
        result = json.loads(self.bundle_cli("run_regression_tests", 1))
        self.assertEqual(result["errors"][0]["id"], "T-001")
        self.d["lexicon"][0]["status"] = "exception"
        self.bundle_cli("validate_language_bundle", 1)

    def test_blank(self):
        path = "templates/language-bundle-template.json"
        self.cli("validate_language_bundle", [path, "--strict"], 1)
        self.cli("run_regression_tests", [path], 2)

    def test_csv_warning(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)/"bad.csv"
            p.write_text("ID,Form,IPA,POS,Gloss,Status\nL-1,mi,mi,N,me,provisional\n", encoding="utf8")
            args = [str(p), "--config", "templates/phonology-audit-config.json"]
            for flag in ("--strict", "--fail-on-warning"):
                self.assertIn("WARNING", self.cli("audit_conlang", args+[flag], 1))

    def test_generation(self):
        a = w.generate(self.d, 100, 19)
        self.assertEqual(a, w.generate(self.d, 100, 19))
        self.assertEqual(len(set(a["words"])), 100)
        self.assertTrue(all(w.Inventory(self.p).legal(x) for x in a["words"]))
        self.assertFalse(set(a["words"]) & {e["headword"] for e in self.d["lexicon"]})

    def test_capacity(self):
        self.p["syllables"] = [1, 1]
        with self.assertRaises(ValueError):
            w.generate(self.d, 20, 1)

    def test_multigraph(self):
        self.p["phonemes"][0]["symbol"] = "sh"
        self.assertTrue(w.Inventory(self.p).legal("sha"))
        self.assertFalse(w.Inventory(self.p).legal("pa"))

    def test_normalize(self):
        self.p["phonemes"][1]["symbol"] = "á"
        self.assertTrue(w.Inventory(self.p).legal("pa\u0301"))

    def test_boundaries(self):
        self.p["illegal_clusters"] = ["an"]
        self.assertFalse(w.Inventory(self.p).legal("pana"))
        self.p["syllable_templates"][0]["slots"][0]["optional"] = True
        self.assertTrue(w.Inventory(self.p).legal("ai"))

    def test_history(self):
        self.assertEqual(w.history(self.d, "pati")["trace"], [["SC-001","fati"],["SC-002","feti"]])
        self.d["history"]["changes"][0]["order"] = 3
        self.assertEqual(w.history(self.d, "pati")["output"], "fati")

    def test_precedence(self):
        self.d["history"]["changes"][0]["order"] = 2
        with self.assertRaises(ValueError):
            w.history(self.d, "pana")

    def test_deletion(self):
        self.d["history"]["changes"] = [dict(id="a", order=1, input=["sh"], output=[], right="#")]
        self.assertEqual(w.history(self.d, "sh a sh")["output"], "sh a")

    def test_paradigm(self):
        cells = self.d["paradigms"][0]["cells"]
        cells["DU"] = None
        cells["PL"]["overrides"] = {"L-0003": "papa"}
        self.assertEqual(w.paradigms(self.d)["L-0003"], dict(SG="pana", PL="papa", DU=None))

    def test_alignment(self):
        self.assertEqual(w.compare(self.d)["p → f"], 2)
        self.d["cognates"].append(["a b","a"])
        with self.assertRaises(ValueError):
            w.compare(self.d)

    def test_cycle(self):
        self.d["etymologies"].append(dict(id="E-002", parent="coast:fena", child="L-0003"))
        with self.assertRaises(ValueError):
            w.etymology(self.d)

    def test_endpoint(self):
        self.d["external_ids"] = []
        with self.assertRaises(ValueError):
            w.etymology(self.d)

    def test_corpus(self):
        self.d["corpus"][0]["rules"].append("missing")
        self.assertIn("Unknown missing", w.corpus(self.d)["errors"])

    def test_gloss(self):
        for gloss in ("1SG boat=PL see", "1SG boat-DU see", "1SG boat-PL"):
            self.d["corpus"][-1]["gloss"] = gloss
            self.assertTrue(w.glosses(self.d))

    def test_homonyms(self):
        a,b = self.d["lexicon"][:2]
        b["headword"] = a["headword"]
        self.assertTrue(w.lexicon(self.d))
        a["homonym_group"] = b["homonym_group"] = "A"
        self.assertFalse(w.lexicon(self.d))

    def test_dictionary(self):
        self.d["lexicon"][0]["status"] = "proposed"
        self.assertNotIn("L-0001", w.dictionary(self.d))

    def test_held_out(self):
        self.d["corpus"].append(dict(id="EX-004", text="mi napa saku", segmented="mi napa saku",
            gloss="1SG pier see", translation="I see the pier.", lexemes=["L-0001","L-0007","L-0004"], rules=["R-001"]))
        reloaded = json.loads(json.dumps(self.d))
        self.assertEqual(reloaded, self.d)
        self.assertFalse(w.report(reloaded)["lexemes"]["unused"])
        self.assertFalse(w.report(reloaded)["errors"])

    def test_resources(self):
        routes = (ROOT/"SKILL.md").read_text(encoding="utf8")
        paths = re.findall(r"(?:references|scripts|templates|examples|schemas)/[\w.-]+", routes)
        self.assertGreaterEqual(len(set(paths)), 30)
        for path in paths:
            self.assertTrue((ROOT/path).is_file(), path)

    def test_invalid_weight(self):
        self.p["phonemes"][0]["generator_weight"] = -1
        with self.assertRaises(ValueError):
            w.schema_check(self.d)

    def test_unknown_override(self):
        self.d["paradigms"][0]["cells"]["PL"]["overrides"] = {"missing":"mu"}
        with self.assertRaises(ValueError):
            w.paradigms(self.d)

    def test_bad_gloss_edge(self):
        self.d["corpus"][0].update(segmented="ti-", text="ti", gloss="2SG-")
        self.assertTrue(w.glosses(self.d))

    def test_test_type(self):
        self.d["tests"][0]["expected"] = 1
        with self.assertRaises(ValueError):
            w.schema_check(self.d)

    def test_release_version(self):
        self.d["release"]["bundle_schema_version"] = "1.1"
        self.assertIn("SCHEMA_VERSION", self.bundle_cli("validate_language_bundle", 1))

    def test_schema(self):
        import jsonschema
        jsonschema.Draft202012Validator.check_schema(json.loads(
            (ROOT/"schemas/bundle.schema.json").read_text(encoding="utf8")))

    def test_csv_consistency(self):
        import csv
        with (ROOT/"examples/pier.csv").open(encoding="utf8") as f:
            rows = list(csv.DictReader(f))
        for row, entry in zip(rows, self.d["lexicon"], strict=True):
            self.assertEqual((row["ID"], row["Form"], row["Gloss"], row["Status"]),
                (entry["id"], entry["headword"], entry["senses"][0]["gloss"], entry["status"]))
