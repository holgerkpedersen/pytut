"""Extract, classify and execute the tutorial's code blocks with real CPython.

The tutorial embeds its examples as ``<pre class="code-block" data-output="...">``.
This module is the single source of truth for two things that used to be
hand-maintained (and drifted):

1. which blocks are actually *runnable* Python (vs. shell / REPL / stdin demos),
2. what those blocks really print.

Runnable examples are executed in a shared throwaway directory — the same way
the browser gives every block one Pyodide filesystem — so a later block that
reads a file written by an earlier one behaves as it does in the page.

Blocks that consult randomness or the clock cannot be pinned to an exact
string; they are reported as *unverifiable* instead of being compared, and must
carry a descriptive ``[...]`` placeholder.

Usage
-----
    python example_checker.py            # report mismatches (exit 1 if any)
    python example_checker.py --fix      # rewrite data-output from real runs
    python example_checker.py --list     # show classification only
"""

from __future__ import annotations

import argparse
import html
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

TEMPLATE = Path(__file__).with_name("templates") / "index.html"
BLOCK_RE = re.compile(
    r'<pre class="code-block"(?P<attrs>[^>]*)><code>(?P<code>.*?)</code></pre>',
    re.S,
)
OUTPUT_RE = re.compile(r'data-output="(?P<out>.*?)"', re.S)

RUNNABLE = "runnable"
INTERACTIVE = "interactive"  # uses input() — needs stdin, cannot auto-verify
REPL = "repl"  # pyodide-style >>> transcript
SHELL = "shell"  # terminal command, not Python
MULTI_FILE = "multi-file"  # needs a companion module on disk
NETWORK = "network"  # reaches the internet
STUB = "stub"  # a file definition with no statements to run

SHELL_CMD_RE = re.compile(r"^\s*(pip3?|python3?|source|cd|ls|mkdir|rm|git)\s")
FILE_HEADER_RE = re.compile(r"^\s*#\s*[\w./-]+\.py\s*$")
# Sources of output that change between runs.
CLOCK_OR_RANDOM_RE = re.compile(
    r"\b(randint|random|choice|shuffle|uuid\d?|datetime\.now|dt\.now|time\.time)\b"
)


@dataclass
class Block:
    """One ``<pre class="code-block">`` from the template."""

    index: int
    code: str
    expected: str
    span: tuple[int, int]

    @property
    def kind(self) -> str:
        lines = [ln for ln in self.code.split("\n") if ln.strip()]
        if not lines:
            return STUB
        body = [ln for ln in lines if not ln.strip().startswith("#")]
        if any(ln.lstrip().startswith((">>>", "...")) for ln in lines):
            return REPL
        if any(SHELL_CMD_RE.match(ln) for ln in lines):
            return SHELL
        if "input(" in self.code:
            return INTERACTIVE
        if re.search(r"^\s*import\s+(mymath|utils)\b", self.code, re.M):
            return MULTI_FILE
        if "requests" in self.code and "import" in self.code:
            return NETWORK
        # A pure definition block: every non-comment line is indented or a def.
        if not body:
            return STUB
        if FILE_HEADER_RE.match(lines[0]) and all(
            ln.strip().startswith(("def ", "return ", "@", "#"))
            or ln.startswith(("    ", "\t"))
            for ln in body
        ):
            return STUB
        return RUNNABLE

    @property
    def is_deterministic(self) -> bool:
        """False when the block prints randomness or the current time."""
        return not CLOCK_OR_RANDOM_RE.search(self.code)

    @property
    def is_placeholder(self) -> bool:
        """Placeholders are descriptive brackets like ``[Terminal command]``."""
        return self.expected.lstrip().startswith("[")


def parse_blocks(template: Path = TEMPLATE) -> list[Block]:
    """Return every code block in document order."""
    text = template.read_text(encoding="utf-8")
    blocks: list[Block] = []
    for i, m in enumerate(BLOCK_RE.finditer(text)):
        out = OUTPUT_RE.search(m.group("attrs"))
        blocks.append(
            Block(
                index=i,
                code=html.unescape(m.group("code")),
                expected=html.unescape(out.group("out")) if out else "",
                span=m.span(),
            )
        )
    return blocks


