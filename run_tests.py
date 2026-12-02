# ==========================================
# MiniLang test runner
#   py run_tests.py
# ==========================================
#
# 1. Valid programs  : must compile, and (if gcc exists) print the expected output
# 2. Invalid programs: must be rejected with an error message

import os
import shutil
import sys

from compiler import compile_full, run_c

FOLDER = "tests"

VALID = [
    ("factorial.ml", "120\n"),
    ("loop.ml", "55\n"),
    ("nested_if.ml", "4\n3\n2\n1\n"),
    ("gcd.ml", "6\n1\n"),
    ("floats.ml", "19.625\n3\n3.5\n1\n-3\n"),
    ("globals.ml", "15\n25\n"),
    ("fib.ml", "0\n1\n1\n2\n3\n5\n8\n13\n21\n34\n"),
    ("call_stmt.ml", "5\n7\n"),
    ("fold.ml", "12\n1\n"),
    ("sem_valid.ml", "120\n"),
]

INVALID = [
    ("sem_errors.ml", "semantic"),
    ("invalid_lexer.ml", "lexer"),
    ("invalid_syntax.ml", "parser"),
    ("invalid_bracket.ml", "parser"),
    ("invalid_expression.ml", "parser"),
]


def read(name):

    path = os.path.join(FOLDER, name)

    if not os.path.exists(path):
        return None

    with open(path, "r", encoding="utf-8") as file:
        return file.read()


def main():

    has_gcc = shutil.which("gcc") is not None
    passed = failed = skipped = 0

    print("\nVALID PROGRAMS (must compile and give the right output)\n")

    for name, expected in VALID:

        source = read(name)

        if source is None:
            print(f"  SKIP  {name:<24} file not found")
            skipped += 1
            continue

        result = compile_full(source)

        if result["errors"]:
            print(f"  FAIL  {name:<24} {result['errors'][0]}")
            failed += 1
            continue

        if not has_gcc:
            print(f"  PASS  {name:<24} compiled (gcc not found, output not checked)")
            passed += 1
            continue

        ok, output = run_c(result["c_code"])

        if ok and output == expected:
            print(f"  PASS  {name:<24} output correct")
            passed += 1
        else:
            print(f"  FAIL  {name:<24} wrong output: {output!r}")
            failed += 1

    print("\nINVALID PROGRAMS (must be rejected)\n")

    for name, stage in INVALID:

        source = read(name)

        if source is None:
            print(f"  SKIP  {name:<24} file not found")
            skipped += 1
            continue

        result = compile_full(source)

        if result["errors"]:
            first = result["errors"][0]
            print(f"  PASS  {name:<24} rejected in {result['stage']}: {first}")
            passed += 1
        else:
            print(f"  FAIL  {name:<24} was accepted, but it should be an error")
            failed += 1

    print(f"\n{passed} passed, {failed} failed, {skipped} skipped\n")

    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
