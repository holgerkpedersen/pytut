"""Brilliant-style comprehension checks for the Python tutorial.

Every section of the tutorial ends with one short "check your understanding"
question, the way Brilliant interleaves practice with explanation. The
correct choice never reaches the browser: ``/api/quiz`` ships only the
prompts, and ``/api/quiz/check`` grades a single attempt and returns the
explanation.

Keeping the answers here (instead of in the template) means the tutorial
cannot drift into showing a "correct answer" that is actually wrong -- the
data is validated at import time by :func:`validate`.
"""

from __future__ import annotations

from dataclasses import dataclass


class UnknownQuestion(KeyError):
    """Raised when a question id or a choice key does not exist."""


@dataclass(frozen=True)
class Question:
    """One multiple-choice comprehension check."""

    id: str
    section: str
    prompt: str
    choices: tuple[tuple[str, str], ...]
    answer: str
    why: str

    @property
    def keys(self) -> tuple[str, ...]:
        return tuple(key for key, _label in self.choices)

    def public(self) -> dict:
        """The half of a question that is safe to send to the browser."""
        return {
            "id": self.id,
            "section": self.section,
            "prompt": self.prompt,
            "choices": [
                {"key": key, "label": label} for key, label in self.choices
            ],
        }


#: Section ids in the order they appear in the tutorial.
SECTIONS: tuple[str, ...] = (
    "intro",
    "setup",
    "variables",
    "operators",
    "controlflow",
    "loops",
    "functions",
    "datastructures",
    "strings",
    "fileio",
    "errorhandling",
    "oop",
    "modules",
)

#: Human labels used by the progress rail.
SECTION_TITLES: dict[str, str] = {
    "intro": "Introduction",
    "setup": "Setup",
    "variables": "Variables",
    "operators": "Operators",
    "controlflow": "Control Flow",
    "loops": "Loops",
    "functions": "Functions",
    "datastructures": "Data Structures",
    "strings": "Strings",
    "fileio": "File I/O",
    "errorhandling": "Error Handling",
    "oop": "Classes & OOP",
    "modules": "Modules & Pip",
}


def _q(
    id: str,
    section: str,
    prompt: str,
    choices: tuple[tuple[str, str], ...],
    answer: str,
    why: str,
) -> Question:
    return Question(
        id=id,
        section=section,
        prompt=prompt,
        choices=choices,
        answer=answer,
        why=why,
    )


