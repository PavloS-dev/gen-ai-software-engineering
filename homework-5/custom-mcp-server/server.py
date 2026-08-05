"""Custom MCP server (FastMCP) exposing lorem-ipsum.md as a Resource and a `read` Tool.

Resources are URIs Claude can read from directly (here: a slice of a local file).
Tools are actions Claude calls to perform an operation (here: the same file read,
exposed as a callable with a default argument) — see README.md for more detail.
"""

from pathlib import Path

from fastmcp import FastMCP

LOREM_IPSUM_PATH = Path(__file__).parent / "lorem-ipsum.md"
DEFAULT_WORD_COUNT = 30

mcp = FastMCP("Lorem Ipsum Server")


def _read_words(word_count: int = DEFAULT_WORD_COUNT) -> str:
    text = LOREM_IPSUM_PATH.read_text(encoding="utf-8")
    words = text.split()
    return " ".join(words[:word_count])


@mcp.resource("resource://lorem-ipsum")
def lorem_ipsum_default() -> str:
    """First 30 words of lorem-ipsum.md."""
    return _read_words(DEFAULT_WORD_COUNT)


@mcp.resource("resource://lorem-ipsum/{word_count}")
def lorem_ipsum_excerpt(word_count: int) -> str:
    """First `word_count` words of lorem-ipsum.md."""
    return _read_words(word_count)


@mcp.tool()
def read(word_count: int = DEFAULT_WORD_COUNT) -> str:
    """Return the first `word_count` words from lorem-ipsum.md (default 30)."""
    return _read_words(word_count)


if __name__ == "__main__":
    mcp.run()
