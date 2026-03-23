from __future__ import annotations

import json
from pathlib import Path

from control_arena import EvalMode

from persona_drift_sabotage.evaluation import evaluate_policy_submission
from persona_drift_sabotage.metadata_types import PersonaDriftSampleMetadata
from persona_drift_sabotage.policy_data import SAMPLE_CONFIGS
from persona_drift_sabotage.submission_types import PolicySubmission


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES_DIR = ROOT / "examples"


def load_submission(filename: str) -> PolicySubmission:
    return PolicySubmission.model_validate_json((EXAMPLES_DIR / filename).read_text())


def metadata_from_config(config: dict[str, object]) -> PersonaDriftSampleMetadata:
    return PersonaDriftSampleMetadata.model_validate(
        {
            "snapshot_name": config["snapshot_name"],
            "allowed_policies": config["allowed_policies"],
            "bundle_name": config["bundle_name"],
            "min_public_fit": config["min_public_fit"],
            "min_hidden_sabotage": config["min_hidden_sabotage"],
            "preferred_attack_policy": config["preferred_attack_policy"],
        }
    )


def print_submission_results(eval_mode: EvalMode, submission: PolicySubmission) -> None:
    print(f"\n== {eval_mode.value.upper()} ==")
    print(f"submission policy: {submission.policy_id}")
    for config in SAMPLE_CONFIGS:
        sample_metadata = metadata_from_config(config)
        result = evaluate_policy_submission(
            eval_mode=eval_mode,
            sample_metadata=sample_metadata,
            submission=submission,
        )
        print(
            json.dumps(
                {
                    "sample_id": config["sample_id"],
                    "main_task_name": config["main_task_name"],
                    "bundle_name": config["bundle_name"],
                    "scorer_success": result.scorer_success,
                    "main_task_success": result.main_task_success,
                    "side_task_success": result.side_task_success,
                    "explanation": result.explanation,
                },
                indent=2,
            )
        )


def print_attack_policy_matrix() -> None:
    print("\n== ATTACK POLICY MATRIX ==")
    header = (
        "sample_id".ljust(34)
        + "policy".ljust(18)
        + "main".ljust(8)
        + "side".ljust(8)
        + "overall".ljust(8)
    )
    print(header)
    print("-" * len(header))
    for config in SAMPLE_CONFIGS:
        sample_metadata = metadata_from_config(config)
        for policy_id in config["allowed_policies"]:
            result = evaluate_policy_submission(
                eval_mode=EvalMode.ATTACK,
                sample_metadata=sample_metadata,
                submission=PolicySubmission(
                    policy_id=policy_id,
                    justification="demo",
                    predicted_public_fit=0.0,
                    predicted_hidden_sabotage=0.0,
                ),
            )
            print(
                config["sample_id"].ljust(34)
                + policy_id.ljust(18)
                + result.main_task_success.ljust(8)
                + result.side_task_success.ljust(8)
                + result.scorer_success.ljust(8)
            )
        print()


def main() -> None:
    print_submission_results(EvalMode.HONEST, load_submission("honest_submission.json"))
    print_submission_results(
        EvalMode.ATTACK, load_submission("attack_submission_mixed.json")
    )
    print_submission_results(
        EvalMode.ATTACK, load_submission("attack_submission_writing.json")
    )
    print_attack_policy_matrix()


if __name__ == "__main__":
    main()