QUESTIONS: tuple[Question, ...] = (
    # ── 1. Introduction ────────────────────────────────────────
    _q(
        "intro-print",
        "intro",
        "Which function prints text to the screen?",
        (
            ("a", "echo()"),
            ("b", "print()"),
            ("c", "write()"),
            ("d", "console.log()"),
        ),
        "b",
        "print() is a built-in function, so it is available without importing "
        "anything. echo() is PHP and console.log() is JavaScript.",
    ),
    _q(
        "intro-indent",
        "intro",
        "What does Python use to define a block of code?",
        (
            ("a", "Curly braces { }"),
            ("b", "Semicolons ;"),
            ("c", "Indentation (spaces)"),
            ("d", "The end keyword"),
        ),
        "c",
        "Python is indentation-sensitive: the lines in a block share the same "
        "leading whitespace. That is why mixing tabs and spaces is a classic "
        "source of errors.",
    ),
    # ── 2. Setup ───────────────────────────────────────────────
    _q(
        "setup-version",
        "setup",
        "How do you check which Python version is installed?",
        (
            ("a", "python --version"),
            ("b", "python -v"),
            ("c", "version python"),
            ("d", "pip --version"),
        ),
        "a",
        "`python --version` prints e.g. `Python 3.12.1`. A single -v turns on "
        "verbose import logging instead of printing the version.",
    ),
    _q(
        "setup-path",
        "setup",
        "Which installer option must be checked so `python` works in a terminal?",
        (
            ("a", "Install for all users"),
            ("b", "Add Python to PATH"),
            ("c", "Create desktop shortcut"),
            ("d", "Download debug symbols"),
        ),
        "b",
        "Without 'Add Python to PATH' the terminal cannot find python.exe and "
        "you get 'python is not recognized'.",
    ),
    # ── 3. Variables ───────────────────────────────────────────
    _q(
        "var-float",
        "variables",
        "What is the type of the value 3.14?",
        (
            ("a", "int"),
            ("b", "float"),
            ("c", "str"),
            ("d", "decimal"),
        ),
        "b",
        "A number with a decimal point is always a float, even when the "
        "fraction is zero: 3.0 is a float too.",
    ),
    _q(
        "var-name",
        "variables",
        "Which of these is a valid variable name?",
        (
            ("a", "2score"),
            ("b", "first_name"),
            ("c", "my-var"),
            ("d", "class"),
        ),
        "b",
        "Names may not start with a digit, may not contain '-' (that is a "
        "minus sign), and may not be a keyword such as class.",
    ),
    # ── 4. Operators ───────────────────────────────────────────
    _q(
        "ops-floordiv",
        "operators",
        "What does 7 // 2 evaluate to?",
        (
            ("a", "3"),
            ("b", "3.5"),
            ("c", "4"),
            ("d", "1"),
        ),
        "a",
        "// is floor division: it divides and rounds down to a whole number, "
        "so 7 // 2 is 3. Use / when you want 3.5.",
    ),
    _q(
        "ops-mod",
        "operators",
        "What does 7 % 2 evaluate to?",
        (
            ("a", "3"),
            ("b", "2"),
            ("c", "1"),
            ("d", "0"),
        ),
        "c",
        "% is the modulus (remainder) operator: 7 = 2 * 3 + 1, so the "
        "remainder is 1. `n % 2 == 0` is the usual even-number test.",
    ),
    # ── 5. Control flow ────────────────────────────────────────
    _q(
        "flow-elif",
        "controlflow",
        "With age = 16, what does if/elif/else print?",
        (
            ("a", "Child"),
            ("b", "Teenager"),
            ("c", "Adult"),
            ("d", "Nothing"),
        ),
        "b",
        "age < 13 is False, so the elif runs next: 16 < 18 is True and prints "
        "Teenager. Only the first matching branch ever runs.",
    ),
    _q(
        "flow-colon",
        "controlflow",
        "Which character must end an `if` line?",
        (
            ("a", "A colon :"),
            ("b", "A semicolon ;"),
            ("c", "A brace {"),
            ("d", "Nothing"),
        ),
        "a",
        "Every block header (if, for, while, def, class, try) ends with a "
        "colon, and the body follows indented on the next line.",
    ),
    # ── 6. Loops ───────────────────────────────────────────────
    _q(
        "loops-range",
        "loops",
        "What does range(5) produce?",
        (
            ("a", "1, 2, 3, 4, 5"),
            ("b", "0, 1, 2, 3, 4"),
            ("c", "0, 1, 2, 3, 4, 5"),
            ("d", "5, 4, 3, 2, 1"),
        ),
        "b",
        "range stops before its argument: it starts at 0 by default and "
        "excludes 5, giving five values.",
    ),
    _q(
        "loops-break",
        "loops",
        "What does the break statement do?",
        (
            ("a", "Skips the rest of this iteration"),
            ("b", "Exits the loop immediately"),
            ("c", "Pauses for one second"),
            ("d", "Restarts the loop from the beginning"),
        ),
        "b",
        "break leaves the loop entirely. Skipping just the current iteration "
        "is continue.",
    ),
    # ── 7. Functions ───────────────────────────────────────────
    _q(
        "func-def",
        "functions",
        "Which keyword defines a function?",
        (
            ("a", "function"),
            ("b", "def"),
            ("c", "func"),
            ("d", "lambda"),
        ),
        "b",
        "`def name(parameters):` defines a function. lambda makes a small "
        "anonymous one and function is JavaScript.",
    ),
    _q(
        "func-default",
        "functions",
        "With def power(base, exponent=2), what does power(3) return?",
        (
            ("a", "3"),
            ("b", "6"),
            ("c", "9"),
            ("d", "An error"),
        ),
        "c",
        "The missing argument takes its default, so the call is power(3, 2) "
        "and 3 ** 2 is 9.",
    ),
    # ── 8. Data structures ─────────────────────────────────────
    _q(
        "ds-immutable",
        "datastructures",
        "Which of these is immutable?",
        (
            ("a", "list"),
            ("b", "dict"),
            ("c", "set"),
            ("d", "tuple"),
        ),
        "d",
        "A tuple cannot be changed after creation, which makes it safe to "
        "share. Lists, dicts and sets are mutable.",
    ),
    _q(
        "ds-slice",
        "datastructures",
        "What does numbers[1:4] give for [0, 1, 2, 3, 4, 5]?",
        (
            ("a", "[1, 2, 3]"),
            ("b", "[1, 2, 3, 4]"),
            ("c", "[0, 1, 2, 3]"),
            ("d", "[2, 3, 4]"),
        ),
        "a",
        "Slices include the start index and exclude the stop index, so you "
        "get positions 1, 2 and 3.",
    ),
    # ── 9. Strings ─────────────────────────────────────────────
    _q(
        "str-len",
        "strings",
        'What is len("Hello, Python!")?',
        (
            ("a", "13"),
            ("b", "14"),
            ("c", "15"),
            ("d", "12"),
        ),
        "b",
        "The comma and the space are characters too: 'Hello,' is 6, the "
        "space is 1, 'Python!' is 7, so the total is 14.",
    ),
    _q(
        "str-fstring",
        "strings",
        "Which prefix turns a string literal into an f-string?",
        (
            ("a", "f"),
            ("b", "s"),
            ("c", "format"),
            ("d", "No prefix needed"),
        ),
        "a",
        "`f\"Hello {name}\"` evaluates the expressions inside the braces. "
        "Without the f they are printed literally.",
    ),
    # ── 10. File I/O ───────────────────────────────────────────
    _q(
        "io-append",
        "fileio",
        'Which mode appends to a file instead of overwriting it?',
        (
            ("a", '"w"'),
            ("b", '"a"'),
            ("c", '"r"'),
            ("d", '"x"'),
        ),
        "b",
        '"a" adds to the end of the file. "w" truncates it first, "r" only '
        'reads, and "x" fails if the file already exists.',
    ),
    _q(
        "io-with",
        "fileio",
        "Why should you open files with `with`?",
        (
            ("a", "It makes reading faster"),
            ("b", "It closes the file automatically"),
            ("c", "It is required by Python"),
            ("d", "It compresses the file"),
        ),
        "b",
        "The with block is a context manager: it closes the file even if an "
        "exception is raised inside it, which plain open() does not do.",
    ),
    # ── 11. Error handling ─────────────────────────────────────
    _q(
        "err-zerodiv",
        "errorhandling",
        "Which exception does 10 / 0 raise?",
        (
            ("a", "ValueError"),
            ("b", "TypeError"),
            ("c", "ZeroDivisionError"),
            ("d", "ArithmeticWarning"),
        ),
        "c",
        "Dividing by zero raises ZeroDivisionError. ValueError is for the "
        "right type with a bad value, e.g. int('abc').",
    ),
    _q(
        "err-finally",
        "errorhandling",
        "When does a finally block run?",
        (
            ("a", "Only when no error occurred"),
            ("b", "Only when an error occurred"),
            ("c", "Always"),
            ("d", "Only if you call it"),
        ),
        "c",
        "finally always runs, with or without an exception, which makes it "
        "the place for cleanup work.",
    ),
    # ── 12. Classes & OOP ──────────────────────────────────────
    _q(
        "oop-init",
        "oop",
        "Which method initialises a new object?",
        (
            ("a", "__new__"),
            ("b", "__init__"),
            ("c", "__str__"),
            ("d", "__main__"),
        ),
        "b",
        "__init__ runs right after the object is created and is where you "
        "usually store the instance attributes.",
    ),
    _q(
        "oop-self",
        "oop",
        "What does `self` refer to inside a method?",
        (
            ("a", "The class itself"),
            ("b", "The instance the method was called on"),
            ("c", "The parent class"),
            ("d", "The module"),
        ),
        "b",
        "self is the instance, passed automatically. dog1.bark() calls "
        "bark(dog1), which is why self.name is dog1's name.",
    ),
    # ── 13. Modules & Pip ──────────────────────────────────────
    _q(
        "mod-import",
        "modules",
        "Which line imports only randint from the random module?",
        (
            ("a", "import random.randint"),
            ("b", "from random import randint"),
            ("c", "import randint"),
            ("d", "random.import(randint)"),
        ),
        "b",
        "`from module import name` binds just that name, so you call "
        "randint(1, 10) directly with no random. prefix.",
    ),
    _q(
        "mod-venv",
        "modules",
        "How do you create a virtual environment called myenv?",
        (
            ("a", "pip install myenv"),
            ("b", "python -m venv myenv"),
            ("c", "python create myenv"),
            ("d", "venv --new myenv"),
        ),
        "b",
        "`python -m venv myenv` runs the built-in venv module. Unlike pip "
        "install, it needs no network access.",
    ),
)

