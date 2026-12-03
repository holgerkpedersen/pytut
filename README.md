<div align="center">

# 🐍 Python 3.12 — Beginner Tutorial

**Learn Python by doing, right in your browser.**
No installs for the reader. No sign-up. Free and open source.

[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/release/python-3120/)
[![Flask](https://img.shields.io/badge/Flask-3.x-000000?logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![Pyodide](https://img.shields.io/badge/Pyodide-WASM-F9A825)](https://pyodide.org/)
[![Tests](https://img.shields.io/badge/tests-36%20passing-brightgreen)](tests/)
[![CI](https://github.com/holgerkpedersen/pytut/actions/workflows/tests.yml/badge.svg)](https://github.com/holgerkpedersen/pytut/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[Quick start](#-quick-start) · [Features](#-features) · [Screenshots](#-screenshots) · [How it works](#-how-it-works) · [Testing](#-testing)

</div>

---

A 13-lesson course that takes you from `print("Hello, world!")` to classes,
modules and pip — with **38 code examples**, most of them runnable on the spot,
and **26 comprehension checks** that tell you immediately whether it landed.

Most tutorials hand you a wall of text and hope. This one borrows the loop that
makes Brilliant and Duolingo work: **explain a little → ask one question →
give instant feedback → show progress.** Reading without recall is the fastest
way to forget Python; this repo builds recall in.

<!-- Hero -->
<img src="docs/hero.png" alt="The Python 3.12 tutorial with progress HUD, code examples and comprehension check" width="100%">

## ✨ What makes it different

| | |
|---|---|
| **🖥️ Code that actually runs** | 31 of the 38 examples execute for real in the browser via **Pyodide** (CPython compiled to WebAssembly). Press *Run* and see the output — no `python` on the reader's machine required. |
| **✅ Examples that can't lie** | `example_checker.py` executes every runnable block with **real CPython** and compares it to the `data-output` shown on the page. If a snippet and its printed output ever drift apart, the test suite fails. |
| **🧠 Recall, not just reading** | 26 multiple-choice checks — **two per lesson**. Wrong answers explain *why*, and offer a retry worth fewer points. |
| **🔒 Answers stay on the server** | Grading happens at `POST /api/quiz/check`, so the answer key is never shipped to the browser. Skipping straight to *Inspect Element* teaches nobody Python. |
| **📊 Progress you can feel** | A progress rail (one dot per lesson), a sticky HUD with completion %, XP and streak — persisted in `localStorage`, with a graceful no-storage fallback. |
| **⌨️ Keyboard-first** | Press `1`–`4` or `a`–`d` to answer the check you are reading. Keys are ignored while the code editor has focus, so they never eat your typing. |
| **♿ Accessible by default** | `prefers-reduced-motion` disables the XP float, card pulses and banner slide. Responsive from 390 px phones up. |

## 🚀 Quick start

```bash
git clone https://github.com/holgerkpedersen/pytut.git
cd pytut

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
python app.py
```

Open **http://localhost:5000/** — that's it. Python 3.12+ recommended.

## 🖼️ Screenshots

<table>
<tr>
<td width="50%">

**Instant feedback on a wrong answer**
<img src="docs/quiz.png" alt="A comprehension check showing an incorrect answer and the explanation">

</td>
<td width="50%" valign="top">

**Reads well on a phone**
<img src="docs/mobile.png" alt="The tutorial on a 390px-wide mobile viewport" width="300">

</td>
</tr>
</table>

## 📚 Curriculum

<div align="center">

| # | Lesson | You will be able to |
|:-:|---|---|
| 1 | Introduction to Python | Run your first script, use `print()` and comments |
| 2 | Setting Up Your Environment | Install Python, use the REPL, pick an editor |
| 3 | Variables & Data Types | Use `int`, `float`, `str`, `bool`, `type()`, f-strings |
| 4 | Operators | Arithmetic, comparison, logical and assignment operators |
| 5 | Control Flow | Branch with `if` / `elif` / `else` |
| 6 | Loops | Iterate with `for` and `while`, use `break` and `continue` |
| 7 | Functions | Define functions, use defaults, `*args` and `**kwargs` |
| 8 | Data Structures | Choose between `list`, `tuple`, `dict` and `set` |
| 9 | Strings & F-Strings | Slice, split, join and format text |
| 10 | File I/O & JSON | Read and write files safely, round-trip JSON |
| 11 | Error Handling | Catch exceptions with `try` / `except` / `finally` |
| 12 | Classes & OOP | Write classes, `__init__`, inheritance |
| 13 | Modules & Pip | Import modules, create your own, install packages |

</div>

Each lesson ends with an exercise. Every lesson has two comprehension checks.

## 🔧 How it works

```
app.py              Flask app: "/" + /api/quiz + /api/quiz/check   (40 lines)
quiz.py             The 13 sections and 26 questions + the answer key
templates/
  index.html        The whole tutorial: 38 code blocks, 11 exercises
static/
  css/style.css     Layout, typography, responsive rules
  css/lesson.css    Progress rail, HUD, quiz cards, animations
  js/main.js        Pyodide bootstrap: Run buttons for code blocks
  js/lesson.js      Quiz engine: rail, XP, streaks, feedback, persistence
  img/              Favicon and social preview card
example_checker.py  Executes code blocks with real CPython; verifies data-output
tests/              36 tests: app routes, quiz key, output integrity
docs/               Screenshots used by this README
```

**Why two execution engines?** The browser (Pyodide) gives readers zero-setup
runs. Real CPython in `example_checker.py` gives *contributors* ground truth:
browser quirks can't silently rewrite what the tutorial claims Python prints.

```bash
python example_checker.py          # report output drift, exit 1 on mismatch
python example_checker.py --fix    # rewrite data-output from real runs
python example_checker.py --list   # show which blocks run, and which can't
```

Some blocks genuinely cannot be auto-verified — `input()` demos, shell
commands, REPL transcripts. Those carry a descriptive `[...]` placeholder, and
a test enforces that they never claim a concrete output.

## 🧪 Testing

```bash
pip install -r requirements-dev.txt
python example_checker.py     # do the documented outputs still match CPython?
python -m pytest tests -q
```

```
36 passed, 73 subtests passed
```

* `tests/test_app.py` — routes, the quiz contract, and `data-output` integrity.
* `tests/test_lesson.py` — every question is well-formed; the answer key never
  leaks through `/api/quiz`.
* `tests/test_output_transcript.py` — end-to-end transcript check with real runs.

Every push and pull request runs both commands on Python 3.12 via
[GitHub Actions](.github/workflows/tests.yml) — so the badge above is real, not
decorative. A tutorial about not trusting unverified output should not ship
unverified output.

## 🤝 Contributing

Found a typo, a broken output, or a question whose explanation is unclear?
Issues and PRs are welcome — especially **new comprehension checks** and
**better explanations for the ones that trip people up.**

If you change a code block, run `python example_checker.py --fix` and
`python -m pytest tests -q` before pushing. The suite is the safety net that
keeps the tutorial honest.

## 📄 License

[MIT](LICENSE) — use it, fork it, teach with it.

<div align="center">

**If this helped you learn Python, a ⭐ makes it easier for the next beginner to find it.**

</div>
