
import re
import argparse
import sys


# 1. Keywords
KEYWORDS = {
    "let", "func", "if", "else",
    "while", "return", "print"
}


# 2. Token Class
class Token:
    def __init__(self, type, value, line, column):
        self.type = type
        self.value = value
        self.line = line
        self.column = column

    def __repr__(self):
        return (
            f"Token({self.type}, {self.value!r}, "
            f"Line {self.line}, Column {self.column})"
        )


# 3. Lexer Error Class
class LexerError(Exception):
    pass


# 4. Token Patterns

TOKEN_SPEC = [
    ("COMMENT", r"//[^\n]*"),
    ("NUMBER", r"\d+(?:\.\d+)?"),
    ("ID", r"[A-Za-z_]\w*"),
    ("OP", r"==|!=|<=|>=|[+\-*/%<>=]"),
    ("PUNCT", r"[(){};,]"),
    ("SKIP", r"[ \t\r]+"),
    ("NEWLINE", r"\n"),
]



# 5. Tokenize Function
def tokenize(source):

    tokens = []

    line = 1
    column = 1
    position = 0

    while position < len(source):

        # Check each pattern
        matched = False

        for kind, pattern in TOKEN_SPEC:

            regex = re.compile(pattern)
            match = regex.match(source, position)

            if match:

                value = match.group()
                matched = True

                if kind == "NEWLINE":
                    line += 1
                    column = 1

                elif kind in ("SKIP", "COMMENT"):
                    column += len(value)

                else:

                    if kind == "ID" and value in KEYWORDS:
                        kind = "KEYWORD"

                    token = Token(
                        kind,
                        value,
                        line,
                        column
                    )

                    tokens.append(token)

                    column += len(value)

                position = match.end()
                break

        # 6. Invalid Character Error
        if not matched:

            char = source[position]

            raise LexerError(
                f"Line {line}, Column {column}: "
                f"Invalid character '{char}'"
            )

    return tokens


# 7. Display Tokens
def print_tokens(tokens):

    print("\n========== TOKENS ==========\n")

    for token in tokens:
        print(token)

    print("\n============================")


# 8. Main Function
def main():

    parser = argparse.ArgumentParser(
        description="MiniLang Lexer"
    )

    parser.add_argument(
        "file",
        help="MiniLang source file"
    )

    parser.add_argument(
        "--tokens",
        action="store_true",
        help="Display generated tokens"
    )

    args = parser.parse_args()

    try:

        with open(args.file, "r", encoding="utf-8") as file:
            source = file.read()

        tokens = tokenize(source)

        if args.tokens:
            print_tokens(tokens)

        else:
            print("Lexical Analysis Successful!")
            print("Total Tokens:", len(tokens))

    except LexerError as error:
        print("\nLEXICAL ERROR:")
        print(error)
        sys.exit(1)

    except FileNotFoundError:
        print("Error: Source file not found.")
        sys.exit(1)


if __name__ == "__main__":
    main()
