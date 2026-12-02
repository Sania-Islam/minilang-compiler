# ==========================================
# MiniLang Compiler Studio: web interface
#   py -m pip install flask
#   py app.py            then open http://127.0.0.1:5000
# ==========================================

import io
import json
from contextlib import redirect_stdout

from flask import Flask, jsonify, request

from compiler import compile_full, run_c
from ast_nodes import print_ast


app = Flask(__name__)

SAMPLES = {
    "Factorial": "func fact(n) {\n    if (n <= 1) { return 1; }\n    return n * fact(n - 1);\n}\n\nlet x = 5;\nprint(fact(x));\n",
    "While loop": "let i = 1;\nlet sum = 0;\nwhile (i <= 10) {\n    sum = sum + i;\n    i = i + 1;\n}\nprint(sum);\n",
    "Else if": "func grade(score) {\n    if (score >= 90) { return 4; }\n    else if (score >= 80) { return 3; }\n    else { return 1; }\n}\n\nprint(grade(85));\n",
    "Constant folding": "let a = 2 * 3 + 4;\nlet b = (10 - 4) / 3;\nprint(a + b);\nif (1 > 2) { print(0); } else { print(1); }\n",
    "Semantic errors": "let a = 1;\nlet a = 2;\nprint(c);\nprint(foo(2));\nlet z = 10 / 0;\n",
    "Syntax error": "let x = 5\nprint(x);\n",
}

PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MiniLang Compiler Studio</title>
<style>
  :root { --bg:#f6f7f9; --card:#fff; --line:#d9dce1; --text:#1c2330; --muted:#6a7383;
          --accent:#1f4fd8; --ok:#17803d; --bad:#b42318; --warn:#9a6700; }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--text);
         font-family:system-ui,-apple-system,"Segoe UI",Arial,sans-serif; }
  header { padding:16px 24px; background:#14213d; color:#fff; }
  header h1 { margin:0; font-size:20px; font-weight:600; }
  header p { margin:2px 0 0; font-size:13px; color:#b9c2d6; }
  main { max-width:1280px; margin:0 auto; padding:16px 24px 32px; }
  .bar { display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin-bottom:12px; }
  button, select { font:inherit; font-size:14px; padding:7px 14px; border-radius:6px;
                   border:1px solid var(--line); background:var(--card); color:var(--text); cursor:pointer; }
  button.primary { background:var(--accent); border-color:var(--accent); color:#fff; }
  button:hover { filter:brightness(.96); }
  #status { margin-left:auto; font-size:13px; color:var(--muted); }
  .grid { display:grid; grid-template-columns:1fr 1fr; gap:16px; }
  @media (max-width:900px) { .grid { grid-template-columns:1fr; } }
  .card { background:var(--card); border:1px solid var(--line); border-radius:10px; overflow:hidden; }
  .card h2 { margin:0; padding:10px 14px; font-size:13px; font-weight:600; color:var(--muted);
             border-bottom:1px solid var(--line); text-transform:uppercase; letter-spacing:.04em; }
  textarea, pre { margin:0; width:100%; height:480px; padding:14px; border:0; outline:0; resize:vertical;
                  font:13px/1.55 ui-monospace,Consolas,"Courier New",monospace; color:var(--text); background:var(--card); }
  pre { overflow:auto; white-space:pre; }
  .tabs { display:flex; flex-wrap:wrap; border-bottom:1px solid var(--line); }
  .tabs button { border:0; border-radius:0; background:transparent; padding:10px 14px; font-size:13px; color:var(--muted); }
  .tabs button.on { color:var(--accent); box-shadow:inset 0 -2px 0 var(--accent); font-weight:600; }
  #view { height:480px; overflow:auto; }
  table { border-collapse:collapse; width:100%; font-size:13px; }
  th, td { text-align:left; padding:8px 14px; border-bottom:1px solid var(--line); }
  th { color:var(--muted); font-weight:600; }
  .bad { color:var(--bad); } .ok { color:var(--ok); } .warn { color:var(--warn); }
</style>
</head>
<body>
<header>
  <h1>MiniLang Compiler Studio</h1>
  <p>Lexer, Parser, Semantic Analyzer, Optimizer and C Code Generator</p>
</header>
<main>
  <div class="bar">
    <button class="primary" id="btnCompile">Compile</button>
    <button id="btnRun">Compile &amp; run</button>
    <select id="samples"><option value="">Load an example...</option></select>
    <span id="status"></span>
  </div>
  <div class="grid">
    <div class="card"><h2>MiniLang source</h2><textarea id="src" spellcheck="false"></textarea></div>
    <div class="card">
      <div class="tabs" id="tabs"></div>
      <div id="view"></div>
    </div>
  </div>
</main>
<script>
const SAMPLES = __SAMPLES__;
const TABS = [["c","C code"],["tokens","Tokens"],["ast","AST"],["opt","Optimized AST"],
              ["symbols","Symbol table"],["msg","Messages"],["out","Output"]];
let last = null, tab = "c";
const $ = id => document.getElementById(id);

for (const k in SAMPLES) { const o = document.createElement("option"); o.value = k; o.textContent = k; $("samples").appendChild(o); }
$("src").value = SAMPLES["Factorial"];
$("samples").onchange = e => { if (e.target.value) { $("src").value = SAMPLES[e.target.value]; e.target.value = ""; } };

$("src").addEventListener("keydown", e => {
  if (e.key === "Tab") { e.preventDefault(); const t = e.target, s = t.selectionStart;
    t.value = t.value.slice(0, s) + "    " + t.value.slice(t.selectionEnd); t.selectionStart = t.selectionEnd = s + 4; }
});

function drawTabs() {
  $("tabs").innerHTML = "";
  for (const [id, label] of TABS) {
    const b = document.createElement("button");
    b.textContent = label; if (id === tab) b.className = "on";
    b.onclick = () => { tab = id; render(); };
    $("tabs").appendChild(b);
  }
}

function text(s) { const p = document.createElement("pre"); p.textContent = s; return p; }

function render() {
  drawTabs();
  const v = $("view"); v.innerHTML = "";
  if (!last) { v.appendChild(text("Write a program and press Compile.")); return; }
  const r = last;
  if (tab === "c") v.appendChild(text(r.c_code || "(no C code: fix the errors first, see Messages)"));
  else if (tab === "tokens") v.appendChild(text(r.tokens.map(t => t[0].padEnd(8) + JSON.stringify(t[1]).padEnd(14) + "line " + t[2] + ", col " + t[3]).join("\n") || "(no tokens)"));
  else if (tab === "ast") v.appendChild(text(r.ast || "(no AST)"));
  else if (tab === "opt") v.appendChild(text(r.opt_ast ? r.opt_ast + "\nConstants folded : " + r.folded + "\nDead code removed: " + r.removed : "(no optimized AST)"));
  else if (tab === "symbols") {
    if (!r.symbols.length) { v.appendChild(text("(no symbols)")); return; }
    const t = document.createElement("table");
    t.innerHTML = "<tr><th>Name</th><th>Kind</th><th>Type</th><th>Scope</th><th>Line</th></tr>";
    for (const s of r.symbols) { const tr = t.insertRow(); for (const x of s) tr.insertCell().textContent = x; }
    v.appendChild(t);
  } else if (tab === "msg") {
    const p = document.createElement("pre");
    const add = (cls, s) => { const d = document.createElement("div"); d.className = cls; d.textContent = s; p.appendChild(d); };
    r.errors.forEach(e => add("bad", "Error: " + e));
    r.warnings.forEach(w => add("warn", "Warning: " + w));
    if (!r.errors.length && !r.warnings.length) add("ok", "No errors, no warnings.");
    v.appendChild(p);
  } else if (tab === "out") v.appendChild(text(r.output === null ? "Press \"Compile & run\" to see the program output." : r.output));
}

async function go(run) {
  const res = await fetch("/api/compile", { method: "POST", headers: { "Content-Type": "application/json" },
                                            body: JSON.stringify({ source: $("src").value, run }) });
  last = await res.json();
  const st = $("status");
  st.className = last.errors.length ? "bad" : "ok";
  st.textContent = (last.errors.length ? "Failed at " + last.stage : "Compiled") +
                   " | " + last.errors.length + " error(s), " + last.warnings.length + " warning(s)";
  tab = last.errors.length ? "msg" : (run ? "out" : "c");
  render();
}
$("btnCompile").onclick = () => go(false);
$("btnRun").onclick = () => go(true);
render();
</script>
</body>
</html>
"""


def ast_text(node):

    if node is None:
        return ""

    buffer = io.StringIO()

    with redirect_stdout(buffer):
        print_ast(node)

    return buffer.getvalue()


@app.route("/")
def index():
    samples = json.dumps(SAMPLES).replace("</", "<\\/")
    return PAGE.replace("__SAMPLES__", samples)


@app.route("/api/compile", methods=["POST"])
def api_compile():

    data = request.get_json(force=True, silent=True) or {}
    result = compile_full(data.get("source", ""))

    output = None

    if data.get("run") and not result["errors"]:
        ok, text = run_c(result["c_code"])
        output = text

    return jsonify({
        "stage": result["stage"],
        "tokens": [[t.type, t.value, t.line, t.column] for t in result["tokens"]],
        "ast": ast_text(result["ast"]),
        "opt_ast": ast_text(result["opt_ast"]),
        "symbols": [[s.name, s.kind, s.type, s.scope, s.line]
                    for s in sorted(result["symbols"], key=lambda s: s.line)],
        "errors": result["errors"],
        "warnings": result["warnings"],
        "folded": result["folded"],
        "removed": result["removed"],
        "c_code": result["c_code"],
        "output": output,
    })


if __name__ == "__main__":
    print("MiniLang Compiler Studio: http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False)
