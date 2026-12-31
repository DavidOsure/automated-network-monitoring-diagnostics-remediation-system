# Automated Network Monitoring, Diagnostics and Remediation System (ANMDRS)

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![VyOS](https://img.shields.io/badge/VyOS-Networking-orange)
![GNS3](https://img.shields.io/badge/GNS3-Lab-blue)
![Version](https://img.shields.io/badge/Version-1.0.0-green)
![Status](https://img.shields.io/badge/Status-Prototype-yellow)

## Project Overview

ANMDRS is a Python-based network automation system designed
to continuously monitor network infrastructure, detect
operational abnormalities, diagnose faults, investigate
configuration discrepancies and perform controlled
automated remediation.

The system integrates ICMP, SNMP and REST API technologies
within a unified monitoring and decision-making framework.

The project explores network automation approaches relevant
to Network Operations Centre (NOC) environments, with an
emphasis on fault management, configuration integrity,
operational visibility and safe automated recovery.

## System Architecture

![ANMDRS System Architecture](./diagrams/system_architecture.png)

The architecture separates reachability monitoring,
operational telemetry and configuration management while
integrating them into a continuous automation workflow.

## Key Features

- Continuous device reachability monitoring using ICMP.
- SNMP-based operational telemetry collection.
- Interface status, speed and error counter monitoring.
- CPU, memory and device uptime monitoring.
- Device reboot detection.
- Severity-based health evaluation.
- Automated fault diagnosis and recommendations.
- Event-driven API configuration investigation.
- Periodic configuration auditing.
- Interface IP configuration discrepancy detection.
- Safety-controlled automated remediation.
- Post-remediation verification and health re-evaluation.
- Timestamped metrics and event logging.

## System Workflow

1. Verify device reachability using ICMP.
2. Collect operational metrics using SNMP.
3. Evaluate device health and classify detected issues.
4. Diagnose faults and generate recommendations.
5. Investigate configuration discrepancies through
   event-driven or periodic API checks.
6. Generate a remediation plan for supported discrepancies.
7. Execute authorized remediation when enabled.
8. Verify the configuration and re-evaluate device health.
9. Record monitoring and operational events.

The workflow operates continuously through a scheduled
monitoring loop.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Automation and decision-making logic |
| GNS3 | Virtual network laboratory |
| VyOS | Managed network device |
| ICMP | Device reachability monitoring |
| SNMPv2c | Operational telemetry collection |
| HTTPS REST API | Configuration investigation and remediation |
| Net-SNMP | SNMP communication utilities |
| Windows | Monitoring host environment |
| Visual Studio Code | Software development |

## Quick Start

### Prerequisites

- Python 3.12 or later
- Net-SNMP command-line utilities
- Windows monitoring host
- GNS3 virtual network environment
- VyOS router with SNMP and HTTPS API enabled
- Management connectivity between the monitoring host and VyOS

### Installation

Clone the repository:

git clone https://github.com/DavidOsure/automated-network-monitoring-diagnostics-remediation-system.git

cd automated-network-monitoring-diagnostics-remediation-system
Install the Python dependencies:

python -m pip install -r requirements.txt
### Configuration

Open src/anmdrs.py and configure the following
parameters to match your authorized laboratory environment:

- Device management IP address
- Interface name and SNMP interface index
- Expected interface speed and IP configuration
- SNMP community string
- VyOS HTTPS API key

Ensure that Net-SNMP utilities are available in the
system PATH.

### Execution

Run the integrated monitoring system from the
repository root:

python src/anmdrs.py
The system continuously performs reachability monitoring,
telemetry collection, health evaluation, diagnostics
and configuration auditing.

Monitoring results are recorded in events.log
and metrics.log.

### Safety Notice

Automated remediation is disabled by default.

The current implementation is intended for controlled
laboratory environments. SNMPv2c and disabled TLS
certificate verification are documented prototype
security limitations.

Do not enable automated remediation on production
infrastructure without additional validation,
authorization and security safeguards.

## Controlled Testing and Validation

The Version 1.0 prototype was validated through controlled
functional testing, network fault scenarios, simulated
metric abnormalities and configuration discrepancies.

| Validation Metric | Result |
|---|---:|
| Documented test cases | 26 |
| Scoped passes | 21 |
| Partial passes | 5 |
| Supporting screenshot figures | 16 |

Testing covered:

- Reachability failure and recovery.
- Interface operational failure.
- Interface performance evaluation.
- Device health and reboot detection.
- API configuration investigation.
- Configuration mismatch detection.
- Advisory and authorized remediation.
- Post-remediation verification.
- Telemetry validity and logging.

Scoped passes include live laboratory tests, simulated
tests, logic validation and tests passed after corrective
actions. These results do not represent production-level
validation.

## Remediation Safety

Automated remediation is disabled by default through
the AUTO_REMEDIATE safety mechanism.
When disabled, the system operates in advisory mode,
identifying supported configuration discrepancies and
proposing corrective actions without modifying the
managed device.

When explicitly enabled, the system can correct supported
interface IP configuration discrepancies and perform
post-remediation verification.

## Project Status

- Version: 1.0.0
- Development milestone: Phase 3 - System Integration
- Project type: Independent network automation project
- Environment: Controlled virtual network laboratory
- Status: Functionally validated prototype with
  documented limitations

## Repository Contents

The repository contains the project source code,
system diagrams, technical documentation and
controlled testing evidence.

- [Source Code](./src/)
- [System Diagrams](./diagrams/)
- [Technical Documentation](./docs/)
- [Controlled Testing Evidence](./evidence/)
- [Sample Monitoring Logs](./sample_logs/)
## Current Limitations

- Single-device laboratory implementation.
- Limited automated remediation scope.
- SNMP metric accuracy requires further validation.
- API reliability and audit scheduling require improvement.
- Configuration persistence and end-to-end connectivity
  following remediation require further validation.
- Limited visualization and centralized alerting.

## Development Roadmap

### Phase 4 - Reliability and Observability

- Integrate Zabbix for monitoring visualization and alerting.
- Improve telemetry accuracy and API reliability.
- Enhance configuration audit scheduling.
- Improve security and remediation safeguards.

### Future Development

- Multi-device monitoring.
- Multi-vendor network device support.
- Physical network device validation.
- Cybersecurity and configuration integrity monitoring.
- Cloud networking integration.

## Author

Baraka David Osure

BSc Telecommunications Engineering

Areas of interest:

- Network Operations (NOC)
- Network Engineering
- Network Automation
- Cloud Networking
- Cybersecurity