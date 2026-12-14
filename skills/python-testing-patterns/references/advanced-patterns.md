# Python Testing Patterns — Advanced Reference

## 1. Async Code (`pytest-asyncio`)

Configure `asyncio_mode = "auto"` in `pyproject.toml`, or explicitly decorate tests with `@pytest.mark.asyncio` and async fixtures with `@pytest_asyncio.fixture`:

```python
import asyncio
import pytest
import pytest_asyncio

@pytest_asyncio.fixture
async def async_client():
    client = await AsyncClient.connect()
    yield client
    await client.close()

@pytest.mark.asyncio
async def test_concurrent_fetches(async_client) -> None:
    results = await asyncio.gather(*(async_client.get(u) for u in ["u1", "u2"]))
    assert len(results) == 2
```

## 2. `monkeypatch` & `tmp_path`

- **`monkeypatch`**: Auto-reverts after each test. Use `monkeypatch.setenv("KEY", "val")`, `monkeypatch.delenv("KEY", raising=False)`, and `monkeypatch.setattr(obj, "attr", val)`.
- **`tmp_path`**: Built-in `pathlib.Path` fixture providing a unique isolated temp directory per test (`file = tmp_path / "data.txt"; file.write_text("hi")`).

## 3. Shared & Parametrized Fixtures (`conftest.py`)

```python
import pytest

@pytest.fixture(params=["sqlite", "postgresql"])
def db_backend(request: pytest.FixtureRequest) -> str:
    return str(request.param)
```

Use `autouse=True` sparingly (e.g., resetting global test state) so test dependencies stay explicit.

## 4. Property-Based Testing (`hypothesis`)

Assert mathematical/structural invariants rather than single examples:

```python
from collections import Counter
from hypothesis import given, strategies as st

@given(st.lists(st.integers()))
def test_sorted_invariants(lst: list[int]) -> None:
    out = sorted(lst)
    assert Counter(out) == Counter(lst)
    assert all(out[i] <= out[i + 1] for i in range(len(out) - 1))
```

## 5. Database Testing (SQLAlchemy 2.0)

Use isolated per-test transactions or in-memory/ephemeral test databases:

```python
from collections.abc import Iterator
import pytest
from sqlalchemy import String, create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(100), unique=True)

@pytest.fixture
def db_session() -> Iterator[Session]:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session

def test_unique_email_constraint(db_session: Session) -> None:
    db_session.add(User(email="a@example.com"))
    db_session.commit()
    db_session.add(User(email="a@example.com"))
    with pytest.raises(IntegrityError):
        db_session.commit()
```

## 6. `pyproject.toml` & CI Config

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = ["-v", "--strict-markers", "--tb=short"]
markers = ["slow: slow tests", "integration: integration tests"]

[tool.coverage.run]
source = ["myapp"]
omit = ["*/tests/*", "*/migrations/*"]

[tool.coverage.report]
exclude_lines = ["pragma: no cover", "if TYPE_CHECKING:", "raise NotImplementedError"]
```

```yaml
# .github/workflows/test.yml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix: { python-version: ["3.11", "3.12", "3.13"] }
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "${{ matrix.python-version }}" }
      - run: pip install -e ".[dev]" && pytest --cov=myapp --cov-report=xml
```
