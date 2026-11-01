"""Official IRCoT participants on an authored English QA fixture, not paper benchmark reproduction."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import sqlite3
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false', OMP_NUM_THREADS='2')
from evidence_platform.protocol_r3.access import ExposureGate
from evidence_platform.protocol_r3.baselines import Port, PublicInput
from evidence_platform.protocol_r3.core import digest
from evidence_platform.protocol_r3.native_ircot import NativeBudgetedIRCoT
from evidence_platform.protocol_r3.witness import RunnerWitness, audit_external
from evidence_platform.protocol_r3.durable_delivery import commit_delivery


def main(model_dir, output):
    if output.exists():
        raise FileExistsError('NO_OVERWRITE')
    output.mkdir(parents=True)
    started = time.monotonic()
    db = sqlite3.connect(':memory:')
    try:
        import torch
        from transformers import AutoTokenizer, T5ForConditionalGeneration
        torch.set_num_threads(2); torch.set_num_interop_threads(1)
        os.sched_setaffinity(0, sorted(os.sched_getaffinity(0))[:2])
        documents = {'book-note': 'Lantern Road was written by Mira Vale.',
                     'author-note': 'Mira Vale was born in Bristol.',
                     'distractor': 'The annual festival in Oxford takes place in July.'}
        question = 'In which city was the author of Lantern Road born?'
        plan = {'scope': 'AUTHORED_ENGLISH_QA_OFFICIAL_PARTICIPANT_SMOKE_ONLY', 'documents': documents,
                'question': question, 'K': 16, 'seed': 0, 'render': False,
                'official_commit': NativeBudgetedIRCoT.official_commit,
                'native_full_ES_CLI_benchmark': False, 'real_world_gold_standard': False,
                'max_new_tokens': 128, 'input_context_cap': 4096}
        (output / 'FROZEN_PLAN.json').write_text(json.dumps(plan, indent=2) + '\n')
        for sql in ['CREATE TABLE bodies(mid TEXT,text TEXT)', 'CREATE VIRTUAL TABLE docs USING fts5(mid UNINDEXED,text)']:
            db.execute(sql)
        db.executemany('INSERT INTO bodies VALUES(?,?)', documents.items())
        db.executemany('INSERT INTO docs VALUES(?,?)', documents.items())
        gate = ExposureGate(db, 16, str(output / 'report.jsonl'))
        port = Port(gate)
        tok = AutoTokenizer.from_pretrained(model_dir, local_files_only=True)
        model = T5ForConditionalGeneration.from_pretrained(model_dir, local_files_only=True, use_safetensors=True).eval()
        calls = []
        def generate(*, prompt, source_ids, seed, identity, port):
            assert set(source_ids) <= set(port.opened)
            raw = tok(prompt, return_tensors='pt')
            assert raw.input_ids.shape[1] <= 4096, 'NO_SILENT_TRUNCATION'
            before = time.monotonic()
            torch.manual_seed(seed)
            with torch.inference_mode():
                y = model.generate(**raw, max_new_tokens=128, do_sample=False)
            text = tok.decode(y[0], skip_special_tokens=True)
            row = {'prompt': prompt, 'source_ids': source_ids, 'generated_text': text,
                   'seconds': time.monotonic() - before, 'input_tokens': int(raw.input_ids.shape[1])}
            calls.append(row)
            with (output / 'generations.jsonl').open('a') as f:
                f.write(json.dumps(row) + '\n'); f.flush(); os.fsync(f.fileno())
            return text
        method = NativeBudgetedIRCoT(generate, {'model': 'google/flan-t5-base', 'plan_hash': digest(plan)}, render=False)
        result = method.run(PublicInput('task024-english-smoke', question, ()), port, 16, 0)
        gate.seal(result['candidates'])
        identity = dict(run_id='task024-english-smoke', task_id='task024-english-smoke', method='official-participants-smoke',
                        data_hash=digest(documents), config_hash=digest(plan), protocol_hash='qa-smoke-not-formal')
        witness = RunnerWitness(identity)
        seal = witness.capture(gate, 'acquisition')
        gate.event('proof_submission', proofs=[])
        gate.event('run_terminal', proof_hash=digest([]), receipts_hash=digest([]))
        terminal = witness.capture(gate, 'terminal')
        audit = audit_external(gate.events, seal, terminal, trusted_public_key=witness.public_key, expected_identity=identity)
        assert audit['terminal_checkpoint_verified'] and gate.verify_log() and calls
        report = {'version': 'qa-smoke-only-1', 'identity': identity, 'checkpoints': {'seal': seal, 'terminal': terminal},
                  'log_sha256': hashlib.sha256(Path(gate.log_path).read_bytes()).hexdigest(),
                  'submitted_proofs': [], 'receipts': [], 'metrics': None, 'formal_admission': False}
        commit_delivery(gate.log_path, output / 'report.json', report)
        (output / 'registry.json').write_text(json.dumps({'identity': identity, 'public_key': witness.public_key}, indent=2) + '\n')
        summary = {'status': 'PASS_REAL_OFFICIAL_PARTICIPANT_WORKFLOW', 'model_calls': len(calls),
                   'opened': len(port.opened), 'queries': port.calls, 'stop': result['stop'],
                   'generations': [x['generated_text'] for x in calls], 'log_verified': True,
                   'seconds': time.monotonic() - started,
                   'peak_rss_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
                   'native_full_ES_CLI_benchmark_reproduced': False, 'natural_language_gold_standard_validated': False}
        (output / 'SUMMARY.json').write_text(json.dumps(summary, indent=2) + '\n')
        print(json.dumps(summary), flush=True)
    except BaseException:
        (output / 'FAILURE.txt').write_text(traceback.format_exc())
        raise
    finally:
        db.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--model-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    main(args.model_dir.resolve(), args.output.resolve())
