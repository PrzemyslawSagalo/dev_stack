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

## Documentation (Man Pages)

Detailed reference documentation is installed as system man pages during provisioning:

| Page | Command | Covers |
| :--- | :--- | :--- |
| `dev-stack(7)` | `man dev-stack` | Tools, shell aliases/functions, tmux/OSC 52, direnv, MCP servers (Atlassian, Nozbe), and config files |
| `dev-stack-nvim(7)` | `man dev-stack-nvim` | Neovim keymaps, plugins, DAP, and options |

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
