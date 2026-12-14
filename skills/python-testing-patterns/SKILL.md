---
name: python-testing-patterns
description: "Write maintainable, isolated Python tests with pytest: fixtures, parameterization, mocking, exception/retry/time testing, markers, and coverage. Use when authoring Python tests or designing test suites."
---

# Python Testing Patterns

Write fast, isolated, behavior-focused Python tests with `pytest`. For async, `monkeypatch`, `tmp_path`, `conftest.py`, Hypothesis, SQLAlchemy, and CI config, see [references/advanced-patterns.md](references/advanced-patterns.md).

## Core Principles

- **AAA structure**: Arrange → Act → Assert; keep one clear behavior per test.
- **Test behavior, not internals**: Drive the public interface, assert observable outputs/errors/side effects, and cover failure/edge paths—not just happy paths.
- **Strict isolation**: Zero shared mutable state between tests; each test cleans up after itself.
- **Descriptive naming**: `test_<unit>_<scenario>_<expected_outcome>` (e.g., `test_create_user_with_duplicate_email_raises_conflict`).

## Core Patterns

### 1. Fixtures & Scopes

Use `yield` fixtures for setup/teardown; narrow scope (`function` default) unless setup is expensive and read-only (`module`/`session`):

```python
from collections.abc import Iterator
import pytest

@pytest.fixture
def db() -> Iterator[Database]:
    conn = Database("sqlite:///:memory:")
    conn.connect()
    yield conn
    conn.disconnect()
```

### 2. Parameterization

Use `@pytest.mark.parametrize` and `pytest.param(..., id=...)` for readable case tables:

```python
@pytest.mark.parametrize("email,expected", [
    pytest.param("user@example.com", True, id="valid"),
    pytest.param("invalid.email", False, id="missing-at"),
    pytest.param("", False, id="empty"),
])
def test_email_validation(email: str, expected: bool) -> None:
    assert is_valid_email(email) is expected
```

### 3. Exceptions

Match both exception type and meaningful message/state:

```python
with pytest.raises(ValueError, match="Cannot divide by zero") as exc_info:
    divide(5, 0)
assert exc_info.value.args
```

### 4. Mocking & Retries

Patch where the symbol is **looked up** (not where it is defined); prefer fakes/real objects over deep mocks, and use `side_effect` lists for retry/error sequences:

```python
from unittest.mock import Mock, patch

def test_retries_transient_error_then_succeeds() -> None:
    client = Mock()
    client.request.side_effect = [ConnectionError(), ConnectionError(), {"status": "ok"}]
    assert ServiceWithRetry(client, max_retries=3).fetch() == {"status": "ok"}
    assert client.request.call_count == 3

def test_does_not_retry_permanent_error() -> None:
    client = Mock()
    client.request.side_effect = ValueError("bad input")
    with pytest.raises(ValueError):
        ServiceWithRetry(client, max_retries=3).fetch()
    assert client.request.call_count == 1
```

### 5. Deterministic Time (`freezegun`)

```python
from datetime import datetime, timezone
from freezegun import freeze_time

def test_token_expiry_across_time() -> None:
    with freeze_time("2026-01-15 10:00:00", tz_offset=0) as frozen:
        token = create_token(expires_in_seconds=3600)
        assert not token.is_expired()
        frozen.move_to("2026-01-15 11:00:01")
        assert token.is_expired()
```

## Organization, Markers & Coverage

Layout: `tests/conftest.py`, `tests/unit/`, `tests/integration/`, `tests/e2e/`.

- **Markers**: Register custom markers (`slow`, `integration`) in `pyproject.toml` with `--strict-markers`; use `@pytest.mark.skip`, `@pytest.mark.skipif`, `@pytest.mark.xfail`. Filter with `pytest -m "not slow"`.
- **Coverage**:
  ```bash
  pytest --cov=myapp --cov-report=term-missing --cov-fail-under=80 tests/
  ```
  Treat coverage as a gap finder, not a vanity metric.
