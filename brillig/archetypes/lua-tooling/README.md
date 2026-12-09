# Archetype: `lua-tooling`

Starter template for Neovim/Lua tooling verified with `luacheck`, `stylua`, and `PlenaryBustedDirectory`.

## Module Boundaries

- `plugin.commands`: Neovim user commands and keymap bindings.
- `plugin.shell`: Buffer, window, and `vim.uv` side-effect wrappers.
- `plugin.core`: Pure state calculations and layout/range math.

## Verification Profile

See [`oracle.json`](oracle.json) and [`model.c4`](model.c4).
