<div align="center">
  <img src="assets/logo.jpg" alt="dev_stack Banner" width="100%">
  <br>
  <p><em>"Where disparate technologies constructively interfere into a unified developer flow."</em></p>
  <br>

  [![CI](https://img.shields.io/github/actions/workflow/status/PrzemyslawSagalo/dev_stack/ci.yml?branch=main&label=CI&logo=githubactions&logoColor=white&style=flat-square&labelColor=161b22)](https://github.com/PrzemyslawSagalo/dev_stack/actions/workflows/ci.yml)
  [![CodeQL](https://img.shields.io/github/actions/workflow/status/PrzemyslawSagalo/dev_stack/github-code-scanning%2Fcodeql?branch=main&label=CodeQL&logo=github&logoColor=white&style=flat-square&labelColor=161b22)](https://github.com/PrzemyslawSagalo/dev_stack/security/code-scanning)
  [![SkillSpector](https://img.shields.io/badge/SkillSpector-scanned-76B900?logo=nvidia&logoColor=white&style=flat-square&labelColor=161b22)](https://github.com/NVIDIA/SkillSpector)
  [![Pre-commit](https://img.shields.io/badge/pre--commit-passing-brightgreen?logo=pre-commit&logoColor=white&style=flat-square&labelColor=161b22)](https://pre-commit.com/)
  [![Conventional Commits](https://img.shields.io/badge/commits-conventional-FE5196?logo=conventionalcommits&logoColor=white&style=flat-square&labelColor=161b22)](https://conventionalcommits.org)
  [![License: MIT](https://img.shields.io/badge/License-MIT-yellow?logo=opensourceinitiative&logoColor=white&style=flat-square&labelColor=161b22)](LICENSE)
  <br>
  [![OS: Ubuntu & AL2023](https://img.shields.io/badge/OS-Ubuntu%2024.04%20%7C%20AL2023-E95420?logo=linux&logoColor=white&style=flat-square&labelColor=161b22)](https://github.com/PrzemyslawSagalo/dev_stack)
  [![Ansible: 2.10+](https://img.shields.io/badge/Ansible-2.10%2B-EE0000?logo=ansible&logoColor=white&style=flat-square&labelColor=161b22)](https://docs.ansible.com/)
  [![Neovim: 0.12+](https://img.shields.io/badge/Neovim-0.12%2B-57A143?logo=neovim&logoColor=white&style=flat-square&labelColor=161b22)](https://neovim.io/)
  [![Python: 3.11 | 3.12 | 3.13](https://img.shields.io/badge/Python-3.11%20%7C%203.12%20%7C%203.13-3776AB?logo=python&logoColor=white&style=flat-square&labelColor=161b22)](https://www.python.org/)
  [![Docker: Containerized Tests](https://img.shields.io/badge/Docker-Containerized%20Tests-2496ED?logo=docker&logoColor=white&style=flat-square&labelColor=161b22)](https://www.docker.com/)
</div>

# Dev Stack

Automated, reproducible, and tested Linux development environment provisioning using Ansible.

Supports modern Linux distributions including **Ubuntu 24.04+** and **Amazon Linux 2023**.

---

## Quick Start

### 1. Fresh Machine Bootstrap (Zero Manual Setup)

On a clean Linux workstation or AWS EC2 instance:

```bash
bash -c "$(curl -fsSL https://raw.githubusercontent.com/PrzemyslawSagalo/dev_stack/main/bootstrap.sh)"
```

Alternatively, if you already cloned the repository:

```bash
chmod +x bootstrap.sh
./bootstrap.sh
```

### 2. Operational Shortcuts (Makefile)

The repository provides a [Makefile](Makefile) for managing common workflows. Run `make help` to view all available commands:

```bash
make help
```

### 3. Direct Ansible Execution

To run or re-apply the playbook directly:

```bash
ansible-playbook setup.yml
```

---

## What It Does & Why

| Area | What | Why |
| :--- | :--- | :--- |
| **Runtimes & Compilers**<br>[`roles/system`](roles/system) | Multi-version Python, C++, Java, Go, and Node.js. | Eliminates dependency conflicts by pre-compiling headers. |
| **Containers**<br>[`roles/system`](roles/system) | Docker CE and Docker Compose v2. | Enables rootless container execution for dev/prod parity. |
| **Cloud & Cluster CLI**<br>[`roles/system`](roles/system) | AWS CLI v2, GitHub CLI (`gh`), Helm, and OpenShift (`oc`). | Provides verified, cryptographically checked cloud toolchains. |
| **Terminal & Core CLI**<br>[`roles/system`](roles/system) | `tmux`, `ripgrep`, `fzf`, `fd`, `zoxide`, `bat`, `lazygit`, `tree-sitter`, `jq`, `yq`, `htop`, `try`, `direnv`, `uv` / `uvx`, `starship`, `agy`. | Accelerates navigation, Git workflows, and terminal productivity. |
| **Dotfiles & Shell**<br>[`roles/dotfiles`](roles/dotfiles) | `starship.toml`, `.bash_aliases`, `~/.config/bash/init.sh`, `.tmux.conf`, `~/.ssh/config`, `~/.gitconfig`, `~/.gitignore_global`, shared AI config (`~/.config/ai/`, [Visual Identity Preview](roles/dotfiles/files/ai/skills/brand-identity/PREVIEW.md)). | Ensures consistent shell behavior, prevents secret leaks, and enforces SkillSpector CI scans. |
| **Editor (IDE)**<br>[`roles/nvim`](roles/nvim) | Neovim v0.12+ with LSP, Treesitter, DAP, and Copilot. | Delivers a high-performance editing and AI pair programming setup. |

---

## Fast Terminal Navigation (`fzf`, `fd`, `zoxide`, `bat`)

Modern CLI navigation primitives are provisioned and configured out of the box with zero setup:

| Tool | Universal Command & Aliases | Purpose & Key Shortcuts |
| :--- | :--- | :--- |
| **`fzf`** | `fzf` | Interactive fuzzy finder. Shell keybindings enabled: `Ctrl+R` (fuzzy command history search), `Ctrl+T` (fuzzy file discovery with `bat` preview), `Alt+C` (fuzzy directory change). |
| **`fd`** | `fd`, `fdfind` | Ultra-fast, `.gitignore`-aware alternative to `find`. Powers `FZF_DEFAULT_COMMAND` and `FZF_CTRL_T_COMMAND`. |
| **`zoxide`** | `zoxide`, `z`, `zi` | Smarter `cd` command tracking frequent directories. Jump instantly with `z <folder>` or interactive fuzzy jump with `zi`. |
| **`bat`** | `bat`, `batcat` | Syntax-highlighting `cat` clone with line numbers and Git integration. Powers `fzf` file previews during `Ctrl+T` fuzzy search. |

---

## Remote Clipboard (OSC 52)

- **macOS (iTerm2)**: Enable **Settings -> General -> Selection -> "Applications in terminal may access clipboard"** (disabled by default). Note that macOS built-in `Terminal.app` does not support OSC 52. Security tip: use a separate iTerm2 profile with clipboard access disabled when connecting to untrusted servers.
- **Windows (PowerShell in Windows Terminal)**: Run PowerShell inside **Windows Terminal** (supports OSC 52 natively; legacy `conhost.exe` does not) and paste from the local clipboard with `Ctrl+Shift+V`.
- **Usage (`tmux` & `nvim` over SSH)**:
  - `tmux`: Releasing a mouse drag copies to your local clipboard via OSC 52 and keeps the selection highlighted until the next click (`Cmd+V` / `Ctrl+Shift+V` to paste locally).
  - `nvim`: `y`/`yy` sends to your local clipboard via OSC 52, while `p` pastes from Neovim's internal cache (write-only OSC 52 avoids SSH/tmux paste hangs); hold `Shift` while dragging to copy directly via `tmux`.

---

## Project Environment Management (`direnv`)

`direnv` automatically loads and unloads environment variables when navigating into and out of project directories, eliminating manual `source .env`, export scripts, or accidental credential leaks.

- **`.envrc` vs `.env`**: `.envrc` is a bash script (variables must use `export VAR=...` or `dotenv` to be exported), whereas `.env` uses plain `KEY=VALUE` lines.
- **Auto-loading `.env`**: `load_dotenv = true` is configured in `~/.config/direnv/direnv.toml`, so plain `.env` files also auto-load after `direnv allow`.
- **Neovim integration**: Run `:DirenvExport` inside Neovim to reload environment variables without restarting the editor.

### Security Model (`direnv allow`)

`direnv` checks authorization before loading any `.envrc` or `.env` file to prevent arbitrary code execution when cloning untrusted repositories:

- **First time entering a project directory**: `direnv` prompts that the `.envrc` or `.env` is blocked.
- **Authorize loading**: Run `direnv allow` to grant execution permissions.
- **Revoke authorization**: Run `direnv deny` / `direnv block` if needed.
- **File modifications**: Any subsequent edit requires re-authorization via `direnv allow`.

### Common `.envrc` Patterns

Create a `.envrc` file at your project root:

#### 1. Custom `.env` Files (e.g., `.env-dev`)
```bash
# Load a named dotenv file, or select one dynamically by environment
dotenv .env-dev
dotenv_if_exists ".env-${APP_ENV:-dev}"
```

#### 2. Per-Project AWS & Cloud Context
```bash
# Pin AWS profile and region for this repository
export AWS_PROFILE=prod-analytics
export AWS_DEFAULT_REGION=eu-west-1
```

#### 3. Kubernetes Context & Namespace
```bash
# Set dedicated kubeconfig or namespace
export KUBECONFIG="$PWD/.kube/config"
export KUBE_NAMESPACE=dev-backend
```

#### 4. Automatic Python Virtual Environment
```bash
# Automatically activate local virtual environment
layout python3
# Or load existing venv
source_env_if_exists .venv/bin/activate
```

#### 5. Model Context Protocol (MCP) & API Tokens
```bash
# Load API tokens for MCP servers (e.g., Jira / Confluence)
export JIRA_INSTANCE_URL="https://yourcompany.atlassian.net"
export JIRA_API_TOKEN="your-secure-token"
```

---

## Atlassian MCP Integration (Jira & Confluence)

`dev_stack` configures out-of-the-box Model Context Protocol (MCP) support for Atlassian Jira and Confluence in [`roles/dotfiles/files/ai/mcp-config.json`](roles/dotfiles/files/ai/mcp-config.json) (deployed to `~/.config/ai/mcp-config.json` and symlinked to `~/.copilot/mcp-config.json` and `~/.gemini/config/mcp_config.json`).

### Execution Engine (`uv` & `uvx`)

The integration uses Astral's [`uv`](https://github.com/astral-sh/uv) and `uvx` toolchain installed at `/usr/local/bin` to execute pinned `mcp-atlassian==0.24.4` ephemerally without manual global package management.

### Required Environment Variables

Set the following environment variables in your environment (e.g., in `~/.bashrc` or exported before starting Copilot CLI / Antigravity) to enable communication with your Jira and Confluence instances:

| Environment Variable | Description | Example |
| :--- | :--- | :--- |
| `JIRA_URL` | Base URL of your Jira instance | `https://your-domain.atlassian.net` |
| `JIRA_USERNAME` | Jira account username or email address | `user@example.com` |
| `JIRA_API_TOKEN` | Jira Cloud API token | `<api-token>` |
| `CONFLUENCE_URL` | Base URL of your Confluence instance | `https://your-domain.atlassian.net/wiki` |
| `CONFLUENCE_USERNAME` | Confluence account username or email address | `user@example.com` |
| `CONFLUENCE_API_TOKEN` | Confluence Cloud API token | `<api-token>` |

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
