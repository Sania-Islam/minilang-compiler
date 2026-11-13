# ==========================================
# MiniLang Parser
# Recursive Descent Parser
# ==========================================

import argparse
import sys

from lexer import tokenize, LexerError, print_tokens
from ast_nodes import *


class ParserError(Exception):
    pass


class Parser:

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    # --------------------------------------
    # Token Helpers
    # --------------------------------------

    def peek(self):
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

    def next(self):
        token = self.peek()

        if token is not None:
            self.pos += 1

        return token

    def check(self, value):
        token = self.peek()
        return token is not None and token.value == value

    def error_location(self):
        token = self.peek()

        if token is not None:
            return token.line, token.column

        if self.tokens:
            last = self.tokens[-1]
            return last.line, last.column + len(last.value)

        return 1, 1

    def raise_error(self, message):
        line, column = self.error_location()

        raise ParserError(
            f"Line {line}, Column {column}: {message}"
        )

    def expect(self, value):
        token = self.peek()

        if token is None or token.value != value:

            actual = (
                repr(token.value)
                if token is not None
                else "end of file"
            )

            self.raise_error(
                f"Expected '{value}', got {actual}"
            )

        return self.next()

    def expect_type(self, token_type):
        token = self.peek()

        if token is None or token.type != token_type:

            actual = (
                repr(token.value)
                if token is not None
                else "end of file"
            )

            self.raise_error(
                f"Expected {token_type}, got {actual}"
            )

        return self.next()

    # --------------------------------------
    # Program
    # --------------------------------------

    def parse_program(self):

        items = []

        while self.peek() is not None:

            if self.check("func"):
                items.append(self.parse_function())

            else:
                items.append(self.parse_statement())

        return Program(items)

    # --------------------------------------
    # Function
    # --------------------------------------

    def parse_function(self):

        func_tok = self.expect("func")

        name = self.expect_type("ID").value

        self.expect("(")

        params = []

        if not self.check(")"):

            params.append(
                Param(self.expect_type("ID").value)
            )

            while self.check(","):

                self.next()

                params.append(
                    Param(self.expect_type("ID").value)
                )

        self.expect(")")

        body = self.parse_block()

        return FuncDef(name, params, body, func_tok.line)

    # --------------------------------------
    # Block
    # --------------------------------------

    def parse_block(self):

        self.expect("{")

        statements = []

        while not self.check("}"):

            if self.peek() is None:
                self.raise_error("Expected '}' to close block")

            statements.append(
                self.parse_statement()
            )

        self.expect("}")

        return Block(statements)

    # --------------------------------------
    # Statements
    # --------------------------------------

    def parse_statement(self):

        if self.check("let"):
            return self.parse_let()

        if self.check("print"):
            return self.parse_print()

        if self.check("if"):
            return self.parse_if()

        if self.check("while"):
            return self.parse_while()

        if self.check("return"):
            return self.parse_return()

        if self.peek() and self.peek().type == "ID":

            nxt = (
                self.tokens[self.pos + 1]
                if self.pos + 1 < len(self.tokens)
                else None
            )

            # function call as statement: greet(5);
            if nxt is not None and nxt.value == "(":
                line = self.peek().line
                expr = self.parse_expr()
                self.expect(";")
                return ExprStmt(expr, line)

            return self.parse_assignment()

        token = self.peek()

        if token:
            self.raise_error(
                f"Unexpected token '{token.value}'"
            )

        self.raise_error("Unexpected end of file")

    # --------------------------------------
    # Let Statement
    # --------------------------------------

    def parse_let(self):

        tok = self.expect("let")

        name = self.expect_type("ID").value

        self.expect("=")

        value = self.parse_expr()

        self.expect(";")

        return Let(name, value, tok.line)

    # --------------------------------------
    # Assignment
    # --------------------------------------

    def parse_assignment(self):

        name_tok = self.expect_type("ID")

        self.expect("=")

        value = self.parse_expr()

        self.expect(";")

        return Assign(name_tok.value, value, name_tok.line)

    # --------------------------------------
    # Print
    # --------------------------------------

    def parse_print(self):

        self.expect("print")

        self.expect("(")

        value = self.parse_expr()

        self.expect(")")

        self.expect(";")

        return Print(value)

    # --------------------------------------
    # If-Else
    # --------------------------------------

    def parse_if(self):

        self.expect("if")

        self.expect("(")

        condition = self.parse_expr()

        self.expect(")")

        then_block = self.parse_block()

        else_block = None

        if self.check("else"):

            self.next()

            if self.check("if"):
                else_block = Block([self.parse_if()])
            else:
                else_block = self.parse_block()

        return If(
            condition,
            then_block,
            else_block
        )

    # --------------------------------------
    # While
    # --------------------------------------

    def parse_while(self):

        self.expect("while")

        self.expect("(")

        condition = self.parse_expr()

        self.expect(")")

        body = self.parse_block()

        return While(condition, body)

    # --------------------------------------
    # Return
    # --------------------------------------

    def parse_return(self):

        tok = self.expect("return")

        value = self.parse_expr()

        self.expect(";")

        return Return(value, tok.line)

    # ======================================
    # EXPRESSIONS
    # ======================================

    # Comparison
    def parse_expr(self):

        node = self.parse_term()

        operators = ("<", ">", "<=", ">=", "==", "!=")

        if self.peek() and self.peek().value in operators:

            op = self.next().value

            right = self.parse_term()

            node = BinOp(op, node, right)

            if self.peek() and self.peek().value in operators:
                self.raise_error(
                    "Chained comparison operators are not supported"
                )

        return node

    # Addition and Subtraction
    def parse_term(self):

        node = self.parse_factor()

        while self.peek() and self.peek().value in ("+", "-"):

            op = self.next().value

            right = self.parse_factor()

            node = BinOp(op, node, right)

        return node

    # Multiplication, Division, Modulo
    def parse_factor(self):

        node = self.parse_unary()

        while self.peek() and self.peek().value in ("*", "/", "%"):

            op = self.next().value

            right = self.parse_unary()

            node = BinOp(op, node, right)

        return node

    # Unary Minus
    def parse_unary(self):

        if self.check("-"):

            op = self.next().value

            operand = self.parse_unary()

            return UnaryOp(op, operand)

        return self.parse_primary()

    # --------------------------------------
    # Primary Expressions
    # --------------------------------------

    def parse_primary(self):

        token = self.peek()

        if token is None:
            self.raise_error("Unexpected end of expression")

        # Number
        if token.type == "NUMBER":

            self.next()

            value = (
                float(token.value)
                if "." in token.value
                else int(token.value)
            )

            return Num(value)

        # Identifier or Function Call
        if token.type == "ID":

            id_tok = self.next()
            name = id_tok.value

            if self.check("("):

                self.next()

                args = []

                if not self.check(")"):

                    args.append(self.parse_expr())

                    while self.check(","):

                        self.next()

                        args.append(self.parse_expr())

                self.expect(")")

                return Call(name, args, id_tok.line)

            return Var(name, id_tok.line)

        # Parenthesized Expression
        if token.value == "(":

            self.next()

            node = self.parse_expr()

            self.expect(")")

            return node

        self.raise_error(
            f"Invalid expression near '{token.value}'"
        )


