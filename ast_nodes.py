
# =================================
# MiniLang AST Nodes
# =================================

# 1. Program Node
class Program:
    def __init__(self, items):
        self.items = items


# 2. Function Definition
class FuncDef:
    def __init__(self, name, params, body, line=0):
        self.name = name
        self.params = params
        self.body = body
        self.line = line

# 3. Function Parameter
class Param:
    def __init__(self, name):
        self.name = name


# 4. Block
class Block:
    def __init__(self, statements):
        self.statements = statements


# 5. Variable Declaration
class Let:
    def __init__(self, name, value, line=0):
        self.name = name
        self.value = value
        self.line = line

# 6. Variable Assignment
class Assign:
    def __init__(self, name, value, line=0):
        self.name = name
        self.value = value
        self.line = line



# 7. Print Statement
class Print:
    def __init__(self, value):
        self.value = value


# 8. If Statement
class If:
    def __init__(self, condition, then_block, else_block=None):
        self.condition = condition
        self.then_block = then_block
        self.else_block = else_block


# 9. While Loop
class While:
    def __init__(self, condition, body):
        self.condition = condition
        self.body = body


# 10. Return Statement
class Return:
    def __init__(self, value, line=0):
        self.value = value
        self.line = line
class ExprStmt:
    def __init__(self, expr, line=0):
        self.expr = expr
        self.line = line

# =================================
# Expression Nodes
# =================================

# 11. Number
class Num:
    def __init__(self, value):
        self.value = value


# 12. Variable
class Var:
    def __init__(self, name, line=0):
        self.name = name
        self.line = line


# 13. Binary Operation
class BinOp:
    def __init__(self, op, left, right):
        self.op = op
        self.left = left
        self.right = right


# 14. Unary Operation
class UnaryOp:
    def __init__(self, op, operand):
        self.op = op
        self.operand = operand


# 15. Function Call
class Call:
    def __init__(self, name, args, line=0):
        self.name = name
        self.args = args
        self.line = line


# =================================
# AST Printer
# =================================

def print_ast(node, indent=0):

    space = " " * indent

    if node is None:
        print(space + "None")
        return

    if isinstance(node, list):
        for item in node:
            print_ast(item, indent)
        return

    # Print Node Name
    print(space + type(node).__name__)

    # Print Node Properties
    for key, value in vars(node).items():

        print(space + "  " + key + ":")

        if hasattr(value, "__dict__") or isinstance(value, list):
            print_ast(value, indent + 4)

        else:
            print(space + "    " + repr(value))


# =================================
# Testing AST
# =================================

if __name__ == "__main__":

    # let x = 10 + 5;

    tree = Program([
        Let(
            "x",
            BinOp(
                "+",
                Num(10),
                Num(5)
            )
        ),

        Print(
            Var("x")
        )
    ])

    print("\n========== AST TREE ==========\n")

    print_ast(tree)