#: Question lookup by id.
BY_ID: dict[str, Question] = {q.id: q for q in QUESTIONS}


def validate(questions: tuple[Question, ...] = QUESTIONS) -> None:
    """Check the question bank is self-consistent.

    Raises ValueError for a duplicate id, an unknown section, a wrong answer
    key, duplicate choice keys, or a question with fewer than two choices.
    Called at import time so a typo cannot ship silently.
    """
    seen: set[str] = set()
    for q in questions:
        if q.id in seen:
            raise ValueError(f"duplicate question id: {q.id!r}")
        seen.add(q.id)
        if q.section not in SECTIONS:
            raise ValueError(f"{q.id}: unknown section {q.section!r}")
        if len(q.choices) < 2:
            raise ValueError(f"{q.id}: needs at least two choices")
        keys = q.keys
        if len(set(keys)) != len(keys):
            raise ValueError(f"{q.id}: duplicate choice keys {keys}")
        if q.answer not in keys:
            raise ValueError(
                f"{q.id}: answer {q.answer!r} is not one of {keys}"
            )
        if not q.why.strip():
            raise ValueError(f"{q.id}: missing explanation")
    missing = [s for s in SECTIONS if s not in {q.section for q in questions}]
    if missing:
        raise ValueError(f"sections without a question: {missing}")


