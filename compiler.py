# ==========================================
# MiniLang Compiler: the whole pipeline
# Lexer -> Parser -> Semantic -> Optimizer -> C code
# ==========================================
#
# compile_full(source)    full result (used by main.py and app.py)
# compile_source(source)  (tokens, ast, errors, c_code)
# run_c(c_code)           compile the C code with gcc and run it

import os
import shutil
import subprocess
import tempfile

from lexer import tokenize, LexerError
from parser import Parser, ParserError
import semantic
import optimizer
import codegen_c


def compile_full(source):

    result = {
        "stage": "lexer",       # where it stopped: lexer/parser/semantic/done
        "tokens": [],
        "ast": None,            # AST before optimization
        "opt_ast": None,        # AST after optimization
        "symbols": [],
        "errors": [],
        "warnings": [],
        "folded": 0,
        "removed": 0,
        "c_code": "",
    }

    # Phase 1 and 2: lexer, parser
    try:
        tokens = tokenize(source)
        result["tokens"] = tokens

        result["stage"] = "parser"
        result["ast"] = Parser(tokens).parse_program()

    except (LexerError, ParserError) as error:
        result["errors"].append(str(error))
        return result

    # Phase 3: semantic analysis
    result["stage"] = "semantic"

    analyzer = semantic.analyze(result["ast"])

    result["symbols"] = analyzer.symbols
    result["warnings"] = analyzer.warnings
    result["errors"] = analyzer.errors

    if analyzer.errors:
        return result

    # Phase 4: optimization (works on a fresh copy of the AST)
    opt = optimizer.Optimizer()
    result["opt_ast"] = opt.run(Parser(tokens).parse_program())
    result["folded"] = opt.folded
    result["removed"] = opt.removed

    # Phase 5: code generation
    result["c_code"] = codegen_c.generate(result["opt_ast"])
    result["stage"] = "done"

    return result


def compile_source(source):

    result = compile_full(source)

    ast = result["opt_ast"] or result["ast"]

    return result["tokens"], ast, result["errors"], result["c_code"]


def run_c(c_code, timeout=5):
    """Compile C code with gcc and run it. Returns (ok, text)."""

    gcc = shutil.which("gcc")

    if gcc is None:
        return False, "gcc was not found on this computer, so the C code cannot be run."

    with tempfile.TemporaryDirectory() as folder:

        source = os.path.join(folder, "out.c")
        exe = os.path.join(folder, "out.exe" if os.name == "nt" else "out")

        with open(source, "w", encoding="utf-8") as file:
            file.write(c_code)

        build = subprocess.run(
            [gcc, source, "-o", exe],
            capture_output=True, text=True
        )

        if build.returncode != 0:
            return False, "C compile error:\n" + build.stderr

        try:
            run = subprocess.run(
                [exe], capture_output=True, text=True, timeout=timeout
            )
        except subprocess.TimeoutExpired:
            return False, f"Program stopped: it ran for more than {timeout} seconds."

        return True, run.stdout