def run_block(
    code: str, workdir: str | Path | None = None, timeout: int = 20
) -> tuple[bool, str]:
    """Execute ``code`` and return ``(ok, stdout_or_error)``."""
    try:
        if workdir is not None:
            proc = subprocess.run(
                [sys.executable, "-I", "-c", code],
                cwd=workdir,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        else:
            with tempfile.TemporaryDirectory() as tmp:
                proc = subprocess.run(
                    [sys.executable, "-I", "-c", code],
                    cwd=tmp,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                )
    except subprocess.TimeoutExpired:
        return False, f"<timeout after {timeout}s>"
    if proc.returncode != 0:
        return False, (proc.stderr or "").strip()
    return True, proc.stdout


def _norm(text: str) -> str:
    """Normalise trailing whitespace so cosmetic differences do not flag."""
    lines = [ln.rstrip() for ln in text.replace("\r\n", "\n").split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


@dataclass
class Result:
    block: Block
    ok: bool
    actual: str
    matches: bool
    verified: bool


def check(template: Path = TEMPLATE) -> list[Result]:
    """Run every runnable block and compare against its ``data-output``."""
    results: list[Result] = []
    with tempfile.TemporaryDirectory() as tmp:
        for block in parse_blocks(template):
            if block.kind != RUNNABLE:
                continue
            ok, actual = run_block(block.code, workdir=tmp)
            if not block.is_deterministic:
                # Cannot be pinned to an exact string: only require that the
                # author left a descriptive placeholder behind.
                results.append(Result(block, ok, actual, True, False))
                continue
            if ok and not _norm(actual) and block.is_placeholder:
                # Silent block (pure definitions, file writes): a hand-written
                # description is the correct "output" here, not an empty string.
                results.append(Result(block, ok, actual, True, True))
                continue
            matches = ok and _norm(actual) == _norm(block.expected)
            results.append(Result(block, ok, actual, matches, True))
    return results


def render_attr(expected: str) -> str:
    """Escape a value for use inside a double-quoted HTML attribute."""
    return (
        expected.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def fix(template: Path = TEMPLATE) -> tuple[int, list[int]]:
    """Rewrite runnable blocks' data-output from real runs.

    Returns ``(replaced_count, skipped_block_indices)``. Blocks whose output is
    empty (a pure definition) or time/random dependent keep their hand-written
    note, because blanking or pinning them would be wrong.
    """
    blocks = parse_blocks(template)
    text = template.read_text(encoding="utf-8")
    replaced = 0
    skipped: list[int] = []
    with tempfile.TemporaryDirectory() as tmp:
        for block in blocks:
            if block.kind != RUNNABLE:
                continue
            ok, actual = run_block(block.code, workdir=tmp)
            if not ok or not _norm(actual) or not block.is_deterministic:
                skipped.append(block.index)
                continue
            if _norm(actual) == _norm(block.expected):
                continue
            start, end = block.span
            chunk = text[start:end]
            new_chunk = OUTPUT_RE.sub(
                lambda _m, val=render_attr(actual): f'data-output="{val}"', chunk, count=1
            )
            text = text[:start] + new_chunk + text[end:]
            replaced += 1
            # Offsets after this block shift by the size delta.
            delta = len(new_chunk) - (end - start)
            for b in blocks:
                if b.span[0] > start:
                    b.span = (b.span[0] + delta, b.span[1] + delta)
    if replaced:
        template.write_text(text, encoding="utf-8")
    return replaced, skipped


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Verify the tutorial's code examples.")
    ap.add_argument("--fix", action="store_true", help="rewrite data-output from real runs")
    ap.add_argument("--list", action="store_true", help="show classification only")
    ap.add_argument("--template", type=Path, default=TEMPLATE)
    args = ap.parse_args(argv)

    if args.list:
        for b in parse_blocks(args.template):
            first = next((ln for ln in b.code.split("\n") if ln.strip()), "")
            flag = "" if b.is_deterministic else " (time/random)"
            print(f"{b.index:2}  {b.kind:<11}{flag:<14} {first.strip()[:56]!r}")
        return 0

    if args.fix:
        n, skipped = fix(args.template)
        print(f"updated {n} data-output value(s)")
        if skipped:
            ids = ", ".join(str(i) for i in skipped)
            print(f"kept hand-written notes for block(s): {ids}")
        return 0

    results = check(args.template)
    bad = [r for r in results if not r.matches]
    placeholders = [r for r in results if not r.verified and not r.block.is_placeholder]
    for r in bad:
        print(f"\n--- block {r.block.index} ({'error' if not r.ok else 'mismatch'}) ---")
        print("code:    ", r.block.code.split(chr(10))[0][:70])
        print("expected:", repr(r.block.expected[:200]))
        print("actual:  ", repr(r.actual[:200]))
    for r in placeholders:
        print(f"\n--- block {r.block.index} needs a [...] placeholder (time/random output) ---")
        print("code:    ", r.block.code.split(chr(10))[0][:70])
        print("current: ", repr(r.block.expected[:120]))

    checked = sum(1 for r in results if r.verified)
    print(
        f"\n{checked - len(bad)}/{checked} deterministic blocks match their data-output"
        f" ({len(placeholders)} time/random block(s) need placeholders)"
    )
    return 1 if (bad or placeholders) else 0


if __name__ == "__main__":
    sys.exit(main())
