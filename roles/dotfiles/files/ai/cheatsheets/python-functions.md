# Python Functions, Arguments & Access Conventions

In CPython, parameter-passing conventions directly affect memory allocation, call overhead, and API stability.

## Positional-Only Arguments (`/`)

Arguments before `/` map directly to the function's internal variable array by index:

```python
def process(data, config, /):  # '/' enforces positional-only arguments
    pass

process(raw_data, current_config)
```

- **Performance:** Fastest call path in CPython; skips keyword name parsing and hash lookups.
- **Zero Dictionary Allocation:** Values are placed directly into a C-level `PyObject*` array.
- **Use Cases:** Algorithms, data structures, mathematical helpers, and internal APIs where parameter names are not part of the public contract.

## Keyword-Only Arguments (`*`)

Arguments after `*` must be passed by name, decoupling callers from parameter order:

```python
def create_user(*, user_id: int, email: str):  # '*' enforces keyword-only arguments
    pass

create_user(email="dev@example.com", user_id=42)
```

- **Call Overhead:** CPython hashes keyword names and binds them by key on each call.
- **Refactoring Safety:** Reordering parameters or adding optional fields preserves backward compatibility.
- **Use Cases:** Domain services, constructors, public APIs, and configuration functions where explicitness prevents positional mistakes.

## Naming Conventions & Access Specifiers

| Access Specifier | Python Convention | Behavior |
| :--- | :--- | :--- |
| **Public** | `foo` | Accessible as part of the public interface. |
| **Protected** | `_foo` | Internal convention; still directly accessible. |
| **Private** | `__foo` | Name-mangled to `_ClassName__foo` to prevent accidental subclass overrides. |

When a parent and child class both define `__private_var`, Python stores `_Parent__private_var` and `_Child__private_var` separately so subclass attributes do not clobber parent state.

## Debugging & REPL Inspection (Pandas Display Options)

Disable row, column, and width truncation when inspecting large DataFrames in interactive debuggers or REPLs:

```python
import pandas as pd

pd.set_option("display.max_rows", 999999)
pd.set_option("display.max_columns", 999999)
pd.set_option("display.max_colwidth", 999999)
```
