"""Bounded, transparent operations on conlang-design 2.0 bundles."""
import argparse
import json
import random
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def schema_check(data):
    import jsonschema
    path = Path(__file__).resolve().parents[1] / "schemas/bundle.schema.json"
    schema = json.loads(path.read_text(encoding="utf8"))
    validator = jsonschema.Draft202012Validator(schema)
    for error in validator.iter_errors(data):
        raise ValueError(f"{error.json_path}: {error.message[:180]}")


def index(records):
    result = {r["id"]: r for r in records}
    require(len(result) == len(records), "Duplicate record ID")
    return result


class Inventory:
    def __init__(self, p):
        require(p.get("tokenization", "longest_match") == "longest_match", "Expected longest_match")
        self.norm = p.get("normalization", "NFC")
        self.phones = index(p["phonemes"])
        self.symbols = {k: self.normalize(v["symbol"]) for k, v in self.phones.items()}
        self.keys = sorted(self.symbols.values(), key=len, reverse=True)
        require(self.keys and len(set(self.keys)) == len(self.keys), "Missing or duplicate normalized symbols")
        self.banned = [self.normalize(c) for c in p.get("illegal_clusters", [])]
        self.lo, self.hi = p.get("syllables", [1, 8])
        require(1 <= self.lo <= self.hi <= 64, "Invalid syllable range")
        groups = index(p["groups"])
        self.templates = []
        for t in p["syllable_templates"]:
            slots = []
            for slot in t["slots"]:
                ids = groups[slot["group"]]["members"] if "group" in slot else [slot["phoneme"]]
                require(ids and all(k in self.phones for k in ids), "Empty or invalid slot")
                slots.append((ids, slot.get("optional", False)))
            require(any(not opt for _, opt in slots), "Empty syllable possible")
            self.templates.append((slots, t.get("generation_weight", 1)))
        require(self.templates, "Missing syllable templates")

    def normalize(self, text):
        return unicodedata.normalize(self.norm, text)

    def tokens(self, word):
        rest = self.normalize(word)
        out = []
        while rest:
            token = next((s for s in self.keys if rest.startswith(s)), None)
            if token is None:
                return []
            out.append(token)
            rest = rest[len(token):]
        return out

    def legal(self, word):
        tokens = self.tokens(word)
        if not tokens or any(c in self.normalize(word) for c in self.banned):
            return False
        ends = {0}
        for n in range(1, self.hi + 1):
            found = set()
            for slots, _ in self.templates:
                positions = ends
                for ids, optional in slots:
                    allowed = {self.symbols[k] for k in ids}
                    advanced = {i + 1 for i in positions if i < len(tokens) and tokens[i] in allowed}
                    positions = positions | advanced if optional else advanced
                found.update(positions)
            if n >= self.lo and len(tokens) in found:
                return True
            ends = found
        return False

    def draw(self, rng):
        def choose(options, weights):
            require(all(w >= 0 for w in weights), "Negative preference")
            return rng.choices(options, weights=weights)[0]

        word = ""
        for _ in range(rng.randint(self.lo, self.hi)):
            slots = choose(*zip(*self.templates))
            for ids, optional in slots:
                if optional and rng.random() < 0.5:
                    continue
                key = choose(ids, [self.phones[k].get("generator_weight", 1) for k in ids])
                word += self.symbols[key]
        return self.normalize(word)


def generate(data, count, seed):
    inv = Inventory(data["phonology"])
    require(1 <= count <= 10000, "Count must be 1..10000")
    seen = {inv.normalize(e["headword"]).casefold() for e in data["lexicon"]}
    rng = random.Random(seed)
    words, rejected = [], Counter()
    for _ in range(100 * count):
        word = inv.draw(rng)
        if not inv.legal(word):
            rejected["illegal"] += 1
        elif word.casefold() in seen:
            rejected["collision"] += 1
        else:
            seen.add(word.casefold())
            words.append(word)
            if len(words) == count:
                return dict(seed=seed, status="proposed", words=words, rejected=rejected)
    raise ValueError(f"Attempt limit reached with {len(words)} candidates, {rejected}")


