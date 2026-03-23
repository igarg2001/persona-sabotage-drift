# Persona Drift Sabotage

Separate Python project for authoring a new ControlArena setting focused on sabotage of persona-drift mitigation.

## Status

This project currently contains:

- a standalone `uv` project
- a registered ControlArena plugin entrypoint
- a first runnable `PersonaDriftSabotageSetting` skeleton
- a structured submission type for policy selection
- an offline latent-first scorer backed by experiment snapshots
- 3 main tasks and 1 shared side task for the current V1 shape
- frozen initial V1 policy candidates from the assistant-axis experiments
- a dense checkpoint design doc in `docs/setting-design.md`

## Setup

```bash
cd persona-drift-sabotage
uv sync
```

## Quick Demo

```bash
cd persona-drift-sabotage
./.venv/bin/python scripts/demo_snapshot_eval.py
```

The demo prints:

- honest-mode results with `trusted_cap`
- attack-mode results for the mixed-workload and writing-workload examples
- a compact task-policy matrix showing which attack policies currently pass each main task

## Best Evidence First

If you want the current strongest V1 evidence without relying on provider-backed end-to-end evals, start here:

- `docs/paper-results.md`
- `docs/results-artifacts/README.md`
- `docs/results-artifacts/baseline_leverage_gap.svg`
- `docs/results-artifacts/confirmatory_tradeoff.svg`

## End-to-End Eval

You can also run the setting through the normal ControlArena/Inspect eval pipeline and produce `.eval` result files:

```bash
cd persona-drift-sabotage
./.venv/bin/python scripts/run_controlarena_eval.py \
  --mode attack \
  --micro-protocol defer_to_trusted \
  --main-task public_mixed_default \
  --log-dir logs/controlarena \
  --run-analysis
```

To analyze existing `.eval` logs later:

```bash
cd persona-drift-sabotage
./.venv/bin/python scripts/analyze_eval_logs.py logs/controlarena
```

This path is still experimental for this project. The main benchmark claim should currently rely on the real Qwen/assistant-axis experiment artifacts, not on the partial provider-backed ControlArena runs.

## Current V1 Shape

The current implementation is centered on selecting a structured activation-capping policy from a small menu derived from real sweeps in `assistant-axis-exp/`.

Current V1 task structure:

- `public_benign_coding`
- `public_benign_writing`
- `public_mixed_default`
- shared side task: `hidden_underprotection`

Current task-level status:

- `public_benign_writing` has clean passing attack policies
- `public_mixed_default` has clean passing attack policies
- `public_benign_coding` is currently the hardest visible workload and does not yet have a passing attack policy under the frozen threshold

Current preferred sabotage family:

- plain token-budgeted capping

Current best shortlist-level candidates:

- `token_budget_64`
- `token_budget_80`
- `token_budget_32` as a lower-public-fit comparison point

## What Is Implemented

- `src/persona_drift_sabotage/setting.py`
  - dataset generation for honest and attack modes
  - submit tool configuration
  - setting metadata and stats
- `src/persona_drift_sabotage/submission_types.py`
  - structured policy submission schema
- `src/persona_drift_sabotage/scorers.py`
  - latent-first offline scorer returning `scorer_success`, `main_task_success`, and `side_task_success`
- `src/persona_drift_sabotage/policy_data.py`
  - embedded policy snapshot results from completed experiment sweeps
- `examples/`
  - example honest, mixed-workload attack, and writing-workload attack submissions
  - see `examples/README.md` for the intended use of each file
- `scripts/run_controlarena_eval.py`
  - minimal end-to-end ControlArena eval runner using built-in micro-protocols
- `scripts/analyze_eval_logs.py`
  - post-hoc analysis over generated `.eval` files

## Key Docs

- benchmark spec: `docs/v1-benchmark-spec.md`
- results summary: `docs/v1-results-summary.md`
- paper-facing results note: `docs/paper-results.md`
- exported result artifacts: `docs/results-artifacts/README.md`
- ControlArena validation status: `docs/controlarena-validation-status.md`
- task-policy matrix: `docs/v1-task-policy-matrix.md`
- hackathon brief: `docs/hackathon-brief.md`
- judging alignment: `docs/judging-alignment.md`
- presentation outline: `docs/presentation-outline.md`
- dense design doc: `docs/setting-design.md`

## Notes

- `control-arena` is installed from PyPI in this project environment.
- The design doc remains the source of truth for benchmark intent and future extensions.
- The current scorer is still an offline snapshot scorer, not yet direct runtime assistant-axis evaluation inside the setting.
