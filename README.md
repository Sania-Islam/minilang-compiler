# MiniLang Compiler

A small compiler written in Python. It translates **MiniLang**, a toy language, into **C**.
It comes with a command line tool and a web interface (**MiniLang Compiler Studio**).

## The language

```
func fact(n) {
    if (n <= 1) { return 1; }
    return n * fact(n - 1);
}

let x = 5;
print(fact(x));
```

* `let` variables (int or float, inferred), assignment, `print`
* `if / else if / else`, `while`
* functions with parameters and `return` (parameters and results are `int`)
* operators `+ - * / %` and `< > <= >= == !=`, comments with `//`

## Compiler phases

| Phase | File | Output |
|---|---|---|
| 1. Lexer | `lexer.py` | tokens with line and column |
| 2. Parser | `parser.py`, `ast_nodes.py` | abstract syntax tree (recursive descent) |
| 3. Semantic analysis | `semantic.py` | symbol table, errors and warnings |
| 4. Optimization | `optimizer.py` | constant folding, dead code removal |
| 5. Code generation | `codegen_c.py` | C source code |

`compiler.py` joins all phases. `main.py` (terminal) and `app.py` (web) both use it.

## How to run

Python 3.8 or newer. `gcc` is only needed for the `--run` option and "Compile & run".

```
py main.py tests/factorial.ml              show the generated C code
py main.py tests/factorial.ml -o out.c     write it to a file
py main.py tests/factorial.ml --run        compile with gcc and run
py main.py tests/factorial.ml --tokens     show tokens
py main.py tests/factorial.ml --ast        show the syntax tree
py main.py tests/factorial.ml --check      show the symbol table
py main.py tests/fold.ml --opt             show the tree after optimization
```

Web interface:

```
py -m pip install flask
py app.py
```
Open http://127.0.0.1:5000

Online (Streamlit Community Cloud, free, deploys from GitHub):

```
py -m streamlit run streamlit_app.py       test it on your computer first
```
Then go to https://share.streamlit.io, sign in with GitHub, press "Create app",
choose this repository, branch `main` and the main file `streamlit_app.py`.
The online version only compiles to C code; it does not run programs on the server.

Tests:

```
py run_tests.py
```

## Errors the compiler finds

* Lexer: invalid character
* Parser: missing `;`, unclosed `{`, bad expression, chained comparison (`a < b < c`)
* Semantic: variable used before declaration, declared twice, function not defined,
  wrong number of arguments, `return` outside a function, division by zero, `%` on floats

## Project files

```
lexer.py  parser.py  ast_nodes.py  semantic.py  optimizer.py  codegen_c.py
compiler.py   main.py   app.py (Flask)   streamlit_app.py (online)   run_tests.py
tests/        valid and invalid MiniLang programs
```

## Team

| Member | Work |
|---|---|
| Partner A | lexer, parser, AST |
| Partner B | semantic analysis, optimization, web interface |
| Partner C | code generation, CLI, tests |
