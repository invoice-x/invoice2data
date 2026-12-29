"""Internal regex helpers with a compile-once cache.

All regex matching in :mod:`invoice2data.extract` goes through these thin
wrappers so each pattern is compiled only once (via an LRU cache) instead of on
every call. The engine is selected once at import time: the stdlib :mod:`re` by
default, or the API-compatible third-party ``regex`` package when
``INVOICE2DATA_REGEX_ENGINE=regex`` is set in the environment.

An opt-in time limit can be applied to each match by setting
``INVOICE2DATA_REGEX_TIMEOUT`` to a positive number of seconds (it is off by
default; unset, 0 or an invalid value disables it). It relies on the ``regex``
engine's native ``timeout`` argument, so it only takes effect together with
``INVOICE2DATA_REGEX_ENGINE=regex``; the stdlib :mod:`re` has no equivalent and
ignores it (with a warning). A match that exceeds the limit raises
:class:`~invoice2data.exceptions.RegexTimeoutError`, so a catastrophically
backtracking template pattern can't hang extraction.
"""

import os
import re
from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache
from logging import getLogger
from typing import Any
from typing import cast

from invoice2data.exceptions import RegexTimeoutError


logger = getLogger(__name__)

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
        return max(0.0, float(os.environ.get("INVOICE2DATA_REGEX_TIMEOUT", "0")))
    except ValueError:
        return 0.0


#: Per-call match time limit in seconds, from ``INVOICE2DATA_REGEX_TIMEOUT``
#: (opt-in: default 0, which disables it). Guards against catastrophic
#: backtracking (ReDoS) in template-supplied patterns. Only enforced by the
#: ``regex`` engine; see :func:`_timeout_kwargs`.
TIMEOUT: float = _read_timeout()

if TIMEOUT > 0 and ENGINE != "regex":
    logger.warning(
        "INVOICE2DATA_REGEX_TIMEOUT is set but the active regex engine is %r, "
        "which does not support timeouts; set INVOICE2DATA_REGEX_ENGINE=regex "
        "(and install the 'regex' package) to enforce it",
        ENGINE,
    )


def _timeout_kwargs() -> dict[str, float]:
    """Extra keyword arguments for a match call: ``timeout`` when it is enforced.

    The limit is only passed when ``TIMEOUT`` is positive and the active engine
    is ``regex`` (the stdlib :mod:`re` methods don't accept ``timeout``).
    """
    return {"timeout": TIMEOUT} if _ENFORCED else {}


#: Whether the time limit is active. Resolved once at import so the default
#: (disabled) path skips the timeout plumbing entirely: these wrappers are on
#: the extraction hot path.
_ENFORCED: bool = TIMEOUT > 0 and ENGINE == "regex"


@contextmanager
def _translate_timeout(pattern: str) -> Iterator[None]:
    """Re-raise the ``regex`` engine's ``TimeoutError`` as RegexTimeoutError."""
    try:
        yield
    except TimeoutError:
        raise RegexTimeoutError(pattern, TIMEOUT) from None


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


def _compiled(pattern: str, flags: int) -> Any:
    """:func:`compile`, typed loosely so the ``regex``-only ``timeout`` kwarg checks."""
    return compile(pattern, flags)


def search(
    pattern: str, string: str, flags: int = 0, pos: int = 0
) -> "re.Match[str] | None":
    """Search ``string`` for the first match of ``pattern``.

    Args:
        pattern (str): The regular expression pattern.
        string (str): The text to search.
        flags (int): Regex flags. Defaults to 0.
        pos (int): Index to start searching at. Unlike searching a slice, the
            text before it stays visible to ``^`` and lookbehinds.

    Returns:
        re.Match[str] | None: A match object, or None if there is no match.
    """
    if not _ENFORCED:
        return compile(pattern, flags).search(string, pos)
    with _translate_timeout(pattern):
        return cast(
            "re.Match[str] | None",
            _compiled(pattern, flags).search(string, pos, **_timeout_kwargs()),
        )


def findall(pattern: str, string: str, flags: int = 0) -> Any:
    """Return all non-overlapping matches of ``pattern`` in ``string``.

    Args:
        pattern (str): The regular expression pattern.
        string (str): The text to search.
        flags (int): Regex flags. Defaults to 0.

    Returns:
        Any: A list of matches (strings or tuples of groups).
    """
    if not _ENFORCED:
        return compile(pattern, flags).findall(string)
    with _translate_timeout(pattern):
        return _compiled(pattern, flags).findall(string, **_timeout_kwargs())


def finditer(pattern: str, string: str, flags: int = 0) -> Any:
    """Iterate over all non-overlapping match objects of ``pattern`` in ``string``.

    Args:
        pattern (str): The regular expression pattern.
        string (str): The text to search.
        flags (int): Regex flags. Defaults to 0.

    Returns:
        Any: An iterator over ``re.Match`` objects (or the active engine's
            equivalent). When the time limit is enforced, matches are collected
            eagerly so a timeout is raised (and translated) here rather than
            mid-iteration in the caller.
    """
    if not _ENFORCED:
        return compile(pattern, flags).finditer(string)
    with _translate_timeout(pattern):
        return iter(
            list(_compiled(pattern, flags).finditer(string, **_timeout_kwargs()))
        )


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
    if not _ENFORCED:
        return compile(pattern, flags).split(string, maxsplit)
    with _translate_timeout(pattern):
        return _compiled(pattern, flags).split(string, maxsplit, **_timeout_kwargs())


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
    if not _ENFORCED:
        return compile(pattern, flags).sub(repl, string, count)
    with _translate_timeout(pattern):
        return cast(
            "str",
            _compiled(pattern, flags).sub(repl, string, count, **_timeout_kwargs()),
        )
