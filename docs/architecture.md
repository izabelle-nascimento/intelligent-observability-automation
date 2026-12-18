
# Architecture

## 1. High-Level Overview

The platform connects monitoring, diagnostic automation, decision-making and controlled remediation.

## 2. Components

### Zabbix
Detects infrastructure events and monitors service availability, CPU, memory and other metrics.

### Zabbix Adapter
Converts a simulated Zabbix-like event payload into the platform's internal event format. It maps severity and event status before passing the data to event ingestion. Native Zabbix webhook integration is not implemented.

### Event Ingestion
Validates and normalizes incoming events, including event ID, source, host, severity, status, service and timezone-aware timestamp. The current implementation does not persist or deduplicate events and does not trigger automation.

### Ansible
Performs read-only diagnostics and executes approved remediation playbooks.

### Python Decision Engine
Evaluates incident context, recurrence, risk and authorization requirements.

### Planned Webhook Integration
A future integration will receive monitoring events and forward validated information to the decision engine. This integration is not currently implemented.

### Audit Trail
Records incident identifiers, collected evidence, decisions, actions and validation results.

## 3. Target Incident Lifecycle

The following describes the current components and the intended future end-to-end flow. The adapter and event ingestion currently operate with simulated payloads; native webhook integration and automatic Decision Engine invocation are not implemented.

1. Zabbix detects an infrastructure issue.
2. A simulated Zabbix-like payload is converted by the Zabbix Adapter.
3. Event Ingestion validates and normalizes the event.
4. In the planned integrated workflow, Ansible collects diagnostic evidence.
4. The decision engine evaluates the incident.
5. The platform checks authorization and risk.
6. An approved remediation is executed, or human approval is requested.
7. The service is validated after the action.
8. The outcome is recorded in the audit trail.

## 4. Safety Controls

- Read-only diagnostics as the first step.
- Explicit allowlist of remediation actions.
- Human approval for higher-risk operations.
- Limited retry attempts.
- Circuit breaker for repeated failures.
- Before-and-after evidence.
- Auditable execution history.

## 5. Initial Lab Topology

- Control node: Ubuntu Server, Ansible and Zabbix Server.
- Managed node: Ubuntu Server, Nginx and Zabbix Agent 2.
- Virtualization: VirtualBox with NAT Network.

## 6. Circuit Breaker

The Circuit Breaker is implemented as an independent Python module in
`decision-engine/circuit_breaker.py`.

It provides three states:

- **CLOSED:** Requests are allowed.
- **OPEN:** Requests are blocked after three consecutive failures.
- **HALF_OPEN:** One controlled recovery attempt is allowed after a
  60-second recovery timeout.

The module persists its state in a local JSON file and uses file locking
to protect concurrent access.

The Circuit Breaker is integrated with the controlled remediation
executor, not the read-only diagnostic workflow. Diagnostics remain
available to support incident investigation even when the circuit is OPEN.

The remediation executor checks Circuit Breaker availability before
normal approved execution. Failed remediation attempts are recorded,
and successful remediation followed by healthy validation resets the
failure state.

The executor also supports a non-destructive `--dry-run` mode. It
validates diagnostic evidence, approval requirements, remediation policy
and Circuit Breaker availability without executing the remediation
playbook or mutating Circuit Breaker state. Explicit `--approve` and
`--approved-by` arguments are still required.

The module currently has 16 automated tests covering state transitions,
persistence, invalid configuration, recovery behavior and non-mutating
request checks.
