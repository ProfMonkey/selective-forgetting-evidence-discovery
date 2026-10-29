import argparse, collections, glob, hashlib, json, os, zipfile

def canon(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

parser = argparse.ArgumentParser(description="Cross-check archived proof receipts against original exposure events.")
parser.add_argument("--raw-dir", required=True, help="Directory containing the raw family ZIPs")
parser.add_argument("--output", required=True, help="Output JSON path")
args = parser.parse_args()
errors, counts, samples = collections.Counter(), collections.Counter(), {}

for archive in glob.glob(os.path.join(args.raw_dir, "*.zip")):
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            if not name.endswith("/report.json.delivery/proof.json"):
                continue
            base = name.rsplit("/", 1)[0]
            event_name = "/".join(base.split("/")[:-1]) + "/report.jsonl"
            try:
                proof = json.loads(z.read(name))
                events = [json.loads(line) for line in z.read(event_name).splitlines()]
            except Exception:
                errors["read_error"] += 1
                continue
            exposure_by_seq = {e.get("seq"): e for e in events if e.get("kind") == "exposure"}
            counts["proof_files"] += 1
            counts["submitted_proofs"] += len(proof.get("submitted_proofs", []))
            counts["receipts"] += len(proof.get("receipts", []))
            if len(proof.get("receipts", [])) != len(proof.get("submitted_proofs", [])):
                errors["receipt_proof_count_mismatch"] += 1
            for receipt in proof.get("receipts", []):
                counts["receipt_premises"] += len(receipt.get("premises", {}))
                for premise_hash, premise in receipt.get("premises", {}).items():
                    event = exposure_by_seq.get(premise.get("event_id"))
                    if event is None:
                        errors["referenced_exposure_missing"] += 1
                        samples.setdefault("referenced_exposure_missing", (name, premise))
                        continue
                    raw = event.get("content", "").encode("utf-8")
                    start, end = premise.get("start", -1), premise.get("end", -1)
                    span = raw[start:end] if isinstance(start, int) and isinstance(end, int) and 0 <= start <= end <= len(raw) else b""
                    try:
                        fact = json.loads(span.decode("utf-8"))
                        fact_hash = sha(canon(fact))
                        valid_fact = isinstance(fact, dict)
                    except Exception:
                        fact_hash, valid_fact = "", False
                    checks = {
                        "event_hash": event.get("hash") == premise.get("event_hash"),
                        "source_mid": event.get("mid") == premise.get("source"),
                        "phase": event.get("phase") == premise.get("phase"),
                        "component": event.get("component") == premise.get("component"),
                        "span_valid_json_fact": valid_fact,
                        "premise_fact_hash": premise_hash == fact_hash,
                        "span_boundary": (start == 0 or raw[start-1:start] == b"\\n") and (end == len(raw) or raw[end-1:end] == b"\\n"),
                    }
                    for check, passed in checks.items():
                        counts["check_" + check + "_total"] += 1
                        if not passed:
                            errors[check + "_mismatch"] += 1
                            samples.setdefault(check + "_mismatch", (name, premise, event, premise_hash))

out = {
    "scope": "Archived proof receipt premises cross-checked against immutable report.jsonl exposure events; all confirmation family archives.",
    "counts": dict(counts), "errors": dict(errors),
    "samples": {key: str(value)[:1200] for key, value in samples.items()},
    "interpretation": "Checks receipt-to-exposure linkage fields and premise key hashes. Combined with semantic_proof_audit.json, this checks archive-internal proof provenance and rule-tree consistency, not omitted inference rules or external truth."
}
with open(args.output, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, sort_keys=True)
print(json.dumps(out, indent=2, sort_keys=True))
