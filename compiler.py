from lexer import tokenize, LexerError
from parser import Parser, ParserError


def compile_source(source):
    tokens = []
    ast = None
    errors = []
    c_code = ""

    try:
        tokens = tokenize(source)
        ast = Parser(tokens).parse_program()
    except (LexerError, ParserError) as e:
        errors.append(str(e))
        return tokens, ast, errors, c_code

    # Partner B: semantic check ekhane jukbe
    # errors += semantic.check(ast)

    # Partner C: code generation ekhane jukbe
    # c_code = codegen_c.generate(ast)

    return tokens, ast, errors, c_code