# truth-table

A small command-line tool that prints the truth table for a propositional logic expression.
case BinaryOp(op, left, right):
    l = self._eval(left, env)
    r = self._eval(right, env)
    match op:
        case Operator.AND: return l and r
        case Operator.OR:  return l or r
        case Operator.XOR: return l != r        # xor on bools is just !=

## Usage

The tool is a single self-contained script with no runtime dependencies.
The easiest way to run it is with [uv](https://docs.astral.sh/uv/), which reads the inline script metadata and picks a suitable Python automatically:

```sh
uv run truth_table.py "a & b"
```

Or, since it has a shebang and no dependencies, run it directly with any Python 3.14+:

```sh
./truth_table.py "~(a | b)"
# or
python3 truth_table.py "a ^ b ^ c"
```

## Expression syntax

- **Atoms** are single letters (`a`-`z`, `A`-`Z`).
- **Operators**, highest to lowest precedence:
  - `~` — NOT (negation, binds tightest)
  - `&` `|` `^` — AND, OR, XOR (left-associative)
- Use parentheses `( )` to override precedence.

```sh
$ uv run truth_table.py "a & b"

 a │ b │ expr
───┼───┼──────
 T │ T │  T
 T │ F │  F
 F │ T │  F
 F │ F │  F
```

## Development

```sh
uv run pytest
```