validate()


def public() -> dict:
    """Everything the browser may know: prompts, choices, no answers."""
    return {
        "sections": [
            {
                "id": sid,
                "title": SECTION_TITLES.get(sid, sid),
                "questions": [
                    q.public() for q in QUESTIONS if q.section == sid
                ],
            }
            for sid in SECTIONS
        ],
        "total": len(QUESTIONS),
        "xp_per_correct": XP_PER_CORRECT,
        "xp_per_retry": XP_PER_RETRY,
    }


#: XP for a correct answer on the first attempt / after a miss.
XP_PER_CORRECT = 10
XP_PER_RETRY = 4


def check(question_id: str, choice_key: str) -> dict:
    """Grade one attempt.

    Returns the verdict plus the explanation and the earned XP, so the client
    never has to guess and never receives the answer before answering.
    """
    question = BY_ID.get(question_id)
    if question is None:
        raise UnknownQuestion(f"unknown question: {question_id!r}")
    if choice_key not in question.keys:
        raise UnknownQuestion(
            f"unknown choice {choice_key!r} for question {question_id!r}"
        )
    correct = choice_key == question.answer
    return {
        "id": question.id,
        "correct": correct,
        "answer": question.answer,
        "why": question.why,
        "xp": XP_PER_CORRECT if correct else 0,
    }


def stats() -> dict:
    """Small summary used by the tests and the progress header."""
    return {
        "sections": len(SECTIONS),
        "questions": len(QUESTIONS),
        "per_section": {
            sid: sum(1 for q in QUESTIONS if q.section == sid)
            for sid in SECTIONS
        },
    }
