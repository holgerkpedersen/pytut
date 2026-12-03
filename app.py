from flask import Flask, jsonify, render_template, request

import quiz

app = Flask(__name__)


@app.route("/")
def index():
    return render_template(
        "index.html",
        sections=quiz.SECTIONS,
        section_titles=quiz.SECTION_TITLES,
        question_total=len(quiz.QUESTIONS),
    )


@app.route("/api/quiz")
def api_quiz():
    """Prompts and choices only -- correct answers never leave the server."""
    return jsonify(quiz.public())


@app.route("/api/quiz/check", methods=["POST"])
def api_quiz_check():
    """Grade a single attempt and return the explanation."""
    payload = request.get_json(silent=True) or {}
    question_id = payload.get("id")
    choice = payload.get("choice")
    if not isinstance(question_id, str) or not isinstance(choice, str):
        return jsonify({"error": "expected {id, choice} as strings"}), 400
    try:
        return jsonify(quiz.check(question_id, choice))
    except quiz.UnknownQuestion as exc:
        # KeyError.__str__ wraps the message in quotes; report it plainly.
        return jsonify({"error": exc.args[0] if exc.args else "unknown"}), 404


if __name__ == "__main__":
    app.run(debug=True, port=5000)
