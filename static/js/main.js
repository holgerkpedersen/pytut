/* ============================================================
   Python 3.12 Tutorial — Interactive Code Editor (Pyodide)
   ============================================================ */

var pyodide = null;
var pyodideReady = false;

// ── Smooth-scroll navigation ────────────────────────────────
document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll('nav a').forEach(function (link) {
    link.addEventListener("click", function (e) {
      e.preventDefault();
      var targetId = this.getAttribute("href").substring(1);
      var target = document.getElementById(targetId);
      if (target) {
        target.scrollIntoView({ behavior: "smooth" });
      }
    });
  });

  // ── Scroll-spy for active nav link ────────────────────────
  var sections = document.querySelectorAll("section");
  var navLinks = document.querySelectorAll("nav a");
  window.addEventListener("scroll", function () {
    var current = "";
    sections.forEach(function (section) {
      if (window.pageYOffset >= section.offsetTop - 150) {
        current = section.getAttribute("id");
      }
    });
    navLinks.forEach(function (link) {
      link.style.background = "";
      link.style.color = "";
      if (link.getAttribute("href") === "#" + current) {
        link.style.background = "#667eea";
        link.style.color = "white";
      }
    });
  });

  // ── Transform code blocks into interactive editors ────────
  transformCodeBlocks();
  transformExerciseBoxes();

  // ── Load Pyodide ──────────────────────────────────────────
  loadPyodideModule();
});

// ── Detect if a block should stay static (non-interactive) ──
function isNonInteractive(block, codeText) {
  // Explicit data-type markers
  var dtype = block.getAttribute("data-type");
  if (dtype === "shell" || dtype === "repl" || dtype === "file-io") return true;

  // Shell commands: lines starting with common CLI patterns
  var lines = codeText.split("\n").filter(function (l) {
    return l.trim() && !l.trim().startsWith("#");
  });
  if (lines.length === 0) return false; // comment-only blocks are fine

  for (var i = 0; i < lines.length; i++) {
    var trimmed = lines[i].trim();
    // REPL prompts
    if (trimmed.startsWith(">>>") || trimmed.startsWith("...")) return true;
    // Shell commands
    if (/^(pip |python |\.\/|cd |ls |mkdir |rm )/.test(trimmed)) return true;
  }

  return false;
}

