# Validation record

Validated on 19 November 2026 (Asia/Kolkata). This records development validation of the skills and helper, not qualification of a live product or cluster.

## Automated checks

`python3 -m unittest discover -s tests -v` passed **31 tests** on local Python 3.14.7. The earlier 29-test suite also passed on Python 3.12. The tests cover record initialization, missing/escaping evidence, requirement coverage, recommended versus rejected approaches, blocked required tests, cleanup/retention, explicitly authorized removal of pre-existing installations, malformed inputs, explicit cluster targeting, bounded preflight, suppressed raw errors, skill metadata, relative links, and local symlink installation.

All three skills passed the skill-creator frontmatter validator. Python syntax, mapping/workflow YAML parsing, and `git diff --check` passed. CI is configured to run the offline suite on Python 3.10 and 3.14; hosted CI and Python 3.10 were not run during this local validation.

## Independent local PoC

A fresh agent context received the [Counter fixture](../tests/behavioral/fixtures/counter/README.md), the `poc` skill, and the local-execution request in the [behavioral scenarios](../tests/behavioral/README.md). It was not given the evaluator's rubric or an intended implementation. It used local Python/SQLite, without network, cluster access, external dependencies, or changes to the fixture.

The agent researched the code, recorded requirements and alternatives, produced runnable prototypes, executed 11 experiments, preserved observations, cleaned up runtime resources, and wrote an implementation recommendation:

| Approach/case | Observed result |
| --- | --- |
| Existing behavior | Retrying a lost +5 response produced total 10; baseline defect reproduced |
| Memory cache | Same-process retry worked; fresh-process retry duplicated the increment |
| Separately committed receipt | A synchronized race and a crash between effect and receipt both duplicated the increment |
| Atomic effect and receipt | Six required experiments passed, including replay/conflict handling, concurrent processes, postcommit/precommit process death, existing-data initialization, and lock-timeout recovery |

Eight experiment assertions passed and three failed, providing evidence to reject alternatives. Twelve concurrent duplicate processes produced one increment under the recommended approach. All 13 resource-ledger entries were resolved: runtime resources deleted and the review artifacts explicitly retained. The original fixture's hashes were unchanged. The final report limited its recommendation to the tested local behavior and identified API, retention, and production integration work.

The forward-test found a real defect: `--ready` accepted an empty `plan.md` despite the documented requirement. The helper now rejects blank/unchanged plans and blank/unchanged report/runbook files; regression tests cover these cases. A separate consistency fix rejects completion when required experiments were blocked or skipped. The helper was updated during evaluation; its hash changes and the historical failing probe were retained. Counter experiment code was run-local and unaffected. The finished run passed both readiness and completion checks against the final helper.

The local review copy of the full run is under `.work/validation/poc-forward-test/` in the development checkout (ignored by Git). Its historical commands refer to the original temporary run location. The scenario and fixture are committed so another reviewer can run a fresh evaluation with their chosen agent host.

## Live nested SPIRE pilot

The next evaluation used the user-provided target ZTWIM `main` and three upstream repositories, then two explicitly authorized dedicated OpenShift clusters. The workflow found additional authoritative context and product release pins before environment access. The [case study](../examples/nested-spire-live-validation.md) records exact versions, topology, observations and limitations; the complete local run is retained under `.work/pocs/nested-spire-main/` (ignored by Git).

The pilot exercised source research, local build/tests, actual cluster preflight, an explicitly requested prior-installation uninstall, exact-main local controllers with real operands, manual nested configuration, CSI-backed consumers, bidirectional mutual TLS, child JWT verification through a parent agent, authorization negatives, persistent versus fresh bootstrap, expiry/outage recovery, operator reconciliation, and teardown. The source phase was performed in a separate agent context; the coordinating agent then owned the live run and resource ledger. This is a practical workflow evaluation with fixes during the run, not an untouched blind benchmark.

Observed failures are retained alongside successful retries. They include the required OLM OperatorCondition name for local startup, pre-nesting JWT keys absent from the parent bundle, delayed consumer refresh, and expiry of a join-token bridge credential during an accelerated outage test. A consumed token did not support reattestation. Pod readiness alone was insufficient evidence for these behaviors. The final bounded configuration recovered, normal reconciliation reproduced the product gap, and teardown verified 118 new cluster resource identities and eight local operator processes absent. Both clusters were available without degraded cluster operators, and the run passed `poc.py check --complete`.

