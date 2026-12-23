"""The linter reads a document as Markdown: what is code is not read, and what
is not code is. Before 2026-12-23 the two raw strings of strip_markdown_code
held double backslashes: a fence was never removed, and an inline span was
taken from its closing backtick to the next one when it held the letter n —
across lines, links included."""

import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "lint_doc_graph.py"
_SPEC = importlib.util.spec_from_file_location("lint_doc_graph", SCRIPT)
assert _SPEC is not None and _SPEC.loader is not None
linter = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(linter)


def test_a_fenced_block_is_not_read() -> None:
    text = "before\n```md\n[dead](nope.md) @nope.md\n```\nafter"
    assert linter.strip_markdown_code(text) == "before\n\nafter"


def test_a_tilde_fence_is_not_read() -> None:
    text = "a\n~~~\n[dead](nope.md)\n~~~\nb"
    assert linter.strip_markdown_code(text) == "a\n\nb"


def test_a_span_holding_the_letter_n_is_a_span_and_the_link_after_it_stands() -> None:
    text = "see `name` and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), then `just`"
    assert linter.strip_markdown_code(text) == (
        "see  and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), then "
    )


def test_a_span_does_not_cross_a_line() -> None:
    text = "a `one\ntwo` and [docs/a.md](docs/a.md)"
    assert linter.strip_markdown_code(text) == text


def test_the_graph_reads_what_is_outside_code(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "a.md").write_text("# a\n", encoding="utf-8")
    (tmp_path / "AGENTS.md").write_text(
        "see `name` and [docs/a.md](docs/a.md), then `just`\n\n"
        "```md\n[dead](nope.md)\n```\n",
        encoding="utf-8",
    )
    assert linter.lint([tmp_path / "AGENTS.md"], tmp_path) == 0
    assert "Documentation graph OK: 2 markdown files" in capsys.readouterr().out


def test_a_broken_link_outside_code_is_reported(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "AGENTS.md").write_text(
        "see [docs/b.md](docs/b.md)\n", encoding="utf-8"
    )
    assert linter.lint([tmp_path / "AGENTS.md"], tmp_path) == 1
    assert "Fix broken local references" in capsys.readouterr().out