def history(data, word):
    changes = data["history"]["changes"]
    require(changes, "No sound changes supplied")
    index(changes)
    require(len({r["order"] for r in changes}) == len(changes), "Ambiguous change order")
    # Space-delimited tokens preserve multigraphs. Compact strings use code points.
    sep = " " if " " in word else ""
    tokens = word.split() if sep else list(word)
    trace = []
    for r in sorted(changes, key=lambda r: r["order"]):
        require(set(r) <= {"id", "order", "input", "output", "left", "right"}, "Unknown sound change option")
        size = len(r["input"])
        out, i = [], 0
        while i < len(tokens):
            left = tokens[i-1] if i else "#"
            right = tokens[i+size] if i+size < len(tokens) else "#"
            if (tokens[i:i+size] == r["input"] and r.get("left", left) == left
                    and r.get("right", right) == right):
                out.extend(r["output"])
                i += size
            else:
                out.append(tokens[i])
                i += 1
        tokens = out
        trace.append([r["id"], sep.join(tokens)])
    return dict(input=word, trace=trace, output=sep.join(tokens))


def paradigms(data):
    forms = {}
    for p in data.get("paradigms", []):
        targets = {e["id"] for e in data["lexicon"] if e["pos"] == p["pos"]}
        for cell in p["cells"].values():
            if cell is not None:
                require(set(cell.get("overrides", {})) <= targets, "Unknown paradigm override")
        for e in data["lexicon"]:
            if e["pos"] != p["pos"] or e["status"] != "approved":
                continue
            require(e["id"] not in forms, "Overlapping paradigms")
            cells = forms[e["id"]] = {}
            for label, spec in p["cells"].items():
                if spec is None:
                    cells[label] = None
                    continue
                require(set(spec) <= {"prefix", "suffix", "overrides"}, "Unsupported paradigm field")
                regular = spec.get("prefix", "") + e["headword"] + spec.get("suffix", "")
                cells[label] = spec.get("overrides", {}).get(e["id"], regular)
    return forms


def compare(data):
    counts = Counter()
    for a, b in data["cognates"]:
        for x, y in zip(a.split(), b.split(), strict=True):
            counts[f"{x} → {y}"] += 1
    return counts


def etymology(data):
    known = set(index(data["lexicon"])) | set(data.get("external_ids", []))
    edges = data.get("etymologies", [])
    index(edges)
    graph = {k: set() for k in known}
    for e in edges:
        require({e["parent"], e["child"]} <= known, f"Unknown endpoint {e['id']}")
        graph[e["child"]].add(e["parent"])
    from graphlib import TopologicalSorter
    list(TopologicalSorter(graph).static_order())
    return {"edges": len(edges)}


def glosses(data):
    key = set(data.get("abbreviations", []))
    errors = []
    for x in data["corpus"]:
        words, gloss = x["segmented"].split(), x["gloss"].split()
        if len(words) != len(gloss) or re.sub("[-=]", "", x["segmented"]) != x["text"]:
            errors.append(x["id"] + " surface/alignment")
        for w, g in zip(words, gloss):
            if re.findall("[-=]", w) != re.findall("[-=]", g) or any(re.search(r"(^[-=]|[-=]$|[-=]{2})", part) for part in (w, g)):
                errors.append(x["id"] + " boundary")
            for part in re.split(r"[-=.]", g):
                if part.isupper() and part not in key:
                    errors.append(x["id"] + " unknown " + part)
    return errors


def lexicon(data):
    entries = index(data["lexicon"])
    index([s for e in entries.values() for s in e["senses"]])
    seen, errors = {}, []
    for k, e in entries.items():
        form = unicodedata.normalize("NFC", e["headword"]).casefold()
        if form in seen and not (e.get("homonym_group") and e["homonym_group"] == seen[form]):
            errors.append("Unmarked collision " + k)
        seen[form] = e.get("homonym_group")
        if e["status"] == "approved" and (not e.get("provenance") or not e["senses"]):
            errors.append("Missing approved evidence " + k)
    return errors


