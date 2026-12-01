"""Internal regex helpers with a compile-once cache.

All regex matching in :mod:`invoice2data.extract` goes through these thin
wrappers so each pattern is compiled only once (via an LRU cache) instead of on
every call. The engine is selected once at import time: the stdlib :mod:`re` by
default, or the API-compatible third-party ``regex`` package when
``INVOICE2DATA_REGEX_ENGINE=regex`` is set in the environment.

Each match runs under a time limit (``INVOICE2DATA_REGEX_TIMEOUT`` seconds,
default 10, 0 disables) and raises
:class:`~invoice2data.exceptions.RegexTimeoutError` when exceeded, so a
catastrophically backtracking template pattern can't hang extraction. The
limit uses ``SIGALRM`` and so applies on POSIX in the main thread only;
elsewhere matches run unguarded.
"""

import os
import re
import signal
import threading
from collections.abc import Callable
from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache
from typing import Any
from typing import TypeVar
from typing import cast

from invoice2data.exceptions import RegexTimeoutError


_T = TypeVar("_T")

_engine: Any = re
if os.environ.get("INVOICE2DATA_REGEX_ENGINE", "re").lower() == "regex":
    try:
        import regex  # type: ignore[import-untyped]

        _engine = regex
    except ImportError:  # pragma: no cover
        pass

#: Name of the active regex engine ("re" or "regex").
ENGINE: str = _engine.__name__

#: The active engine's ``PatternError``/``error`` type, re-exported so callers
#: can ``except _regex.error`` without caring which engine is active. Both
#: engines expose the same attribute name.
error = _engine.error


def _read_timeout() -> float:
    try:
        return max(0.0, float(os.environ.get("INVOICE2DATA_REGEX_TIMEOUT", "10")))
    except ValueError:
        return 10.0


#: Per-call match time limit in seconds, from ``INVOICE2DATA_REGEX_TIMEOUT``
#: (default 10; 0 disables). Guards against catastrophic backtracking (ReDoS)
#: in template-supplied patterns without changing the regex engine.
TIMEOUT: float = _read_timeout()


class _Expired(BaseException):
    """Raised by the SIGALRM handler.

    A BaseException so no ``except Exception`` between here and the guard
    swallows it.
    """


def _on_alarm(signum: int, frame: Any) -> None:
    raise _Expired


def _can_use_alarm() -> bool:
    """Whether a SIGALRM timer can be armed safely for the current call.

    Requires POSIX ``setitimer`` (not Windows), the main thread (only it can
    install signal handlers), and no timer already pending -- the host
    application's own ``alarm``/``setitimer`` is never clobbered, and nested
    guarded calls fall through to the outer one.
    """
    return (
        TIMEOUT > 0
        and hasattr(signal, "setitimer")
        and threading.current_thread() is threading.main_thread()
        and signal.getitimer(signal.ITIMER_REAL)[0] == 0
    )


@contextmanager
def _time_limit(pattern: str) -> Iterator[None]:
    """Abort the enclosed match with :class:`RegexTimeoutError` after ``TIMEOUT``.

    CPython's ``re`` (and ``regex``) check for pending signals while
    backtracking, so the handler interrupts a runaway match. Where a timer
    can't be armed (see :func:`_can_use_alarm`) the call runs unguarded.
    """
    if not _can_use_alarm():
        yield
        return
    previous = signal.signal(signal.SIGALRM, _on_alarm)
    try:
        signal.setitimer(signal.ITIMER_REAL, TIMEOUT)
        try:
            yield
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
    except _Expired:
        raise RegexTimeoutError(pattern, TIMEOUT) from None
    finally:
        # ``None`` means the old handler wasn't installed from Python.
        signal.signal(signal.SIGALRM, signal.SIG_DFL if previous is None else previous)


def _guarded(pattern: str, call: Callable[[], _T]) -> _T:
    with _time_limit(pattern):
        return call()


@lru_cache(maxsize=4096)
def compile(pattern: str, flags: int = 0) -> "re.Pattern[str]":
    """Compile a regex pattern, caching the result.

    Args:
        pattern (str): The regular expression pattern.
        flags (int): Regex flags passed to the engine. Defaults to 0.

    Returns:
        re.Pattern[str]: The compiled pattern object. The active engine
            (`re` or the API-compatible `regex`) is treated as `re` for typing.
    """
    return cast("re.Pattern[str]", _engine.compile(pattern, flags))


def search(pattern: str, string: str, flags: int = 0) -> "re.Match[str] | None":
    """Search ``string`` for the first match of ``pattern``.

    Args:
        pattern (str): The regular expression pattern.
        string (str): The text to search.
        flags (int): Regex flags. Defaults to 0.

    Returns:
        re.Match[str] | None: A match object, or None if there is no match.
    """
    return _guarded(pattern, lambda: compile(pattern, flags).search(string))


def findall(pattern: str, string: str, flags: int = 0) -> Any:
    """Return all non-overlapping matches of ``pattern`` in ``string``.

    Args:
        pattern (str): The regular expression pattern.
        string (str): The text to search.
        flags (int): Regex flags. Defaults to 0.

    Returns:
        Any: A list of matches (strings or tuples of groups).
    """
    return _guarded(pattern, lambda: compile(pattern, flags).findall(string))


def finditer(pattern: str, string: str, flags: int = 0) -> Any:
    """Iterate over all non-overlapping match objects of ``pattern`` in ``string``.

    Args:
        pattern (str): The regular expression pattern.
        string (str): The text to search.
        flags (int): Regex flags. Defaults to 0.

    Returns:
        Any: An iterator over ``re.Match`` objects (or the active engine's
            equivalent). Matches are collected eagerly so the time limit
            covers the whole scan.
    """
    # Matching is lazy, so drain the iterator inside the time limit.
    matches = _guarded(pattern, lambda: list(compile(pattern, flags).finditer(string)))
    return iter(matches)


def split(pattern: str, string: str, maxsplit: int = 0, flags: int = 0) -> Any:
    """Split ``string`` by occurrences of ``pattern``.

    Args:
        pattern (str): The regular expression pattern.
        string (str): The text to split.
        maxsplit (int): Maximum number of splits. Defaults to 0 (no limit).
        flags (int): Regex flags. Defaults to 0.

    Returns:
        Any: A list of substrings.
    """
    return _guarded(pattern, lambda: compile(pattern, flags).split(string, maxsplit))


def sub(pattern: str, repl: str, string: str, count: int = 0, flags: int = 0) -> str:
    """Replace occurrences of ``pattern`` in ``string`` with ``repl``.

    Args:
        pattern (str): The regular expression pattern.
        repl (str): The replacement string.
        string (str): The text to operate on.
        count (int): Maximum number of replacements. Defaults to 0 (all).
        flags (int): Regex flags. Defaults to 0.

    Returns:
        str: The string with replacements applied.
    """
    return _guarded(pattern, lambda: compile(pattern, flags).sub(repl, string, count))
