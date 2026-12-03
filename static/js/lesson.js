// Brilliant-style lesson layer for the Python tutorial.
//
// The Brilliant learning loop is: short lesson step -> one small question ->
// immediate feedback -> visible progress. The tutorial already has the
// explanation half (sections + runnable code). This file adds the practice
// half: a progress rail, XP/streak, and one comprehension check per section
// graded by the server (/api/quiz/check) so answers stay out of the browser.
//
// Everything degrades gracefully: if the quiz API is unreachable the lesson
// still reads fine, and if localStorage is blocked nothing is remembered but
// the session still works.

(function () {
  "use strict";

  var STORAGE_KEY = "pytut.lesson.v1";
  var REDUCED_MOTION = window.matchMedia
    ? window.matchMedia("(prefers-reduced-motion: reduce)").matches
    : false;

  var state = {
    xp: 0,
    streak: 0,
    best: 0,
    answers: {} // questionId -> "correct" | "wrong"
  };

  var catalog = null; // populated from /api/quiz
  var railEl = null;
  var xpEl = null;
  var streakEl = null;
  var barEl = null;
  var barFillEl = null;

  // ── Persistence (never throws) ───────────────────────────────
  function safeStorage() {
    try {
      var probe = "__probe__";
      window.localStorage.setItem(probe, "1");
      window.localStorage.removeItem(probe);
      return window.localStorage;
    } catch (err) {
      return null; // private mode / disabled storage
    }
  }

  var store = safeStorage();

  function loadState() {
    if (!store) {
      return;
    }
    try {
      var raw = store.getItem(STORAGE_KEY);
      if (!raw) {
        return;
      }
      var parsed = JSON.parse(raw);
      if (typeof parsed.xp === "number" && isFinite(parsed.xp)) {
        state.xp = Math.max(0, Math.floor(parsed.xp));
      }
      if (typeof parsed.streak === "number") {
        state.streak = Math.max(0, Math.floor(parsed.streak));
      }
      if (typeof parsed.best === "number") {
        state.best = Math.max(0, Math.floor(parsed.best));
      }
      if (parsed.answers && typeof parsed.answers === "object") {
        state.answers = parsed.answers;
      }
    } catch (err) {
      // Corrupt payload: start fresh rather than crash the lesson.
      state = { xp: 0, streak: 0, best: 0, answers: {} };
    }
  }

  function saveState() {
    if (!store) {
      return;
    }
    try {
      store.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch (err) {
      // Quota or disabled storage: progress is simply not persisted.
    }
  }

  // ── Progress model ───────────────────────────────────────────
  function allQuestions() {
    if (!catalog) {
      return [];
    }
    var out = [];
    catalog.sections.forEach(function (section) {
      section.questions.forEach(function (q) {
        out.push({ question: q, section: section });
      });
    });
    return out;
  }

  function sectionProgress(sectionId) {
    if (!catalog) {
      return { done: 0, total: 0 };
    }
    var done = 0;
    var total = 0;
    catalog.sections.forEach(function (section) {
      if (section.id !== sectionId) {
        return;
      }
      section.questions.forEach(function (q) {
        total += 1;
        if (state.answers[q.id] === "correct") {
          done += 1;
        }
      });
    });
    return { done: done, total: total };
  }

  function totalProgress() {
    var all = allQuestions();
    var done = all.filter(function (entry) {
      return state.answers[entry.question.id] === "correct";
    }).length;
    return { done: done, total: all.length };
  }

  // ── Rendering the progress chrome ────────────────────────────
  function buildChrome() {
    var nav = document.querySelector("nav");
    if (!nav) {
      return;
    }

    var wrap = document.createElement("div");
    wrap.className = "lesson-hud";
    wrap.setAttribute("role", "status");
    wrap.setAttribute("aria-live", "polite");

    var progress = document.createElement("div");
    progress.className = "hud-progress";
    barEl = document.createElement("div");
    barEl.className = "hud-bar";
    barEl.setAttribute("role", "progressbar");
    barEl.setAttribute("aria-valuemin", "0");
    barEl.setAttribute("aria-valuemax", "100");
    barEl.setAttribute("aria-valuenow", "0");
    barFillEl = document.createElement("div");
    barFillEl.className = "hud-bar-fill";
    barEl.appendChild(barFillEl);
    progress.appendChild(barEl);

    var meta = document.createElement("div");
    meta.className = "hud-meta";

    xpEl = document.createElement("span");
    xpEl.className = "hud-xp";
    xpEl.innerHTML = '<span class="hud-icon">⚡</span> <span class="hud-value">0</span> XP';

    streakEl = document.createElement("span");
    streakEl.className = "hud-streak";
    streakEl.innerHTML = '<span class="hud-icon">🔥</span> <span class="hud-value">0</span> streak';

    meta.appendChild(xpEl);
    meta.appendChild(streakEl);
    progress.appendChild(meta);
    wrap.appendChild(progress);
    nav.appendChild(wrap);

    buildRail();
    renderChrome();
  }

  function buildRail() {
    railEl = document.createElement("aside");
    railEl.className = "lesson-rail";
    railEl.setAttribute("aria-label", "Lesson progress");

    catalog.sections.forEach(function (section, index) {
      var dot = document.createElement("a");
      dot.className = "rail-dot";
      dot.href = "#" + section.id;
      dot.setAttribute("data-section", section.id);
      dot.setAttribute("title", section.title);
      dot.innerHTML =
        '<span class="rail-index">' + (index + 1) + "</span>" +
        '<span class="rail-label">' + section.title + "</span>";
      railEl.appendChild(dot);
    });

    document.body.appendChild(railEl);
  }

  function renderChrome() {
    var overall = totalProgress();
    var pct = overall.total ? Math.round((overall.done / overall.total) * 100) : 0;

    if (barFillEl) {
      barFillEl.style.width = pct + "%";
    }
    if (barEl) {
      barEl.setAttribute("aria-valuenow", String(pct));
      barEl.setAttribute("title", overall.done + " of " + overall.total + " checks complete");
    }
    if (xpEl) {
      xpEl.querySelector(".hud-value").textContent = String(state.xp);
    }
    if (streakEl) {
      streakEl.querySelector(".hud-value").textContent = String(state.streak);
      streakEl.classList.toggle("is-hot", state.streak >= 3);
    }
    if (railEl) {
      Array.prototype.forEach.call(railEl.children, function (dot) {
        var sec = sectionProgress(dot.getAttribute("data-section"));
        var complete = sec.total > 0 && sec.done === sec.total;
        dot.classList.toggle("is-complete", complete);
        dot.classList.toggle("is-started", sec.done > 0 && !complete);
      });
    }
  }

  // ── Feedback animation (respects reduced motion) ────────────
  function pulse(el, kind) {
    if (REDUCED_MOTION || !el || !el.animate) {
      return;
    }
    var frames =
      kind === "wrong"
        ? [
            { transform: "translateX(0)" },
            { transform: "translateX(-6px)" },
            { transform: "translateX(6px)" },
            { transform: "translateX(0)" }
          ]
        : [
            { transform: "scale(1)" },
            { transform: "scale(1.03)" },
            { transform: "scale(1)" }
          ];
    el.animate(frames, { duration: kind === "wrong" ? 260 : 200, easing: "ease-out" });
  }

  function floatXp(anchor, amount) {
    if (REDUCED_MOTION || !document.body) {
      return;
    }
    var badge = document.createElement("span");
    badge.className = "xp-float";
    badge.textContent = "+" + amount + " XP";
    var rect = anchor.getBoundingClientRect();
    badge.style.top = rect.top + window.scrollY + "px";
    badge.style.left = rect.left + rect.width / 2 + "px";
    document.body.appendChild(badge);
    if (badge.animate) {
      var anim = badge.animate(
        [
          { transform: "translate(-50%, 0) scale(0.85)", opacity: 0 },
          { transform: "translate(-50%, -18px) scale(1)", opacity: 1, offset: 0.35 },
          { transform: "translate(-50%, -56px) scale(1)", opacity: 0 }
        ],
        { duration: 1100, easing: "ease-out" }
      );
      anim.onfinish = function () {
        if (badge.parentNode) {
          badge.parentNode.removeChild(badge);
        }
      };
    } else {
      badge.parentNode.removeChild(badge);
    }
  }

  // ── Quiz card construction ──────────────────────────────────
  function buildQuizCard(question, section) {
    var card = document.createElement("div");
    card.className = "quiz-card";
    card.setAttribute("data-question", question.id);
    card.setAttribute("data-section", section.id);

    var eyebrow = document.createElement("div");
    eyebrow.className = "quiz-eyebrow";
    eyebrow.textContent = "Check your understanding";
    card.appendChild(eyebrow);

    var prompt = document.createElement("p");
    prompt.className = "quiz-prompt";
    prompt.textContent = question.prompt;
    card.appendChild(prompt);

    var list = document.createElement("div");
    list.className = "quiz-choices";
    list.setAttribute("role", "group");
    list.setAttribute("aria-labelledby", "quiz-" + question.id + "-prompt");
    prompt.id = "quiz-" + question.id + "-prompt";

    question.choices.forEach(function (choice, index) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "quiz-choice";
      btn.setAttribute("data-choice", choice.key);
      btn.innerHTML =
        '<span class="choice-key">' + (index + 1) + "</span>" +
        '<span class="choice-label"></span>';
      btn.querySelector(".choice-label").textContent = choice.label;
      btn.addEventListener("click", function () {
        answer(card, question, choice.key, btn);
      });
      list.appendChild(btn);
    });
    card.appendChild(list);

    var feedback = document.createElement("div");
    feedback.className = "quiz-feedback";
    feedback.setAttribute("aria-live", "polite");
    card.appendChild(feedback);

    return card;
  }

  function renderAnswered(card, question, choiceKey, wasCorrect) {
    var list = card.querySelector(".quiz-choices");
    Array.prototype.forEach.call(list.children, function (btn) {
      btn.disabled = true;
      var key = btn.getAttribute("data-choice");
      if (key === question.answer) {
        btn.classList.add("is-answer");
      }
      if (key === choiceKey && !wasCorrect) {
        btn.classList.add("is-wrong");
      }
      if (key === choiceKey && wasCorrect) {
        btn.classList.add("is-correct");
      }
    });
    card.classList.add(wasCorrect ? "is-solved" : "is-missed");
  }

  function showFeedback(card, payload, wasCorrect) {
    var feedback = card.querySelector(".quiz-feedback");
    if (!feedback) {
      return;
    }
    feedback.innerHTML = "";
    feedback.className = "quiz-feedback " + (wasCorrect ? "ok" : "bad");

    var verdict = document.createElement("div");
    verdict.className = "feedback-verdict";
    verdict.textContent = wasCorrect ? "✔ Correct" : "✕ Not quite";
    feedback.appendChild(verdict);

    var why = document.createElement("div");
    why.className = "feedback-why";
    why.textContent = payload.why || "";
    feedback.appendChild(why);

    if (!wasCorrect) {
      var retry = document.createElement("button");
      retry.type = "button";
      retry.className = "retry-btn";
      retry.textContent = "Try again";
      retry.addEventListener("click", function () {
        resetCard(card);
      });
      feedback.appendChild(retry);
    }
    feedback.style.display = "block";
  }

  function resetCard(card) {
    card.classList.remove("is-missed", "is-solved");
    Array.prototype.forEach.call(
      card.querySelectorAll(".quiz-choice"),
      function (btn) {
        btn.disabled = false;
        btn.classList.remove("is-answer", "is-wrong", "is-correct");
      }
    );
    var feedback = card.querySelector(".quiz-feedback");
    if (feedback) {
      feedback.innerHTML = "";
      feedback.style.display = "none";
    }
  }

  function answer(card, question, choiceKey, btn) {
    var firstAttempt = !state.answers[question.id];

    fetch("/api/quiz/check", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id: question.id, choice: choiceKey })
    })
      .then(function (resp) {
        if (!resp.ok) {
          throw new Error("HTTP " + resp.status);
        }
        return resp.json();
      })
      .then(function (payload) {
        var wasCorrect = !!payload.correct;

        if (wasCorrect) {
          var gained = firstAttempt
            ? catalog.xp_per_correct
            : catalog.xp_per_retry;
          state.xp += gained;
          state.streak += 1;
          state.best = Math.max(state.best, state.streak);
          state.answers[question.id] = "correct";
          floatXp(btn, gained);
        } else {
          state.streak = 0;
          // Remember the miss so a later correct answer is worth less, but
          // do not mark the question as complete.
          if (!state.answers[question.id]) {
            state.answers[question.id] = "wrong";
          }
        }

        renderAnswered(card, question, choiceKey, wasCorrect);
        showFeedback(card, payload, wasCorrect);
        pulse(card, wasCorrect ? "right" : "wrong");
        saveState();
        renderChrome();
        celebrateIfDone();
      })
      .catch(function () {
        // Offline or server error: tell the learner instead of failing mute.
        var feedback = card.querySelector(".quiz-feedback");
        if (feedback) {
          feedback.className = "quiz-feedback bad";
          feedback.textContent =
            "Could not reach the checker. Is the Flask server still running?";
          feedback.style.display = "block";
        }
        Array.prototype.forEach.call(
          card.querySelectorAll(".quiz-choice"),
          function (b) {
            b.disabled = false;
          }
        );
      });
  }

  // ── Completion celebration ──────────────────────────────────
  var celebrated = false;

  function celebrateIfDone() {
    if (celebrated || !catalog) {
      return;
    }
    var overall = totalProgress();
    if (!overall.total || overall.done < overall.total) {
      return;
    }
    celebrated = true;

    var banner = document.createElement("div");
    banner.className = "lesson-complete";
    banner.innerHTML =
      '<div class="complete-title">🎉 Course complete</div>' +
      '<div class="complete-text"></div>';
    banner.querySelector(".complete-text").textContent =
      "You finished every check with " + state.xp + " XP and a best streak of " +
      state.best + " in a row.";
    document.body.appendChild(banner);
    if (!REDUCED_MOTION) {
      banner.classList.add("is-animated");
    }
  }

  // ── Keyboard support (1-4 / a-d) ────────────────────────────
  function wireKeyboard() {
    document.addEventListener("keydown", function (event) {
      if (event.altKey || event.ctrlKey || event.metaKey) {
        return;
      }
      var tag = (event.target.tagName || "").toLowerCase();
      if (tag === "textarea" || tag === "input") {
        return; // the code editor owns the keyboard
      }
      var cards = document.querySelectorAll(".quiz-card");
      for (var i = 0; i < cards.length; i += 1) {
        var card = cards[i];
        if (card.classList.contains("is-solved")) {
          continue;
        }
        var rect = card.getBoundingClientRect();
        if (rect.top > window.innerHeight * 0.6 || rect.bottom < 0) {
          continue; // only the card you are reading
        }
        var index = parseInt(event.key, 10);
        var letters = "abcd";
        var letterIndex = letters.indexOf(String(event.key).toLowerCase());
        if (isNaN(index) && letterIndex !== -1) {
          index = letterIndex + 1;
        }
        if (isNaN(index) || index < 1) {
          return;
        }
        var btn = card.querySelector(
          '.quiz-choice:nth-child(' + index + ")"
        );
        if (btn && !btn.disabled) {
          event.preventDefault();
          btn.click();
        }
        return;
      }
    });
  }

  // ── Boot ────────────────────────────────────────────────────
  function mount() {
    loadState();
    fetch("/api/quiz")
      .then(function (resp) {
        if (!resp.ok) {
          throw new Error("HTTP " + resp.status);
        }
        return resp.json();
      })
      .then(function (payload) {
        catalog = payload;
        buildChrome();
        wireKeyboard();

        catalog.sections.forEach(function (section) {
          var host = document.getElementById(section.id);
          if (!host || !section.questions.length) {
            return;
          }
          var mountPoint = document.createElement("div");
          mountPoint.className = "quiz-mount";
          section.questions.forEach(function (question) {
            var card = buildQuizCard(question, section);
            mountPoint.appendChild(card);
            if (state.answers[question.id] === "correct") {
              card.classList.add("is-solved");
              var list = card.querySelector(".quiz-choices");
              Array.prototype.forEach.call(list.children, function (btn) {
                btn.disabled = true;
                if (btn.getAttribute("data-choice") === question.answer) {
                  btn.classList.add("is-answer", "is-correct");
                }
              });
              var feedback = card.querySelector(".quiz-feedback");
              feedback.className = "quiz-feedback ok";
              feedback.innerHTML =
                '<div class="feedback-verdict">✔ Already solved</div>';
              feedback.style.display = "block";
            }
          });
          host.appendChild(mountPoint);
        });

        renderChrome();
        celebrateIfDone();
      })
      .catch(function () {
        // No API: the tutorial is still fully readable without the checks.
        return null;
      });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mount);
  } else {
    mount();
  }
})();
