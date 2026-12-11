# AGENTS.md — dev_stack Project Instructions

## Project Documentation & Standards

Before writing or changing any code — even for quick, direct requests that don't go through a `/maister:*` workflow — ground yourself in the project's documentation:

1. Read @.maister/docs/INDEX.md to see what's documented. It is the map to everything the team maintains — coding standards by domain, project vision/tech-stack/architecture, and any other project knowledge (business domain, glossaries, decisions, etc.).
2. Then open and read the specific files it points to that are relevant to your task — standards AND any project/domain docs. The index alone is not enough.
3. Follow the standards as you work (they represent team decisions; if one conflicts with the task, ask the user) and use the project docs as context.
4. Never edit INDEX.md: it is maintained by maister. Change the source document instead, and say which documents you changed.

### Standards Evolution

When the work shows something the next change should know — a convention, a pitfall met, an important fact about the code — that no standard or project document holds yet, suggest it in one line: the rule, why it matters, where it applies. Prefer nothing over restating an existing standard or something true only for this change; a decision or a fact about the system belongs in a project document under `.maister/docs/project/`. When the user agrees, run `/maister:standards-update` with it — it asks where to put it, so do not ask again first.

## Maister Workflows

This project uses the maister plugin for structured development workflows. When any `/maister:*` command is invoked, execute it via the Skill tool immediately — do not skip workflows for "straightforward" tasks. The user chose the workflow intentionally; complexity assessment is the workflow's job.

## Testing Architecture

| Directory / Target | Test Tier | Framework | Discovery / Execution Command | Environment & Prerequisites | Mocking Policy |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `tests/unit` | **Unit Tests** | **Bats-core** (`bats-core`, `bats-support`, `bats-assert`, `bats-file`) | `bats --print-output-on-failure tests/unit` | Fast, hermetic, zero system bootstrap | Mock external dependencies; test pure input/output logic |
| `tests/smoke` | **Smoke Tests** | **Bats-core** (`bats-core`, `bats-support`, `bats-assert`, `bats-file`) | `bats --print-output-on-failure tests/smoke` | Post-bootstrap (`./bootstrap.sh` required) | Live environment verification (binaries, packages, symlinks) |
| `tests/e2e/cli` | **CLI End-to-End Tests** | **Bats-core** (`bats-core`, `bats-support`, `bats-assert`, `bats-file`) | `bats --print-output-on-failure tests/e2e/cli` | Post-bootstrap live CLI/shell environment | Behavioral validation of CLI tools and workflows (zero mocks) |
| `tests/e2e/nvim` | **Neovim End-to-End Tests** | **Plenary Busted** (`plenary.nvim.busted`) | `nvim --headless -c "PlenaryBustedDirectory tests/e2e/nvim {init = vim.fn.stdpath(\"config\") .. \"/init.lua\", sequential = true}"` | Post-bootstrap live Neovim runtime | **Zero mocks:** Real plugins loaded and executed via live Neovim APIs |

### Testing Rules

- **Strict Tier Separation:** Never mix unit, smoke, CLI E2E, or Neovim E2E tests across tier directories.
- **Bats Suites (`tests/unit`, `tests/smoke`, `tests/e2e/cli`):** Always load `bats-support`, `bats-assert`, and `bats-file` via `bats_load_library` and use `$BATS_TEST_TMPDIR` for temporary paths. Exclusively use official library assertions (`assert_success`, `assert_failure`, `assert_output`, `assert_file_exists`, `assert_file_not_empty`, `assert_dir_exists`, `assert_dir_not_exists`, `assert_file_permission`, `assert_symlink_to`); never write custom `assert_*` wrappers or raw `[ "$status" ... ]`, `[[ "$output" ... ]]`, or `readlink -f` checks.
- **Neovim E2E (`tests/e2e/nvim`):** Test against real installed plugins (`vim-bbye`, `copilot.vim`, `nvim-dap`, `nvim-dap-ui`, etc.) using standard Busted assertions (`assert.are.same`, `assert.are.equal`, `assert.is_true`, `assert.is_not_nil`); for keymaps bound directly to plugin or module functions (DAP, Telescope, LSP), assert direct function identity (`assert.are.equal(target_fn, map_info.callback)`).
- **No Legacy Cleanup Tests:** Never write unit, smoke, or E2E tests for legacy migration or orphan cleanup tasks in `roles/cleanup`.

## Pre-Commit Quality Gate

- **Zero-Warning Gate:** Run `pre-commit run --all-files` and ensure zero errors or warnings before pushing:
  - `ansible-lint`: Ansible playbooks, roles, tasks, and syntax.
  - `StyLua`: Lua formatting across Neovim configs and E2E test specs.
  - `Luacheck`: Static Lua analysis (`std +busted` for Busted test files).
  - `shellcheck`: Shell script linting and safety checks.
  - `shfmt`: Shell script formatting (`-i 4 -ci`).

## Git & Pull Request Policy

- **Atomic PRs:** Maintain exactly 1 atomic commit per pull request; update ongoing PR branches with `git commit --amend`.
- **Push Policy:** Update feature branches using `--force-with-lease` with `git push`.
- **Zero Autonomous Merging:** Never merge pull requests autonomously; always require explicit human authorization.

## Ansible & Cryptographic Integrity

- **Native Modules Over Custom Shells:** Strictly use native Ansible modules (`ansible.builtin.*`, `community.general.*`) and native task attributes (`retries`, `delay`, `until`, `cache_valid_time`, `deb822_repository`, `rpm_key`, `checksum`) instead of ad-hoc `command`, `shell`, or curl-to-sh pipelines.
- **Strict Cryptographic Integrity:** Never bypass GPG signature or cryptographic checksum verification (`disable_gpg_check: true` and `VERIFY_CHECKSUM: "false"` are strictly forbidden); install tools via official GPG-signed package repositories or verified binary releases with pinned cryptographic checksums.
- **Centralized Legacy Cleanup (`roles/cleanup`):** Keep `roles/system`, `roles/dotfiles`, and `roles/nvim` strictly declarative for the target state. Place all legacy migration and orphan removal tasks exclusively in `roles/cleanup/tasks/main.yml` (executed first in `setup.yml` with `tags: cleanup`), with `failed_when: false` on every task so cleanup errors never halt provisioning.
