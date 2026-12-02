# ==========================================
# MiniLang Optimizer  (Partner B)
# Constant folding + dead code removal
# ==========================================
#
# Usage from code:
#     import optimizer
#     ast = optimizer.optimize(ast)
#
# Usage from terminal (shows the AST before and after):
#     py optimizer.py tests/fold.ml
#
# What it does:
#   * Constant folding:  2 * 3 + 4        ->  10
#   * Constant if:       if (1 > 2) {...} else {...}  ->  the else block
#   * Dead loop:         while (0) {...}  ->  removed
#   * Dead code:         statements after 'return' are removed
#
# NOTE for Partner C: a constant 'if' is replaced by the block that
# survives, so a Block node can now appear as a normal statement.
# Generate it as  { ...statements... }  in C.

import argparse
import sys

from ast_nodes import *
from lexer import tokenize, LexerError
from parser import Parser, ParserError


def c_div(a, b):
    """Integer division that truncates toward zero, like C."""
    quotient = abs(a) // abs(b)
    return -quotient if (a < 0) != (b < 0) else quotient


class Optimizer:

    def __init__(self):
        self.folded = 0     # expressions replaced by a constant
        self.removed = 0    # statements / branches removed

    # --------------------------------------
    # Program, functions, statements
    # --------------------------------------

    def run(self, program):

        result = []

        for item in program.items:

            if isinstance(item, FuncDef):
                item.body = self.opt_block(item.body)
                result.append(item)

            else:
                new = self.opt_statement(item)

                if new is not None:
                    result.append(new)

        program.items = result
        return program

    def opt_block(self, block):
        return Block(self.opt_statements(block.statements))

    def opt_statements(self, statements):

        result = []

        for index, stmt in enumerate(statements):

            new = self.opt_statement(stmt)

            if new is None:
                continue

            result.append(new)

            # everything after a return can never run
            if isinstance(new, Return):
                self.removed += len(statements) - index - 1
                break

        return result

    def opt_statement(self, stmt):
        """Returns the optimized statement, or None if it is removed."""

        if isinstance(stmt, (Let, Assign, Return, Print)):
            stmt.value = self.fold(stmt.value)

        elif isinstance(stmt, ExprStmt):
            stmt.expr = self.fold(stmt.expr)

        elif isinstance(stmt, If):

            stmt.condition = self.fold(stmt.condition)
            stmt.then_block = self.opt_block(stmt.then_block)

            if stmt.else_block is not None:
                stmt.else_block = self.opt_block(stmt.else_block)

            if isinstance(stmt.condition, Num):

                self.removed += 1

                if stmt.condition.value != 0:
                    return stmt.then_block

                return stmt.else_block      # may be None

        elif isinstance(stmt, While):

            stmt.condition = self.fold(stmt.condition)
            stmt.body = self.opt_block(stmt.body)

            if isinstance(stmt.condition, Num) and stmt.condition.value == 0:
                self.removed += 1
                return None

        elif isinstance(stmt, Block):
            return self.opt_block(stmt)

        return stmt

    # --------------------------------------
    # Expressions
    # --------------------------------------

    def fold(self, node):

        if isinstance(node, UnaryOp):

            node.operand = self.fold(node.operand)

            if node.op == "-" and isinstance(node.operand, Num):
                self.folded += 1
                return Num(-node.operand.value)

            return node

        if isinstance(node, BinOp):

            node.left = self.fold(node.left)
            node.right = self.fold(node.right)

            if isinstance(node.left, Num) and isinstance(node.right, Num):

                value = self.compute(
                    node.op,
                    node.left.value,
                    node.right.value
                )

                if value is not None:
                    self.folded += 1
                    return Num(value)

            return node

        if isinstance(node, Call):
            node.args = [self.fold(arg) for arg in node.args]

        return node

    def compute(self, op, a, b):
        """Returns the constant result, or None if it must not be folded."""

        both_int = isinstance(a, int) and isinstance(b, int)

        if op == "+":
            return a + b

        if op == "-":
            return a - b

        if op == "*":
            return a * b

        if op == "/":

            if b == 0:
                return None     # semantic analyzer reports this

            return c_div(a, b) if both_int else a / b

        if op == "%":

            if b == 0 or not both_int:
                return None

            return a - b * c_div(a, b)

        if op == "<":
            return int(a < b)

        if op == ">":
            return int(a > b)

        if op == "<=":
            return int(a <= b)

        if op == ">=":
            return int(a >= b)

        if op == "==":
            return int(a == b)

        if op == "!=":
            return int(a != b)

        return None


# ==========================================
# Public helper
# ==========================================

def optimize(ast):
    return Optimizer().run(ast)


# ==========================================
# Command Line Interface
# ==========================================

def main():

    cli = argparse.ArgumentParser(
        description="MiniLang Optimizer (shows AST before and after)"
    )

    cli.add_argument("file", help="MiniLang source file")

    args = cli.parse_args()

    try:

        with open(args.file, "r", encoding="utf-8") as file:
            source = file.read()

        tokens = tokenize(source)

        before = Parser(tokens).parse_program()
        after = Parser(tokens).parse_program()

    except (LexerError, ParserError) as error:

        print("\nCOMPILER ERROR:")
        print(error)
        sys.exit(1)

    except FileNotFoundError:

        print("Error: Source file not found.")
        sys.exit(1)

    optimizer = Optimizer()
    optimizer.run(after)

    print("\n========== AST BEFORE ==========\n")
    print_ast(before)

    print("\n========== AST AFTER ===========\n")
    print_ast(after)

    print("\n================================")
    print(f"Constants folded : {optimizer.folded}")
    print(f"Dead code removed: {optimizer.removed}")


if __name__ == "__main__":
    main()
