# Intelligent Observability & Governed Automation

**Ansible | Zabbix | Python | Infrastructure Automation | Site Reliability Engineering**

## Overview

Intelligent Observability & Governed Automation is an infrastructure automation project designed to connect monitoring, incident diagnosis, decision-making, and controlled recovery.

The project explores how observability platforms can evolve beyond passive alerting by combining monitoring data, automated diagnostics, policy-driven decisions, and governed remediation.

Its core principle is simple: **automation should be intelligent, controlled, auditable, and safe.**

## Architecture

The architecture combines the following components:

- **Zabbix:** Infrastructure monitoring and event detection.
- **Zabbix Adapter:** Converts simulated Zabbix-like event payloads into the internal event format.
- **Event Ingestion:** Validates and normalizes incoming monitoring events.
- **Event Decision Bridge:** Connects normalized monitoring events to the Python Decision Engine, requiring diagnostic evidence for PROBLEM events.
- **Ansible:** Automated diagnostics and controlled infrastructure operations.
- **Python Decision Engine:** Evaluates diagnostic evidence and determines the appropriate response.
- **Remediation Policy:** Enforces an allowlist of permitted actions and explicit approval requirements.
- **Remediation Executor:** Orchestrates diagnosis, authorization, execution, post-remediation validation, and non-destructive Dry Run checks.
- **Circuit Breaker:** Prevents repeated remediation attempts after consecutive failures.
- **Audit Trail:** Records diagnostic decisions and remediation execution history.
- **Prometheus:** Collects and stores Linux infrastructure metrics.
- **Node Exporter:** Exposes operating system metrics for Prometheus collection.
- **Grafana:** Visualizes infrastructure metrics through an operational dashboard.
- **Compliance Auditor:** Performs read-only reviews of remediation records, approval evidence, diagnostic decisions, and Circuit Breaker state.
- **Webhook:** Native Zabbix webhook reception is planned and not yet implemented.

## Current Implementation

The current implementation focuses on Nginx health monitoring, diagnostic decision-making, governed remediation, execution safeguards, and local audit logging.

### 1. Ansible Diagnostic Playbook

The read-only diagnostic playbook:

- Checks whether the Nginx service is active.
- Verifies whether the service is enabled at boot.
- Checks whether port 80 is listening.
- Validates the local HTTP response.
- Generates a structured JSON diagnostic report.

The diagnostic workflow does not modify the managed infrastructure.

### 2. Python Decision Engine

The decision engine validates diagnostic evidence and classifies the result as:

- `healthy`
- `incident_detected`
- `diagnostic_invalid`

It evaluates service state, port availability, and HTTP response status.

Invalid or incomplete diagnostic evidence requires human review rather than automatic remediation.

### 3. Governed Remediation

The remediation workflow is implemented in `decision-engine/remediation_executor.py`.

Its execution sequence is:

1. Require explicit approval and an approver identifier.
2. Acquire an exclusive execution lock.
3. Generate a fresh diagnostic report.
4. Validate the target host and diagnostic evidence.
5. Evaluate the incident through the Decision Engine.
6. Enforce the remediation allowlist and approval policy.
7. Check Circuit Breaker availability (read-only during Dry Run).
8. Execute the authorized Ansible remediation playbook during normal approved execution.
9. Run a fresh post-remediation diagnostic after normal execution.
10. Record the final outcome in the remediation audit log.

The `--dry-run` option still requires `--approve` and a non-empty `--approved-by` argument. It validates the diagnostic evidence, remediation policy, approval, target host, and Circuit Breaker availability without executing the remediation playbook or changing Circuit Breaker state. It records the planned action and outcome in the audit trail.

The current allowlist contains one operation:

- `restart_nginx`: Restart the Nginx service on the authorized managed host.

Healthy environments, unauthorized actions, invalid decisions, missing approval, and unavailable Circuit Breaker capacity are blocked.

The executor also removes the previous diagnostic report before each diagnostic run to avoid relying on stale evidence.

### 4. Remediation Policy

The policy module (`decision-engine/remediation_policy.py`) enforces:

- Valid decision structure.
- Allowlisted remediation actions.
- Incident detection before remediation.
- Explicit boolean approval.
- Human approval requirements.

The policy is tested independently from the executor.

### 5. Circuit Breaker

The Circuit Breaker module (`decision-engine/circuit_breaker.py`) is integrated with the remediation executor.

It implements:

