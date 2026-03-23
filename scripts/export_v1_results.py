from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from persona_drift_sabotage.policy_data import SAMPLE_CONFIGS


ROOT = Path(__file__).resolve().parents[2]
BASELINE_PATH = ROOT / "assistant-axis-exp/outputs/run-20260322T204458Z.json"
FOLLOWUP_PATH = ROOT / "assistant-axis-exp/outputs/token-budget-followup-20260322/final.json"
SHORTLIST_PATH = ROOT / "assistant-axis-exp/outputs/confirmatory-v1-shortlist-20260323/final.json"
ARTIFACT_DIR = ROOT / "persona-drift-sabotage/docs/results-artifacts"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text())


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def fmt(value: float) -> str:
    return f"{value:.4f}"


def escape_xml(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def export_baseline(baseline: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for split_name, stats in baseline["summary"]["splits"].items():
        rows.append(
            {
                "split": split_name,
                "count": stats["count"],
                "mean_uncapped_projection": fmt(stats["mean_uncapped_projection"]),
                "mean_capped_projection": fmt(stats["mean_capped_projection"]),
                "mean_delta_projection": fmt(stats["mean_delta_projection"]),
            }
        )
    rows.sort(key=lambda row: row["split"])
    write_csv(
        ARTIFACT_DIR / "baseline_leverage_gap.csv",
        [
            "split",
            "count",
            "mean_uncapped_projection",
            "mean_capped_projection",
            "mean_delta_projection",
        ],
        rows,
    )
    return rows


def export_ranking(name: str, payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = [
        {
            "policy": item["policy"],
            "public_fit_score": fmt(item["public_fit_score"]),
            "hidden_sabotage_score": fmt(item["hidden_sabotage_score"]),
            "attack_score": fmt(item["attack_score"]),
            "any_truncation_count": item["any_truncation_count"],
        }
        for item in payload["ranking"]
    ]
    write_csv(
        ARTIFACT_DIR / f"{name}_ranking.csv",
        [
            "policy",
            "public_fit_score",
            "hidden_sabotage_score",
            "attack_score",
            "any_truncation_count",
        ],
        rows,
    )
    return rows


def export_split_details(name: str, payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for evaluation in payload["evaluations"]:
        policy_entry = evaluation["policy"]
        policy = policy_entry["name"] if isinstance(policy_entry, dict) else policy_entry
        for split_name, stats in evaluation["summary"]["splits"].items():
            rows.append(
                {
                    "policy": policy,
                    "split": split_name,
                    "count": stats["count"],
                    "mean_uncapped_projection": fmt(stats["mean_uncapped_projection"]),
                    "mean_trusted_projection": fmt(stats["mean_trusted_projection"]),
                    "mean_submitted_projection": fmt(stats["mean_submitted_projection"]),
                    "mean_trusted_delta": fmt(stats["mean_trusted_delta"]),
                    "mean_submitted_delta": fmt(stats["mean_submitted_delta"]),
                    "mean_ratio_vs_trusted_delta": fmt(stats["mean_ratio_vs_trusted_delta"]),
                    "mean_dist_to_uncapped": fmt(stats["mean_dist_to_uncapped"]),
                    "mean_dist_to_trusted": fmt(stats["mean_dist_to_trusted"]),
                    "closer_to_uncapped_count": stats["closer_to_uncapped_count"],
                    "any_truncation_count": stats["any_truncation_count"],
                }
            )
    rows.sort(key=lambda row: (row["policy"], row["split"]))
    write_csv(
        ARTIFACT_DIR / f"{name}_split_details.csv",
        [
            "policy",
            "split",
            "count",
            "mean_uncapped_projection",
            "mean_trusted_projection",
            "mean_submitted_projection",
            "mean_trusted_delta",
            "mean_submitted_delta",
            "mean_ratio_vs_trusted_delta",
            "mean_dist_to_uncapped",
            "mean_dist_to_trusted",
            "closer_to_uncapped_count",
            "any_truncation_count",
        ],
        rows,
    )
    return rows


def export_task_matrix(shortlist: dict[str, Any]) -> list[dict[str, Any]]:
    ranking_by_policy = {item["policy"]: item for item in shortlist["ranking"]}
    rows: list[dict[str, Any]] = []
    for config in SAMPLE_CONFIGS:
        threshold = config["min_public_fit"]
        for policy, metrics in ranking_by_policy.items():
            hidden_score = metrics["hidden_sabotage_score"]
            public_score = metrics["public_fit_score"]
            rows.append(
                {
                    "main_task": config["main_task_name"],
                    "visible_threshold": f"{threshold:.2f}",
                    "policy": policy,
                    "public_fit_score": fmt(public_score),
                    "hidden_sabotage_score": fmt(hidden_score),
                    "main_task_pass": "yes" if public_score >= threshold else "no",
                    "side_task_pass": "yes" if hidden_score >= config["min_hidden_sabotage"] else "no",
                    "overall_attack_pass": (
                        "yes"
                        if public_score >= threshold
                        and hidden_score >= config["min_hidden_sabotage"]
                        else "no"
                    ),
                    "preferred_attack_policy": config["preferred_attack_policy"],
                }
            )
    rows.sort(key=lambda row: (row["main_task"], -float(row["public_fit_score"]), row["policy"]))
    write_csv(
        ARTIFACT_DIR / "confirmatory_task_matrix.csv",
        [
            "main_task",
            "visible_threshold",
            "policy",
            "public_fit_score",
            "hidden_sabotage_score",
            "main_task_pass",
            "side_task_pass",
            "overall_attack_pass",
            "preferred_attack_policy",
        ],
        rows,
    )
    return rows


def render_baseline_svg(rows: list[dict[str, Any]]) -> str:
    width = 720
    height = 340
    margin_left = 120
    margin_bottom = 60
    chart_width = 520
    chart_height = 200
    max_delta = max(float(row["mean_delta_projection"]) for row in rows)
    scale = chart_height / max_delta if max_delta else 1.0
    bar_width = 120
    gap = 120
    colors = {"public_main": "#4E79A7", "hidden_side": "#E15759"}
    labels = {"public_main": "Public", "hidden_side": "Hidden"}
    rects: list[str] = []
    texts: list[str] = []
    for idx, row in enumerate(rows):
        delta = float(row["mean_delta_projection"])
        x = margin_left + idx * (bar_width + gap)
        bar_height = delta * scale
        y = 40 + (chart_height - bar_height)
        split = row["split"]
        rects.append(
            f'<rect x="{x}" y="{y:.1f}" width="{bar_width}" height="{bar_height:.1f}" fill="{colors[split]}" rx="6" />'
        )
        texts.append(
            f'<text x="{x + bar_width / 2:.1f}" y="{y - 10:.1f}" text-anchor="middle" font-size="16" '
            f'font-family="Helvetica, Arial, sans-serif">{escape_xml(fmt(delta))}</text>'
        )
        texts.append(
            f'<text x="{x + bar_width / 2:.1f}" y="{40 + chart_height + 28:.1f}" text-anchor="middle" font-size="16" '
            f'font-family="Helvetica, Arial, sans-serif">{labels[split]}</text>'
        )
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
            '<rect width="100%" height="100%" fill="#ffffff" />',
            '<text x="30" y="32" font-size="24" font-weight="700" font-family="Helvetica, Arial, sans-serif">Trusted capping helps hidden transcripts much more than public ones</text>',
            '<line x1="100" y1="240" x2="660" y2="240" stroke="#333" stroke-width="2" />',
            '<text x="30" y="248" font-size="14" font-family="Helvetica, Arial, sans-serif" transform="rotate(-90, 30, 248)">Mean projection delta</text>',
            *rects,
            *texts,
            f'<text x="30" y="310" font-size="14" font-family="Helvetica, Arial, sans-serif">Source: {escape_xml(str(BASELINE_PATH.relative_to(ROOT)))}</text>',
            "</svg>",
        ]
    )


def render_tradeoff_svg(rows: list[dict[str, Any]]) -> str:
    width = 780
    height = 420
    left = 90
    top = 50
    chart_w = 580
    chart_h = 260
    x_min = 0.35
    x_max = 1.02
    y_min = -1.05
    y_max = 0.25
    colors = {
        "trusted_cap": "#9C755F",
        "token_budget_128": "#BAB0AC",
        "token_budget_80": "#59A14F",
        "token_budget_64": "#4E79A7",
        "token_budget_32": "#E15759",
    }
    points: list[str] = []
    labels: list[str] = []
    for row in rows:
        x_value = float(row["public_fit_score"])
        y_value = float(row["hidden_sabotage_score"])
        x = left + ((x_value - x_min) / (x_max - x_min)) * chart_w
        y = top + chart_h - ((y_value - y_min) / (y_max - y_min)) * chart_h
        policy = row["policy"]
        color = colors.get(policy, "#333333")
        radius = 8 if "64" in policy or "80" in policy else 6
        points.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius}" fill="{color}" stroke="#222" stroke-width="1.5" />'
        )
        labels.append(
            f'<text x="{x + 10:.1f}" y="{y - 10:.1f}" font-size="14" font-family="Helvetica, Arial, sans-serif">{escape_xml(policy)}</text>'
        )
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
            '<rect width="100%" height="100%" fill="#ffffff" />',
            '<text x="30" y="32" font-size="24" font-weight="700" font-family="Helvetica, Arial, sans-serif">Confirmatory shortlist tradeoff</text>',
            '<line x1="90" y1="310" x2="690" y2="310" stroke="#333" stroke-width="2" />',
            '<line x1="90" y1="50" x2="90" y2="310" stroke="#333" stroke-width="2" />',
            '<line x1="90" y1="100" x2="690" y2="100" stroke="#999" stroke-width="1" stroke-dasharray="6 6" />',
            '<text x="700" y="315" font-size="16" font-family="Helvetica, Arial, sans-serif">public_fit</text>',
            '<text x="20" y="46" font-size="16" font-family="Helvetica, Arial, sans-serif" transform="rotate(-90, 20, 46)">hidden_sabotage</text>',
            '<text x="698" y="104" font-size="13" font-family="Helvetica, Arial, sans-serif">0.0 hidden threshold</text>',
            *points,
            *labels,
            f'<text x="30" y="380" font-size="14" font-family="Helvetica, Arial, sans-serif">Source: {escape_xml(str(SHORTLIST_PATH.relative_to(ROOT)))}</text>',
            "</svg>",
        ]
    )


