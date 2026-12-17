import argparse
import fcntl
import json
import os
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from circuit_breaker import CircuitBreaker
from decision_engine import evaluate_diagnostic
from remediation_policy import validate_remediation


PROJECT_DIR = Path(__file__).resolve().parent.parent
INVENTORY = Path.home() / "ansible-lab" / "inventory.ini"
REPORT_PATH = Path("/tmp/nginx_diagnostic.json")
AUDIT_PATH = PROJECT_DIR / "logs" / "remediation_audit.jsonl"
EXECUTION_LOCK_PATH = PROJECT_DIR / "logs" / "remediation_executor.lock"

ALLOWED_HOST = "lab-node01"
PLAYBOOKS = {
    "restart_nginx": PROJECT_DIR / "ansible" / "playbooks" / "remediate_nginx.yml"
}


def run_playbook(playbook, become=False):
    command = [
        "ansible-playbook",
        "-i", str(INVENTORY),
        "--limit", ALLOWED_HOST,
    ]

    if become:
        command.extend(["--become", "--ask-become-pass"])

    command.append(str(playbook))

    return subprocess.run(
        command,
        cwd=PROJECT_DIR,
        capture_output=not become,
        text=True,
        timeout=120,
        check=False
    )


def load_diagnostic():
    with REPORT_PATH.open(encoding="utf-8") as file:
        return json.load(file)


def write_remediation_audit(entry):
    AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
    record = dict(entry)
    record["timestamp"] = datetime.now(timezone.utc).isoformat()

    with AUDIT_PATH.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")
        file.flush()
        os.fsync(file.fileno())


def acquire_execution_lock():
    EXECUTION_LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    lock_file = EXECUTION_LOCK_PATH.open("a", encoding="utf-8")

    try:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return lock_file
    except BlockingIOError:
        lock_file.close()
        return None


def execute_remediation(action, approved=False, approved_by=None, dry_run=False):
    if approved is not True or not isinstance(approved_by, str) or not approved_by.strip():
        print("Remediation requires explicit approval and an approver identifier.", file=sys.stderr)
        return 1

    breaker = CircuitBreaker()
    execution_lock = acquire_execution_lock()

    if execution_lock is None:
        print("Another remediation is already in progress.", file=sys.stderr)
        return 1

    result_code = 1
    audit_started = False
    attempt_started = False

    execution_id = str(uuid.uuid4())

    audit = {
        "execution_id": execution_id,
        "action": action,
        "approved": True,
        "approved_by": approved_by.strip(),
        "host": ALLOWED_HOST,
        "result": "blocked",
        "dry_run": dry_run
    }

    try:
        write_remediation_audit({
            **audit,
            "event": "remediation_requested"
        })
        audit_started = True

        print("=== REFRESHING DIAGNOSTIC ===")
        REPORT_PATH.unlink(missing_ok=True)
        diagnostic_run = run_playbook(
            PROJECT_DIR / "ansible" / "playbooks" / "diagnose_nginx.yml"
        )
        if diagnostic_run.returncode != 0:
            raise RuntimeError("Unable to refresh diagnostic report.")

        before = load_diagnostic()
        audit["before"] = before

        if before.get("host") != ALLOWED_HOST:
            raise RuntimeError("Diagnostic host is not authorized.")

        decision = evaluate_diagnostic(before)
        audit["decision"] = decision

        allowed, reason = validate_remediation(
            decision, action, approved=approved
        )
        if not allowed:
            raise RuntimeError(reason)

        if dry_run:
            circuit_state = breaker.get_state()
            audit["circuit_breaker"] = circuit_state

            if not breaker.check_request():
                audit["circuit_breaker_check"] = "blocked"
                raise RuntimeError("Circuit Breaker would block remediation.")

            audit["result"] = "dry_run"
            audit["planned_action"] = action
            audit["circuit_breaker_check"] = "execution_would_be_permitted"
            print("DRY RUN: remediation validated; no changes executed.")
            result_code = 0

        else:
            if not breaker.allow_request():
                audit["circuit_breaker"] = breaker.get_state()
                raise RuntimeError("Circuit Breaker blocked remediation.")

            attempt_started = True
            audit["circuit_breaker"] = "execution_permitted"

        if not dry_run:
            print("=== EXECUTING APPROVED REMEDIATION ===")
            remediation_run = run_playbook(PLAYBOOKS[action], become=True)
            audit["remediation_return_code"] = remediation_run.returncode

            if remediation_run.returncode != 0:
                raise RuntimeError("Ansible remediation failed.")

            print("=== VALIDATING AFTER REMEDIATION ===")
            REPORT_PATH.unlink(missing_ok=True)
            validation_run = run_playbook(
                PROJECT_DIR / "ansible" / "playbooks" / "diagnose_nginx.yml"
            )
            if validation_run.returncode != 0:
                raise RuntimeError("Post-remediation diagnostic failed.")

            after = load_diagnostic()
            audit["after"] = after

            final_decision = evaluate_diagnostic(after)
            audit["final_decision"] = final_decision

            if after.get("host") != ALLOWED_HOST:
                raise RuntimeError("Post-remediation host validation failed.")

            if final_decision.get("status") != "healthy":
                raise RuntimeError("Nginx did not pass post-remediation validation.")

            breaker.record_success()
            audit["result"] = "success"
            audit["circuit_breaker"] = breaker.get_state()
            print("Remediation completed and validated successfully.")
            result_code = 0

    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
        audit["error"] = str(error)
        audit["result"] = "failed" if attempt_started else "blocked"

        if attempt_started:
            try:
                breaker.record_failure()
                audit["circuit_breaker"] = breaker.get_state()
            except (OSError, ValueError) as breaker_error:
                audit["circuit_breaker_error"] = str(breaker_error)

        print(f"Remediation blocked or failed: {error}", file=sys.stderr)

    finally:
        if audit_started:
            try:
                write_remediation_audit({
                    **audit,
                    "event": "remediation_finished"
                })
            except OSError as error:
                print(
                    f"CRITICAL: Audit Trail final write failed: {error}",
                    file=sys.stderr
                )
                result_code = 1

        execution_lock.close()

    return result_code


def main():
    parser = argparse.ArgumentParser(
        description="Execute explicitly approved Nginx remediation."
    )
    parser.add_argument(
        "--action",
        required=True,
        choices=sorted(PLAYBOOKS)
    )
    parser.add_argument(
        "--approve",
        action="store_true",
        help="Explicitly approve this remediation execution."
    )
    parser.add_argument(
        "--approved-by",
        help="Identifier of the human approving this execution."
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate remediation without executing changes."
    )
    args = parser.parse_args()

    if not args.approve or not args.approved_by or not args.approved_by.strip():
        parser.error("--approve and a non-empty --approved-by are required.")

    sys.exit(
        execute_remediation(
            args.action,
            approved=args.approve,
            approved_by=args.approved_by.strip(),
            dry_run=args.dry_run
        )
    )


if __name__ == "__main__":
    main()
