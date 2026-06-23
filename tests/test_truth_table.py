import pytest

from truth_table import (
    Atom,
    BinaryOp,
    EOFToken,
    Evaluator,
    LexError,
    Lexer,
    Operator,
    ParseError,
    Parser,
    Token,
    TokenType,
    UnaryOp,
    classify_token,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def parse(expr: str):
    """Lex and parse an expression string into an AST node."""
    lexer = Lexer(expr)
    lexer.parse_tokens()
    return Parser(lexer.tokens).parse()


def evaluate(expr: str, env: dict[str, bool]) -> bool:
    return Evaluator(parse(expr)).evaluate(env)


# ---------------------------------------------------------------------------
# Lexer
# ---------------------------------------------------------------------------

class TestLexer:
    def test_atoms_and_operators(self):
        lexer = Lexer("a & b")
        lexer.parse_tokens()
        assert lexer.tokens == [
            Token(TokenType.ATOM, "a"),
            Token(TokenType.OPERATOR, Operator.AND),
            Token(TokenType.ATOM, "b"),
            Token(TokenType.EOF, EOFToken),
        ]

    def test_whitespace_is_ignored(self):
        lexer = Lexer("  a   |b ")
        lexer.parse_tokens()
        kinds = [t.kind for t in lexer.tokens]
        assert kinds == [
            TokenType.ATOM,
            TokenType.OPERATOR,
            TokenType.ATOM,
            TokenType.EOF,
        ]

    def test_empty_input_yields_only_eof(self):
        lexer = Lexer("")
        lexer.parse_tokens()
        assert lexer.tokens == [Token(TokenType.EOF, EOFToken)]

    @pytest.mark.parametrize("char", ["&", "|", "~", "^", "(", ")"])
    def test_all_operators_classify(self, char):
        token = classify_token(0, char)
        assert token.kind is TokenType.OPERATOR
        assert token.value is Operator(char)

    @pytest.mark.parametrize("bad", ["1", "!", "@", "."])
    def test_invalid_character_raises(self, bad):
        with pytest.raises(LexError):
            classify_token(3, bad)


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------

class TestParser:
    def test_single_atom(self):
        assert parse("a") == Atom("a")

    def test_not(self):
        assert parse("~a") == UnaryOp(Operator.NOT, Atom("a"))

    def test_binary_op(self):
        assert parse("a & b") == BinaryOp(Operator.AND, Atom("a"), Atom("b"))

    def test_left_associativity(self):
        # a & b & c  ->  (a & b) & c
        assert parse("a & b & c") == BinaryOp(
            Operator.AND,
            BinaryOp(Operator.AND, Atom("a"), Atom("b")),
            Atom("c"),
        )

    def test_not_binds_tighter_than_and(self):
        # ~a & b  ->  (~a) & b
        assert parse("~a & b") == BinaryOp(
            Operator.AND,
            UnaryOp(Operator.NOT, Atom("a")),
            Atom("b"),
        )

    def test_parentheses_override_precedence(self):
        # ~(a & b)  ->  ~(a & b), not (~a) & b
        assert parse("~(a & b)") == UnaryOp(
            Operator.NOT,
            BinaryOp(Operator.AND, Atom("a"), Atom("b")),
        )

    def test_nested_parentheses(self):
        assert parse("(a)") == Atom("a")
        assert parse("((a | b))") == BinaryOp(Operator.OR, Atom("a"), Atom("b"))

    def test_empty_expression_raises(self):
        with pytest.raises(ParseError):
            parse("")

    def test_unterminated_paren_raises(self):
        with pytest.raises(ParseError):
            parse("(a & b")

    def test_trailing_tokens_raise(self):
        with pytest.raises(ParseError):
            parse("a b")

    def test_missing_operand_raises(self):
        with pytest.raises(ParseError):
            parse("a &")


# ---------------------------------------------------------------------------
# Evaluator
# ---------------------------------------------------------------------------

class TestEvaluator:
    def test_get_atoms_collects_unique_names(self):
        ev = Evaluator(parse("a & b | a"))
        assert ev.get_atoms(ev.ast) == {"a", "b"}

    @pytest.mark.parametrize(
        "a,b,expected",
        [(True, True, True), (True, False, False), (False, False, False)],
    )
    def test_and(self, a, b, expected):
        assert evaluate("a & b", {"a": a, "b": b}) is expected

    @pytest.mark.parametrize(
        "a,b,expected",
        [(True, False, True), (False, False, False), (True, True, True)],
    )
    def test_or(self, a, b, expected):
        assert evaluate("a | b", {"a": a, "b": b}) is expected

    @pytest.mark.parametrize(
        "a,b,expected",
        [(True, True, False), (True, False, True), (False, False, False)],
    )
    def test_xor(self, a, b, expected):
        assert evaluate("a ^ b", {"a": a, "b": b}) is expected

    @pytest.mark.parametrize("a,expected", [(True, False), (False, True)])
    def test_not(self, a, expected):
        assert evaluate("~a", {"a": a}) is expected

    def test_precedence_in_evaluation(self):
        # ~a & b with a=True, b=True -> (~True) & True -> False
        assert evaluate("~a & b", {"a": True, "b": True}) is False

    def test_parentheses_change_result(self):
        env = {"a": False, "b": True}
        # ~(a | b) -> ~True -> False
        assert evaluate("~(a | b)", env) is False
        # ~a | b   -> True | True -> True
        assert evaluate("~a | b", env) is True

    def test_de_morgan_equivalence(self):
        # ~(a & b) == ~a | ~b for every assignment
        for a in (True, False):
            for b in (True, False):
                env = {"a": a, "b": b}
                assert evaluate("~(a & b)", env) == evaluate("~a | ~b", env)
