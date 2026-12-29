# Compare designs before recommending one

Read this when selecting an implementation, including the default end-to-end PoC workflow. A mechanism proof answers whether a particular path works. A comparison answers which credible path best meets the user's requirements. Do not silently replace the second objective with the first after finding a convenient implementation.

## Preserve the intended decision

New runs default to `decision_goal: compare`. Use `mechanism` only when the user explicitly limits the objective to a particular mechanism; record that scope in `brief.md`. Choosing the first experiment, writing a plan, or assuming a small budget does not establish user agreement to exclude competing designs. Preserve existing authorization and continue applicable in-scope experiments without repeated permission requests. If access or a real budget prevents the comparison, deliver partial findings and a concrete next experiment.

A successful comparison recommends a **production candidate under stated requirements**, not a production-ready deployment. Production qualification may still need long-duration, scale, security, upgrade or operational acceptance work beyond a PoC. If priorities produce different winners, explain the conditional choices instead of inventing a universal best design.

## Map independent choices

Find the decisions that can materially change correctness, integration or operations. Depending on the feature, these may include protocol/bootstrap, component placement, communication transport, persistence, ownership/reconciliation, replication or an existing managed service. Discover options from the target's pinned code, upstream implementations, examples and relevant proposals. Keep shipped capabilities separate from changes that would need implementation.

Trace the feature's data and control flow across relevant boundaries: inputs, outputs, state, ownership, dependencies and failure propagation. Separate decisions at each layer and assess their interactions. For example, retry deduplication, transaction boundaries and worker coordination are independent choices in a stateful API. Where identity matters, authentication, caller identification and authorization are separate choices, including who controls the attributes used by policy. Adapt the dimensions to the actual feature; do not require identity, networking or deployment analysis when it cannot affect the requested decision.

For features with plugin/provider/driver registries or strategy lists, inventory the selected version's available mechanisms before shortlisting. Inspect registration/build code as well as documentation and distinguish upstream availability, actual binary inclusion and product API exposure. Record each mechanism's prerequisites, applicability and candidate/exclusion references; examples in a skill are not an exhaustive catalog. For platform-dependent options, use declared deployment constraints and relevant repository/IaC context, then confirm with authorized environment metadata during preflight. An unknown platform is an unresolved applicability question, not an exclusion. A credential filename or directory name does not establish the platform. Do not access new environments or credentials solely to fill the inventory.

Record each relevant dimension and its options in `design_dimensions`, then represent candidate combinations as approaches with explicit `choices`. Review compatibility and interactions: changing storage can alter concurrency and recovery, while changing component placement can alter transport and failure behavior. Account for any independently variable choice that could change the recommendation, even if the first implementation happened to fix it. Concrete domain-specific options belong in the run records or relevant examples, not in a universal checklist.

Cover all credible options relevant to the user's constraints. This does not require cloning every dependency, inventing alternatives, or executing an unbounded Cartesian product. Use a coverage rationale to explain which combinations need direct tests, which independent observations can legitimately transfer, and which combinations are ruled out by evidence. An option appearing once in a table is insufficient when its interaction with another choice could change the result.

Every candidate has a disposition:

| Disposition | Meaning |
| --- | --- |
| `candidate` | Plausible, with discriminating tests still to run |
| `validated` | Passed the required criteria in its tested configuration; production qualification remains separate |
| `ruled_out` | A versioned source or observed result violates an explicit constraint; link the evidence and reasoning |
| `blocked` | A specific prerequisite/access gap prevents evaluation; record the next action |
| `deferred` | Evaluation has not been performed; record why and what would resolve it |

Extra setup work, missing credentials, a failed local runtime, and success of another design are not evidence that a candidate is unsuitable. A claim that one option dominates another needs supported advantages and no unassessed tradeoff that could reverse the choice. Keep unresolved options visible. Discard impossible combinations based on source evidence before spending cluster resources; use small experiments to resolve uncertain feasibility.

## Establish production-relevant criteria before testing

Turn the user's requirements and decisive research findings into acceptance criteria. Identify hard constraints versus preferences and state assumptions behind their priority. Ask only when an unresolved priority would change the decision. Select relevant criteria such as:

- functional correctness, error semantics, data integrity and compatibility;
- initialization, persistence, restart, lost state and recovery;
- concurrency, placement, replication, availability and dependency failure where relevant;
- identity, authorization and least privilege when the feature crosses those boundaries;
- normal operation, configuration management, upgrades, migration and rollback;
- implementation and operating effort, dependencies, observability, portability and resource cost.

Link these criteria to requirements and each viable candidate's experiments. Compare candidates under equivalent versions, inputs and failure conditions. Separate observed measurements from source-supported behavior and estimates. Do not fabricate scores, operational cost or capacity numbers. A manual repair does not pass a criterion requiring unattended recovery, and bypassing normal lifecycle management does not establish supported operation.

## Test in stages and revise the comparison

1. Screen compatibility and prerequisites from pinned sources. Record justified exclusions.
2. Execute the cheapest discriminating tests for each remaining candidate, including the choices most likely to overturn the initial preference.
3. Run the relevant end-to-end, failure and lifecycle suite on viable finalists. Exercise interactions where one design choice changes correctness, persistence, coordination, transport or recovery; justify any transferred evidence.
4. Revisit alternatives after unexpected failures. A successful workaround does not close the original requirement when it adds an unaccepted manual step or changes the promised behavior.

Once a candidate is genuinely ruled out, preserve the reason and failed evidence and skip its now-uninformative remaining experiments with explicit reasons. Do not erase tests or downgrade their original `required` flag. In contrast, an unavailable experiment leaves a blocker, not a design rejection.

The investigation can stop with a supported recommendation when relevant options and interactions are accounted for, the selected candidate passes its hard criteria, other candidates are validated or ruled out, and the comparative rationale is backed by evidence. If a remaining unknown could change the winner, keep the recommendation provisional and the comparison incomplete. Cleanup and useful partial reporting still proceed.

## Make the decision auditable

`research.md` records dimensions, candidate combinations and exclusions. `plan.md` records common criteria, discriminating tests, interaction coverage and any user-agreed scope changes. `report.md` compares outcomes by criterion, explains why the preferred candidate wins, when another would win, remaining qualification, and unresolved alternatives.

The [record contract](records.md#comparison-records) and helper enforce structural coverage. They cannot discover omitted options, judge whether a source actually rules out a design, or certify that the agent selected the right goal. Review the reasoning and evidence, not only the helper's exit code. Keep feature-specific option matrices in the run's research rather than treating examples as exhaustive.
