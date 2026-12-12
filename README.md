<div align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:0d1117,50:0f2e1d,100:00ff9c&height=150&section=header&text=HAVEN%20ULTIMATE&fontSize=38&fontColor=00ff9c&fontAlignY=55" alt="HAVEN ULTIMATE banner" />
  <br>
  <img src="https://readme-typing-svg.herokuapp.com?font=Fira+Code&size=17&duration=2600&pause=800&color=00FF9C&center=true&vCenter=true&width=720&lines=Cybersecurity+Research+Project;Modular+Security+Framework+Architecture;Documentation+%7C+Lab+Review+%7C+Verification" alt="Typing SVG" />
  <br><br>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Platform-Kali%20Linux-557C94?logo=kalilinux&logoColor=white" alt="Platform: Kali Linux" />
  <img src="https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white" alt="Database: SQLite" />
  <img src="https://img.shields.io/badge/Project-Cybersecurity-0f2e1d" alt="Project: Cybersecurity" />
  <img src="https://img.shields.io/badge/Repository-Documentation%20Edition-00ff9c" alt="Documentation Edition" />
</div>

<br>

## Overview

**HAVEN ULTIMATE** is a cybersecurity research project whose source tree describes a modular Command and Control (C2) framework. The project is organized around server-side components, a web dashboard, API routes, protocol listener modules, cryptographic utilities, reporting, configuration, and a SQLite database.

This repository is the **documentation and review edition** of the project. It provides the project overview, architecture inventory, setup notes, source-review workflow, verification commands, and a user manual.

> **Important scope note:** The uploaded source archive contains dual-use and high-risk functionality, including implants, payload generation, credential-related modules, persistence, lateral movement, and evasion. Those operational source files and binaries are intentionally not included in this public documentation package. This repository is not a runnable C2 distribution.

<br>

## Project Type

**Personal cybersecurity research project.**

<br>

## What's Inside

| File | Purpose |
|---|---|
| [`USER_MANUAL.md`](./USER_MANUAL.md) | Step-by-step guide to reviewing the project and running safe verification checks |
| [`docs/HAVEN_ULTIMATE_User_Manual.docx`](./docs/HAVEN_ULTIMATE_User_Manual.docx) | Editable Microsoft Word version of the user manual |
| [`docs/PROJECT_DOCUMENTATION.md`](./docs/PROJECT_DOCUMENTATION.md) | Project report: objectives, technologies, modules, database, testing, limitations |
| [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md) | High-level architecture and source-directory inventory |
| [`docs/SOURCE_INVENTORY.md`](./docs/SOURCE_INVENTORY.md) | Summary of the source archive inspected and excluded high-risk components |
| [`SECURITY.md`](./SECURITY.md) | Safe-use boundaries and vulnerability-reporting guidance |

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
- **JavaScript** — dashboard interaction.
- **HTML5 / CSS3** — web interface.
- **SQLite** — local database.
- **JSON / YAML** — configuration and data representation.
- **Bash** — Linux helper and build scripts.
- **aiohttp / Jinja2** — web application libraries referenced by the source requirements.
- **pytest** — test framework referenced by the project.

See [`docs/PROJECT_DOCUMENTATION.md`](./docs/PROJECT_DOCUMENTATION.md) for the fuller inventory.

<br>

## Quick Start: Review This Documentation Repository

```bash
git clone https://github.com/<YOUR-USERNAME>/<YOUR-REPOSITORY>.git
cd <YOUR-REPOSITORY>

# Read the manual and project report
less USER_MANUAL.md
less docs/PROJECT_DOCUMENTATION.md

# Review repository contents
find . -maxdepth 3 -type f -print | sort

# Check Git status
git status
```

Replace the placeholders with the actual GitHub username and repository name after creating the repository.

<br>

## Safe Source-Review Commands

Run these only in a local copy of the original source archive, inside an isolated lab or review VM. They inspect files and metadata; they do not start the framework.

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

The following checks were observed during the project preparation recorded during personal project preparation:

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

HAVEN ULTIMATE's original source describes capabilities that can affect remote systems. Use of such capabilities requires explicit authorization and a controlled environment. This documentation edition does not provide operational instructions for activating implants, listeners, payloads, remote tasking, credential collection, persistence, lateral movement, or evasion.

The public package intentionally excludes operational code and binaries. Keep any separately retained source private and access-controlled, and do not publish secrets, private keys, live credentials, databases containing sensitive records, generated payloads, or compiled implants.

<br>

## Repository Layout

```text
HAVEN-ULTIMATE-GitHub-Docs/
├── README.md
├── USER_MANUAL.md
├── SECURITY.md
└── docs/
    ├── ARCHITECTURE.md
    ├── PROJECT_DOCUMENTATION.md
    └── SOURCE_INVENTORY.md
```

<br>

## Contributing

Documentation corrections are welcome:

1. Keep statements tied to verified source files or recorded test results.
2. Distinguish implemented source code from advertised or unverified features.
3. Do not add secrets, private keys, credentials, payload binaries, or operational implant code.
4. Describe security issues responsibly and avoid publishing exploit instructions.

<br>

## License

No license file was present in the supplied archive. **No open-source license is granted by this documentation package.** Add a license only after the project owners have confirmed they have the right to license all included material.

<br>

<div align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:0d1117,50:0f2e1d,100:00ff9c&height=95&section=footer" alt="Footer banner" />
  <br>
  Personal project
</div>
