"""The opt-in regex time limit aborts catastrophically backtracking matches (ReDoS).

The limit uses the ``regex`` engine's native ``timeout`` argument, so it only
applies with ``INVOICE2DATA_REGEX_ENGINE=regex``.
"""

import importlib
import time
from collections.abc import Generator
from types import ModuleType
from typing import Any

import pytest

from invoice2data import RegexTimeoutError
from invoice2data.extract import _regex


# Exponential backtracking: the overlapping alternatives try every split of
# the ``a`` run before the trailing ``!`` makes the match fail. (``regex``
# optimises the classic ``(.+)+`` away, but not this.) Unguarded this runs for
# a very long time.
REDOS_PATTERN = r"^(a|a)+\d$"
REDOS_TEXT = "a" * 30 + "!"
SHORT_TIMEOUT = 0.2


def _reload(
    monkeypatch: pytest.MonkeyPatch, engine: str, timeout: str | None
) -> ModuleType:
    monkeypatch.setenv("INVOICE2DATA_REGEX_ENGINE", engine)
    if timeout is None:
        monkeypatch.delenv("INVOICE2DATA_REGEX_TIMEOUT", raising=False)
    else:
        monkeypatch.setenv("INVOICE2DATA_REGEX_TIMEOUT", timeout)
    return importlib.reload(_regex)


@pytest.fixture
def restore_regex(monkeypatch: pytest.MonkeyPatch) -> Generator[None, None, None]:
    """Reload ``_regex`` from the real environment after the test."""
    yield
    monkeypatch.undo()
    importlib.reload(_regex)


@pytest.fixture
def guarded(monkeypatch: pytest.MonkeyPatch, restore_regex: None) -> ModuleType:
    """``_regex`` running on the ``regex`` engine with a short time limit."""
    module = _reload(monkeypatch, "regex", str(SHORT_TIMEOUT))
    assert module.ENGINE == "regex"
    return module


@pytest.mark.parametrize(
    "call",
    [
        lambda m: m.search(REDOS_PATTERN, REDOS_TEXT),
        lambda m: m.findall(REDOS_PATTERN, REDOS_TEXT),
        lambda m: m.finditer(REDOS_PATTERN, REDOS_TEXT),
        lambda m: m.sub(REDOS_PATTERN, "", REDOS_TEXT),
        lambda m: m.split(REDOS_PATTERN, REDOS_TEXT),
    ],
    ids=["search", "findall", "finditer", "sub", "split"],
)
def test_runaway_match_raises(guarded: ModuleType, call: Any) -> None:
    start = time.monotonic()
    with pytest.raises(RegexTimeoutError) as excinfo:
        call(guarded)

    assert time.monotonic() - start < SHORT_TIMEOUT + 2
    assert excinfo.value.pattern == REDOS_PATTERN
    assert excinfo.value.timeout == SHORT_TIMEOUT
    # Subclasses ValueError so the input-backend cascade skips the template.
    assert isinstance(excinfo.value, ValueError)


def test_normal_match_unaffected(guarded: ModuleType) -> None:
    match = guarded.search(r"Total\s+(\d+)", "Grand Total   42")

    assert match is not None
    assert match.group(1) == "42"
    assert [m.group() for m in guarded.finditer(r"\d", "a1b2")] == ["1", "2"]
    assert guarded.sub(r"\d", "#", "a1b2", count=1) == "a#b2"
    assert guarded.split(r",", "a,b,c", maxsplit=1) == ["a", "b,c"]


def test_timeout_is_off_by_default(
    monkeypatch: pytest.MonkeyPatch, restore_regex: None
) -> None:
    """The limit is opt-in: without the env var, no timeout is passed."""
    module = _reload(monkeypatch, "regex", None)

    assert module.TIMEOUT == 0.0
    assert module._timeout_kwargs() == {}


def test_re_engine_ignores_timeout_with_warning(
    monkeypatch: pytest.MonkeyPatch,
    restore_regex: None,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The stdlib ``re`` has no timeout support, so the setting is a no-op."""
    with caplog.at_level("WARNING"):
        module = _reload(monkeypatch, "re", "5")

    assert module.ENGINE == "re"
    assert module.TIMEOUT == 5.0
    assert module._timeout_kwargs() == {}
    assert "does not support timeouts" in caplog.text
    # The wrappers still work (no unexpected ``timeout=`` kwarg reaches ``re``).
    assert module.search(r"\d+", "abc123") is not None
    assert list(module.finditer(r"\d", "a1b2"))


@pytest.mark.parametrize(
    ("value", "expected"),
    [("2.5", 2.5), ("0", 0.0), ("-1", 0.0), ("garbage", 0.0)],
)
def test_timeout_env_var(
    monkeypatch: pytest.MonkeyPatch, restore_regex: None, value: str, expected: float
) -> None:
    assert expected == _reload(monkeypatch, "regex", value).TIMEOUT


def test_timed_out_keyword_is_treated_as_no_match(
    guarded: ModuleType, caplog: pytest.LogCaptureFixture
) -> None:
    from invoice2data.extract.invoice_template import _keyword_matches

    with caplog.at_level("WARNING"):
        assert _keyword_matches(REDOS_PATTERN, REDOS_TEXT) is False

    assert "treated as no match" in caplog.text


def _redos_template(tmp_path: Any) -> Any:
    from invoice2data.extract.loader import read_templates

    (tmp_path / "redos.yml").write_text(
        "issuer: ReDoS Co\n"
        "keywords:\n"
        "  - ReDoS Co\n"
        "fields:\n"
        f"  malicious_field: '{REDOS_PATTERN}'\n",
        encoding="utf-8",
    )
    return read_templates(str(tmp_path))


def test_timed_out_field_aborts_template_with_warning(
    guarded: ModuleType, tmp_path: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """A runaway field regex skips the template instead of hanging extraction."""
    from types import SimpleNamespace

    from invoice2data.api import _run_template

    [template] = _redos_template(tmp_path)
    reader = SimpleNamespace(__name__="fake_reader")

    with caplog.at_level("WARNING"):
        result = _run_template(template, REDOS_TEXT, "invoice.pdf", reader)

    assert result == {}
    assert "Template redos.yml aborted under fake_reader" in caplog.text
    assert "match time limit" in caplog.text


def test_aborted_template_is_reported_instead_of_no_template(
    guarded: ModuleType, tmp_path: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """A timed-out match must not be reported as "No template for X"."""
    from invoice2data import extract_data
    from invoice2data.input import text as text_reader

    templates = _redos_template(tmp_path)
    invoice = tmp_path / "invoice.txt"
    invoice.write_text(f"{REDOS_TEXT}\nReDoS Co\n", encoding="utf-8")

    with caplog.at_level("ERROR"):
        assert extract_data(str(invoice), templates, text_reader) == {}

    assert "Template redos.yml matched" in caplog.text
    assert "aborted by the regex time limit" in caplog.text
    assert "No template for" not in caplog.text


def test_aborted_template_raises_regex_timeout(
    guarded: ModuleType, tmp_path: Any
) -> None:
    """With raise_on_error, the timeout is raised rather than NoTemplateFoundError."""
    from invoice2data import extract_data
    from invoice2data.input import text as text_reader

    templates = _redos_template(tmp_path)
    invoice = tmp_path / "invoice.txt"
    invoice.write_text(f"{REDOS_TEXT}\nReDoS Co\n", encoding="utf-8")

    with pytest.raises(RegexTimeoutError) as excinfo:
        extract_data(str(invoice), templates, text_reader, raise_on_error=True)

    assert excinfo.value.template_name == "redos.yml"
