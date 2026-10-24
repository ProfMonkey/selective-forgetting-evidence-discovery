"""Small examples whose full contents can be audited by a person."""

from .data import Corpus, Memory, Task
from .judge import build_truth


def tiny() -> tuple[Corpus, dict, dict]:
    rows = (
        Memory("M1", "lin", "participates", "P", "P", "林舟参加项目 P"),
        Memory("M2", "chen", "participates", "P", "P", "陈岚参加项目 P"),
        Memory("M3", "lin", "participates", "Q", "Q", "林舟参加项目 Q"),
        Memory("M4", "chen", "participates", "Q", "Q", "陈岚参加项目 Q"),
        Memory("M5", "lin", "lives_in", "city", "海城", "林舟住海城"),
        Memory("M6", "chen", "lives_in", "city", "海城", "陈岚住海城"),
        Memory("M7", "lin", "participates", "R1", "R", "林舟参加 ID=R1、名为 R 的项目"),
        Memory("M8", "chen", "participates", "R2", "R", "陈岚参加 ID=R2、名为 R 的项目"),
        Memory("M9", "lin", "participates", "S", "S", "林舟参加项目 S；缺另一前提"),
        Memory("M10", "P", "mentions", "Q", "Q", "示意关联，不是参与证明"),
        Memory("M11", "A", "edge", "X", "X", "搜索图 A→X"),
        Memory("M12", "A", "edge", "U", "U", "搜索图 A→U"),
        Memory("M13", "X", "edge", "Z", "Z", "搜索图 X→Z"),
        Memory("M14", "Z", "edge", "Y", "Y", "搜索图 Z→Y"),
        Memory("M15", "Y", "edge", "B", "B", "搜索图 Y→B"),
        Memory("M16", "V", "edge", "B", "B", "搜索图 V→B"),
        Memory("M17", "U", "edge", "A", "A", "搜索图 U→A 循环"),
    )
    corpus = Corpus(rows, (Task("T1", "lin", "chen"),))
    return corpus, build_truth(corpus), {"generator_version": "hand_audited_v1",
                                        "size": len(rows), "purpose": "manual validation"}

