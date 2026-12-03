"""Tests for the tutorial app and its example checker.

The interesting invariant is that every code block in the template renders
correctly *in the browser*: runnable blocks must show a verified transcript,
and non-runnable blocks (shell commands, stdin demos, pure definitions) must
carry a descriptive ``[...]`` note rather than a real-but-unreachable output.

These tests exist because the placeholders had silently rotated between
blocks, leaving e.g. a variables block annotated "[Exits the Python REPL]".
"""

import re
import unittest

from app import app
import example_checker as ec


class TestApp(unittest.TestCase):
    def test_index_renders(self):
        client = app.test_client()
        resp = client.get("/")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_data(as_text=True)
        self.assertIn("code-block", body)

    def test_index_has_no_control_characters(self):
        """A lost backslash once turned "\\activate" into a BEL character."""
        client = app.test_client()
        body = client.get("/").get_data(as_text=True)
        bad = [hex(ord(c)) for c in body if ord(c) < 9 or 11 <= ord(c) < 32]
        self.assertEqual(bad, [], f"control characters leaked into the page: {bad}")

    def test_venv_activation_path_is_escaped_correctly(self):
        client = app.test_client()
        body = client.get("/").get_data(as_text=True)
        self.assertIn(r"Scripts\activate", body)


class TestBlockClassification(unittest.TestCase):
    def test_blocks_are_parsed(self):
        blocks = ec.parse_blocks()
        self.assertGreater(len(blocks), 30)

    def test_every_block_has_a_data_output_attribute(self):
        text = ec.TEMPLATE.read_text(encoding="utf-8")
        found = len(re.findall(r"data-output=", text))
        self.assertEqual(found, len(ec.parse_blocks()))

    def test_every_code_block_is_parsed(self):
        """A malformed tag must not let a block escape checking silently."""
        text = ec.TEMPLATE.read_text(encoding="utf-8")
        tags = len(re.findall(r'<pre class="code-block"', text))
        self.assertEqual(tags, len(ec.parse_blocks()))

    def test_data_output_has_no_raw_angle_brackets(self):
        """Regression: raw < > inside an attribute value truncated the <pre>
        tag, so the Comparison Operators block was never checked and carried
        the type() block's transcript."""
        text = ec.TEMPLATE.read_text(encoding="utf-8")
        raw = [
            m.group("out")
            for m in re.finditer(r'data-output="(?P<out>[^"]*)"', text)
            if "<" in m.group("out") or ">" in m.group("out")
        ]
        self.assertEqual(raw, [], f"unescaped angle brackets in data-output: {raw}")

    def test_non_runnable_blocks_use_placeholders(self):
        """Shell/REPL/stdin blocks must describe themselves, not fake output."""
        for block in ec.parse_blocks():
            if block.kind in (ec.SHELL, ec.REPL, ec.INTERACTIVE):
                with self.subTest(block=block.index, kind=block.kind):
                    self.assertTrue(
                        block.is_placeholder,
                        f"block {block.index} ({block.kind}) has a concrete "
                        f"data-output it can never produce: {block.expected!r}",
                    )

    def test_placeholder_text_matches_the_block_it_annotates(self):
        """Regression: notes must not drift onto neighbouring blocks."""
        expectations = {
            1: "Terminal",
            2: "Interactive Python shell",
            3: "hello.py",
            5: "age=25",
            7: "num_int=100",
            26: "notes.txt",
            34: "Random",
            35: "mymath.py",
        }
        blocks = {b.index: b for b in ec.parse_blocks()}
        for index, needle in expectations.items():
            with self.subTest(block=index):
                self.assertIn(index, blocks)
                self.assertIn(needle, blocks[index].expected)

    def test_silent_runnable_blocks_are_documented(self):
        """A block that prints nothing must still say what it did."""
        for block in ec.parse_blocks():
            if block.kind != ec.RUNNABLE:
                continue
            ok, actual = ec.run_block(block.code)
            if ok and not ec._norm(actual):
                with self.subTest(block=block.index):
                    self.assertTrue(
                        block.is_placeholder,
                        f"silent block {block.index} has no [...] explanation",
                    )


class TestDeterministicOutputs(unittest.TestCase):
    def test_random_and_clock_blocks_are_detected(self):
        blocks = {b.index: b for b in ec.parse_blocks()}
        self.assertFalse(blocks[34].is_deterministic)
        self.assertTrue(blocks[0].is_deterministic)

    def test_verified_blocks_match_their_documented_output(self):
        """The whole tutorial: every pinned transcript must be reproducible."""
        results = ec.check()
        bad = [r for r in results if not r.matches]
        detail = "\n".join(
            f"block {r.block.index}: expected {r.block.expected!r} "
            f"got {r.actual!r} (ok={r.ok})"
            for r in bad
        )
        self.assertEqual(bad, [], f"{len(bad)} block(s) drifted:\n{detail}")

    def test_norm_ignores_trailing_whitespace_only(self):
        self.assertEqual(ec._norm("a  \nb\n\n"), "a\nb")
        self.assertNotEqual(ec._norm("a\nb"), ec._norm("a\nc"))


if __name__ == "__main__":
    unittest.main()