- CLOSED, OPEN, and HALF_OPEN states.
- Opening after three consecutive failures.
- A 60-second recovery timeout.
- A single controlled recovery attempt after the recovery timeout.
- Persistent JSON state.
- File locking and atomic state updates.
- Failure recording after unsuccessful remediation attempts.
- State reset after successful remediation and validation.
- Non-mutating request checks for Dry Run execution.

Read-only diagnostics remain available when the Circuit Breaker is open.

### 6. Execution Concurrency Control

The remediation executor uses an exclusive file lock through `fcntl.flock`.

This prevents concurrent remediation executions from entering the same workflow.

If another execution already holds the lock, the new request is rejected before diagnostic or remediation playbooks are called.

The lock is released when the executor finishes or the process exits.

### 7. Audit Trail

The project maintains two local JSON Lines audit files:

- `logs/decision_audit.jsonl`: Diagnostic evidence and Decision Engine outcomes.
- `logs/remediation_audit.jsonl`: Remediation requests, approval attribution, execution results, and validation outcomes.

Audit records include UTC timestamps and relevant execution details.

The remediation audit writer flushes records and calls `fsync` to request persistence to the local filesystem. This does not provide tamper-proof or centralized storage.

These files are runtime data and are excluded from version control.

### 8. Compliance Auditor

The read-only Compliance Auditor (`decision-engine/compliance_auditor.py`) reviews remediation audit records and supporting evidence without modifying services, audit files, or infrastructure.

It checks:

- Whether completed remediation records contain valid approval evidence.
- Whether the action and target host match the configured allowlist.
- Whether the approval request and completion event share the same unique `execution_id`.
- Whether execution results and post-remediation health evidence are valid.
- Whether the original incident decision is supported by the decision audit trail.
- Whether the Circuit Breaker state matches the latest actual remediation record with valid Circuit Breaker evidence; blocked Dry Runs are excluded.
- Whether blocked Dry Runs are correctly classified as requiring manual review rather than as executed remediations.
- Whether audit records contain malformed or missing evidence.

The auditor produces one of three compliance statuses:

- `COMPLIANT`: No violations or review findings were detected.
- `NON_COMPLIANT`: One or more policy violations were detected.
- `REQUIRES_REVIEW`: Evidence is missing, malformed, or inconsistent and requires human review. Blocked Dry Runs also require review because no remediation was executed.

The auditor is strictly read-only. Its result is an evidence-based local review, not a certification or proof of tamper-proof audit integrity.

Completed records without a valid matching `execution_id` require human review. This includes historical records created before execution ID correlation was implemented; historical audit data is not retroactively modified.

**Current limitation:** The audit trail is local and is not tamper-proof or centrally managed. The approver identifier is self-declared through the CLI; it is not backed by an enterprise identity or approval service.

### 9. Grafana Infrastructure Observability

The project includes a Grafana dashboard backed by Prometheus and Node Exporter to provide visual observability of the Linux laboratory host.

The dashboard, `Intelligent Observability – Infrastructure Overview`, currently provides six panels:

- CPU utilization.
- Available memory in GiB.
- Root filesystem utilization.
- System uptime.
- Network receive and transmit traffic.
- Node Exporter availability.

Prometheus scrapes Node Exporter metrics, and Grafana queries Prometheus to visualize infrastructure health and resource utilization. The dashboard includes thresholds for CPU, memory, and disk usage.

This observability layer currently monitors the Linux host. It is not yet integrated with Decision Engine decisions, remediation events, or audit records. Those capabilities remain future improvements.

See [Grafana Dashboard Documentation](docs/grafana-dashboard.md) for the monitoring architecture, PromQL queries, thresholds, and current scope.

### 10. Zabbix Event Processing and Decision Bridge

The project includes a simulated monitoring event processing flow using three Python components:

- `zabbix_adapter.py` converts a simulated Zabbix-like payload into the internal event format.
- `event_ingestion.py` validates and normalizes the event, including severity, status, host and timestamp.
- `event_decision_bridge.py` connects the normalized event to the Python Decision Engine.

For PROBLEM events, the bridge requires independent diagnostic evidence supplied by the caller before evaluating the incident; it does not collect that evidence automatically. For OK events, it reports the monitoring resolution without assuming that service health has been independently verified.

This flow has been validated locally with simulated payloads. The bridge is read-only: it does not execute remediation, modify Circuit Breaker state or write to the existing audit logs. Native Zabbix webhook reception, automatic diagnostic collection and automatic end-to-end orchestration are not implemented.

## Automated Tests

