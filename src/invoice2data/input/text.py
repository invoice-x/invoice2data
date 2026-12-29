"""text input module for invoice2data."""

# SPDX-License-Identifier: MIT

from pathlib import Path


def to_text(path: str) -> str:
    """Reads the content of a text file.

    The file is read as UTF-8, with or without a byte order mark. A file that is
    not valid UTF-8 is read in the encoding of the system locale.

    Args:
      path (str): The path to the text file.

    Returns:
      str: The content of the text file.
    """
    try:
        return Path(path).read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return Path(path).read_text()
