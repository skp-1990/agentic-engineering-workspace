# Nested identity and attestation PoC

```text
Use poc to compare available upstream attestation methods for a nested identity deployment.
Repositories: <product operator>, <upstream identity server>, <registration controller>.
Target versions: <refs>. The parent and child are in independent clusters.
Investigate bootstrap, reattestation, persistence, CA lifetime, trust propagation,
operator integration, and recovery when the parent is unavailable.
Inventory node and workload attestors from the pinned SPIRE catalogs and check applicability.
Compare how the child server is identified by the upstream-facing agent, including
unix, k8s and combined selector policies; keep this separate from agent bootstrap.
Compare both bootstrap methods and upstream-facing agent placement. Include credible
sidecar, separate Deployment and DaemonSet candidates, checking transport and identity
prerequisites before assuming that moving a container preserves the mechanism.
Explain implementation complexity and operational tradeoffs, then test viable approaches.
Ask for the environment roles and permissions you need after researching them.
```

Expected behavior: distinguish first startup from restart/reattestation, compare approaches against common requirements, detect cloud-specific and privilege prerequisites, inspect actual issued lifetime, and make outage tests bounded and reversible. Do not turn a planning formula into a measured nesting/fanout limit or introduce a cloud service without an account/cost scope. Clearly identify temporary manual patches and restoration of normal reconciliation.

## Required design exploration for this example

| Independent choice | Candidates to investigate | Discriminating questions |
| --- | --- | --- |
| Bridge bootstrap | All applicable pinned-catalog methods, including join token, remote PSAT, X.509 PoP, HTTP challenge and platform-specific identity | Fresh enrollment, lost/expired identity, unattended reattestation, API/PKI dependencies, credential rotation |
| Upstream-facing agent placement | Sidecar in child server pod, separate Deployment, DaemonSet in downstream cluster | Socket/transport reachability, process/workload attestation, least privilege, pod/node movement, replica identity, failure isolation |
| Child-server workload identification | `unix`, `k8s`, or combined workload attestors with an explicit selector policy | Caller PID/container visibility, kubelet authentication/TLS, same-UID and same-pod isolation, identity stability and failure behavior |
| Product ownership | Existing API, bounded manual proof, proposed native reconciliation | Generated configuration, supported interfaces, upgrades, reconciliation and cleanup |

## Inventory attestors before selecting candidates

At the pilot's pinned SPIRE revision, both the [agent catalog](https://github.com/spiffe/spire/blob/f62d747d56e9caa6a38ad4bcbc32dbcc3dc1399a/pkg/agent/catalog/nodeattestor.go) and [server catalog](https://github.com/spiffe/spire/blob/f62d747d56e9caa6a38ad4bcbc32dbcc3dc1399a/pkg/server/catalog/nodeattestor.go) include the ten methods below. Refresh this inventory for another revision and verify the actual binary and ZTWIM configuration surface. These are source-supported candidates to screen, not ten completed experiments.

| Method | Prerequisite / identity source | Questions that can change the recommendation |
| --- | --- | --- |
| `k8s_psat` | Projected Kubernetes service-account token; parent validates against the downstream API | Remote TokenReview/RBAC and allowlists, audience, reviewer credential renewal, token refresh, state-loss recovery and agent identity after rescheduling |
| `x509pop` | Independently provisioned X.509 certificate/key and trusted issuer | Enrollment and rotation owner, expired/lost key recovery, identity changes on certificate replacement, and avoiding dependence on the not-yet-running child |
| `http_challenge` | Parent-reachable challenge endpoint and controlled DNS/routing | Callback routing and endpoint ownership per replica, DNS/port policy, default TOFU behavior, cold re-enrollment, and routing changes across placements |
| `gcp_iit` | GCP instance identity token from instance metadata and parent project policy | Metadata access from each placement, instance-level identity/agent collisions, metadata access isolation, TOFU and fresh-state recovery, and API/IAM only where required by the selected configuration |
| `join_token` | Independently supplied one-use enrollment token and trusted parent bundle | Token consumption versus SVID renewal; fresh enrollment automation, issuer privilege and recovery when persisted identity is lost/expired |
| `aws_iid` | AWS instance identity and required AWS API policy | Actual AWS applicability, metadata access, IAM, instance identity, and the selected version's enrollment/recovery rules |
| `azure_imds` | Azure IMDS attested instance document | Actual Azure applicability, tenant/subscription/VM policy, metadata access, identity uniqueness and lifecycle |
| `azure_msi` | Azure managed identity token | Managed identity availability and scope, token access, identity uniqueness and lifecycle; do not treat it as identical to `azure_imds` |
| `sshpop` | Independently provisioned SSH host certificate/key and trusted SSH CA | Existing SSH PKI fit, certificate/key lifecycle, replacement identity, and bootstrap independence |
| `tpm_devid` | TPM, provisioned DevID and manufacturer/issuer trust | Actual hardware/device access from each placement, privilege, credential provisioning and node replacement/recovery |

