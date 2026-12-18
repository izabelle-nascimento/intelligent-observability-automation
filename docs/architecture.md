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

### Event Decision Bridge
Connects normalized monitoring events to the Python Decision Engine.

For PROBLEM events, independent diagnostic evidence is required before the incident can be evaluated. For OK events, it reports the monitoring resolution without assuming that service health has been independently verified.

The bridge operates in read-only mode. It does not execute remediation, modify Circuit Breaker state or write to existing audit logs.

### Ansible
Performs read-only diagnostics and executes approved remediation playbooks.

### Python Decision Engine
Evaluates diagnostic evidence, incident context, risk and authorization requirements.

### Planned Webhook Integration
Native Zabbix webhook integration is a future capability. The current implementation uses simulated Zabbix-like payloads and invokes the adapter, event ingestion and decision bridge directly through Python.

No real webhook receiver or automatic diagnostic collection is implemented.

### Audit Trail
Records incident identifiers, collected evidence, decisions, actions and validation results through the existing audit mechanisms.

## 3. Implemented Workflows and Target Architecture

### 3.1 Monitoring Event Processing

The implemented event-processing flow is validated locally using simulated Zabbix-like payloads:

1. A simulated monitoring event is provided to the Zabbix Adapter.
2. The adapter maps the payload into the internal event format.
3. Event Ingestion validates and normalizes the event.
4. Event Decision Bridge receives the normalized event.
5. For PROBLEM events, independent diagnostic evidence must be supplied.
6. The Decision Engine evaluates the supplied diagnostic evidence.
7. Invalid events or diagnostic data are rejected or routed for human review.

This bridge is read-only. It does not collect diagnostics automatically, execute remediation, modify Circuit Breaker state or write audit records.

### 3.2 Independent Diagnostic and Remediation Workflow

The project also implements a separate controlled workflow:

1. Ansible collects diagnostic evidence from the managed service.
2. Python Decision Engine evaluates the diagnostic report.
3. Remediation Policy checks the requested action and approval requirements.
4. The Remediation Executor validates authorization and execution conditions.
5. Approved and allowlisted remediation can be executed.
6. Post-remediation validation checks service health.
7. Execution evidence and outcomes are recorded through the audit mechanisms.

This workflow has been validated separately in the local lab, including a controlled Nginx failure, approved remediation and HTTP 200 post-remediation validation.

### 3.3 Planned End-to-End Integration

The following capabilities remain future improvements:

- Native Zabbix webhook reception.
- Automatic diagnostic collection triggered by monitoring events.
- Orchestration connecting event processing, diagnostics, decision-making and controlled remediation.
- Integration of Decision Engine decisions and audit events into centralized observability.

The current implementation does not provide automatic end-to-end orchestration between the monitoring event bridge and the remediation executor.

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
