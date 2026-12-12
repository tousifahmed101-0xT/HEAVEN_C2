<div align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:0b1220,45:123b45,100:0f766e&height=165&section=header&text=HAVEN%20ULTIMATE&fontSize=40&fontColor=ecfeff&fontAlignY=55" alt="HAVEN ULTIMATE banner" />
  <p><strong>Cybersecurity Research • Modular Architecture • Controlled Lab Review</strong></p>
  <p>
    <img src="https://img.shields.io/badge/Language-Python%20%7C%20C-0f766e?style=for-the-badge" alt="Python and C" />
    <img src="https://img.shields.io/badge/Platform-Cross--platform-155e75?style=for-the-badge" alt="Cross platform" />
    <img src="https://img.shields.io/badge/Database-SQLite-334155?style=for-the-badge" alt="SQLite" />
    <img src="https://img.shields.io/badge/Status-Research%20Project-0f766e?style=for-the-badge" alt="Research project" />
  </p>
</div>

---

## Overview

**HAVEN ULTIMATE** is a personal cybersecurity research project built around a modular Command-and-Control (C2) framework architecture. The repository contains Python-based server and management components, native code, a web interface, configuration assets, testing files, and supporting utilities.

The project is intended for **source-code study, security research, and controlled, explicitly authorized lab evaluation**. Its components should not be deployed against systems or networks without written authorization.

> **Responsible-use notice:** The source tree includes dual-use capabilities and compiled components that could be misused. Treat this repository as sensitive security research. Use isolated lab systems, restrict access, and do not test against third-party infrastructure. This README intentionally does not provide instructions for deploying implants, generating payloads, collecting credentials, establishing persistence, moving laterally, or bypassing security controls.

## Project at a Glance

| Area | Repository location | High-level purpose |
|---|---|---|
| Application core | `core/` | Main server-side application logic |
| Web interface | `web/` | Dashboard templates and frontend assets |
| Network components | `listeners/` | Protocol-related listener source modules |
| Beacon management | `beacon/` | Beacon state and task-management components |
| Native components | `implant/` | Platform-specific native source and build assets |
| Extension system | `modules/` | Modular security functionality |
| Script engine | `aggressor/` | Custom scripting-related components |
| Profile handling | `malleable/` | Profile parsing and transformation components |
| Cryptography | `crypto/` | Cryptographic utility source |
| Configuration | `config/` | Application and environment configuration |
| Reporting | `reports/` | Report-generation components |
| Tests | `tests/`, `test_api.py` | Test and validation source |
| Supporting scripts | `scripts/`, `*.sh` | Project support and build-related scripts |

This inventory describes the repository layout, not a guarantee that every component is complete, safe, or production-ready.

## Technology Stack

Languages and formats identified in the source tree:

- **Python**: Main application, server-side modules, utilities, and tests.
- **C**: Native, platform-specific source components.
- **JavaScript**: Web interface behavior.
- **HTML**: Dashboard and template structure.
- **CSS**: Web interface styling.
- **Bash / Shell**: Linux helper and build scripts.
- **PowerShell**: Windows-oriented scripting source.
- **Aggressor Script**: Files with `.aggressor` and `.cna` extensions.
- **JSON / YAML**: Configuration and structured data.
- **SQLite**: Local database storage.

Supporting libraries referenced by the project include `aiohttp`, `Jinja2`, `cryptography`, `PyYAML`, `psutil`, and `pytest`. Their presence in dependency declarations does not imply that every feature has been verified.

## Repository Structure

```text
haven-ultimate/
├── aggressor/
├── beacon/
├── config/
├── core/
├── crypto/
├── evasion/
├── implant/
├── listeners/
├── malleable/
├── modules/
├── payloads/
├── reports/
├── scripts/
├── tests/
├── web/
├── requirements.txt
├── setup.py
└── README.md
```

Some directories contain sensitive or dual-use source and compiled artifacts. Review repository contents carefully before sharing or redistributing them.

## Verification and Project Status

Do not interpret the presence of source files, build scripts, or dependencies as proof of working functionality. Record test results with the exact environment, versions, and scope used.

A responsible review should distinguish between:

- source files present in the repository;
- components that pass static checks;
- tests that have actually been executed;
- features that have been validated in an isolated lab;
- features that remain unverified.

No claim of complete functionality or production readiness is made by this README.

## Safety and Disclosure

- Use only systems you own or are explicitly authorized to assess.
- Keep research environments isolated from personal, university, and production networks.
- Never commit real credentials, API tokens, private keys, certificates, personal data, or sensitive database contents.
- Do not publish compiled artifacts or modules that could enable unauthorized access.
- Report vulnerabilities privately and responsibly.
- Review all third-party dependencies and their licenses before redistribution.

## License

Choose and add a license only after confirming that you own or have permission to license **all** code and other material in this repository, including third-party components. A license for your original work does not override the licenses of dependencies or externally sourced files.

---

<div align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:0b1220,45:123b45,100:0f766e&height=95&section=footer" alt="Footer banner" />
  <sub>HAVEN ULTIMATE · Personal Cybersecurity Research Project</sub>
</div>
