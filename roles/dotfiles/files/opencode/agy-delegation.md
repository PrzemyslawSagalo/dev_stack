# Automatic Antigravity (`agy`) Delegation

In this `agy-copilot` profile, `/usr/local/bin/agy -p` and `/usr/local/bin/agy models` are permitted.

## When to Delegate Automatically
Without requiring the user to type `/agy`, automatically delegate to `/usr/local/bin/agy -p` when a task involves:
- Complex multi-file refactoring, deep root-cause debugging, or architecture design.
- Any user request targeting Antigravity (`agy`) or a specific Antigravity model.

Keep simple single-file edits, quick lookups, and routine shell or Git checks local in OpenCode.

## Model Selection
- Pass `--model <id>` after `-p` when a model is specified or clearly beneficial; omit `--model` to use the default `agy` model.
- Run `/usr/local/bin/agy models` to discover available model IDs (for example, `gemini-4-neon-high`, `claude-sonnet-5-5-medium`, `claude-opus-5-5-high`).

## Safe Invocation Rules
- Always keep `-p` as the first argument (`agy -p ...`) so the shell permission rule matches.
- Pass the prompt verbatim using a single-quoted heredoc (choosing a delimiter not present in the prompt) without shell expansion:
  ```bash
  /usr/local/bin/agy -p "$(cat <<'AGY_PROMPT'
  <literal prompt>
  AGY_PROMPT
  )" --model <id> --output-format text
  ```
- NEVER pass `--dangerously-skip-permissions`.
