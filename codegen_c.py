# ==========================================
# MiniLang C Code Generator  (Partner C)
# AST  ->  C source code
# ==========================================
#
# Usage:
#     import codegen_c
#     c_code = codegen_c.generate(ast)
#
# Rules used (same as the semantic analyzer):
#   * variables are int or float (C: int / double), inferred from the value
#   * function parameters and return values are int
#   * top-level statements go into main()
#   * top-level 'let' variables become C globals, so functions can read them
#   * functions get prototypes, so they can be called before they are defined

import sys

from ast_nodes import *


COMPARISON_OPS = ("<", ">", "<=", ">=", "==", "!=")

# MiniLang names that clash with C are renamed (int -> int_)
C_RESERVED = {
    "auto", "break", "case", "char", "const", "continue", "default", "do",
    "double", "enum", "extern", "float", "for", "goto", "inline", "int",
    "long", "register", "restrict", "short", "signed", "sizeof", "static",
    "struct", "switch", "typedef", "union", "unsigned", "void", "volatile",
    "main", "printf", "scanf", "NULL", "bool", "true", "false",
}


class CodeGenerator:

    def __init__(self):
        self.lines = []
        self.level = 0
        self.globals = {}       # global variable name -> "int" / "float"
        self.scopes = []        # stack of {name: type}

    # --------------------------------------
    # Small helpers
    # --------------------------------------

    def emit(self, text=""):
        if text:
            self.lines.append("    " * self.level + text)
        else:
            self.lines.append("")

    def name(self, name):
        return name + "_" if name in C_RESERVED else name

    def ctype(self, type_):
        return "double" if type_ == "float" else "int"

    def lookup(self, name):

        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]

        return "int"

    def declare(self, name, type_):
        self.scopes[-1][name] = type_

    # --------------------------------------
    # Types
    # --------------------------------------

    def infer(self, node):

        if isinstance(node, Num):
            return "float" if isinstance(node.value, float) else "int"

        if isinstance(node, Var):
            return self.lookup(node.name)

        if isinstance(node, UnaryOp):
            return self.infer(node.operand)

        if isinstance(node, BinOp):

            if node.op in COMPARISON_OPS:
                return "int"

            left = self.infer(node.left)
            right = self.infer(node.right)

            return "float" if "float" in (left, right) else "int"

        return "int"        # function calls return int

    # --------------------------------------
    # Expressions
    # --------------------------------------

    def expr(self, node):

        if isinstance(node, Num):

            value = node.value
            text = repr(value)

            return f"({text})" if value < 0 else text

        if isinstance(node, Var):
            return self.name(node.name)

        if isinstance(node, UnaryOp):
            return f"(-{self.expr(node.operand)})"

        if isinstance(node, BinOp):
            return (
                f"({self.expr(node.left)} {node.op} "
                f"{self.expr(node.right)})"
            )

        if isinstance(node, Call):
            args = ", ".join(self.expr(a) for a in node.args)
            return f"{self.name(node.name)}({args})"

        raise ValueError(f"Cannot generate code for {type(node).__name__}")

    def top(self, node):
        """Expression for a statement: no brackets around the outside."""

        if isinstance(node, BinOp):
            return (
                f"{self.expr(node.left)} {node.op} "
                f"{self.expr(node.right)}"
            )

        return self.expr(node)

    # --------------------------------------
    # Statements
    # --------------------------------------

    def body(self, statements):
        """Statements of a { } block, with its own scope."""

        self.scopes.append({})
        self.level += 1

        for stmt in statements:
            self.statement(stmt)

        self.level -= 1
        self.scopes.pop()

    def statement(self, node):

        if isinstance(node, Let):

            type_ = self.infer(node.value)
            self.declare(node.name, type_)

            self.emit(
                f"{self.ctype(type_)} {self.name(node.name)} = "
                f"{self.top(node.value)};"
            )

        elif isinstance(node, Assign):

            self.emit(f"{self.name(node.name)} = {self.top(node.value)};")

        elif isinstance(node, Print):

            fmt = "%g" if self.infer(node.value) == "float" else "%d"

            self.emit(f'printf("{fmt}\\n", {self.top(node.value)});')

        elif isinstance(node, If):
            self.gen_if(node, "if")

        elif isinstance(node, While):

            self.emit(f"while ({self.top(node.condition)}) {{")
            self.body(node.body.statements)
            self.emit("}")

        elif isinstance(node, Return):

            self.emit(f"return {self.top(node.value)};")

        elif isinstance(node, ExprStmt):

            self.emit(f"{self.expr(node.expr)};")

        elif isinstance(node, Block):

            self.emit("{")
            self.body(node.statements)
            self.emit("}")

        else:
            raise ValueError(
                f"Cannot generate code for {type(node).__name__}"
            )

    def gen_if(self, node, keyword):

        self.emit(f"{keyword} ({self.top(node.condition)}) {{")
        self.body(node.then_block.statements)
        self.emit("}")

        other = node.else_block

        if other is None:
            return

        # else { if ... }  becomes  else if ...
        if len(other.statements) == 1 and isinstance(other.statements[0], If):
            self.gen_if(other.statements[0], "else if")
            return

        self.emit("else {")
        self.body(other.statements)
        self.emit("}")

    # --------------------------------------
    # Functions
    # --------------------------------------

    def prototype(self, func):

        params = ", ".join(
            f"int {self.name(p.name)}" for p in func.params
        ) or "void"

        return f"int {self.name(func.name)}({params})"

    def gen_function(self, func):

        self.emit(self.prototype(func) + " {")

        self.scopes.append({p.name: "int" for p in func.params})
        self.level += 1

        for stmt in func.body.statements:
            self.statement(stmt)

        # C needs a return on every path
        statements = func.body.statements

        if not statements or not isinstance(statements[-1], Return):
            self.emit("return 0;")

        self.level -= 1
        self.scopes.pop()

        self.emit("}")

    # --------------------------------------
    # Whole program
    # --------------------------------------

    def generate(self, program):

        functions = [i for i in program.items if isinstance(i, FuncDef)]
        others = [i for i in program.items if not isinstance(i, FuncDef)]

        # types of the global variables (top-level 'let')
        self.scopes = [self.globals]

        for item in others:
            if isinstance(item, Let):
                self.globals[item.name] = self.infer(item.value)

        self.emit("/* Generated by the MiniLang compiler */")
        self.emit("#include <stdio.h>")
        self.emit()

        if functions:

            for func in functions:
                self.emit(self.prototype(func) + ";")

            self.emit()

        if self.globals:

            for name, type_ in self.globals.items():
                self.emit(f"{self.ctype(type_)} {self.name(name)};")

            self.emit()

        for func in functions:
            self.gen_function(func)
            self.emit()

        # main(): top-level statements in order
        self.emit("int main(void) {")

        self.scopes = [self.globals, {}]
        self.level += 1

        for item in others:

            if isinstance(item, Let):
                # global variable: only assign here
                self.emit(
                    f"{self.name(item.name)} = {self.top(item.value)};"
                )

            else:
                self.statement(item)

        self.emit("return 0;")

        self.level -= 1
        self.emit("}")

        return "\n".join(self.lines) + "\n"


# ==========================================
# Public helper
# ==========================================

def generate(ast):
    return CodeGenerator().generate(ast)


# ==========================================
# Command Line Interface (quick test)
# ==========================================

def main():

    from lexer import tokenize
    from parser import Parser

    if len(sys.argv) != 2:
        print("Usage: py codegen_c.py file.ml")
        sys.exit(1)

    with open(sys.argv[1], "r", encoding="utf-8") as file:
        source = file.read()

    ast = Parser(tokenize(source)).parse_program()

    print(generate(ast))


if __name__ == "__main__":
    main()
