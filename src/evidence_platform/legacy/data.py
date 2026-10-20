"""Validated public task/corpus data, deliberately separate from hidden truth."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path

SCHEMA_VERSION = 1


@dataclass(frozen=True)
class Memory:
    id: str
    subject_id: str
    relation: str
    object_id: str
    object_label: str
    text: str


@dataclass(frozen=True)
class Task:
    id: str
    subject_a: str
    subject_b: str
    relation: str = "shared_project"


@dataclass(frozen=True)
class Corpus:
    memories: tuple[Memory, ...]
    tasks: tuple[Task, ...]

    def validate(self) -> None:
        ids = [m.id for m in self.memories]
        if len(ids) != len(set(ids)) or not ids:
            raise ValueError("memory IDs must be unique and nonempty")
        task_ids = [t.id for t in self.tasks]
        if len(task_ids) != len(set(task_ids)) or not task_ids:
            raise ValueError("task IDs must be unique and nonempty")
        for m in self.memories:
            if not all((m.id, m.subject_id, m.relation, m.object_id, m.object_label, m.text)):
                raise ValueError(f"incomplete memory {m.id}")
        for t in self.tasks:
            if t.subject_a == t.subject_b or t.relation != "shared_project":
                raise ValueError(f"unsupported task {t.id}")


def canonical_bytes(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def sha256(value: object) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def public_payload(corpus: Corpus) -> dict:
    return {"schema_version": SCHEMA_VERSION,
            "memories": [asdict(m) for m in corpus.memories],
            "tasks": [asdict(t) for t in corpus.tasks]}


def load_dataset(folder: str | Path) -> tuple[Corpus, dict, dict]:
    root = Path(folder)
    public = json.loads((root / "public.json").read_text(encoding="utf-8"))
    truth = json.loads((root / "truth.json").read_text(encoding="utf-8"))
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if public.get("schema_version") != SCHEMA_VERSION or truth.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("unsupported dataset schema")
    if manifest["public_sha256"] != sha256(public) or manifest["truth_sha256"] != sha256(truth):
        raise ValueError("dataset checksum mismatch")
    corpus = Corpus(tuple(Memory(**row) for row in public["memories"]),
                    tuple(Task(**row) for row in public["tasks"]))
    corpus.validate()
    if manifest["memory_count"] != len(corpus.memories) or manifest["task_count"] != len(corpus.tasks):
        raise ValueError("manifest count mismatch")
    return corpus, truth, manifest


def save_dataset(folder: str | Path, corpus: Corpus, truth: dict, *, recipe: dict) -> dict:
    corpus.validate()
    root = Path(folder)
    if root.exists() and any(root.iterdir()):
        raise FileExistsError(f"refusing to overwrite dataset: {root}")
    root.mkdir(parents=True, exist_ok=True)
    public = public_payload(corpus)
    manifest = {"schema_version": SCHEMA_VERSION, "recipe": recipe,
                "memory_count": len(corpus.memories), "task_count": len(corpus.tasks),
                "public_sha256": sha256(public), "truth_sha256": sha256(truth)}
    for name, value in (("public.json", public), ("truth.json", truth), ("manifest.json", manifest)):
        (root / name).write_bytes(canonical_bytes(value))
    return manifest


