# Run records and helper commands

`poc.py` uses Python 3.10+ and the standard library. It initializes local files, validates records, and performs optional read-only Kubernetes preflight. It is not an autonomous deployment engine, secret scrubber, authorization mechanism, or semantic judge of test results. The agent performs research and implementation with host tools and must evaluate the actual evidence.

```bash
python3 <skill-dir>/scripts/poc.py init .work/pocs/example --objective 'Compare approaches for the requested feature'
python3 <skill-dir>/scripts/poc.py check .work/pocs/example
python3 <skill-dir>/scripts/poc.py check .work/pocs/example --ready
python3 <skill-dir>/scripts/poc.py check .work/pocs/example --complete
```

Initialization refuses an existing directory, including an empty directory or symlink. To resume, read it rather than initialize again. `check` never changes state. Exit code 0 means the requested consistency checks passed, 1 means invalid/incomplete records, and 2 means CLI usage error. Keep one writer for a run; do not edit `run.json` concurrently.

New runs use schema version 2 and default to `decision_goal: compare`. For an explicitly user-requested mechanism-only proof, initialize with `--goal mechanism` and preserve that request in `brief.md`. A mechanism check does not validate a comparative recommendation. The check output includes `decision_goal` so this distinction is visible.

## Files

| File | Purpose |
| --- | --- |
| `brief.md` | User intent, scope, requirements and acceptance |
| `research.md` | Concepts, versioned sources, repository map, competing approaches |
| `plan.md` | Topology, authorization, preflight, matrix, budgets, rollback |
| `run.json` | Machine-checkable progress, experiments, attempts, resource ledger |
| `runbook.md` | Parameterized reproduction and cleanup instructions |
| `report.md` | Decision, results, tradeoffs, implementation work, limitations |
| `artifacts/` | Prototype, manifests, setup/verify/cleanup scripts |
| `evidence/` | Inspected and sanitized observations, with timestamps and provenance |
| `private/` | Ignored local connection references and sensitive rollback data; never export |

The whole `.work/` tree is ignored by this repository. Other output locations are not automatically ignored; check the destination's Git rules. Local privacy permissions and ignore files do not make a file safe to share. Manually inspect/redact reports, commands and evidence; do not store actual secret values in any shareable field. Evidence paths must be relative files inside the run and cannot point into `private/` or escape through a symlink.

## State contract (schema version 2)

Top-level fields are initialized for you. `phase` is one of `discovery`, `planning`, `awaiting_environment`, `ready`, `experimenting`, `reporting`, `blocked`, `completed`. Set `next_action` after each meaningful step, including how to resume a blocked run. `verdict` is `inconclusive` until evidence justifies `supported`, `supported_with_constraints`, or `not_supported`. Failed approaches can still lead to a completed investigation. For a supported verdict, set `recommended_approach` to the ID validated by passing required experiments.

Edit the arrays as research and experiments progress. This is an **illustrative, explicitly narrow mechanism experiment**, not evidence that any real feature was tested. Comparison runs also need the records in the next section:

```json
{
  "decision_goal": "mechanism",
  "repositories": [{"role": "target", "location": "https://example.org/team/project", "revision": "exact-commit-and-any-local-diff"}],
  "requirements": [{"id": "R1", "question": "Does the public API preserve the requested value?", "acceptance": "Consumer reads back the same value", "required": true}],
  "approaches": [{"id": "A1", "summary": "Use the existing public API"}],
  "environments": [{"id": "L1", "kind": "local", "role": "test process", "ready": true, "identity": "isolated-local-process", "baseline": "Runtime/version and baseline recorded in plan.md"}],
  "experiments": [{
    "id": "E1", "approach_id": "A1", "requirement_ids": ["R1"], "environment_ids": ["L1"], "required": true,
    "hypothesis": "The existing API suffices", "procedure": "artifacts/verify.py", "expected": "Read-back equals the submitted value",
    "timeout_seconds": 30, "cleanup": "Stop the local test process", "status": "planned", "attempts": []
  }],
  "resources": []
}
```

`required` on an experiment means required to judge **its approach**. Set it before execution; do not downgrade a failing test after the fact. All required requirements need required experiment coverage. Multiple approaches can share requirements, so a rejected alternative's failures do not invalidate a successful recommended approach. In a comparison, remaining tests of a source- or experiment-backed `ruled_out` candidate may be explicitly skipped; retain their required flags, reasons and exclusion evidence. Missing access alone is not a valid exclusion.

## Comparison records

`design_dimensions` lists relevant independent choices. Each has an `id`, `question` and nonempty `options` array of `{id, summary}` objects. Each approach maps dimension IDs to option IDs in `choices`, and includes `disposition`, `rationale` and evidence. Use `candidate`, `validated`, `ruled_out`, `blocked` or `deferred`; blocked/deferred candidates also need `next_action`. A validated candidate has passed its required criteria, which is not a production qualification claim.

For example, these additional fields describe a **planned** comparison. Populate the ordinary requirement, environment and experiment records separately; these rows alone are not a ready run:

```json
{
  "decision_goal": "compare",
  "design_dimensions": [{"id": "D1", "question": "Where does state live?", "options": [
    {"id": "memory", "summary": "Process-local memory"},
    {"id": "durable", "summary": "Persistent shared store"}
  ]}],
  "approaches": [
    {"id": "A1", "summary": "In-memory state", "choices": {"D1": "memory"}, "disposition": "candidate", "rationale": "Test restart and multiprocess behavior"},
    {"id": "A2", "summary": "Durable state", "choices": {"D1": "durable"}, "disposition": "candidate", "rationale": "Test transaction and recovery behavior"}
  ],
  "comparison": {
    "criteria_requirement_ids": ["R1"],
    "coverage_rationale": "Compare both state choices under the same consumer and lifecycle requirements; investigate any additional coordination choices revealed by source research.",
    "rationale": "Decision pending experiments.",
    "evidence": []
  }
}
```

`comparison.criteria_requirement_ids` links the common criteria to requirements and must include every required requirement. Record preference priorities in the brief/plan. `coverage_rationale` explains relevant combinations, interactions, exclusions and any transferred evidence; coverage of each option does not by itself establish adequate interaction coverage. Final `rationale` and `evidence` support the comparative decision. Evidence references must be existing shareable files; source-based exclusions need a saved citation/ref and explanation, and experimental claims need their observations. The helper cannot judge their truth.

At `--ready`, each option must be represented in a candidate (including a justified exclusion), and each viable candidate must have required experiments covering the hard criteria. At `--complete`, every candidate must be `validated` or `ruled_out`. Validated candidates need passing required experiments; ruled-out candidates need evidence. A supported recommendation must select a validated candidate. `not_supported` requires all candidates to be ruled out. A blocked/deferred/unassessed alternative leaves the comparison partial, even if the selected mechanism works: preserve findings in phase `reporting` or `blocked` with a next action.

Version 1 records remain readable under their historical checks; the CLI reports `decision_goal: legacy` when absent. This does not retroactively establish comparison coverage. To resume a legacy run for a comparative decision, preserve its historical results, set schema version 2 and goal `compare`, map the missing alternatives/criteria and add experiments. Do not invent evidence or relabel an incomplete comparison as a mechanism proof merely to pass validation.

Experiment statuses are `planned`, `running`, `passed`, `failed`, `blocked`, `skipped`, `inconclusive`. Append a completed attempt and set the experiment status to the last attempt's status. Keep earlier attempts. While an attempt is running, use `status: running` and append its record when it finishes; interrupted work must be inspected and recorded before retrying.

An attempt contains:

```json
{
  "status": "passed",
  "started_at": "2026-01-01T10:00:00Z", "finished_at": "2026-01-01T10:00:01Z",
  "command": "python3 artifacts/verify.py", "exit_code": 0,
  "observation": "Actual consumer read-back matched the submitted value",
  "evidence": ["evidence/E1-attempt-1.txt"],
  "change": "Initial attempt"
}
```

Timestamps must include timezones. `passed`, `failed`, and `inconclusive` require a safe command/script reference, integer exit code, and existing evidence file(s). `blocked`, `skipped`, and `inconclusive` need a `reason`; a skipped/blocked attempt can omit command/exit code and evidence when no command ran. Passing a negative test may have a nonzero exit code; the observation must explain the expected rejection.

Before mutation, add a resource entry; update its observed identity afterward:

```json
{
  "id": "X1", "environment_id": "C1", "locator": "Deployment/poc-example/demo",
  "action": "created", "identity": "observed-resource-uid",
  "rollback": "Delete only this run-owned UID, then verify absence",
  "cleanup_status": "pending", "evidence": []
}
```

For `action: modified`, include `baseline_ref` pointing to protected prior field values and later mark `restored`, never `deleted`. Created resources must become `deleted` or explicitly `retained`. Retention requires `owner` and `retention_reason`. Final cleanup states (`deleted`, `restored`, `retained`) require identity and evidence. `pending` or `failed` cleanup prevents completion. This includes local processes/files needing cleanup and external resources, not just Kubernetes objects.

Use `action: removed` only when the user explicitly requests removal of pre-existing resources, such as uninstalling a previous test installation before the new PoC. Include `baseline_ref` for the prior identity/ownership inventory and `removal_authorization` describing the user's instruction and its scope. Record whether rollback is possible; an inventory is not a data backup. Verified intentional removal ends with `cleanup_status: deleted`; a verified rollback ends with `restored`. This does not authorize removal or turn ordinary cleanup into permission to delete existing resources. The agent must check actual ownership and scope before acting.

`--ready` requires a nonempty, edited `plan.md`, linked requirements/approaches/environments, bounded experiments, and ready environments with identity/baseline, plus the comparison checks above when applicable. It does not check permissions or execute a plan. `--complete` requires terminal experiments, resolved cleanup, nonempty edited report/runbook, and `phase: completed`. Required blocked/skipped experiments prevent completion except explicitly skipped remaining tests of evidence-backed ruled-out comparison candidates. A supported verdict additionally requires all required experiments of the recommended approach to pass and cover every required requirement. An executed but inconclusive mechanism experiment can finish with an inconclusive verdict; unavailable required tests or unresolved alternatives leave partial work. The agent must still read the evidence and verify the report's truth; passing this checker is not proof by itself.