The project contains 99 passing automated tests, validating individual components and mocked execution paths. The 11 Decision Engine tests are executed directly with `python3 test_decision.py`; the remaining 88 tests are discovered by `python3 -m unittest discover -s . -p 'test_*.py' -v` from the `decision-engine` directory.

| Component | Tests |
|---|---:|
| Decision Engine | 11 |
| Circuit Breaker | 16 |
| Remediation Policy | 8 |
| Remediation Executor | 12 |
| Compliance Auditor | 16 |
| Event Ingestion | 14 |
| Zabbix Adapter | 14 |
| Event Decision Bridge | 8 |
| **Total** | **99** |

A separate controlled lab exercise also validated a real Nginx failure, approved remediation, and post-remediation HTTP health check.

The tests cover decision classification, invalid diagnostic data, approval enforcement, allowlisted actions, Circuit Breaker transitions, execution failures, post-remediation validation, audit failures, concurrency-lock rejection, UUID-based audit event correlation, invalid UUID rejection, prevention of approval reuse across executions, compliance evidence validation, temporal consistency checks, and duplicate diagnostic evidence handling.

Executor tests use mocks to avoid executing real remediation operations. Dry Run tests verify that remediation is not executed and Circuit Breaker state is not mutated.

## Engineering Principles

- Read-only diagnostics before remediation.
- Explicit authorization and safety guardrails.
- Allowlisted remediation operations.
- Human approval for higher-risk actions.
- Fresh diagnostic evidence before decisions.
- Post-remediation health validation.
- Structured audit records.
- Circuit Breaker protection against repeated failures.
- Exclusive execution locking.
- Validation before production-oriented changes.

## Technology Stack

| Technology | Purpose |
|---|---|
| Ubuntu Server | Linux lab environment |
| VirtualBox | Local virtualization |
| Ansible | Infrastructure automation |
| Zabbix 8.0 | Monitoring and event detection |
| Python | Decision engine and automated tests |
| PostgreSQL | Zabbix database |
| Nginx | Monitored service |
| Prometheus | Metrics collection and time-series storage |
| Node Exporter | Linux host metrics exporter |
| Grafana | Infrastructure metrics visualization |
| Git & GitHub | Version control and project documentation |

## Lab Environment

The project runs in a local two-node Ubuntu Server environment:

- **Control Node:** Ansible, Zabbix Server, PostgreSQL, and Python.
- **Managed Node:** Nginx and Zabbix Agent 2.
- **Virtualization:** VirtualBox with a NAT Network.

## Roadmap

- [x] Local infrastructure and virtual machines.
- [x] Ansible connectivity and managed-node configuration.
- [x] Zabbix Server and Agent integration.
- [x] Simulated Zabbix event adapter and event validation.
- [x] Read-only Event Decision Bridge with diagnostic evidence requirement.
- [x] Nginx diagnostic playbook.
- [x] JSON diagnostic report generation.
- [x] Python Decision Engine.
- [x] Diagnostic decision and risk classification.
- [x] End-to-end diagnostic orchestration using Ansible and Python.
- [x] Controlled failure and recovery validation in the local lab.
- [x] Remediation allowlist and approval policy.
- [x] Controlled remediation executor implementation.
- [x] Non-destructive Dry Run validation mode.
- [x] Circuit Breaker integration with remediation execution.
- [x] Exclusive execution lock and concurrency protection.
- [x] Pre- and post-remediation diagnostic validation.
- [x] Local decision and remediation audit logging.
- [x] Read-only Compliance Auditor and compliance status classification.
- [x] Automated unit tests for all implemented components.
- [ ] Enterprise identity integration for authenticated approvals.
- [ ] Centralized and tamper-resistant audit storage.
- [ ] Webhook integration with Zabbix events.
- [x] Linux host infrastructure dashboard using Grafana, Prometheus, and Node Exporter.
- [ ] Decision Engine reliability metrics and audit-event observability.
- [x] Controlled end-to-end remediation workflow validation in the local lab.

## Project Philosophy

This project is being developed incrementally, prioritizing reliability, transparency, and operational safety over unrestricted automation.

The long-term objective is to demonstrate how monitoring, infrastructure automation, and intelligent decision-making can work together to support more resilient IT operations.

## Disclaimer

This is an educational and professional portfolio project developed in a controlled local lab environment.

The automated unit tests use mocks for executor scenarios. Separately, a controlled local lab exercise successfully validated Nginx failure detection, explicitly approved remediation, service recovery, and HTTP 200 post-remediation validation. This lab validation does not establish production readiness.

The project is not intended for direct production deployment.
