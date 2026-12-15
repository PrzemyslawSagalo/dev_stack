# AI Coding Assistants (Commands, Skills, Agents & MCP)

Architectural primitives and execution models across modern AI coding CLIs (`copilot` and `agy`).

## 1. Commands

- **Definition:** Synchronous, user-driven slash triggers (e.g., `/explain`, `/test`, `/plan`).
- **Behavior:** Deterministic macro or prompt templates applied to explicit user-provided context rather than autonomous routing.

## 2. Skills (Function Calling & Modular Workflows)

- **Definition:** Passive tool contracts and lazy-loaded workflow instructions (`SKILL.md`) exposed to the model.
- **Behavior:** The model emits a structured tool request (JSON Schema); the host CLI (`copilot` or `agy`) executes the local operation (file I/O, search, shell command) and returns the output to context.

## 3. Agents

- **Definition:** Autonomous orchestrators executing iterative reasoning loops (Reason + Act) and delegating focused tasks to subagents.
- **Workflow:**
  1. Decomposes the objective and loads relevant standards or skills.
  2. Invokes tools and subagents autonomously.
  3. Evaluates command output, test results, and diagnostics.
  4. Iterates until verification gates pass.

## 4. MCP Servers (Model Context Protocol)

- **Definition:** Open standard unifying how AI clients connect to external data sources, APIs, and tools.
- **Architecture:**
  - **Client:** The AI CLI (GitHub `copilot` CLI, Google Antigravity `agy` CLI), configured from the shared `~/.config/ai/mcp-config.json` source of truth.
  - **Server:** Standalone local (`stdio` / `uvx`) process or remote Streamable HTTP endpoint exposing capabilities (e.g., `atlassian`, `nozbe`).
  - **Primitives:** Servers expose **Tools** (executable actions), **Resources** (read-only data such as schemas or logs), and **Prompts** (reusable workflow templates).
- **Engineering Value:** Decouples tool integrations from individual CLI harnesses so one MCP server works uniformly across `copilot` and `agy`.
