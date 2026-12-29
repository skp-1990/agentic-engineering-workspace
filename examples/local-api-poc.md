# Local API/library PoC

```text
Use poc to compare approaches for adding idempotent retries to this service.
Repository: <local path>. Investigate the request handling and persistence paths.
I need to know whether retrying after a lost response can duplicate a side effect,
and whether request keys or transactional storage can prevent it.
Run a local prototype and test process restarts and concurrent duplicate requests.
Use only temporary local files/processes; no cluster, external service, or new dependency.
```

The same comparison workflow can map these independent choices:

| Dimension | Example options to investigate from the target code | Decisive behavior |
| --- | --- | --- |
| Retry state | Process-local cache, durable response store, event ledger | Multiple workers and process restart |
| Atomicity | Separate effect/result writes, one atomic transaction | Interruption between steps and response loss |
| Coordination | Existing locking/transaction mechanisms and supported alternatives | Duplicate requests, conflicting payloads and bounded contention |

Use the actual repository's storage/runtime constraints to derive candidates; these examples do not require a specific database or deployment platform. A [local Python/SQLite evaluation](../docs/validation.md#follow-up-comparison-checks) exercised six candidates with no Kubernetes or SPIRE dependency.

Expected behavior: inspect the service, compare feasible approaches, derive a local harness, preserve a baseline duplicate-side-effect reproduction, test each strategy and the relevant concurrency/restart cases, then clean up local processes/state. The final report links actual observations to the implementation recommendation and states where a local simulation differs from the real deployment.
