# ==========================================
# MiniLang Semantic Analyzer  (Partner B)
# Symbol table + error / warning checks
# ==========================================
#
# Usage from code:
#     import semantic
#     analyzer = semantic.analyze(ast)
#     analyzer.errors     -> list of "Line N: message"
#     analyzer.warnings   -> list of "Line N: message"
#     analyzer.symbols    -> list of Symbol (for the symbol table)
#
# Usage from terminal:
#     py semantic.py tests/sem_valid.ml
#
# Language rules assumed (MiniLang v1):
#   * Variables are int or float, inferred from the value.
#   * Function parameters and return values are int.
#   * Functions can be called before they are defined.

import argparse
import sys

from ast_nodes import *
from lexer import tokenize, LexerError
from parser import Parser, ParserError


COMPARISON_OPS = ("<", ">", "<=", ">=", "==", "!=")


# ==========================================
# Symbol table
# ==========================================

class Symbol:

    def __init__(self, name, kind, type_, line, scope):
        self.name = name
        self.kind = kind        # variable / param / function
        self.type = type_       # int / float
        self.line = line
        self.scope = scope      # scope label, e.g. global, fact, fact.if


class Scope:

    def __init__(self, label, parent=None):
        self.label = label
        self.parent = parent
        self.symbols = {}

    def lookup_local(self, name):
        return self.symbols.get(name)

    def lookup(self, name):
        scope = self

        while scope is not None:

            if name in scope.symbols:
                return scope.symbols[name]

            scope = scope.parent

        return None


# ==========================================
# Analyzer
# ==========================================

