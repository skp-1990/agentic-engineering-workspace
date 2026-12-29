"""Offline behavioral contracts for the helper; no real cluster access."""

from contextlib import redirect_stdout
import copy
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("poc", ROOT / ".agents/skills/poc/scripts/poc.py")
poc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(poc)


class RunTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.run = self.root / "run"
        self.state = poc.init_run(self.run, "Test a local feature", goal="mechanism")
        (self.run / "evidence/result.txt").write_text("Consumer observed expected result.\n")

    def planned(self):
        (self.run / "plan.md").write_text("Run the isolated consumer verification with a ten-second timeout and stop the process.\n")
        state = copy.deepcopy(self.state)
        state["requirements"] = [{"id": "R1", "question": "Does it work?", "acceptance": "Expected consumer result", "required": True}]
        state["approaches"] = [{"id": "A1", "summary": "Existing mechanism"}]
        state["environments"] = [{"id": "L1", "kind": "local", "role": "test process", "ready": True,
                                  "identity": "isolated process", "baseline": "Python runtime recorded"}]
        state["experiments"] = [{"id": "E1", "approach_id": "A1", "requirement_ids": ["R1"], "environment_ids": ["L1"],
                                 "required": True, "hypothesis": "Mechanism works", "procedure": "Run local verification",
                                 "expected": "Consumer result", "cleanup": "Stop local process", "timeout_seconds": 10,
                                 "status": "planned", "attempts": []}]
        return state

    def complete(self):
        state = self.planned()
        state.update(phase="completed", verdict="supported", recommended_approach="A1")
        experiment = state["experiments"][0]
        experiment["status"] = "passed"
        experiment["attempts"] = [{"status": "passed", "started_at": "2026-01-01T00:00:00Z",
                                   "finished_at": "2026-01-01T00:00:01Z", "command": "python3 verify.py",
                                   "exit_code": 0, "observation": "Expected consumer result",
                                   "evidence": ["evidence/result.txt"]}]
        (self.run / "report.md").write_text("Observed consumer result; see evidence/result.txt.\n")
        (self.run / "runbook.md").write_text("Run the isolated local verification and stop it.\n")
        return state

    def comparison(self):
        state = self.complete()
        state["decision_goal"] = "compare"
        state["design_dimensions"] = [
            {"id": "D1", "question": "Where does the helper run?", "options": [
                {"id": "local", "summary": "Alongside the consumer"},
                {"id": "remote", "summary": "Separately scheduled"}]},
            {"id": "D2", "question": "How is state stored?", "options": [
                {"id": "disk", "summary": "Persistent disk"},
                {"id": "memory", "summary": "Memory only"}]},
        ]
        state["comparison"] = {
            "criteria_requirement_ids": ["R1"],
            "coverage_rationale": "Fixture permits local disk; remote and memory violate independent constraints. See evidence.",
            "rationale": "Only A1 meets the fixture's required behavior; no production reliability claim.",
            "evidence": ["evidence/result.txt"],
        }
        state["approaches"][0].update(disposition="validated", choices={"D1": "local", "D2": "disk"},
                                       rationale="Consumer behavior validated", evidence=["evidence/result.txt"])
        state["approaches"].append({"id": "A2", "summary": "Remote helper with memory state",
                                    "disposition": "ruled_out", "choices": {"D1": "remote", "D2": "memory"},
                                    "rationale": "Fixture source establishes incompatible transport and persistence",
                                    "evidence": ["evidence/result.txt"]})
        return state

    def test_new_runs_default_to_comparison(self):
        state = poc.init_run(self.root / "comparison", "Choose an implementation")
        self.assertEqual(state["schema_version"], 2)
        self.assertEqual(state["decision_goal"], "compare")
        self.assertEqual(poc.validate(self.root / "comparison", state), [])
        state = self.complete()
        state["decision_goal"] = "compare"
        self.assertTrue(poc.validate(self.run, state, "complete"))

    def test_legacy_record_stays_readable_without_claiming_comparison(self):
        state = self.complete()
        state["schema_version"] = 1
        for field in ("decision_goal", "design_dimensions", "comparison"):
            state.pop(field)
        self.assertEqual(poc.validate(self.run, state, "complete"), [])
        (self.run / "run.json").write_text(json.dumps(state))
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(poc.main(["check", str(self.run), "--complete"]), 0)
        self.assertEqual(json.loads(output.getvalue())["decision_goal"], "legacy")

    def test_comparison_accepts_validated_and_source_ruled_out_candidates(self):
        state = self.comparison()
        self.assertEqual(poc.validate(self.run, state, "ready"), [])
        self.assertEqual(poc.validate(self.run, state, "complete"), [])

    def test_unrepresented_option_blocks_comparison(self):
        state = self.comparison()
        state["design_dimensions"][0]["options"].append({"id": "per_node", "summary": "One helper per node"})
        for gate in ("ready", "complete"):
            self.assertTrue(any("option has no candidate" in e for e in poc.validate(self.run, state, gate)))

    def test_deferred_blocked_or_unfinished_alternative_blocks_comparison(self):
        for disposition in ("candidate", "blocked", "deferred"):
            state = self.comparison()
            state["approaches"][1].update(disposition=disposition, next_action="Run cross-node recovery experiment")
            self.assertTrue(any("unresolved alternative" in e for e in poc.validate(self.run, state, "complete")))

    def test_exclusions_require_contained_evidence(self):
        for paths in ([], ["private/secret.txt"], ["../outside.txt"]):
            state = self.comparison()
            state["approaches"][1]["evidence"] = paths
            self.assertTrue(poc.validate(self.run, state, "complete"))

    def test_validated_alternative_requires_its_own_passing_tests(self):
        state = self.comparison()
        state["approaches"][1]["disposition"] = "validated"
        self.assertTrue(poc.validate(self.run, state, "complete"))
        experiment = copy.deepcopy(state["experiments"][0])
        experiment.update(id="E2", approach_id="A2")
        state["experiments"].append(experiment)
        self.assertEqual(poc.validate(self.run, state, "complete"), [])
        experiment["status"] = "failed"
        experiment["attempts"][0]["status"] = "failed"
        self.assertTrue(poc.validate(self.run, state, "complete"))
        state["approaches"][1]["disposition"] = "ruled_out"
        self.assertEqual(poc.validate(self.run, state, "complete"), [])

    def test_each_viable_candidate_covers_hard_criteria(self):
        state = self.comparison()
        state["approaches"][1]["disposition"] = "candidate"
        experiment = copy.deepcopy(state["experiments"][0])
        experiment.update(id="E2", approach_id="A2")
        state["experiments"].append(experiment)
        state["requirements"].append({"id": "R2", "question": "Recovery?", "acceptance": "Recovers", "required": True})
        state["experiments"][0]["requirement_ids"].append("R2")
        state["comparison"]["criteria_requirement_ids"].append("R2")
        self.assertTrue(any("A2: missing experiment for criterion R2" in e for e in poc.validate(self.run, state, "ready")))
        state["comparison"]["criteria_requirement_ids"].remove("R2")
        self.assertTrue(any("required criterion R2 is missing" in e for e in poc.validate(self.run, state, "ready")))

    def test_eliminated_candidate_can_skip_remaining_tests_without_downgrading(self):
        state = self.comparison()
        experiment = copy.deepcopy(state["experiments"][0])
        experiment.update(id="E2", approach_id="A2", status="skipped")
        experiment["attempts"] = [{"status": "skipped", "started_at": "2026-01-01T00:00:00Z",
                                   "finished_at": "2026-01-01T00:00:01Z", "observation": "Not executed",
                                   "reason": "Source-backed incompatibility rules out this candidate before runtime testing"}]
        state["experiments"].append(experiment)
        self.assertEqual(poc.validate(self.run, state, "complete"), [])
        state["approaches"][1]["evidence"] = []
        self.assertTrue(poc.validate(self.run, state, "complete"))

    def test_comparison_needs_coverage_reason_and_decision_evidence(self):
        for field, empty in (("coverage_rationale", ""), ("rationale", ""), ("evidence", [])):
            state = self.comparison()
            state["comparison"][field] = empty
            self.assertTrue(poc.validate(self.run, state, "complete"))

    def test_comparison_rejects_malformed_dimensions_and_decisions(self):
        for field, value in (("decision_goal", {}), ("decision_goal", "legacy"), ("design_dimensions", {}), ("comparison", [])):
            state = self.comparison()
            state[field] = value
            self.assertTrue(poc.validate(self.run, state, "complete"))
        for value in (None, {}, [None], [{"id": [], "summary": "bad"}]):
            state = self.comparison()
            state["design_dimensions"][0]["options"] = value
            self.assertTrue(poc.validate(self.run, state, "complete"))
        for value in ([], {"D1": []}, {"D1": "missing", "D2": "disk"}):
            state = self.comparison()
            state["approaches"][0]["choices"] = value
            self.assertTrue(poc.validate(self.run, state, "complete"))

    def test_not_supported_comparison_cannot_contain_validated_candidate(self):
        state = self.comparison()
        state["verdict"] = "not_supported"
        self.assertTrue(poc.validate(self.run, state, "complete"))

    def test_initialization_and_private_directory(self):
        self.assertEqual(poc.validate(self.run, self.state), [])
        self.assertEqual((self.run.stat().st_mode & 0o777), 0o700)
        self.assertEqual(((self.run / "private").stat().st_mode & 0o777), 0o700)
        self.assertIn("private/", (self.run / ".gitignore").read_text())

    def test_reinitialization_never_overwrites(self):
        for existing in (self.run, self.root / "empty", self.root / "link"):
            if existing.name == "empty":
                existing.mkdir()
            if existing.name == "link":
                existing.symlink_to(self.run, target_is_directory=True)
            with self.assertRaises(FileExistsError):
                poc.init_run(existing, "New objective")
        self.assertEqual(json.loads((self.run / "run.json").read_text())["objective"], "Test a local feature")

    def test_empty_objective_does_not_create_a_run(self):
        target = self.root / "bad"
        with self.assertRaises(ValueError):
            poc.init_run(target, "  ")
        self.assertFalse(target.exists())

    def test_ready_requires_coverage_and_environment(self):
        self.assertTrue(poc.validate(self.run, self.state, "ready"))
        state = self.planned()
        self.assertEqual(poc.validate(self.run, state, "ready"), [])
        state["environments"][0]["ready"] = False
        self.assertTrue(any("not ready" in error for error in poc.validate(self.run, state, "ready")))
        state["experiments"][0]["requirement_ids"] = ["unknown"]
        self.assertTrue(any("lacks a required experiment" in error for error in poc.validate(self.run, state, "ready")))

    def test_success_requires_real_evidence_files(self):
        state = self.complete()
        self.assertEqual(poc.validate(self.run, state, "complete"), [])
        (self.run / "evidence/result.txt").unlink()
        self.assertTrue(poc.validate(self.run, state, "complete"))

    def test_ready_rejects_empty_or_unchanged_plan(self):
        state = self.planned()
        for content in ("", "  \n", (poc.TEMPLATES / "plan.md").read_text()):
            (self.run / "plan.md").write_text(content)
            self.assertTrue(poc.validate(self.run, state, "ready"))

    def test_completion_rejects_empty_or_unchanged_reports(self):
        for name in ("report.md", "runbook.md"):
            for content in ("", "  \n", (poc.TEMPLATES / name).read_text()):
                state = self.complete()
                (self.run / name).write_text(content)
                self.assertTrue(poc.validate(self.run, state, "complete"))

    def test_evidence_cannot_escape_or_reference_private_data(self):
        state = self.complete()
        (self.root / "outside.txt").write_text("outside")
        (self.run / "private/secret.txt").write_text("private")
        (self.run / "evidence/outside-link").symlink_to(self.root / "outside.txt")
        (self.run / "evidence/private-link").symlink_to(self.run / "private/secret.txt")
        for path in ("../outside.txt", str(self.root / "outside.txt"), "private/secret.txt",
                     "evidence/outside-link", "evidence/private-link"):
            with self.subTest(path=path):
                state["experiments"][0]["attempts"][0]["evidence"] = [path]
                self.assertTrue(poc.validate(self.run, state, "complete"))

    def test_zero_exit_does_not_override_a_failed_observation(self):
        state = self.complete()
        state["experiments"][0]["status"] = "failed"
        state["experiments"][0]["attempts"][0]["status"] = "failed"
        self.assertTrue(poc.validate(self.run, state, "complete"))
        state["verdict"] = "not_supported"
        self.assertEqual(poc.validate(self.run, state, "complete"), [])

    def test_negative_control_can_pass_with_nonzero_exit(self):
        state = self.complete()
        state["experiments"][0]["attempts"][0]["exit_code"] = 1
        state["experiments"][0]["attempts"][0]["observation"] = "Invalid request rejected as expected; control succeeds"
        self.assertEqual(poc.validate(self.run, state, "complete"), [])

    def test_failed_alternative_preserved_without_invalidating_recommendation(self):
        state = self.complete()
        state["approaches"].append({"id": "A2", "summary": "Rejected mechanism"})
        alternative = copy.deepcopy(state["experiments"][0])
        alternative.update(id="E2", approach_id="A2", status="failed")
        alternative["attempts"][0]["status"] = "failed"
        state["experiments"].append(alternative)
        self.assertEqual(poc.validate(self.run, state, "complete"), [])

    def test_required_blocked_test_cannot_support_a_verdict(self):
        for status in ("blocked", "skipped", "inconclusive"):
            state = self.complete()
            state["experiments"][0]["status"] = status
            state["experiments"][0]["attempts"][0].update(status=status, reason="Missing prerequisite")
            self.assertTrue(poc.validate(self.run, state, "complete"))
            state["verdict"] = "inconclusive"
            if status == "inconclusive":
                self.assertEqual(poc.validate(self.run, state, "complete"), [])
            else:
                self.assertTrue(poc.validate(self.run, state, "complete"))

    def test_lifecycle_failure_cannot_be_hidden_by_a_happy_path(self):
        state = self.complete()
        lifecycle = copy.deepcopy(state["experiments"][0])
        lifecycle.update(id="E2", status="failed")
        lifecycle["attempts"][0]["status"] = "failed"
        state["experiments"].append(lifecycle)
        self.assertTrue(poc.validate(self.run, state, "complete"))

    def test_uncovered_requirement_and_unfinished_experiment_block_completion(self):
        state = self.complete()
        state["requirements"].append({"id": "R2", "question": "Restart?", "acceptance": "Survives", "required": True})
        self.assertTrue(poc.validate(self.run, state, "complete"))
        state = self.complete()
        state["experiments"][0]["status"] = "running"
        self.assertTrue(poc.validate(self.run, state, "complete"))

    def resource(self):
        return {"id": "X1", "environment_id": "L1", "locator": "test process", "action": "created",
                "identity": "recorded-process-id", "rollback": "Stop exact process", "cleanup_status": "pending",
                "evidence": ["evidence/result.txt"]}

    def test_cleanup_failure_and_pending_cleanup_block_completion(self):
        for status in ("pending", "failed"):
            state = self.complete()
            row = self.resource()
            row["cleanup_status"] = status
            state["resources"] = [row]
            self.assertTrue(poc.validate(self.run, state, "complete"))

    def test_retention_requires_owner_reason_and_evidence(self):
        state = self.complete()
        row = self.resource()
        row["cleanup_status"] = "retained"
        state["resources"] = [row]
        self.assertTrue(poc.validate(self.run, state, "complete"))
        row.update(owner="requesting team", retention_reason="User requested demo retention until tomorrow")
        self.assertEqual(poc.validate(self.run, state, "complete"), [])

    def test_modified_existing_resource_requires_restore_not_delete(self):
        state = self.complete()
        row = self.resource()
        row.update(action="modified", cleanup_status="deleted")
        state["resources"] = [row]
        self.assertTrue(poc.validate(self.run, state, "complete"))
        row.update(cleanup_status="restored", baseline_ref="private/prior-fields.json")
        self.assertEqual(poc.validate(self.run, state, "complete"), [])

    def test_intentional_removal_requires_scope_baseline_and_evidence(self):
        state = self.complete()
        row = self.resource()
        row.update(action="removed", cleanup_status="deleted")
        state["resources"] = [row]
        self.assertTrue(poc.validate(self.run, state, "complete"))
        row["baseline_ref"] = "private/pre-uninstall-inventory.json"
        self.assertTrue(poc.validate(self.run, state, "complete"))
        row["removal_authorization"] = "User requested complete uninstall on the dedicated test environment"
        self.assertEqual(poc.validate(self.run, state, "complete"), [])
        row["evidence"] = []
        self.assertTrue(poc.validate(self.run, state, "complete"))

    def test_intentional_removal_completion_requires_deleted_or_restored(self):
        state = self.complete()
        row = self.resource()
        row.update(action="removed", baseline_ref="private/prior.json",
                   removal_authorization="User requested removing prior test installation")
        state["resources"] = [row]
        for status in ("pending", "failed", "retained"):
            row.update(cleanup_status=status, owner="team", retention_reason="Not deleted")
            self.assertTrue(poc.validate(self.run, state, "complete"))
        for status in ("deleted", "restored"):
            row["cleanup_status"] = status
            self.assertEqual(poc.validate(self.run, state, "complete"), [])

    def test_malformed_records_return_errors_not_exceptions(self):
        for value in (None, [], "invalid"):
            self.assertTrue(poc.validate(self.run, value))
        for field in ("phase", "verdict", "requirements", "repositories"):
            state = self.complete()
            state[field] = {"malformed": True}
            self.assertTrue(poc.validate(self.run, state, "complete"))
        for field in ("status", "approach_id", "environment_ids", "attempts"):
            state = self.complete()
            state["experiments"][0][field] = {"malformed": True}
            self.assertTrue(poc.validate(self.run, state, "complete"))

    def test_duplicate_ids_and_attempt_mismatch_are_rejected(self):
        state = self.complete()
        state["requirements"].append(copy.deepcopy(state["requirements"][0]))
        self.assertTrue(poc.validate(self.run, state, "complete"))
        state = self.complete()
        state["experiments"][0]["attempts"][0]["status"] = "failed"
        self.assertTrue(poc.validate(self.run, state, "complete"))

    def test_timestamps_must_be_ordered_and_timezone_aware(self):
        for finish in ("2025-01-01T00:00:00Z", "2026-01-01T00:00:02", "bad"):
            state = self.complete()
            state["experiments"][0]["attempts"][0]["finished_at"] = finish
            self.assertTrue(poc.validate(self.run, state, "complete"))

    def test_cli_check_does_not_mutate_state(self):
        before = (self.run / "run.json").read_bytes()
        with redirect_stdout(io.StringIO()) as output:
            code = poc.main(["check", str(self.run)])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(output.getvalue())["valid"])
        self.assertEqual(before, (self.run / "run.json").read_bytes())


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.config = Path(self.temp.name) / "config"
        self.config.write_text("not a real kubeconfig")
        self.which = patch.object(poc.shutil, "which", return_value="/fake/kubectl")
        self.which.start()
        self.addCleanup(self.which.stop)

    def success(self, args, **kwargs):
        if "version" in args:
            output = json.dumps({"serverVersion": {"gitVersion": "v1.31.0"}})
        elif "namespace" in args:
            output = "12345678-1234-1234-1234-123456789012"
        else:
            output = "yes"
        return subprocess.CompletedProcess(args, 0, output)

    def call(self):
        return poc.preflight(self.config, "explicit-context", "poc-test", ["get:pods", "create:deployments.apps"])

    def test_commands_are_targeted_bounded_and_read_only(self):
        with patch.object(poc.subprocess, "run", side_effect=self.success) as run:
            self.assertEqual(self.call()["status"], "passed")
        self.assertEqual(run.call_count, 4)
        for call in run.call_args_list:
            args = call.args[0]
            self.assertIn(f"--kubeconfig={self.config}", args)
            self.assertIn("--context=explicit-context", args)
            self.assertIn("--request-timeout=20s", args)
            self.assertEqual(call.kwargs["timeout"], 20)
            self.assertEqual(call.kwargs["stderr"], subprocess.DEVNULL)
            self.assertNotIn("shell", call.kwargs)
            self.assertTrue(any(command in args for command in ("version", "get", "auth")))
            self.assertFalse({"apply", "delete", "patch", "use-context", "--raw"}.intersection(args))
            if "auth" in args:
                self.assertIn("--namespace=poc-test", args)

    def test_failure_and_timeout_never_echo_raw_sensitive_output(self):
        failures = [subprocess.CompletedProcess([], 1, "token=SECRET"),
                    subprocess.TimeoutExpired("token=SECRET", 20, output="SECRET"),
                    OSError("token=SECRET")]
        for failure in failures:
            with self.subTest(failure=type(failure).__name__):
                kwargs = {"side_effect": failure} if isinstance(failure, Exception) else {"return_value": failure}
                with patch.object(poc.subprocess, "run", **kwargs):
                    report = self.call()
                self.assertEqual(report["status"], "blocked")
                self.assertNotIn("SECRET", json.dumps(report))

    def test_malformed_success_output_is_not_a_pass(self):
        with patch.object(poc.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "token=SECRET")):
            report = self.call()
        self.assertEqual(report["status"], "blocked")
        self.assertNotIn("SECRET", json.dumps(report))

    def test_permission_denial_blocks_readiness(self):
        def result(args, **kwargs):
            if "auth" in args:
                return subprocess.CompletedProcess(args, 0, "no")
            return self.success(args, **kwargs)
        with patch.object(poc.subprocess, "run", side_effect=result):
            self.assertEqual(self.call()["status"], "blocked")

    def test_missing_config_never_invokes_cli(self):
        self.config.unlink()
        with patch.object(poc.subprocess, "run") as run:
            self.assertEqual(self.call()["status"], "blocked")
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
