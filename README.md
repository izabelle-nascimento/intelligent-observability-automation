
# Intelligent Observability & Governed Automation

**Ansible | Zabbix | Python | Infrastructure Automation | Site Reliability Engineering**

## Overview

Intelligent Observability & Governed Automation is an infrastructure automation project designed to bridge the gap between monitoring, incident diagnosis, decision-making, and controlled recovery.

The project explores how observability platforms can evolve beyond passive alerting by combining monitoring data, automated diagnostics, and policy-driven decision logic.

Its core principle is simple: **automation should be intelligent, controlled, auditable, and safe.**

## Architecture

The proposed architecture combines five main components:

- **Zabbix:** Infrastructure monitoring and event detection.
- **Ansible:** Automated diagnostics and controlled infrastructure operations.
- **Python Decision Engine:** Evaluates diagnostic evidence and determines the appropriate response.
- **Webhook:** Planned integration layer for monitoring events and automation workflows.
- **Audit Trail:** Traceability of incidents, decisions, actions, and outcomes.

## Current Implementation

The initial implementation focuses on Nginx service health monitoring and diagnostic decision-making.

### Ansible Diagnostic Playbook

The diagnostic playbook currently:

- Checks whether the Nginx service is active.
- Verifies whether the service is enabled at boot.
- Checks whether port 80 is listening.
- Validates the local HTTP response.
- Generates a structured JSON diagnostic report.

### Python Decision Engine

The Python engine evaluates the diagnostic report and classifies the service condition.

Current decision outcomes:

| Condition | Decision |
|---|---|
| All health checks pass | No action required |
| One or more checks fail | Human approval required |

### Automated Tests

The initial test suite validates healthy and failed service scenarios.

## Engineering Principles

- Read-only diagnostics before remediation.
- Explicit authorization and safety guardrails.
- Allowlisted remediation operations.
- Human approval for higher-risk actions.
- Post-remediation health validation.
- Structured evidence and auditability.
- Protection against repeated failed actions.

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
- [x] Nginx diagnostic playbook.
- [x] JSON diagnostic report generation.
- [x] Initial Python decision engine.
- [x] Basic decision engine tests.
- [x] End-to-end diagnostic orchestration using Ansible and Python.
- [x] Failure detection and risk classification with human approval gates.
- [x] Controlled failure and recovery validation in the local lab.
- [x] Risk classification and policy-based decisions.
- [ ] Controlled remediation with explicit authorization.
- [ ] Webhook integration.
- [ ] Audit logging and execution history.
- [ ] Circuit breaker and retry protection.
- [ ] Reliability metrics and observability dashboard.

## Project Philosophy

This project is being developed incrementally, prioritizing reliability, transparency, and operational safety over unrestricted automation.

The long-term objective is to demonstrate how monitoring, infrastructure automation, and intelligent decision-making can work together to support more resilient IT operations.

## Disclaimer

This is an educational and professional portfolio project developed in a controlled local lab environment. It is not intended for direct production deployment.
