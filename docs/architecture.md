
# Architecture

## 1. High-Level Overview

The platform connects monitoring, diagnostic automation, decision-making and controlled remediation.

## 2. Components

### Zabbix
Detects infrastructure events and monitors service availability, CPU, memory and other metrics.

### Ansible
Performs read-only diagnostics and executes approved remediation playbooks.

### Python Decision Engine
Evaluates incident context, recurrence, risk and authorization requirements.

### Webhook
Receives monitoring events and forwards validated information to the decision engine.

### Audit Trail
Records incident identifiers, collected evidence, decisions, actions and validation results.

## 3. Incident Lifecycle

1. Zabbix detects an infrastructure issue.
2. An event is received by the webhook.
3. Ansible collects diagnostic evidence.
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
