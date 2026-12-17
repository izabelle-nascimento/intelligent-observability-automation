import fcntl
import json
import os
import time
from pathlib import Path


class CircuitBreaker:
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"

    def __init__(self, state_file=None, failure_threshold=3, recovery_timeout=60):
        if type(failure_threshold) is not int or failure_threshold < 1:
            raise ValueError("failure_threshold must be a positive integer.")

        if recovery_timeout <= 0:
            raise ValueError("recovery_timeout must be positive.")

        self.state_file = Path(
            state_file or Path(__file__).resolve().parent.parent
            / "logs" / "circuit_breaker.json"
        )
        self.lock_file = self.state_file.with_suffix(".lock")
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout

    def _default_state(self):
        return {
            "state": self.CLOSED,
            "consecutive_failures": 0,
            "opened_at": None,
            "half_open_in_progress": False,
            "half_open_started_at": None,
        }

    def _load(self):
        if not self.state_file.exists():
            return self._default_state()

        try:
            with self.state_file.open(encoding="utf-8") as file:
                state = json.load(file)
        except (json.JSONDecodeError, OSError) as error:
            raise ValueError("Unable to read circuit breaker state.") from error

        if not isinstance(state, dict):
            raise ValueError("Invalid circuit breaker state.")

        required = self._default_state()
        if set(state) != set(required):
            raise ValueError("Circuit breaker state has missing or unexpected fields.")

        if state["state"] not in (self.CLOSED, self.OPEN, self.HALF_OPEN):
            raise ValueError("Invalid circuit breaker status.")

        if type(state["consecutive_failures"]) is not int or state["consecutive_failures"] < 0:
            raise ValueError("Invalid failure counter.")

        if type(state["half_open_in_progress"]) is not bool:
            raise ValueError("Invalid recovery flag.")

        for field in ("opened_at", "half_open_started_at"):
            value = state[field]
            if value is not None and (type(value) not in (int, float) or value < 0):
                raise ValueError(f"Invalid {field} value.")

        if state["state"] == self.CLOSED:
            if state["half_open_in_progress"] or state["opened_at"] is not None:
                raise ValueError("Inconsistent CLOSED state.")

        if state["state"] == self.OPEN and state["opened_at"] is None:
            raise ValueError("OPEN state requires opened_at.")

        if state["state"] == self.HALF_OPEN:
            if not state["half_open_in_progress"] or state["half_open_started_at"] is None:
                raise ValueError("Inconsistent HALF_OPEN state.")

        return state

    def _save(self, state):
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.state_file.with_suffix(".tmp")

        with temporary.open("w", encoding="utf-8") as file:
            json.dump(state, file, indent=4)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())

        os.replace(temporary, self.state_file)

    def _locked(self):
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        lock = self.lock_file.open("a")
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        return lock

    def check_request(self):
        """Check whether a request would be allowed without changing state."""
        lock = self._locked()
        try:
            state = self._load()
            now = time.time()

            if state["state"] == self.CLOSED:
                return True

            if state["state"] == self.OPEN:
                return now - state["opened_at"] >= self.recovery_timeout

            if state["state"] == self.HALF_OPEN:
                return False

            return False
        finally:
            lock.close()

    def allow_request(self):
        lock = self._locked()
        try:
            state = self._load()
            now = time.time()

            if state["state"] == self.CLOSED:
                return True

            if state["state"] == self.HALF_OPEN:
                if now - state["half_open_started_at"] >= self.recovery_timeout:
                    state["half_open_in_progress"] = False
                    state["half_open_started_at"] = None
                    state["state"] = self.OPEN
                    state["opened_at"] = now
                    self._save(state)
                return False

            if now - state["opened_at"] < self.recovery_timeout:
                return False

            state["state"] = self.HALF_OPEN
            state["half_open_in_progress"] = True
            state["half_open_started_at"] = now
            self._save(state)
            return True
        finally:
            lock.close()

    def record_success(self):
        lock = self._locked()
        try:
            state = self._load()
            self._save(self._default_state())
        finally:
            lock.close()

    def record_failure(self):
        lock = self._locked()
        try:
            state = self._load()
            now = time.time()

            if state["state"] == self.HALF_OPEN:
                state["state"] = self.OPEN
                state["opened_at"] = now
                state["half_open_in_progress"] = False
                state["half_open_started_at"] = None
            else:
                state["consecutive_failures"] += 1
                if state["consecutive_failures"] >= self.failure_threshold:
                    state["state"] = self.OPEN
                    state["opened_at"] = now

            self._save(state)
        finally:
            lock.close()

    def get_state(self):
        lock = self._locked()
        try:
            return self._load()
        finally:
            lock.close()


if __name__ == "__main__":
    import sys

    commands = {
        "allow": "allow",
        "success": "success",
        "failure": "failure",
        "status": "status",
    }

    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        print("Usage: circuit_breaker.py {allow|success|failure|status}", file=sys.stderr)
        sys.exit(2)

    breaker = CircuitBreaker()
    command = commands[sys.argv[1]]

    try:
        if command == "allow":
            if breaker.allow_request():
                print("Execution permitted.")
                sys.exit(0)
            print("Circuit OPEN or recovery attempt unavailable. Execution blocked.")
            sys.exit(2)

        if command == "success":
            breaker.record_success()
            print("Successful execution recorded.")

        elif command == "failure":
            breaker.record_failure()
            print("Failed execution recorded.")

        elif command == "status":
            print(json.dumps(breaker.get_state(), indent=4))

    except (OSError, ValueError) as error:
        print(f"Circuit Breaker error: {error}", file=sys.stderr)
        sys.exit(1)
