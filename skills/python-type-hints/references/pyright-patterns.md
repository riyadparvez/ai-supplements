# Pyright Patterns

Reference for non-trivial Python typing cases.

## Generics & Decorators

Preserve input-output types with `TypeVar` (or PEP 695 `def first[T](...)` on Python 3.12+ if matching repo style), and preserve callable signatures with `ParamSpec` (use `Concatenate` only when adding/removing leading parameters):

```python
from collections.abc import Callable, Iterable
from functools import wraps
from typing import ParamSpec, TypeVar

T, R = TypeVar("T"), TypeVar("R")
P = ParamSpec("P")

def first(items: Iterable[T]) -> T:
    return next(iter(items))

def traced(func: Callable[P, R]) -> Callable[P, R]:
    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        return func(*args, **kwargs)
    return wrapper
```

## Protocols & `TypedDict`

Keep `Protocol`s minimal—include only methods consumers call. Use `TypedDict` (with `NotRequired` on 3.11+ / `typing_extensions`) for stable runtime dicts, distinguishing missing keys from `None` values:

```python
from typing import NotRequired, Protocol, TypedDict

class SupportsClose(Protocol):
    def close(self) -> None: ...

class UserPayload(TypedDict):
    id: int
    name: str
    nickname: NotRequired[str]
```

## Overloads, Narrowing & Casts

- **`@overload`**: Use when return type depends predictably on literal args or distinct input types, backed by one runtime implementation. Don't mask unrelated behaviors.
- **Narrowing `object`**: Prefer `object` + runtime checks over `Any` (remember `isinstance(True, int)` is `True`—exclude `bool` when checking `int`).
- **`cast()`**: Use only at boundaries where runtime logic or an external contract already guarantees the type and Pyright cannot infer it. Never chain casts or silence real mismatches.

## Async, Generators & Context Managers

- `async def` returns the **awaited** type `T`, not `Coroutine[..., T]`. Use `Awaitable[T]` / `Coroutine[...]` for values holding awaitables.
- Sync generators: `Iterator[T]` (yield-only) or `Generator[YieldT, SendT, ReturnT]`.
- Async generators: `AsyncIterator[T]` or `AsyncGenerator[YieldT, SendT]`.
- Context managers: `AbstractContextManager[T]` / `ContextManager[T]` (and async equivalents) for values; functions decorated with `@contextmanager` return `Iterator[T]`.

## Class Attributes & Runtime Consumers

- Use `ClassVar[T]` for shared class state (never annotate mutable class attributes as instance fields), `Final[T]` for non-reassignable bindings, and `Self` for fluent/subclass-preserving methods.
- Check whether ORMs, Pydantic, FastAPI, or DI inspect annotations at runtime before moving imports under `TYPE_CHECKING`.

## Third-Party Libraries & Suppressions

Library typing priority: (1) bundled `py.typed`, (2) official stubs, (3) `types-*` packages, (4) narrow local `Protocol`/adapter, (5) minimal local stub covering only used surface (based on installed version), (6) narrow boundary `cast`.

When suppression is unavoidable: use rule-specific `# pyright: ignore[ruleName]` on the smallest expression with a brief reason—never disable rules project-wide for one dependency.
