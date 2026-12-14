---
name: python-type-safety
description: "Python type-system patterns for strict static checking: generics, bounded TypeVars, structural Protocols, discriminated Ok/Err results, type narrowing, type aliases (PEP 695 vs TypeAlias), Callable signatures, and mypy strict config. Use when designing type-safe Python APIs or adopting strict type checking."
---

# Python Type Safety

Use Python's type system to catch bugs statically and make contracts explicit. For Pyright-focused typing workflows and baseline diffing, see **python-type-hints**.

## Core Patterns

### 1. Annotate Public APIs & Narrow Unions

Use modern `X | None` union syntax (Python 3.10+; `Optional[X]` only for 3.9 without `from __future__ import annotations`):

```python
def process_user(user_id: str) -> UserData:
    user = find_user(user_id)  # -> User | None
    if user is None:
        raise UserNotFoundError(user_id)
    return UserData(name=user.name, email=user.email)

def filter_valid(items: list[Item | None]) -> list[Item]:
    return [item for item in items if item is not None]
```

### 2. Discriminated `Result` Union (Zero `type: ignore`)

Model success/failure as separate frozen dataclasses so `Ok(None)` works cleanly and narrowing requires no casts:

```python
from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")
E = TypeVar("E", bound=Exception)

@dataclass(frozen=True)
class Ok(Generic[T]):
    value: T

@dataclass(frozen=True)
class Err(Generic[E]):
    error: E

type Result[T, E] = Ok[T] | Err[E]  # Python 3.12+ (or TypeAlias on 3.10-3.11)
```

### 3. Generics, Bounded `TypeVar`, and Abstract Interfaces

```python
from abc import ABC, abstractmethod
from typing import Any, Generic, TypeVar
from pydantic import BaseModel

T, ID = TypeVar("T"), TypeVar("ID")
ModelT = TypeVar("ModelT", bound=BaseModel)

class Repository(ABC, Generic[T, ID]):
    @abstractmethod
    async def get(self, id: ID) -> T | None: ...
    @abstractmethod
    async def save(self, entity: T) -> T: ...

def validate_model(model_cls: type[ModelT], data: dict[str, Any]) -> ModelT:
    return model_cls.model_validate(data)
```

### 4. Structural Typing with `Protocol`

Define small behavioral interfaces without requiring inheritance. Use `@runtime_checkable` only when `isinstance()` is needed (note: runtime checks verify attribute/method presence, not signatures):

```python
from typing import Any, Protocol, Self, runtime_checkable

@runtime_checkable
class Serializable(Protocol):
    def to_dict(self) -> dict[str, Any]: ...
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self: ...

class Closeable(Protocol):
    def close(self) -> None: ...
```

### 5. Type Aliases & Callables

- **Python 3.12+** (PEP 695): `type Handler[T] = Callable[[Request], T]`
- **Python 3.10–3.11** (PEP 613): `UserId: TypeAlias = str`
- **Callbacks**: Prefer `collections.abc.Callable` / `Awaitable`; use a `Protocol` with `__call__` when keyword/default parameters matter:
  ```python
  class OnProgress(Protocol):
      def __call__(self, current: int, total: int, *, message: str = "") -> None: ...
  ```

## `mypy --strict` Configuration

`strict = true` already enables `warn_return_any`, `warn_unused_ignores`, `disallow_untyped_defs`, `disallow_incomplete_defs`, `no_implicit_optional`, etc.:

```toml
[tool.mypy]
python_version = "3.12"
strict = true

# Adopt incrementally on legacy repos via per-module overrides
[[tool.mypy.overrides]]
module = "myapp.legacy.*"
disallow_untyped_defs = false
```

## Rules

- Always parameterize generic containers (`list[str]`, `dict[str, Any]`, never bare `list`/`dict`).
- Prefer `object` + narrowing, generics, or `Protocol` over `Any`; restrict `Any` to genuinely dynamic boundaries.
- Enforce type checks in CI (`mypy --strict`, `pyright`, or `pyrefly`).
