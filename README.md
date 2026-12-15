# Intelligent Observability & Automation

An intelligent observability and controlled self-healing platform integrating Zabbix, Ansible and Python.

## Overview

This project explores how infrastructure monitoring can evolve from passive alerting into controlled, auditable automation.

The platform is designed to detect infrastructure issues, collect diagnostic evidence, evaluate remediation decisions and execute authorized recovery actions.

## Architecture

- **Zabbix:** infrastructure monitoring and alert detection.
- **Ansible:** evidence collection and controlled remediation.
- **Python Decision Engine:** risk evaluation and remediation authorization.
- **Webhook:** communication between monitoring and automation.
- **Audit Trail:** traceability of decisions, actions and outcomes.

## Core Principles

- Read-only diagnostics before remediation.
- Explicit authorization and safety guardrails.
- Allowlisted remediation actions.
- Human approval for higher-risk operations.
- Post-remediation health validation.
- Audit logging and failure protection.

## Initial Lab Environment

| Component | Role |
|---|---|
| Ubuntu Server | Ansible control node and Zabbix Server |
| Ubuntu Server | Managed node with Nginx and Zabbix Agent 2 |
| VirtualBox | Local virtualization environment |

## Project Status

**Phase 1 — Lab Infrastructure**

- [x] Virtual machines configured.
- [x] Ansible connectivity established.
- [x] Nginx installed on managed node.
- [x] Zabbix Server configured.
- [x] Zabbix Agent 2 connected.
- [ ] Diagnostic playbook.
- [ ] Controlled remediation.
- [ ] Python decision engine.
- [ ] Webhook integration.
- [ ] Audit and reliability metrics.

## Security Notice

This repository will contain sanitized examples only. No production credentials, secrets or sensitive infrastructure information should be committed.

## Disclaimer

This is an educational portfolio project developed in a local lab environment. It is not intended for direct production deployment.
