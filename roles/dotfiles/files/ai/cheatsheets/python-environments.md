# Python Environments & Package Tooling

Practical reference for deterministic Python environment isolation, version management, and dependency tooling (`uv`, `uvx`, `pyenv`, `poetry`, `pip`, `conda`).

## Fast Project & Tool Management (`uv` / `uvx`)

Manage Python versions, virtual environments, lockfiles, and ephemeral CLI tools with `uv`:

```bash
# Install and pin a Python version for the current project
uv python install 3.13
uv python pin 3.13

# Initialize or sync a project virtualenv (.venv) from pyproject.toml / uv.lock
uv venv
uv sync

# Add dependencies and execute commands inside the managed environment
uv add httpx pytest
uv run pytest

# Run an isolated CLI tool with a pinned version without installing it globally
uvx ruff==0.11.0 check .
```

## Python Version Management (`pyenv`)

Install and manage multiple isolated CPython versions without polluting system interpreters:

```bash
# Install a specific CPython version
pyenv install 3.13.2

# Pin the local project directory (.python-version)
pyenv local 3.13.2

# Verify the active interpreter and create a virtualenv
pyenv which python
python -m venv .venv
source .venv/bin/activate
```

## Dependency Management (`poetry`)

### Enforce In-Project Virtual Environments

Create `.venv` inside the repository root for predictable IDE and tool discovery:

```bash
poetry config virtualenvs.in-project true
```

### Environment Inspection

```bash
# Print the absolute path to the active virtualenv
poetry env info -p

# Display full environment diagnostics (Python version, platform, path)
poetry env info
```

## Package Resolvers (`pip` & `conda`)

```bash
# Inspect active hierarchical pip configuration (global, user, site)
pip config -v list

# Query active Conda channel resolution order
conda config --get channels
```