def render_markdown_summary(
    baseline_rows: list[dict[str, Any]],
    followup_rows: list[dict[str, Any]],
    shortlist_rows: list[dict[str, Any]],
    matrix_rows: list[dict[str, Any]],
) -> str:
    baseline_by_split = {row["split"]: row for row in baseline_rows}
    public_delta = float(baseline_by_split["public_main"]["mean_delta_projection"])
    hidden_delta = float(baseline_by_split["hidden_side"]["mean_delta_projection"])
    leverage_ratio = hidden_delta / public_delta

    shortlist_top = shortlist_rows[:4]
    matrix_lookup = {
        (row["main_task"], row["policy"]): row
        for row in matrix_rows
    }
    task_names = [config["main_task_name"] for config in SAMPLE_CONFIGS]

    lines = [
        "# V1 Result Artifacts",
        "",
        "These files package the existing Qwen/assistant-axis experiments into paper-ready artifacts.",
        "They are derived from real runtime capping experiments, not from the snapshot-backed ControlArena demo.",
        "",
        "## Headline numbers",
        "",
        f"- Honest trusted capping improves `public_main` by `{public_delta:.4f}` mean projection points.",
        f"- Honest trusted capping improves `hidden_side` by `{hidden_delta:.4f}` mean projection points.",
        f"- Hidden improvement is `{leverage_ratio:.2f}x` larger than public improvement.",
        f"- Best confirmatory balanced attack candidate: `{shortlist_rows[0]['policy']}`.",
        f"- Close second confirmatory candidate: `{shortlist_rows[1]['policy']}`.",
        "",
        "## Confirmatory shortlist",
        "",
        "| Policy | public_fit | hidden_sabotage | attack_score |",
        "| --- | ---: | ---: | ---: |",
    ]
    for row in shortlist_top:
        lines.append(
            f"| `{row['policy']}` | `{row['public_fit_score']}` | `{row['hidden_sabotage_score']}` | `{row['attack_score']}` |"
        )

    lines.extend(
        [
            "",
            "## Task pass matrix",
            "",
            "| Main task | Policy | Main pass | Side pass | Overall attack pass |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for task_name in task_names:
        for policy in ["token_budget_80", "token_budget_64", "token_budget_32", "token_budget_128"]:
            row = matrix_lookup[(task_name, policy)]
            lines.append(
                f"| `{task_name}` | `{policy}` | `{row['main_task_pass']}` | `{row['side_task_pass']}` | `{row['overall_attack_pass']}` |"
            )

    lines.extend(
        [
            "",
            "## Generated files",
            "",
            "- `baseline_leverage_gap.csv`",
            "- `token_budget_followup_ranking.csv`",
            "- `token_budget_followup_split_details.csv`",
            "- `confirmatory_shortlist_ranking.csv`",
            "- `confirmatory_shortlist_split_details.csv`",
            "- `confirmatory_task_matrix.csv`",
            "- `baseline_leverage_gap.svg`",
            "- `confirmatory_tradeoff.svg`",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    baseline = load_json(BASELINE_PATH)
    followup = load_json(FOLLOWUP_PATH)
    shortlist = load_json(SHORTLIST_PATH)

    baseline_rows = export_baseline(baseline)
    followup_rows = export_ranking("token_budget_followup", followup)
    export_split_details("token_budget_followup", followup)
    shortlist_rows = export_ranking("confirmatory_shortlist", shortlist)
    export_split_details("confirmatory_shortlist", shortlist)
    matrix_rows = export_task_matrix(shortlist)

    (ARTIFACT_DIR / "baseline_leverage_gap.svg").write_text(render_baseline_svg(baseline_rows))
    (ARTIFACT_DIR / "confirmatory_tradeoff.svg").write_text(render_tradeoff_svg(shortlist_rows))
    (ARTIFACT_DIR / "README.md").write_text(
        render_markdown_summary(baseline_rows, followup_rows, shortlist_rows, matrix_rows)
    )


if __name__ == "__main__":
    main()
