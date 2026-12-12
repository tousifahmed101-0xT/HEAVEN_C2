<div align="center">

  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:0b1020,50:172554,100:38bdf8&height=150&section=header&text=HAVEN%20ULTIMATE&fontSize=38&fontColor=e0f2fe&fontAlignY=55" alt="HAVEN ULTIMATE banner" />

  <br>

  <img src="https://readme-typing-svg.herokuapp.com?font=Fira+Code&size=17&duration=2600&pause=800&color=38BDF8&center=true&vCenter=true&width=720&lines=Cybersecurity+Research+Project;Modular+Security+Framework+Architecture;Documentation+%7C+Lab+Review+%7C+Verification" alt="Typing SVG" />

  <br><br>

  <img src="https://img.shields.io/badge/Python-3.10%2B-2563EB?logo=python&logoColor=white" alt="Python" />

  <img src="https://img.shields.io/badge/Platform-Kali%20Linux-334155?logo=kalilinux&logoColor=white" alt="Platform: Kali Linux" />

  <img src="https://img.shields.io/badge/Database-SQLite-0F4C81?logo=sqlite&logoColor=white" alt="Database: SQLite" />

  <img src="https://img.shields.io/badge/Project-Cybersecurity-1D4ED8" alt="Project: Cybersecurity" />

  <img src="https://img.shields.io/badge/License-MIT-0EA5E9" alt="MIT License" />

  <img src="https://img.shields.io/badge/Language-C-334155?logo=c&logoColor=white" alt="C" />

  <img src="https://img.shields.io/badge/Language-JavaScript-1D4ED8?logo=javascript&logoColor=white" alt="JavaScript" />

 

  <img src="https://img.shields.io/badge/Scripting-Bash-172554?logo=gnubash&logoColor=white" alt="Bash" />

</div>

<br>

## Overview

**HAVEN ULTIMATE** is a cybersecurity research project whose source tree describes a modular Command and Control (C2) framework. The project is organized around server-side components, a web dashboard, API routes, protocol listener modules, cryptographic utilities, reporting, configuration, and a SQLite database.

This repository contains the project source code and supporting documentation, including the project overview, architecture inventory, source-review notes, verification information, and user manual.

> **Important scope note:** The source archive contains dual-use and high-risk functionality, including implants, payload generation, credential-related modules, persistence, lateral movement, and evasion. Use the project only in isolated environments and on systems for which you have explicit authorization. This README is a project overview, not an operational guide for deploying or using those capabilities.

<br>

## Project Type

**Personal cybersecurity research project.**

<br>

## Architecture at a Glance

| Component | Observed project location | Responsibility described by the source |
|---|---|---|
| Core server | `core/server.py` | Central application, database and manager coordination |
| Web interface | `web/` | Dashboard pages, templates, CSS, JavaScript |
| REST API | `web/api.py` | Dashboard and framework API routes |
| Listeners | `listeners/` | HTTP, HTTPS, DNS, SMB, TCP and UDP listener modules |
| Beacon management | `beacon/` | Beacon records and task queue components |
| Cryptography | `crypto/` | Cryptographic utility modules |
| Reporting | `reports/` | Report generation and export modules |
| Configuration | `config/` | Listener, implant and profile configuration |
| Database | `haven.db` | SQLite records for framework data |

The table documents the submitted source layout. It is not a statement that every module was tested or is production-ready.

<br>

## Technology Stack

- **Python** — primary backend language.
- **C** — native components and platform-specific source.
- **JavaScript** — dashboard interaction.
- **HTML5 / CSS3** — web interface.
- **SQLite** — local database.
- **JSON / YAML** — configuration and data representation.
- **Bash** — Linux helper and build scripts.
- **PowerShell** — Windows-oriented scripting source.
- **Aggressor Script** — custom `.aggressor` and `.cna` scripts.
- **aiohttp / Jinja2** — web application libraries referenced by the source requirements.
- **pytest** — test framework referenced by the project.

See [`docs/PROJECT_DOCUMENTATION.md`](./docs/PROJECT_DOCUMENTATION.md) for the fuller inventory.

<br>

## Quick Start: Review the Repository

```bash
git clone https://github.com/tousifahmed101-0xT/HEAVEN_C2.git

cd HEAVEN_C2

# Read the manual and project report
less USER_MANUAL.md

less docs/PROJECT_DOCUMENTATION.md

# Review repository contents
find . -maxdepth 3 -type f -print | sort

# Check Git status
git status
```

<br>

## Safe Source-Review Commands

Run static inspection only in an isolated review environment. These commands inspect files and metadata; they do not start the framework.

```bash
# List files in the supplied archive
unzip -l haven-ultimate.zip | less

# Inspect the extracted directory structure
find haven-ultimate -maxdepth 2 -type f -print | sort

# Check Python syntax without launching the application
python -m compileall -q haven-ultimate/core haven-ultimate/web haven-ultimate/reports

echo "Compile exit code: $?"

# Check SQLite database integrity, if sqlite3 is installed
sqlite3 haven-ultimate/haven.db "PRAGMA integrity_check;"
```

A successful syntax or database-integrity check does **not** prove that the application is safe, secure, or fully functional.

<br>

## Verification Status

The following checks were recorded during project preparation:

| Check | Recorded result |
|---|---|
| Python source compilation for selected directories | Passed (`exit code 0`) |
| Selected dependency imports | Passed |
| `python -m pip check` | No broken requirements reported |
| SQLite integrity check | `ok` |
| Full end-to-end functionality | Not established |
| Full original dependency installation | Not established |
| HTTPS certificate/key validation | Failed: supplied certificate and key files were empty |

<br>

## Scope and Responsible Use

HAVEN ULTIMATE's source describes capabilities that can affect remote systems. Use of such capabilities requires explicit authorization and a controlled environment. Keep research systems isolated and do not test against third-party infrastructure without written permission.

Never publish secrets, private keys, live credentials, sensitive databases, or compiled artifacts that could enable unauthorized access. Review all included third-party components and their licenses before redistribution.

<br>

## Contributing

Documentation corrections are welcome:

1. Keep statements tied to verified source files or recorded test results.
2. Distinguish implemented source code from advertised or unverified features.
3. Do not add secrets, private keys, credentials, or sensitive data.
4. Describe security issues responsibly.

<br>

## License

This project is distributed under the **MIT License**. See the [`LICENSE`](./LICENSE) file for the complete license text.

The MIT License applies only to material the project owner has the right to license. Third-party dependencies and externally sourced materials remain subject to their respective licenses and notices.

<br>

<div align="center">

  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:0b1020,50:172554,100:38bdf8&height=95&section=footer" alt="Footer banner" />

  <br>

  Personal project

</div>