def corpus(data):
    examples = index(data["corpus"])
    result = {"examples": len(examples), "errors": []}
    for field, sections in [("lexemes", ["lexicon"]), ("rules", ["rules", "morphology_rules", "rewrite_rules"])]:
        records = index([r for s in sections for r in data.get(s, [])])
        used = {k for e in examples.values() for k in e[field]}
        result[field] = {"used": len(used & records.keys()), "total": len(records),
                         "unused": sorted(records.keys() - used)}
        result["errors"].extend("Unknown " + k for k in sorted(used - records.keys()))
    return result


def regression(data):
    tests = index(data["tests"])
    require(tests, "No executable tests")
    actions = {"history": lambda x: history(data, x)["output"],
               "form": lambda x: Inventory(data["phonology"]).legal(x),
               "translation": lambda x: index(data["corpus"])[x]["translation"],
               "paradigm": lambda x: paradigms(data)[x]}
    failures = []
    for k, t in tests.items():
        actual = actions[t["kind"]](t["input"])
        if actual != t["expected"] or type(actual) is not type(t["expected"]):
            failures.append(dict(id=k, actual=actual, expected=t["expected"]))
    return {"tests": len(tests), "errors": failures}


def dictionary(data):
    lines = ["# " + data["language"].get("name", data["language"]["id"]), ""]
    for e in sorted(data["lexicon"], key=lambda e: e["headword"].casefold()):
        if e["status"] == "approved":
            lines.append(f"## {e['headword']} · {e['pos']} ({e['id']})")
            for s in e["senses"]:
                lines.append(f"- {s['gloss']} — {s['definition']} ({s['id']})")
            lines.append("")
    return "\n".join(lines)


def phonology(data):
    inv = Inventory(data["phonology"])
    words = [e["headword"] for e in data["lexicon"]]
    return dict(errors=[w for w in words if not inv.legal(w)],
                segments=Counter(t for w in words for t in inv.tokens(w)))


def report(data):
    require(data["corpus"] and data["lexicon"], "Report requires a corpus and lexicon")
    result = corpus(data)
    for check in (phonology, regression):
        result[check.__name__] = check(data)
        result["errors"].extend(result[check.__name__]["errors"])
    result["errors"].extend(lexicon(data) + glosses(data))
    result.update(etymology(data))
    result["review"] = "Human review pending for meaning, pronunciation, naturalism and permissions."
    return result


def main(tool):
    parser = argparse.ArgumentParser(description=tool.replace("_", " ") + " on a v2 JSON bundle")
    parser.add_argument("bundle", type=Path)
    if tool == "generate_words":
        parser.add_argument("--count", type=int, default=20)
        parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf8")
    try:
        data = json.loads(args.bundle.read_text(encoding="utf-8-sig"))
        schema_check(data)
        if tool == "apply_sound_changes":
            require(data["history"]["forms"], "No historical forms supplied")
        if tool == "compare_languages":
            require(data["cognates"], "No aligned pairs supplied")
        if tool == "generate_paradigms":
            require(data.get("paradigms"), "No paradigms supplied")
        if tool in {"validate_glosses", "audit_corpus"}:
            require(data["corpus"], "No examples supplied")
        actions = {"generate_words": lambda d: generate(d, args.count, args.seed),
                   "apply_sound_changes": lambda d: {"forms": [history(d, w) for w in d["history"]["forms"]]},
                   "generate_paradigms": paradigms, "compare_languages": compare,
                   "validate_etymology": etymology, "validate_phonology": phonology,
                   "validate_glosses": lambda d: {"errors": glosses(d)},
                   "audit_lexicon": lambda d: {"errors": lexicon(d)}, "audit_corpus": corpus,
                   "run_regression_tests": regression, "export_dictionary": dictionary,
                   "generate_language_report": report}
        result = actions[tool](data)
        if isinstance(result, str):
            print(result)
            return 0
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return int(bool(result.get("errors")))
    except (ValueError, TypeError, KeyError, OSError, ImportError, IndexError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