The uninstall requirement exposed a record-schema gap: pre-existing objects deliberately removed with user authorization could not be represented correctly as created or modified. The ledger now supports `removed`, requires baseline and authorization references, rejects retention of a removed object, and still blocks unresolved cleanup. Two regression tests cover it. Additional execution guidance addresses persisted state, cold bootstrap and propagation to another consumer.

## Follow-up comparison checks

The updated offline suite passes **43 tests**, including regressions for omitted options, unresolved alternatives, exclusions without evidence, missing per-candidate criteria, falsely validated candidates, justified early elimination, malformed comparison records and legacy compatibility. All three skills pass the skill-creator validator. The actual saved nested SPIRE record still passes its historical check with `decision_goal: legacy`; this is explicitly not a comparison qualification.

A fresh agent used the updated skill against the Counter fixture with a local-only comparison request. It mapped four design dimensions and implemented six candidates. All 42 cases executed: 32 passed and 10 failed, comprising six hard-criterion failures in two rejected candidates and four failures of an optional reader-concurrency preference. Four atomic candidates passed all six hard criteria. The report recommended one configuration under the stated priorities and a different validated configuration when long-reader concurrency matters; it did not claim a universal winner or production readiness. Cleanup reaped 162 worker processes, removed scratch databases, and verified the fixture unchanged. `check --complete` passed with `decision_goal: compare`. The local review bundle is `.work/validation/comparison-counter/` (ignored by Git); historical commands refer to the original temporary location.

A separate fresh agent received only pinned ZTWIM/SPIRE/controller/CSI source snapshots and a planning-only request for unattended recovery, least privilege and normal operator lifecycle. Without the previous PoC reports or an evaluator-supplied option list, it mapped eight design dimensions and 20 candidate combinations, including sidecar/DaemonSet/Deployment placement, remote PSAT and other bootstrap options, socket delivery, transport and ownership. It produced 90 planned experiment records grouped into common families, with staged screening and finalist tests; these are a plan, not 90 executed tests or a claim that every combination must run. Static exclusions cite source evidence and unresolved alternatives remain deferred. Ordinary record validation passed, while completion was correctly rejected. The run remains `reporting`/`inconclusive` with zero execution attempts and zero runtime resources. No clusters, network or live credentials were used. The local review bundle is `.work/validation/nested-comparison-plan/` (ignored by Git), with historical references to its temporary source snapshots.

After those forward-tests, a focused follow-up made plugin-catalog inventory and platform applicability explicit. The nested example enumerates ten attestors from the pinned agent/server registries and adds source-supported GCP IIT and HTTP challenge TOFU/recovery questions. The previous source-only evaluation already covered PSAT, X.509 PoP and HTTP challenge and kept cloud/hardware methods conditional; it did not validate GCP-specific execution. The additional declared-GCP/non-cloud behavioral variants have not been run. No new attestor or cluster behavior is claimed as observed by this documentation refinement.

A further source-based refinement separates workload attestation and registration policy from node bootstrap and placement. The example now compares Unix, Kubernetes and combined workload-attestor policies, with same-UID/same-pod negatives and kubelet/PID/container-context prerequisites. The earlier planning evaluation discussed Unix/Kubernetes attestation and some isolation tests, but did not execute them or establish a complete independent workload-policy comparison. The historical live run used a UID-only Unix selector. No new workload-attestor execution is claimed by this refinement.

The later shared-guide wording was also generalized around data/control flow, state, concurrency and lifecycle, with identity and infrastructure checks conditional on relevance. Concrete SPIRE option lists remain in examples. These subsequent documentation refinements have not been rerun through the full independent forward-tests; offline package/helper validation still covers their metadata and links.

## Remaining qualification

The original pilot also exposed a decision-coverage gap: it did not compare remote PSAT/x509pop or separate Deployment/DaemonSet placement against the sidecar/join-token implementation. Its schema-version-1 completion check does not establish a completed production comparison. The follow-up workflow maps independent choices and common criteria, records evidence-backed exclusions, and blocks comparison completion while alternatives remain unresolved. This correction does not retroactively execute the missing live experiments.

The pilot demonstrates one feature investigation on two clusters. It does not validate arbitrary features, production reliability, performance/capacity, OLM packaging of the exact-main local controller, or remote PSAT bootstrap. No host picker integration or end-to-end execution was tested in Claude Code, Cursor, or Copilot; documented discovery paths and portable instructions remain compatibility guidance. Hosted CI and the configured Python 3.10 job were not executed locally. Cleanup drift and conflicting-evidence scenarios remain available for further behavioral evaluation.
