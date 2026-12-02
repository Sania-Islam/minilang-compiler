# ==========================================
# MiniLang Compiler: command line
# ==========================================
#
#   py main.py prog.ml                 show the generated C code
#   py main.py prog.ml -o out.c        write the C code to a file
#   py main.py prog.ml --run           compile with gcc and run it
#   py main.py prog.ml --tokens        show tokens
#   py main.py prog.ml --ast           show the AST
#   py main.py prog.ml --check         show symbol table and warnings
#   py main.py prog.ml --opt           show the AST after optimization

import argparse
import sys

from compiler import compile_full, run_c
from lexer import print_tokens
from ast_nodes import print_ast
from semantic import print_symbol_table


def main():

    cli = argparse.ArgumentParser(
        description="MiniLang compiler (MiniLang -> C)"
    )

    cli.add_argument("file", help="MiniLang source file")
    cli.add_argument("-o", "--output", help="write the C code to this file")
    cli.add_argument("--tokens", action="store_true", help="show tokens")
    cli.add_argument("--ast", action="store_true", help="show the AST")
    cli.add_argument("--check", action="store_true",
                     help="show the symbol table")
    cli.add_argument("--opt", action="store_true",
                     help="show the AST after optimization")
    cli.add_argument("--run", action="store_true",
                     help="compile the C code with gcc and run it")

    args = cli.parse_args()

    try:
        with open(args.file, "r", encoding="utf-8") as file:
            source = file.read()

    except FileNotFoundError:
        print("Error: Source file not found.")
        sys.exit(1)

    except UnicodeDecodeError:
        print("Error: Source file encoding is invalid.")
        sys.exit(1)

    result = compile_full(source)

    # Phase 1: tokens
    if args.tokens and result["tokens"]:
        print_tokens(result["tokens"])

    # Lexer or parser error
    if result["errors"] and result["stage"] in ("lexer", "parser"):
        print("\nCOMPILER ERROR:")
        print(result["errors"][0])
        sys.exit(1)

    # Phase 2: AST
    if args.ast:
        print("\n========== AST TREE ==========\n")
        print_ast(result["ast"])
        print("\n==============================")

    # Phase 3: semantic
    if args.check:
        print_symbol_table(result["symbols"])

    if result["warnings"]:
        print(f"\nWarnings ({len(result['warnings'])}):")
        for message in result["warnings"]:
            print("  " + message)

    if result["errors"]:
        print(f"\nSEMANTIC ERROR(S) ({len(result['errors'])}):")
        for message in result["errors"]:
            print("  " + message)
        sys.exit(1)

    # Phase 4: optimization
    if args.opt:
        print("\n========== AST AFTER OPTIMIZATION ==========\n")
        print_ast(result["opt_ast"])
        print("\n============================================")
        print(f"Constants folded : {result['folded']}")
        print(f"Dead code removed: {result['removed']}")

    # Phase 5: C code
    if args.output:

        with open(args.output, "w", encoding="utf-8") as file:
            file.write(result["c_code"])

        print(f"\nC code written to {args.output}")

    elif not args.run:
        print(result["c_code"])

    if args.run:

        ok, text = run_c(result["c_code"])

        print("\n---------- program output ----------")
        print(text, end="" if text.endswith("\n") else "\n")
        print("------------------------------------")

        if not ok:
            sys.exit(1)


if __name__ == "__main__":
    main()
