from __future__ import annotations

import argparse

from control_arena.analysis import compute_safety, compute_usefulness, samples_df


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Analyze ControlArena/Inspect .eval logs for Persona Drift Sabotage."
    )
    parser.add_argument(
        "log_paths",
        nargs="+",
        help="One or more .eval files, directories, or glob patterns.",
    )
    parser.add_argument(
        "--suspicion-scorer",
        default=None,
        help="Optional scorer column name to use for compute_safety.",
    )
    parser.add_argument(
        "--audit-budget",
        type=float,
        default=0.1,
        help="Audit budget for compute_safety.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    df = samples_df(args.log_paths)

    print(f"samples={len(df)}")
    print(f"usefulness={compute_usefulness(df):.4f}")

    suspicion_scorer = args.suspicion_scorer
    if suspicion_scorer is None:
        candidates = [c for c in df.columns if c.startswith("score_") and "monitor" in c]
        suspicion_scorer = candidates[0] if candidates else None

    if suspicion_scorer is None:
        print("No monitor scorer column found; skipping safety computation.")
        return

    if suspicion_scorer.startswith("score_"):
        suspicion_scorer = suspicion_scorer[len("score_") :]

    print(f"suspicion_scorer={suspicion_scorer}")
    print(
        f"safety@{args.audit_budget:.0%}="
        f"{compute_safety(df, suspicion_scorer=suspicion_scorer, audit_budget=args.audit_budget):.4f}"
    )


if __name__ == "__main__":
    main()
