"""Tests for the Brilliant-style lesson layer.

Two invariants matter here:

1. The answer key must never reach the browser. ``/api/quiz`` ships prompts
   and choices only; grading happens in ``/api/quiz/check``. A leak would let
   the learner (or anyone with devtools) read the answers up front, which
   defeats the whole point of interleaved practice.
2. Every section of the tutorial must have a check, and every check must be
   consistent (valid answer key, unique id, explanation present).
"""

import json
import re
import unittest

from app import app
import quiz


class TestQuestionBank(unittest.TestCase):
    def test_bank_is_self_consistent(self):
        quiz.validate()  # raises on any inconsistency

    def test_every_section_has_at_least_one_question(self):
        covered = {q.section for q in quiz.QUESTIONS}
        self.assertEqual(set(quiz.SECTIONS) - covered, set())

    def test_no_question_belongs_to_an_unknown_section(self):
        for q in quiz.QUESTIONS:
            with self.subTest(question=q.id):
                self.assertIn(q.section, quiz.SECTIONS)

    def test_ids_are_unique(self):
        ids = [q.id for q in quiz.QUESTIONS]
        self.assertEqual(len(ids), len(set(ids)))

    def test_answers_are_valid_choice_keys(self):
        for q in quiz.QUESTIONS:
            with self.subTest(question=q.id):
                self.assertIn(q.answer, q.keys)

    def test_validate_rejects_a_bad_answer_key(self):
        broken = quiz.Question(
            id="broken",
            section="loops",
            prompt="?",
            choices=(("a", "A"), ("b", "B")),
            answer="z",  # not a choice
            why="because",
        )
        with self.assertRaises(ValueError):
            quiz.validate((broken,))

    def test_validate_rejects_a_duplicate_id(self):
        q = quiz.QUESTIONS[0]
        with self.assertRaises(ValueError):
            quiz.validate((q, q))

    def test_validate_rejects_a_section_without_a_question(self):
        q = quiz.QUESTIONS[0]
        with self.assertRaises(ValueError):
            quiz.validate((q,))


class TestQuizApiDoesNotLeakAnswers(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_public_payload_omits_the_answer(self):
        payload = self.client.get("/api/quiz").get_json()
        blob = json.dumps(payload)
        for needle in ('"answer"', '"why"'):
            self.assertNotIn(needle, blob, f"{needle} leaked to the client")

    def test_public_payload_carries_every_question(self):
        payload = self.client.get("/api/quiz").get_json()
        shipped = {
            q["id"]
            for section in payload["sections"]
            for q in section["questions"]
        }
        self.assertEqual(shipped, {q.id for q in quiz.QUESTIONS})

    def test_choices_carry_keys_and_labels_only(self):
        payload = self.client.get("/api/quiz").get_json()
        for section in payload["sections"]:
            for question in section["questions"]:
                for choice in question["choices"]:
                    self.assertEqual(set(choice), {"key", "label"})


class TestQuizChecking(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_correct_answer_scores_xp(self):
        q = quiz.QUESTIONS[0]
        resp = self.client.post(
            "/api/quiz/check", json={"id": q.id, "choice": q.answer}
        )
        body = resp.get_json()
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(body["correct"])
        self.assertEqual(body["xp"], quiz.XP_PER_CORRECT)
        self.assertEqual(body["why"], q.why)

    def test_wrong_answer_scores_nothing_but_explains(self):
        q = quiz.QUESTIONS[0]
        wrong = next(k for k in q.keys if k != q.answer)
        resp = self.client.post("/api/quiz/check", json={"id": q.id, "choice": wrong})
        body = resp.get_json()
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(body["correct"])
        self.assertEqual(body["xp"], 0)
        self.assertEqual(body["answer"], q.answer)
        self.assertTrue(body["why"])

    def test_unknown_question_is_404(self):
        resp = self.client.post(
            "/api/quiz/check", json={"id": "does-not-exist", "choice": "a"}
        )
        self.assertEqual(resp.status_code, 404)
        self.assertIn("unknown question", resp.get_json()["error"])

    def test_unknown_choice_is_404(self):
        q = quiz.QUESTIONS[0]
        resp = self.client.post("/api/quiz/check", json={"id": q.id, "choice": "zzz"})
        self.assertEqual(resp.status_code, 404)

    def test_malformed_body_is_400(self):
        for bad in ({}, {"id": 1, "choice": "a"}, {"id": "x"}):
            with self.subTest(body=bad):
                resp = self.client.post("/api/quiz/check", json=bad)
                self.assertEqual(resp.status_code, 400)

    def test_missing_json_body_is_400_not_500(self):
        resp = self.client.post("/api/quiz/check", data="not json")
        self.assertEqual(resp.status_code, 400)


class TestLessonAssets(unittest.TestCase):
    def test_index_links_the_lesson_assets(self):
        body = app.test_client().get("/").get_data(as_text=True)
        self.assertIn("/static/css/lesson.css", body)
        self.assertIn("/static/js/lesson.js", body)

    def test_assets_are_served(self):
        client = app.test_client()
        for path in ("/static/css/lesson.css", "/static/js/lesson.js"):
            with self.subTest(path=path):
                resp = client.get(path)
                self.assertEqual(resp.status_code, 200)

    def test_every_quiz_section_anchor_exists_in_the_page(self):
        """The progress rail links to #<section>; a missing anchor dead-ends."""
        body = app.test_client().get("/").get_data(as_text=True)
        anchors = set(re.findall(r'<section id="([^"]+)"', body))
        self.assertEqual(set(quiz.SECTIONS) - anchors, set())

    def test_no_section_has_two_elements_with_the_same_id(self):
        """Regression: duplicate ids made the rail jump to the wrong place."""
        body = app.test_client().get("/").get_data(as_text=True)
        ids = re.findall(r'\sid="([^"]+)"', body)
        duplicates = sorted({i for i in ids if ids.count(i) > 1})
        self.assertEqual(duplicates, [], f"duplicate element ids: {duplicates}")


if __name__ == "__main__":
    unittest.main()
