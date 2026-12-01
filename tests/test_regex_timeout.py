"""The _regex wrappers abort catastrophically backtracking matches (ReDoS)."""

import importlib
import signal
import threading
import time
from collections.abc import Generator
from typing import Any

import pytest

from invoice2data import RegexTimeoutError
from invoice2data.extract import _regex


pytestmark = pytest.mark.skipif(
    not hasattr(signal, "setitimer"), reason="time limit needs POSIX SIGALRM"
)

# Exponential backtracking: every split of the ``a`` run is tried before the
# trailing ``!`` makes the match fail. Unguarded this runs for hours.
REDOS_PATTERN = r"^(.+)+\d$"
REDOS_TEXT = "a" * 40 + "!"


@pytest.fixture
def short_timeout(monkeypatch: pytest.MonkeyPatch) -> Generator[float, None, None]:
    monkeypatch.setattr(_regex, "TIMEOUT", 0.2)
    yield 0.2
    # Never leave a timer armed for the rest of the suite.
    signal.setitimer(signal.ITIMER_REAL, 0)


@pytest.mark.parametrize(
    "call",
    [
        lambda: _regex.search(REDOS_PATTERN, REDOS_TEXT),
        lambda: _regex.findall(REDOS_PATTERN, REDOS_TEXT),
        lambda: _regex.finditer(REDOS_PATTERN, REDOS_TEXT),
        lambda: _regex.sub(REDOS_PATTERN, "", REDOS_TEXT),
        lambda: _regex.split(REDOS_PATTERN, REDOS_TEXT),
    ],
    ids=["search", "findall", "finditer", "sub", "split"],
)
def test_runaway_match_raises(short_timeout: float, call: Any) -> None:
    start = time.monotonic()
    with pytest.raises(RegexTimeoutError) as excinfo:
        call()

    assert time.monotonic() - start < short_timeout + 2
    assert excinfo.value.pattern == REDOS_PATTERN
    assert excinfo.value.timeout == short_timeout
    # Subclasses ValueError so the input-backend cascade skips the template.
    assert isinstance(excinfo.value, ValueError)


def test_normal_match_unaffected_and_state_restored(short_timeout: float) -> None:
    handler_before = signal.getsignal(signal.SIGALRM)

    match = _regex.search(r"Total\s+(\d+)", "Grand Total   42")

    assert match is not None
    assert match.group(1) == "42"
    assert signal.getitimer(signal.ITIMER_REAL)[0] == 0
    assert signal.getsignal(signal.SIGALRM) is handler_before


def test_state_restored_after_timeout(short_timeout: float) -> None:
    handler_before = signal.getsignal(signal.SIGALRM)

    with pytest.raises(RegexTimeoutError):
        _regex.search(REDOS_PATTERN, REDOS_TEXT)

    assert signal.getitimer(signal.ITIMER_REAL)[0] == 0
    assert signal.getsignal(signal.SIGALRM) is handler_before


def test_host_timer_is_not_clobbered(short_timeout: float) -> None:
    """An application's own pending alarm keeps its handler and deadline."""
    fired: list[int] = []
    previous = signal.signal(signal.SIGALRM, lambda signum, frame: fired.append(1))
    try:
        signal.setitimer(signal.ITIMER_REAL, 30)

        assert _regex.search(r"\d+", "abc123") is not None

        assert signal.getitimer(signal.ITIMER_REAL)[0] > 25
        assert signal.getsignal(signal.SIGALRM) is not _regex._on_alarm
        assert fired == []
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def test_zero_disables_the_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_regex, "TIMEOUT", 0.0)
    calls: list[str] = []
    monkeypatch.setattr(
        _regex.signal, "setitimer", lambda *a: calls.append("armed") or (0.0, 0.0)
    )

    assert _regex.search(r"\d+", "abc123") is not None
    assert calls == []


def test_worker_thread_runs_unguarded(short_timeout: float) -> None:
    """Signal handlers are main-thread only; other threads must not error."""
    results: list[object] = []
    worker = threading.Thread(
        target=lambda: results.append(_regex.search(r"\d+", "abc123"))
    )
    worker.start()
    worker.join()

    assert results and results[0] is not None


@pytest.mark.parametrize(
    ("value", "expected"),
    [("2.5", 2.5), ("0", 0.0), ("-1", 0.0), ("garbage", 10.0)],
)
def test_timeout_env_var(
    monkeypatch: pytest.MonkeyPatch, value: str, expected: float
) -> None:
    monkeypatch.setenv("INVOICE2DATA_REGEX_TIMEOUT", value)
    try:
        assert importlib.reload(_regex).TIMEOUT == expected
    finally:
        monkeypatch.delenv("INVOICE2DATA_REGEX_TIMEOUT")
        importlib.reload(_regex)


def test_regex_engine_is_also_interrupted(monkeypatch: pytest.MonkeyPatch) -> None:
    pytest.importorskip("regex")
    monkeypatch.setenv("INVOICE2DATA_REGEX_ENGINE", "regex")
    try:
        reloaded = importlib.reload(_regex)
        monkeypatch.setattr(reloaded, "TIMEOUT", 0.2)
        # ``regex`` optimises ``(.+)+`` away, but not overlapping alternatives.
        with pytest.raises(RegexTimeoutError):
            reloaded.search(r"^(a|a)+\d$", "a" * 30 + "!")
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        monkeypatch.delenv("INVOICE2DATA_REGEX_ENGINE")
        importlib.reload(_regex)


def test_timed_out_keyword_is_treated_as_no_match(
    short_timeout: float, caplog: pytest.LogCaptureFixture
) -> None:
    from invoice2data.extract.invoice_template import _keyword_matches

    with caplog.at_level("WARNING"):
        assert _keyword_matches(REDOS_PATTERN, REDOS_TEXT) is False

    assert "treated as no match" in caplog.text


def test_timed_out_field_aborts_template_with_warning(
    short_timeout: float, tmp_path: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """A runaway field regex skips the template instead of hanging extraction."""
    from types import SimpleNamespace

    from invoice2data.api import _run_template
    from invoice2data.extract.loader import read_templates

    (tmp_path / "redos.yml").write_text(
        "issuer: ReDoS Co\n"
        "keywords:\n"
        "  - ReDoS Co\n"
        "fields:\n"
        f"  malicious_field: '{REDOS_PATTERN}'\n",
        encoding="utf-8",
    )
    [template] = read_templates(str(tmp_path))
    reader = SimpleNamespace(__name__="fake_reader")

    with caplog.at_level("WARNING"):
        result = _run_template(template, REDOS_TEXT, "invoice.pdf", reader)

    assert result == {}
    assert "Template redos.yml aborted under fake_reader" in caplog.text
    assert "match time limit" in caplog.text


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


def test_aborted_template_is_reported_instead_of_no_template(
    short_timeout: float, tmp_path: Any, caplog: pytest.LogCaptureFixture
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
    short_timeout: float, tmp_path: Any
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
