# Design experiments before execution

Assign stable IDs to requirements (`R1`), approaches (`A1`), experiments (`E1`), and environments (`C1` or `L1`). Requirements include both user goals and critical assumptions discovered during research. Give each an observable acceptance criterion and mark whether it is required for the requested conclusion.

Each experiment needs: linked requirements and approach, hypothesis, target environment roles, prerequisites, exact procedure or script, expected observation, pass/fail rule, bounded duration, likely side effects, evidence to collect, and cleanup/rollback. Store concise machine-checkable fields in `run.json`; put detailed procedures in `plan.md` and `artifacts/`.

For comparisons, apply [comparison.md](comparison.md) before choosing the experiment subset. Link every viable candidate to common hard criteria, cover relevant interactions between independent choices, and explain source-backed exclusions. Use small discriminating tests first and full lifecycle tests for viable finalists. A local success cannot substitute for a cross-boundary variant's authentication, transport or recovery test.

Choose relevant cases, not a universal checklist:

| Kind | What it can establish |
| --- | --- |
| Baseline/control | Existing behavior without the feature; distinguish environment failure from feature failure |
| Happy path | Actual consumer-visible result across every required boundary |
| Negative control | Wrong identity/input/config is rejected for the intended reason, while a valid control works |
| Lifecycle | Initialization, updates, restart, state/schema migration, renewal or reconciliation where relevant, disablement and removal |
| Failure/recovery | Unavailable peer, delayed dependency, bad config, partition, expiry, recovery after restoration |
| Compatibility | Selected versions, skew, network topology, platform restrictions, migration |
| Capacity | Measured load/fanout/latency under stated conditions, only when relevant and affordable |

Select the failure cases most likely to invalidate the recommendation. For an unsafe or unavailable test, record `skipped` or `blocked` with why and how it limits the conclusion. A failure injection requires scope for the affected resource and a verified recovery method. Prefer disposable test instances; do not interrupt shared infrastructure to simulate failure.

Separate intermediate checks from the requested result: accepted input, successful compilation, a healthy process or accepted configuration does not establish correct application behavior. Where networking or identity is involved, distinguish connectivity, authentication and authorization. A negative test passes only when the intended rejection or invariant is demonstrated with a working positive control; an unrelated failure is not sufficient evidence.

Compare approaches under equivalent versions and inputs. Restore the baseline between variants and record carryover. Bound each experiment and the overall investigation with a reasonable time/resource budget, reporting the assumed budget when the user has not given one. An assumed budget does not justify silently dropping alternatives or declaring a winner; unresolved comparisons remain partial. After two unsuccessful fixes of the same failure, reassess the hypothesis and environment rather than repeating the command. Continue another viable approach when it can answer the question within scope; otherwise report the blocker.

Use realistic lifecycle intervals when practical. Shortened TTLs or synthetic load can help discriminate designs, but record how they differ from real operation. A brief test cannot establish long-term renewal, reliability, scale, or production readiness.

Plan only enough implementation to make the experiment meaningful. Mark manual patches, disabled reconciliation, insecure bootstrap, custom images, and other shortcuts explicitly; test their removal or explain the production work they defer. Do not label a shortcut as a product-supported feature.