// ── Detect code that will hang (input() calls) ──────────────
function hasInputCalls(codeText) {
  // Match input( but not inside comments or strings (rough heuristic)
  var lines = codeText.split("\n");
  for (var i = 0; i < lines.length; i++) {
    var trimmed = lines[i].trim();
    if (trimmed.startsWith("#")) continue;
    if (/[^#]*\binput\s*\(/.test(trimmed)) return true;
  }
  return false;
}

// ── Transform <pre class="code-block"> → editable editor ────
function transformCodeBlocks() {
  document.querySelectorAll(".code-block").forEach(function (block) {
    var codeEl = block.querySelector("code");
    if (!codeEl) return;

    var codeText = codeEl.textContent;
    // Expected transcript, verified against real CPython by example_checker.py
    var expected = (block.getAttribute("data-output") || "").replace(/\r\n/g, "\n");

    // Keep non-interactive blocks as static display
    if (isNonInteractive(block, codeText)) {
      // Add a small badge to indicate it's not runnable
      var wrapper = document.createElement("div");
      wrapper.className = "code-editor-wrapper";

      var header = document.createElement("div");
      header.className = "code-editor-header";
      header.innerHTML = '<span class="dots"><span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span></span>' +
        '<span>Terminal / Reference</span>';

      var display = document.createElement("pre");
      display.style.cssText = "margin:0; padding:1rem; background:#2d2d2d; color:#f8f8f2; font-family:'Fira Code','Consolas',monospace; font-size:0.95rem; line-height:1.5; white-space:pre; overflow-x:auto;";
      display.textContent = codeText;

      wrapper.appendChild(header);
      wrapper.appendChild(display);

      // Show what this command / file produces, when the tutorial says so.
      if (expected) {
        var expectedBox = document.createElement("div");
        expectedBox.className = "output-box";
        var expectedLabel = document.createElement("div");
        expectedLabel.className = "output-label";
        expectedLabel.textContent = "Expected output";
        expectedBox.appendChild(expectedLabel);
        expectedBox.appendChild(document.createTextNode(expected));
        wrapper.appendChild(expectedBox);
      }

      block.parentNode.insertBefore(wrapper, block);
      block.remove();
      return;
    }

    // Build interactive editor wrapper
    var wrapper = document.createElement("div");
    wrapper.className = "code-editor-wrapper";

    // Title bar with traffic-light dots
    var header = document.createElement("div");
    header.className = "code-editor-header";
    header.innerHTML = '<span class="dots"><span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span></span>' +
      '<span>Python 3.12</span>';

    // Editable textarea (pre-filled with original code)
    var textarea = document.createElement("textarea");
    textarea.className = "code-textarea";
    textarea.spellcheck = false;
    textarea.value = codeText;

    // Handle Tab key → insert 4 spaces
    textarea.addEventListener("keydown", function (e) {
      if (e.key === "Tab") {
        e.preventDefault();
        var start = this.selectionStart;
        var end = this.selectionEnd;
        this.value = this.value.substring(0, start) + "    " + this.value.substring(end);
        this.selectionStart = this.selectionEnd = start + 4;
      }
    });

    // Run button
    var btn = document.createElement("button");
    btn.className = "run-btn";
    btn.innerHTML = '<span class="icon">&#9658;</span> Run Code';
    btn.disabled = true;
    btn.addEventListener("click", function () {
      runPython(textarea, output, inputArea, expected);
    });

    // Input simulation area (hidden until code uses input())
    var inputArea = document.createElement("div");
    inputArea.className = "input-simulation";
    inputArea.style.display = "none";
    inputArea.style.marginBottom = "0.5rem";
    inputArea.innerHTML = '<label style="font-size:0.85rem; color:#666;">Simulated stdin (one value per line, used sequentially for each input() call):</label>' +
      '<textarea class="input-simulation-text" placeholder="Enter values for input() calls, one per line&#10;Example:&#10;42&#10;hello world" style="width:100%; min-height:60px; font-family:monospace; font-size:0.9rem; padding:0.5rem; border:1px solid #ddd; border-radius:4px; resize:vertical;"></textarea>';

    // Output area (hidden until first run)
    var output = document.createElement("div");
    output.className = "output-box";
    output.style.display = "none";

    // Assemble: wrap the original block inside our wrapper
    wrapper.appendChild(header);
    wrapper.appendChild(textarea);

    // Replace old block with new wrapper
    block.parentNode.insertBefore(wrapper, block);
    block.remove();

    // Add input area + button + output after wrapper
    var btnRow = document.createElement("div");
    btnRow.style.marginBottom = "0.5rem";
    wrapper.parentNode.insertBefore(inputArea, wrapper.nextSibling);
    wrapper.parentNode.insertBefore(btnRow, inputArea.nextSibling);
    btnRow.appendChild(btn);
    wrapper.parentNode.insertBefore(output, btnRow.nextSibling);
  });
}

// ── Transform exercise boxes into editors ───────────────────
function transformExerciseBoxes() {
  document.querySelectorAll(".exercise-box").forEach(function (box) {
    // Extract the exercise text
    var strongEl = box.querySelector("strong");
    var label = "✏️ Exercise";
    if (strongEl && strongEl.nextSibling) {
      label = "✏️ " + strongEl.nextSibling.textContent.trim();
    }

    var wrapper = document.createElement("div");
    wrapper.className = "exercise-editor-wrapper";

    // Label & hint
    var labelText = document.createElement("div");
    labelText.className = "exercise-label";
    labelText.textContent = label;

    var hint = document.createElement("div");
    hint.className = "exercise-hint";
    hint.textContent = "Type your solution below and click Run to test it.";

    // Editable textarea (empty — user writes their own code)
    var textarea = document.createElement("textarea");
    textarea.className = "code-textarea";
    textarea.spellcheck = false;
    textarea.placeholder = "# Write your Python code here...";
    textarea.style.minHeight = "80px";

    // Tab key handling
    textarea.addEventListener("keydown", function (e) {
      if (e.key === "Tab") {
        e.preventDefault();
        var start = this.selectionStart;
        var end = this.selectionEnd;
        this.value = this.value.substring(0, start) + "    " + this.value.substring(end);
        this.selectionStart = this.selectionEnd = start + 4;
      }
    });

    // Run button
    var btn = document.createElement("button");
    btn.className = "run-btn";
    btn.innerHTML = '<span class="icon">&#9658;</span> Run Code';
    btn.disabled = true;
    btn.addEventListener("click", function () {
      runPython(textarea, output, inputArea);
    });

    // Input simulation area (hidden until code uses input())
    var inputArea = document.createElement("div");
    inputArea.className = "input-simulation";
    inputArea.style.display = "none";
    inputArea.style.marginBottom = "0.5rem";
    inputArea.innerHTML = '<label style="font-size:0.85rem; color:#666;">Simulated stdin (one value per line, used sequentially for each input() call):</label>' +
      '<textarea class="input-simulation-text" placeholder="Enter values for input() calls, one per line&#10;Example:&#10;42&#10;hello world" style="width:100%; min-height:60px; font-family:monospace; font-size:0.9rem; padding:0.5rem; border:1px solid #ddd; border-radius:4px; resize:vertical;"></textarea>';

    // Output area
    var output = document.createElement("div");
    output.className = "output-box";
    output.style.display = "none";

    wrapper.appendChild(labelText);
    wrapper.appendChild(hint);
    wrapper.appendChild(textarea);

    box.parentNode.insertBefore(wrapper, box);
    box.remove();

    // Button + output after wrapper
    var btnRow = document.createElement("div");
    btnRow.style.marginBottom = "0.5rem";
    wrapper.parentNode.insertBefore(inputArea, wrapper.nextSibling);
    wrapper.parentNode.insertBefore(btnRow, inputArea.nextSibling);
    btnRow.appendChild(btn);
    wrapper.parentNode.insertBefore(output, btnRow.nextSibling);
  });
}

// ── Load Pyodide from CDN ───────────────────────────────────
function loadPyodideModule() {
  var statusEl = document.getElementById("pyodide-status");

  // Dynamically create the script tag for pyodide.js (bootstrap loader)
  var script = document.createElement("script");
  script.src = "https://cdn.jsdelivr.net/pyodide/v0.27.1/full/pyodide.js";
  script.onload = function () {
    initPyodide();
  };
  script.onerror = function () {
    if (statusEl) {
      statusEl.textContent = "⚠ Failed to load Python runtime";
      statusEl.className = "error";
      statusEl.style.background = "#ffebee";
      statusEl.style.color = "#c62828";
    }
  };
  document.head.appendChild(script);

  // Also need the data files — Pyodide loads them automatically from CDN indexURL
}

async function initPyodide() {
  var statusEl = document.getElementById("pyodide-status");
  if (statusEl) {
    statusEl.textContent = "⏳ Loading Python runtime…";
    statusEl.className = "loading";
  }

  try {
    pyodide = await loadPyodide({ indexURL: "https://cdn.jsdelivr.net/pyodide/v0.27.1/full/" });
    pyodideReady = true;

    // Enable all run buttons
    document.querySelectorAll(".run-btn").forEach(function (btn) {
      btn.disabled = false;
    });

    if (statusEl) {
      statusEl.textContent = "✓ Python ready";
      statusEl.className = "ready";
    }
  } catch (err) {
    console.error("Pyodide init failed:", err);
    if (statusEl) {
      statusEl.textContent = "⚠ Python runtime error";
      statusEl.style.background = "#ffebee";
      statusEl.style.color = "#c62828";
    }
  }
}

// ── Execute Python code via Pyodide ─────────────────────────
async function runPython(textarea, output, inputArea, expected) {
  if (!pyodideReady) return;

  var code = textarea.value.trim();
  if (!code) {
    showOutput(output, "# Nothing to run — type some Python first!", false);
    return;
  }

  // Check if code uses input() — if so, show the input simulation area
  var usesInput = hasInputCalls(code);
  if (usesInput && inputArea) {
    inputArea.style.display = "block";
  } else if (inputArea) {
    inputArea.style.display = "none";
  }

  // Parse simulated stdin values (one per line)
  var inputValues = [];
  if (usesInput && inputArea) {
    var inputTextarea = inputArea.querySelector(".input-simulation-text");
    if (inputTextarea && inputTextarea.value.trim()) {
      inputValues = inputTextarea.value.split("\n").map(function(v) { return v.trim(); }).filter(function(v) { return v !== ""; });
    }
  }

  // Show "running" state
  output.style.display = "block";
  output.classList.remove("error");
  var labelEl = document.createElement("div");
  labelEl.className = "output-label";
  labelEl.textContent = "Running…";
  output.innerHTML = "";
  output.appendChild(labelEl);

  try {
    // Capture stdout into a per-execution buffer.
    // A Pyodide "batched" handler is called once per complete line with the
    // newline REMOVED (docs/usage/streams.md), so the newline has to be put
    // back here. Pushing the raw msg and joining with "" later would glue
    // every line together ("14HelloPython!...").
    var outputBuffer = [];
    pyodide.setStdout({ batched: function (msg) { outputBuffer.push(msg + "\n"); } });

    // Inject custom input() function that reads from our simulated stdin queue
    var inputIndex = 0;
    pyodide.globals.set("input", function (prompt) {
      // A real terminal writes the prompt with NO newline, then echoes the
      // typed answer followed by one. The buffer entries below reproduce that
      // shape exactly, so the transcript matches a terminal byte for byte.
      if (prompt !== undefined) {
        outputBuffer.push(String(prompt));
      }
      if (inputIndex < inputValues.length) {
        var val = inputValues[inputIndex++];
        outputBuffer.push(val + "\n"); // echo the input like real terminal
        return val;
      }
      // No more simulated input — return empty string (like EOF)
      return "";
    });

    // Run the code
    await pyodide.runPythonAsync(code);

    // Display captured output
    if (outputBuffer.length > 0) {
      showOutput(output, outputBuffer.join(""), false);
    } else {
      showOutput(output, "# Code executed successfully (no output)", false);
    }

    // Compare against the tutorial's expected transcript, when one exists.
    if (expected) {
      showMatchNote(output, outputBuffer.join(""), expected);
    }
  } catch (err) {
    // Show Python traceback / error message
    var errorMsg = err.message || String(err);

    // Clean up the error — Pyodide gives verbose tracebacks
    var lines = errorMsg.split("\n");
    var cleanLines = [];
    for (var i = 0; i < lines.length; i++) {
      if (lines[i].trim() && !lines[i].includes("pyodide") && !lines[i].includes("asyncToPromise")) {
        cleanLines.push(lines[i]);
      }
    }
    // If we filtered too much, fall back to original
    var displayError = cleanLines.length > 0 ? cleanLines.join("\n") : errorMsg;

    showOutput(output, "❌ Error:\n" + displayError, true);
  }
}

function showOutput(el, text, isError) {
  el.style.display = "block";
  el.innerHTML = "";

  var labelEl = document.createElement("div");
  labelEl.className = "output-label";
  labelEl.textContent = isError ? "Error" : "Output";
  el.appendChild(labelEl);

  var textNode = document.createTextNode(text);
  el.appendChild(textNode);

  if (isError) {
    el.classList.add("error");
  } else {
    el.classList.remove("error");
  }

  // Auto-scroll to bottom of output
  el.scrollTop = el.scrollHeight;
}

// Normalise a transcript for comparison: trim trailing spaces on each line
// and drop trailing blank lines (same rule as example_checker._norm).
function normaliseOutput(text) {
  var lines = String(text).replace(/\r\n/g, "\n").split("\n");
  for (var i = 0; i < lines.length; i++) {
    lines[i] = lines[i].replace(/\s+$/, "");
  }
  while (lines.length && !lines[lines.length - 1]) {
    lines.pop();
  }
  return lines.join("\n");
}

// Append a matching/mismatching note when the tutorial documents an output.
function showMatchNote(el, actual, expected) {
  var note = document.createElement("div");
  note.className = "output-match";

  if (!normaliseOutput(actual)) {
    // Silent block: nothing to compare against a written explanation.
    return;
  }

  // Placeholders are descriptive notes like "[Terminal command]" or
  // "[Random values ...]", not transcripts (same rule as
  // example_checker.Block.is_placeholder). Comparing against them is wrong.
  if (String(expected).replace(/^\s+/, "").charAt(0) === "[") {
    return;
  }

  if (normaliseOutput(actual) === normaliseOutput(expected)) {
    note.textContent = "✔ Matches the expected output";
    note.style.color = "#2e7d32";
  } else {
    note.textContent = "≠ Differs from the expected output:\n" + expected;
    note.style.color = "#c62828";
    note.style.whiteSpace = "pre-wrap";
  }
  el.appendChild(note);
  el.scrollTop = el.scrollHeight;
}
