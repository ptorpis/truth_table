#!/usr/bin/env python3
# /// script
# requires-python = ">=3.14"
# dependencies = []
# ///
import argparse
from enum import StrEnum, Enum
from typing import NamedTuple
from dataclasses import dataclass
from itertools import product

class Operator(StrEnum):
    AND = "&"
    OR = "|"
    NOT = "~"
    XOR = "^"
    OPEN_PAREN = "("
    CLOSE_PAREN = ")"

class EOFToken:
    pass

class TokenType(Enum):
    ATOM = str
    OPERATOR = Operator
    EOF = EOFToken

class Token(NamedTuple):
    kind: TokenType
    value: str | Operator

OPERATOR_CHARS = {op.value for op in Operator}

class LexError(Exception):
    pass

class ParseError(Exception):
    pass

def classify_token(pos, char):
    match char:
        case c if c in OPERATOR_CHARS:
            return Token(TokenType.OPERATOR, Operator(c))
        case c if c.isalpha():
            return Token(TokenType.ATOM, c)
        case _:
            raise LexError(f"unexpected character {char!r} at position {pos}")

INFIX_BP = {
    Operator.AND: 2,
    Operator.OR: 2,
    Operator.XOR: 2,
}

PREFIX_BP = {
    Operator.NOT: 3
}

@dataclass(frozen=True)
class Atom:
    name: str

@dataclass(frozen=True)
class UnaryOp:
    op: Operator
    operand: Node

@dataclass(frozen=True)
class BinaryOp:
    op: Operator
    left: Node
    right: Node

Node = Atom | UnaryOp | BinaryOp

class Lexer:
    def __init__(self, expr):
        self.expr = expr 
        self.tokens: list[Token] = []
    
    def parse_tokens(self):
        self.tokens = [classify_token(i, char) for i, char in enumerate(self.expr) if not char.isspace()]
        self.tokens.append(Token(TokenType.EOF, EOFToken))

    def print_parsed(self):
        for item in self.tokens:
            print(item)
        
SENTINEL = -1

class Parser:
    """
    Implements Pratt-parsing.
    """
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.cursor = 0

    def peek(self):
        return self.tokens[self.cursor]

    def consume(self):
        temp = self.tokens[self.cursor]
        self.cursor += 1
        return temp
    
    def infix_bp(self, token: Token) -> int:
        if token.kind is TokenType.OPERATOR:
            return INFIX_BP.get(token.value, SENTINEL)
        return SENTINEL

    def parse_expression(self, min_bp: int):
        token = self.consume()

        match token:
            case t if token.kind == TokenType.ATOM:
                left = Atom(t.value)
            case t if token.kind == TokenType.OPERATOR and token.value == Operator.NOT:
                operand = self.parse_expression(PREFIX_BP[Operator.NOT])
                left = UnaryOp(Operator.NOT, operand)
            case t if token.kind == TokenType.OPERATOR and token.value == Operator.OPEN_PAREN:
                inner = self.parse_expression(0)
                closer = self.consume()
                if closer.value is not Operator.CLOSE_PAREN: raise ParseError("Unterminated expression in '(")
                left = inner
            case _:
                raise ParseError(f"Expected operand, got {token.kind}")

        while True:
            next = self.peek()
            binding_power = self.infix_bp(next)
            if binding_power <= min_bp:
                break
            operator = self.consume()
            right = self.parse_expression(binding_power)
            left = BinaryOp(operator.value, left, right)

        return left
    
    def parse(self) -> Node:
        node = self.parse_expression(0)
        if self.peek().kind is not TokenType.EOF: raise ParseError("Trailing tokens not parsed")
        return node

class Evaluator:
    def __init__(self, ast: Node):
        self.ast = ast
    
    def print_nodes(self):
        print(self.ast)
    
    def get_atoms(self, node: Node) -> set[str]:
        match node:
            case Atom(name):
                return {name}
            case UnaryOp(_, operand):
                return self.get_atoms(operand)
            case BinaryOp(_, left, right):
                return self.get_atoms(left) | self.get_atoms(right)
    
    def evaluate(self, env):
        return self._eval(self.ast, env)

    def _eval(self, node: Node, env) -> bool:
        match node:
            case Atom(name):
                return env[name]
            case UnaryOp(_, operand):
                return not self._eval(operand, env)
            case BinaryOp(op, left, right):
                l = self._eval(left, env)
                r = self._eval(right, env)
                match op:
                    case Operator.AND: return l and r
                    case Operator.OR:  return l or r
                    case Operator.XOR: return l != r


    def make_table(self, atoms: set[str]):
        atoms = sorted(atoms)
        headers = atoms + ["expr"]
        widths = [len(h) for h in headers]
        print()

        VBAR = '\u2502'
        HBAR = '\u2500'
        CROSS = '\u253c'

        def fmt(b: bool) -> str:
            return "T" if b else "F"

        def row(cells: list[str]) -> str:
            return f" {VBAR} ".join(f"{c:^{w}}" for c, w in zip(cells, widths))

        separator = f"{HBAR}{CROSS}{HBAR}".join(HBAR * w for w in widths)

        print(row(headers))
        print(separator)
        for values in product([True, False], repeat=len(atoms)):
            env = dict(zip(atoms, values))
            result = self.evaluate(env)
            cells = [fmt(v) for v in values] + [fmt(result)]
            print(row(cells))
        print()



def main():
    parser = argparse.ArgumentParser(
        description=(
            "Generate the truth table for a propositional logic expression.\n\n"
            "Atoms are single letters (a-z, A-Z). Supported operators, from "
            "highest to lowest precedence:\n"
            "  ~   NOT  (negation, binds tightest)\n"
            "  & | ^   AND, OR, XOR (left-associative)\n"
            "Use parentheses ( ) to override precedence."
        ),
        epilog=(
            "examples:\n"
            "  %(prog)s \"a & b\"\n"
            "  %(prog)s \"~(a | b)\"\n"
            "  %(prog)s \"a ^ b ^ c\"\n"
            "  %(prog)s \"(a & b) | ~c\""
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "expr",
        help="the logic expression to evaluate, e.g. \"~a & (b | c)\"",
    )
    args = parser.parse_args()

    lexer = Lexer(args.expr)
    lexer.parse_tokens()
    expression_parser = Parser(lexer.tokens)
    node = expression_parser.parse()
    evaluator = Evaluator(node)
    atoms = evaluator.get_atoms(evaluator.ast)
    evaluator.make_table(atoms)


if __name__ == '__main__':
    main()