class SemanticAnalyzer:

    def __init__(self):
        self._errors = []       # (line, message)
        self._warnings = []     # (line, message)
        self.symbols = []       # every symbol ever declared
        self.functions = {}     # name -> {"params": n, "line": l}
        self.scope = None
        self.current_func = None
        self.last_line = 0

    # --------------------------------------
    # Reporting
    # --------------------------------------

    def error(self, line, message):
        self._errors.append((line, message))

    def warn(self, line, message):
        self._warnings.append((line, message))

    @property
    def errors(self):
        ordered = sorted(self._errors, key=lambda item: item[0])
        return [f"Line {line}: {msg}" for line, msg in ordered]

    @property
    def warnings(self):
        ordered = sorted(self._warnings, key=lambda item: item[0])
        return [f"Line {line}: {msg}" for line, msg in ordered]

    def line_of(self, node):
        """Line of a node. Nodes without a line use the last known one."""
        line = getattr(node, "line", 0)

        if line:
            self.last_line = line
            return line

        return self.last_line

    # --------------------------------------
    # Scopes and declarations
    # --------------------------------------

    def push_scope(self, name):
        label = name if self.scope is None else f"{self.scope.label}.{name}"
        self.scope = Scope(label, self.scope)

    def pop_scope(self):
        self.scope = self.scope.parent

    def declare(self, name, kind, type_, line):
        """Add a symbol to the current scope. Returns False if it clashes."""

        existing = self.scope.lookup_local(name)

        if existing is not None:
            self.error(
                line,
                f"variable '{name}' is already declared in this scope "
                f"(first declared on line {existing.line})"
            )
            return False

        if kind == "variable" and self.scope.label == "global" \
                and name in self.functions:
            self.error(
                line,
                f"'{name}' is already used as a function name"
            )
            return False

        symbol = Symbol(name, kind, type_, line, self.scope.label)
        self.scope.symbols[name] = symbol
        self.symbols.append(symbol)
        return True

    # --------------------------------------
    # Entry point
    # --------------------------------------

    def run(self, program):

        self.scope = Scope("global")

        # Pass 1: register every function (so call order does not matter)
        for item in program.items:
            if isinstance(item, FuncDef):
                self.declare_function(item)

        # Pass 2: check everything in order
        for item in program.items:

            if isinstance(item, FuncDef):
                self.visit_function(item)

            else:
                self.visit_statement(item)

        return self

    # --------------------------------------
    # Functions
    # --------------------------------------

    def declare_function(self, func):

        line = self.line_of(func)

        if func.name in self.functions:
            first = self.functions[func.name]["line"]
            self.error(
                line,
                f"function '{func.name}' is already defined "
                f"(first defined on line {first})"
            )
            return

        self.functions[func.name] = {
            "params": len(func.params),
            "line": line
        }

        symbol = Symbol(func.name, "function", "int", line, "global")
        self.symbols.append(symbol)

    def visit_function(self, func):

        line = self.line_of(func)

        saved_func = self.current_func
        self.current_func = func

        # function scope sits directly under the global scope
        self.push_scope(func.name)

        seen = set()

        for param in func.params:

            if param.name in seen:
                self.error(
                    line,
                    f"duplicate parameter '{param.name}' "
                    f"in function '{func.name}'"
                )
                continue

            seen.add(param.name)
            self.declare(param.name, "param", "int", line)

        self.visit_statements(func.body.statements)

        if not self.contains_return(func.body.statements):
            self.warn(
                line,
                f"function '{func.name}' has no return statement"
            )

        self.pop_scope()
        self.current_func = saved_func

    def contains_return(self, statements):

        for stmt in statements:

            if isinstance(stmt, Return):
                return True

            if isinstance(stmt, If):

                if self.contains_return(stmt.then_block.statements):
                    return True

                if stmt.else_block is not None and \
                        self.contains_return(stmt.else_block.statements):
                    return True

            if isinstance(stmt, While):
                if self.contains_return(stmt.body.statements):
                    return True

            if isinstance(stmt, Block):
                if self.contains_return(stmt.statements):
                    return True

        return False

    # --------------------------------------
    # Statements
    # --------------------------------------

    def visit_statements(self, statements):

        returned = False
        warned = False

        for stmt in statements:

            if returned and not warned:
                self.warn(
                    self.line_of(stmt),
                    "unreachable code after 'return'"
                )
                warned = True

            self.visit_statement(stmt)

            if isinstance(stmt, Return):
                returned = True

    def visit_block(self, block, name):

        self.push_scope(name)
        self.visit_statements(block.statements)
        self.pop_scope()

    def visit_statement(self, node):

        line = self.line_of(node)

        if isinstance(node, Let):

            # value is checked first, so "let x = x + 1;" is an error
            value_type = self.infer(node.value)
            self.declare(node.name, "variable", value_type, line)

        elif isinstance(node, Assign):

            value_type = self.infer(node.value)
            symbol = self.scope.lookup(node.name)

            if symbol is None:
                self.error(
                    line,
                    f"variable '{node.name}' used before declaration"
                )

            elif symbol.type == "int" and value_type == "float":
                self.warn(
                    line,
                    f"assigning a float to int variable '{node.name}' "
                    f"(decimal part will be lost)"
                )

        elif isinstance(node, Print):
            self.infer(node.value)

        elif isinstance(node, If):

            self.infer(node.condition)
            self.visit_block(node.then_block, "if")

            if node.else_block is not None:
                self.visit_block(node.else_block, "else")

        elif isinstance(node, While):

            self.infer(node.condition)
            self.visit_block(node.body, "while")

        elif isinstance(node, Return):

            value_type = self.infer(node.value)

            if self.current_func is None:
                self.error(line, "'return' used outside of a function")

            elif value_type == "float":
                self.warn(
                    line,
                    f"function '{self.current_func.name}' returns int, "
                    f"but this value is float (it will be truncated)"
                )

        elif isinstance(node, ExprStmt):
            self.infer(node.expr)

        elif isinstance(node, Block):
            self.visit_block(node, "block")

    # --------------------------------------
    # Expressions: returns "int" or "float"
    # --------------------------------------

    def is_zero(self, node):

        if isinstance(node, Num):
            return node.value == 0

        if isinstance(node, UnaryOp) and node.op == "-":
            return self.is_zero(node.operand)

        return False

    def infer(self, node):

        if isinstance(node, Num):
            return "float" if isinstance(node.value, float) else "int"

        if isinstance(node, Var):

            line = self.line_of(node)
            symbol = self.scope.lookup(node.name)

            if symbol is None:

                if node.name in self.functions:
                    self.error(
                        line,
                        f"'{node.name}' is a function, "
                        f"call it like {node.name}(...)"
                    )

                else:
                    self.error(
                        line,
                        f"variable '{node.name}' used before declaration"
                    )

                return "int"

            return symbol.type

        if isinstance(node, UnaryOp):
            return self.infer(node.operand)

        if isinstance(node, BinOp):

            left = self.infer(node.left)
            right = self.infer(node.right)
            line = self.last_line

            if node.op == "/" and self.is_zero(node.right):
                self.error(line, "division by zero")

            if node.op == "%":

                if self.is_zero(node.right):
                    self.error(line, "modulo by zero")

                if "float" in (left, right):
                    self.error(
                        line,
                        "operator '%' needs integer operands"
                    )

            if node.op in COMPARISON_OPS:
                return "int"

            return "float" if "float" in (left, right) else "int"

        if isinstance(node, Call):

            line = self.line_of(node)
            arg_types = [self.infer(arg) for arg in node.args]
            info = self.functions.get(node.name)

            if info is None:
                self.error(
                    line,
                    f"function '{node.name}' is not defined"
                )

            elif len(node.args) != info["params"]:
                self.error(
                    line,
                    f"function '{node.name}' expects {info['params']} "
                    f"argument(s), got {len(node.args)}"
                )

            else:

                for position, arg_type in enumerate(arg_types, 1):

                    if arg_type == "float":
                        self.warn(
                            line,
                            f"argument {position} of '{node.name}' "
                            f"is float, but parameters are int"
                        )

            return "int"

        return "int"


