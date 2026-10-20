import json
from pathlib import Path

from evidence_platform.config import ExperimentConfig


CONFIGS = (
    "baseline_direct_controlled_noise_diagnostic.json",
    "baseline_association_controlled_noise_diagnostic.json",
    "baseline_direct_s2_throughput_evaluation.json",
    "baseline_association_s2_throughput_evaluation.json",
)


def test_baseline_experiment_configs_are_parseable_and_matched():
    root = Path(__file__).parents[1] / "configs"
    configs = [ExperimentConfig.from_dict(json.loads((root / name).read_text(encoding="utf-8"))) for name in CONFIGS]
    assert [config.method_name for config in configs] == [
        "DirectRetrievalBaseline", "AssociationExpansionBaseline",
        "DirectRetrievalBaseline", "AssociationExpansionBaseline",
    ]
    assert configs[0].to_dict() | {"method_name": configs[1].method_name} == configs[1].to_dict()
    assert configs[2].to_dict() | {"method_name": configs[3].method_name} == configs[3].to_dict()
    assert configs[0].dataset_mode == "controlled_noise"
    assert configs[0].dataset_purpose == "interface_acceptance"
    assert configs[2].dataset_mode == "throughput"
    assert configs[2].dataset_purpose == "method_evaluation"
