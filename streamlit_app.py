# ==========================================
# MiniLang Compiler Studio: Streamlit version (online)
#   local :  py -m streamlit run streamlit_app.py
#   online:  Streamlit Community Cloud (deploys from GitHub)
#
# The online version only compiles to C code. It does not run the
# program on the server, so visitors cannot run code on it.
# ==========================================

import io
from contextlib import redirect_stdout

import streamlit as st

from compiler import compile_full
from ast_nodes import print_ast


SAMPLES = {
    "Factorial": "func fact(n) {\n    if (n <= 1) { return 1; }\n    return n * fact(n - 1);\n}\n\nlet x = 5;\nprint(fact(x));\n",
    "While loop": "let i = 1;\nlet sum = 0;\nwhile (i <= 10) {\n    sum = sum + i;\n    i = i + 1;\n}\nprint(sum);\n",
    "Else if": "func grade(score) {\n    if (score >= 90) { return 4; }\n    else if (score >= 80) { return 3; }\n    else { return 1; }\n}\n\nprint(grade(85));\n",
    "Constant folding": "let a = 2 * 3 + 4;\nlet b = (10 - 4) / 3;\nprint(a + b);\nif (1 > 2) { print(0); } else { print(1); }\n",
    "Semantic errors": "let a = 1;\nlet a = 2;\nprint(c);\nprint(foo(2));\nlet z = 10 / 0;\n",
    "Syntax error": "let x = 5\nprint(x);\n",
}


def ast_text(node):

    if node is None:
        return "(not available)"

    buffer = io.StringIO()

    with redirect_stdout(buffer):
        print_ast(node)

    return buffer.getvalue()


def load_sample():
    st.session_state["source"] = SAMPLES[st.session_state["sample"]]


st.set_page_config(page_title="MiniLang Compiler Studio", layout="wide")

st.title("MiniLang Compiler Studio")
st.caption(
    "Lexer, Parser, Semantic Analyzer, Optimizer and C Code Generator. "
    "Press Ctrl+Enter inside the editor to compile."
)

if "source" not in st.session_state:
    st.session_state["source"] = SAMPLES["Factorial"]

left, right = st.columns(2)

with left:

    st.selectbox(
        "Load an example",
        list(SAMPLES),
        key="sample",
        on_change=load_sample,
    )

    source = st.text_area(
        "MiniLang source",
        key="source",
        height=460,
    )

result = compile_full(source)

with right:

    if result["errors"]:
        st.error(f"Failed at the {result['stage']} phase: "
                 f"{len(result['errors'])} error(s)")
    else:
        st.success(f"Compiled successfully: {len(result['warnings'])} warning(s)")

    tabs = st.tabs(["C code", "Tokens", "AST", "Optimized AST",
                    "Symbol table", "Messages"])

    with tabs[0]:
        if result["c_code"]:
            st.code(result["c_code"], language="c")
        else:
            st.info("No C code yet. Fix the errors first (see Messages).")

    with tabs[1]:
        st.dataframe(
            [{"type": t.type, "value": t.value, "line": t.line,
              "column": t.column} for t in result["tokens"]],
            hide_index=True,
        )

    with tabs[2]:
        st.code(ast_text(result["ast"]), language="text")

    with tabs[3]:
        st.code(ast_text(result["opt_ast"]), language="text")
        if result["opt_ast"] is not None:
            st.write(f"Constants folded: {result['folded']}, "
                     f"dead code removed: {result['removed']}")

    with tabs[4]:
        st.dataframe(
            [{"name": s.name, "kind": s.kind, "type": s.type,
              "scope": s.scope, "line": s.line}
             for s in sorted(result["symbols"], key=lambda s: s.line)],
            hide_index=True,
        )

    with tabs[5]:
        for message in result["errors"]:
            st.error(message)
        for message in result["warnings"]:
            st.warning(message)
        if not result["errors"] and not result["warnings"]:
            st.success("No errors, no warnings.")
