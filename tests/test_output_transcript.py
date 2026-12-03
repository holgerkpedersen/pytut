"""The browser transcript must match the documented ``data-output``.

``example_checker`` proves the *Python* side: every ``data-output`` equals what
real CPython prints.  These tests prove the *browser* side, i.e. that
``static/js/main.js`` rebuilds that same transcript instead of mangling it.

The bug they pin down: a Pyodide ``batched`` stdout handler is called once per
complete line **with the newline removed** (pyodide docs/usage/streams.md and
``StringWriter.write`` in ``src/js/streams.ts``).  ``main.js`` pushed that raw
string and joined the buffer with ``""``, which glued every line together::

    14HelloPython!hello, python!HELLO, PYTHON!...

while the lesson still documented one line per statement -- so the page
reported "≠ Differs from the expected output" for correct code.

The real ``main.js`` is loaded into a Node VM with a fake DOM, and the Pyodide
stub feeds the handler genuine CPython output using that same contract.
"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import example_checker

ROOT = Path(__file__).resolve().parent.parent
MAIN_JS = ROOT / "static" / "js" / "main.js"
NODE = shutil.which("node")

#: Minimal harness: fake DOM + a Pyodide stub that mirrors StringWriter.
NODE_HARNESS = r"""
const fs = require("fs"), vm = require("vm"), { spawnSync } = require("child_process");
const [jsPath, payloadPath] = process.argv.slice(2);
const payload = JSON.parse(fs.readFileSync(payloadPath, "utf8"));

function fakeEl(tag) {
  const el = {
    tagName: tag, className: "", textContent: "", style: {},
    children: [], scrollTop: 0, scrollHeight: 0,
    classList: { add() {}, remove() {} },
    appendChild(c) { el.children.push(c); return c; },
  };
  Object.defineProperty(el, "innerHTML", {
    get() { return ""; },
    set(v) { if (v === "") { el.children.length = 0; } },
  });
  Object.defineProperty(el, "text", {
    get() {
      return el.textContent + el.children.map(function (c) { return c.text; }).join("");
    },
  });
  return el;
}

const sandbox = {
  window: {},
  console: console,
  document: {
    addEventListener() {},
    querySelectorAll() { return []; },
    createElement(t) { return fakeEl(t); },
    createTextNode(t) {
      return { textContent: t, get text() { return this.textContent; } };
    },
  },
};
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(jsPath, "utf8"), sandbox, { filename: jsPath });

// ── Pyodide stub: does exactly what the batched handler contract says ──
const stdout = { batched: null };
sandbox.pyodide = {
  globals: { set() {} },
  setStdout(opts) { stdout.batched = opts.batched; },
  async runPythonAsync(code) {
    const r = spawnSync(payload.python, ["-I", "-c", code], { encoding: "utf8" });
    if (r.status !== 0) { throw new Error((r.stderr || "").trim()); }
    // Pyodide runs in WASM, where CPython writes "\n". This host may be
    // Windows, where a subprocess writes "\r\n" -- normalise so the stub
    // feeds the handler what the browser would really feed it.
    const lines = String(r.stdout).split(/\r?\n/);
    const partial = lines.pop();            // "" when stdout ends with a newline
    lines.forEach(function (line) { stdout.batched(line); });  // newline removed
    if (partial) { stdout.batched(partial); }                  // closed stream
  },
};
sandbox.pyodideReady = true;

const output = fakeEl("div");
sandbox.runPython({ value: payload.code }, output, null, payload.expected)
  .then(function () {
    const node = output.children.filter(function (c) { return c.tagName === undefined; })[0];
    const note = output.children.filter(function (c) { return c.className === "output-match"; })[0];
    process.stdout.write(JSON.stringify({
      actual: node ? node.textContent : null,
      note: note ? note.textContent : null,
    }));
  })
  .catch(function (err) {
    process.stdout.write(JSON.stringify({ error: String((err && err.message) || err) }));
    process.exitCode = 1;
  });
"""


def run_transcript(code: str, expected: str, js_path: Path = MAIN_JS) -> dict:
    """Run one block through the real ``runPython`` and return the DOM result."""
    with tempfile.TemporaryDirectory() as tmp:
        harness = Path(tmp) / "harness.js"
        harness.write_text(NODE_HARNESS, encoding="utf-8")
        payload = Path(tmp) / "payload.json"
        payload.write_text(
            json.dumps(
                {"code": code, "expected": expected, "python": sys.executable}
            ),
            encoding="utf-8",
        )
        proc = subprocess.run(
            [NODE, str(harness), str(js_path), str(payload)],
            capture_output=True,
            text=True,
            timeout=120,
        )
    if proc.returncode != 0:
        raise AssertionError(f"harness failed:\n{proc.stderr}\n{proc.stdout}")
    return json.loads(proc.stdout)


def strings_block():
    """The tutorial's Strings example -- the block that reported the mismatch."""
    for block in example_checker.parse_blocks():
        if 'text = "Hello, Python!"' in block.code:
            return block
    raise AssertionError("the Strings example block is missing from the template")


@unittest.skipIf(NODE is None, "node is required to exercise the browser runner")
class TestBrowserTranscript(unittest.TestCase):
    def test_strings_block_matches_its_documented_output(self):
        block = strings_block()
        result = run_transcript(block.code, block.expected)

        self.assertIsNone(result.get("error"), result.get("error"))
        expected = example_checker._norm(block.expected)
        actual = result["actual"]
        # The displayed transcript is newline-terminated, exactly as a real
        # terminal leaves it; the comparison rule (same as the page's
        # normaliseOutput) drops the trailing blank line.
        self.assertTrue(actual.endswith("\n"), repr(actual[-20:]))
        self.assertEqual(
            example_checker._norm(actual),
            expected,
            "browser output must be the documented transcript, one line per print",
        )
        self.assertGreaterEqual(
            len(expected.splitlines()), 7, "guard: the sample really is multi-line"
        )
        self.assertEqual(result["note"], "\u2714 Matches the expected output")

    def test_the_regression_is_real(self):
        """Guard the guard: dropping the newline again must fail the check.

        Without this, a future edit could break the transcript and the test
        above would still pass if it were checking the wrong thing.
        """
        block = strings_block()
        with tempfile.TemporaryDirectory() as tmp:
            broken = Path(tmp) / "main.js"
            source = MAIN_JS.read_text(encoding="utf-8")
            self.assertIn('outputBuffer.push(msg + "\\n")', source)
            broken.write_text(
                source.replace('outputBuffer.push(msg + "\\n")', "outputBuffer.push(msg)"),
                encoding="utf-8",
            )
            result = run_transcript(block.code, block.expected, js_path=broken)

        self.assertNotEqual(
            result["actual"],
            example_checker._norm(block.expected),
            "a newline-less buffer must NOT look like the expected transcript",
        )
        self.assertIn("Differs", result["note"] or "")


if __name__ == "__main__":
    unittest.main()