# ==========================================
# Public helpers
# ==========================================

def analyze(ast):
    return SemanticAnalyzer().run(ast)


def check(ast):
    """Returns the list of semantic errors (empty list means OK)."""
    return analyze(ast).errors


def print_symbol_table(symbols):

    print("\n========== SYMBOL TABLE ==========\n")

    rows = sorted(symbols, key=lambda s: s.line)

    print(f"{'name':<12}{'kind':<10}{'type':<8}{'scope':<14}{'line'}")
    print("-" * 50)

    for s in rows:
        print(f"{s.name:<12}{s.kind:<10}{s.type:<8}{s.scope:<14}{s.line}")

    print("\n==================================")


# ==========================================
# Command Line Interface
# ==========================================

def main():

    cli = argparse.ArgumentParser(
        description="MiniLang Semantic Analyzer"
    )

    cli.add_argument("file", help="MiniLang source file")

    args = cli.parse_args()

    try:

        with open(args.file, "r", encoding="utf-8") as file:
            source = file.read()

        tokens = tokenize(source)
        ast = Parser(tokens).parse_program()

    except (LexerError, ParserError) as error:

        print("\nCOMPILER ERROR:")
        print(error)
        sys.exit(1)

    except FileNotFoundError:

        print("Error: Source file not found.")
        sys.exit(1)

    analyzer = analyze(ast)

    print_symbol_table(analyzer.symbols)

    errors = analyzer.errors
    warnings = analyzer.warnings

    if errors:
        print(f"\nErrors ({len(errors)}):")
        for message in errors:
            print("  " + message)

    if warnings:
        print(f"\nWarnings ({len(warnings)}):")
        for message in warnings:
            print("  " + message)

    if errors:
        print(
            f"\nSemantic Analysis Failed: "
            f"{len(errors)} error(s), {len(warnings)} warning(s)"
        )
        sys.exit(1)

    print(
        f"\nSemantic Analysis Successful! "
        f"(0 errors, {len(warnings)} warning(s))"
    )


if __name__ == "__main__":
    main()