# ==========================================
# Command Line Interface
# ==========================================

def main():

    cli = argparse.ArgumentParser(
        description="MiniLang Front-end Parser"
    )

    cli.add_argument(
        "file",
        help="MiniLang source file"
    )

    cli.add_argument(
        "--tokens",
        action="store_true",
        help="Display generated tokens"
    )

    cli.add_argument(
        "--ast",
        action="store_true",
        help="Display Abstract Syntax Tree"
    )

    args = cli.parse_args()

    try:

        # Read Source Code
        with open(
            args.file,
            "r",
            encoding="utf-8"
        ) as file:

            source = file.read()

        # Phase 1: Lexer
        tokens = tokenize(source)

        # Display Tokens
        if args.tokens:
            print_tokens(tokens)

        # Phase 2: Parser
        parser = Parser(tokens)

        ast = parser.parse_program()

        # Display AST
        if args.ast:

            print("\n========== AST TREE ==========\n")

            print_ast(ast)

            print("\n==============================")

        if not args.tokens and not args.ast:
            print("Lexical Analysis Successful!")

        print("Syntax Analysis Successful!")

        if not args.tokens and not args.ast:
            print("AST Generated Successfully!")

    except (LexerError, ParserError) as error:

        print("\nCOMPILER ERROR:")
        print(error)

        sys.exit(1)

    except FileNotFoundError:

        print("Error: Source file not found.")
        sys.exit(1)

    except UnicodeDecodeError:

        print("Error: Source file encoding is invalid.")
        sys.exit(1)


if __name__ == "__main__":
    main()