The pinned [GCP IIT documentation](https://github.com/spiffe/spire/blob/f62d747d56e9caa6a38ad4bcbc32dbcc3dc1399a/doc/plugin_server_nodeattestor_gcp_iit.md) specifies one-time attestation for an instance through TOFU. A renewable metadata token does not by itself prove that the same instance can reattest after losing/expiring its SPIRE identity. The pinned [HTTP challenge documentation](https://github.com/spiffe/spire/blob/f62d747d56e9caa6a38ad4bcbc32dbcc3dc1399a/doc/plugin_server_nodeattestor_http_challenge.md) also defaults to TOFU and couples its configuration to port policy. Test the intended security policy and recovery behavior; do not silently weaken it to get a passing recovery result. The pinned [X.509 PoP](https://github.com/spiffe/spire/blob/f62d747d56e9caa6a38ad4bcbc32dbcc3dc1399a/doc/plugin_server_nodeattestor_x509pop.md) and [PSAT](https://github.com/spiffe/spire/blob/f62d747d56e9caa6a38ad4bcbc32dbcc3dc1399a/doc/plugin_server_nodeattestor_k8s_psat.md) contracts likewise need real credential lifecycle and caller-identity tests.

If the declared deployment is GCP, investigate `gcp_iit` explicitly; do not leave it hidden under a generic cloud category. Confirm node platform and metadata policy during authorized preflight. Conversely, do not require AWS/Azure/TPM infrastructure for a deployment that explicitly excludes it: record the scope evidence for non-applicability. If the platform or credential supplier is unknown, keep applicability unresolved and obtain the missing context before pruning. Existing historical PoC notes can identify candidates and failure hypotheses, but their settings and conclusions must be revalidated at the chosen revision.

## Compare child-server workload attestation independently

The upstream server node-attests the upstream-facing agent. The child SPIRE server is then a **workload of that agent**: the agent identifies the process calling its Workload API and matches the upstream registration policy to deliver its SVID. The child uses that SVID to request an intermediate CA from the upstream server; the matching registration must grant downstream authority. Success of agent node attestation does not prove correct child-process identification or authorization.

`NodeAttestor "k8s_psat"` and `WorkloadAttestor "k8s"` serve different boundaries. Remote PSAT makes the parent validate the agent's token against the child API. The Kubernetes workload attestor maps the caller's PID/cgroup to its container/pod and obtains metadata from the local kubelet. Validate its kubelet credential/audience, TLS trust and permissions separately from the agent's projected PSAT token and the parent's API-reviewer credentials.

| Workload choice | Candidate policy / advantage | Prerequisites and comparison questions |
| --- | --- | --- |
| `unix` | UID/GID and, when configured, executable path/digest selectors; avoids a kubelet lookup for this identification step | Caller PID visibility and `/proc` access; OpenShift UID allocation; same-UID callers; executable visibility/permissions; changed binaries and UIDs during rollout. A UID-only policy does not distinguish another socket-accessible process with that UID. |
| `k8s` | Namespace/service account plus calling-container name and, where suitable, an immutable calling-container image selector; expresses Kubernetes workload context | PID/cgroup/container discovery; authenticated, verified kubelet access; credential refresh, cache/startup timing, SCC/SELinux and rescheduling. Namespace/service account/labels can be shared across sidecars; they alone do not identify the server container. |
| `unix` + `k8s` | A registration requiring both process and Kubernetes attributes when both add a justified boundary | Verify the combined selectors are actually collected and required; evaluate extra privileges/dependencies, UID changes and either attestor being unavailable. Do not equate enabling two plugins with enforcing two checks. |

The pinned [workload-attestor catalog](https://github.com/spiffe/spire/blob/f62d747d56e9caa6a38ad4bcbc32dbcc3dc1399a/pkg/agent/catalog/workloadattestor.go) allows multiple attestors and also includes Docker, systemd, Windows and Slurm implementations; screen those against the actual runtime rather than assuming they fit this Kubernetes server. Consult the pinned [Unix](https://github.com/spiffe/spire/blob/f62d747d56e9caa6a38ad4bcbc32dbcc3dc1399a/doc/plugin_agent_workloadattestor_unix.md) and [Kubernetes](https://github.com/spiffe/spire/blob/f62d747d56e9caa6a38ad4bcbc32dbcc3dc1399a/doc/plugin_agent_workloadattestor_k8s.md) contracts and code. For each placement, verify the actual caller PID/cgroup visibility and count any required hostPID, hostPath or SCC permissions. A shared socket alone does not establish that visibility, and a sidecar should not inherit host-level privileges without demonstrating why they are needed. A Unix-domain Workload API socket does not itself require choosing the Unix workload attestor.

The pinned agent [collects selectors from configured attestors](https://github.com/spiffe/spire/blob/f62d747d56e9caa6a38ad4bcbc32dbcc3dc1399a/pkg/agent/attestor/workload/workload.go) and [matches entries against the collected selector set](https://github.com/spiffe/spire/blob/f62d747d56e9caa6a38ad4bcbc32dbcc3dc1399a/pkg/agent/manager/cache/sets.go). Put all intended conditions in the matching registration; a broader alternative entry can still grant the same identity. Require the correct parent agent/alias and intended downstream flag. Inspect registration ownership/reconciliation as well as the plugin config. Do not assume process identity survives an arbitrary proxy to a socket in another pod or node.

For every viable placement/workload-policy combination, plan:

- A positive request by the actual child server through the intended Workload API, followed by downstream CA issuance and real consumer verification.
- Controlled negative callers with equivalent socket reachability: another same-UID process, the controller-manager/another sidecar, a wrong container in the same pod, wrong service account/namespace and an unrelated same-node pod. A filesystem or network denial alone does not establish that the workload selector policy distinguished the caller.
- Container-specific policy tests: `k8s:container-name`/`k8s:container-image` refer to the calling container, while `k8s:pod-image` can describe another container in the pod. Check that selecting attributes cannot be satisfied through an unrelated sibling, and examine Kubernetes permissions controlling those attributes.
- Restart/rescheduling, changing pod UID, OpenShift UID allocation, binary/image update, process visibility and socket recreation under the intended SCC/SELinux policy.
- Kubelet/API dependency outage, stale/missing container metadata, client credential renewal and either plugin failing in a combined policy. Require fresh unauthorized requests to fail closed and distinguish already-issued identities from new issuance. Preserve kubelet TLS verification.

These are planned comparisons, not assertions that either workload attestor already meets the production requirements in every placement.

Assess relevant bootstrap × placement × workload-attestation/selector-policy combinations, then test viable finalists against the same criteria. Do not treat a successful sidecar/join-token proof as evidence for the other combinations. The pilot's [SPIRE v1.15.5 upstream-authority plugin](https://github.com/spiffe/spire/blob/f62d747d56e9caa6a38ad4bcbc32dbcc3dc1399a/doc/plugin_server_upstreamauthority_spire.md) uses a Unix Workload API socket on Linux: a Kubernetes Service alone does not connect that socket across pods/nodes. A Deployment or DaemonSet candidate must establish its supported socket-sharing, scheduling and attestation design, or include and assess the necessary transport/product changes. Consult the selected version's source rather than assuming these topologies are equivalent.

Remote PSAT needs an explicit parent-to-child API authentication/authorization test; local agents attesting to their local server do not cover it. Include valid and invalid service accounts/audiences, credential rotation, token refresh and fresh-state recovery where those affect the decision. For placement, examine rescheduling, agent/server restarts, node loss and multiple replicas when required, in addition to consumer-visible identity issuance and trust propagation.

Record a criterion-by-candidate comparison with observed, source-supported and untested cells. Rule out an option only with evidence tied to an explicit requirement. If PKI, cloud access or environment capacity is unavailable, leave that candidate blocked/deferred and the production recommendation provisional. This is a design-space example, not a claim that those combinations have already been tested.

A recorded two-cluster trial is summarized in the [nested SPIRE live case study](nested-spire-live-validation.md). It exercised manual sidecar/join-token nesting with a UID-only Unix workload selector. Kubernetes and combined workload-attestation policies were not compared. Remote PSAT, x509pop, http_challenge, gcp_iit, separate Deployment and DaemonSet placement were not validated, so that historical trial is a mechanism proof and an incomplete production comparison.
