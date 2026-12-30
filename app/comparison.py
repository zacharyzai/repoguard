"""Opt-in observations on two isolated predicates over exact built-in integers."""

import ast
import operator
from collections.abc import Collection
from itertools import product

OPERATORS = {
    ast.Lt: ("<", operator.lt),
    ast.LtE: ("<=", operator.le),
    ast.Gt: (">", operator.gt),
    ast.GtE: (">=", operator.ge),
    ast.Eq: ("==", operator.eq),
    ast.NotEq: ("!=", operator.ne),
}


def _operand(node, integers):
    if isinstance(node, ast.Name) and node.id in integers:
        return node.id
    if isinstance(node, ast.Constant) and type(node.value) is int:
        return node.value
    if (
        isinstance(node, ast.UnaryOp)
        and isinstance(node.op, (ast.USub, ast.UAdd))
        and isinstance(node.operand, ast.Constant)
        and type(node.operand.value) is int
    ):
        return (
            -node.operand.value if isinstance(node.op, ast.USub) else node.operand.value
        )
    raise ValueError("Expected an integer literal or known integer name")


def _predicate(source, integers):
    if len(source.encode()) > 16384:
        raise ValueError("Snippet exceeds 16 KiB")
    tree = ast.parse(source)
    if len(tree.body) != 1:
        raise ValueError("Expected one expression or function")
    stmt = tree.body[0]
    function = None
    if isinstance(stmt, ast.Expr):
        node = stmt.value
    elif isinstance(stmt, ast.FunctionDef):
        args = stmt.args
        if (
            stmt.decorator_list
            or (
                stmt.returns is not None
                and not (
                    isinstance(stmt.returns, ast.Name) and stmt.returns.id == "bool"
                )
            )
            or getattr(stmt, "type_params", [])
            or args.defaults
            or args.vararg
            or args.kwarg
            or args.kwonlyargs
            or args.posonlyargs
            or len(stmt.body) != 1
            or not isinstance(stmt.body[0], ast.Return)
        ):
            raise ValueError("Expected a plain function with a single return")
        integers = {
            a.arg
            for a in args.args
            if isinstance(a.annotation, ast.Name) and a.annotation.id == "int"
        }
        if len(integers) != len(args.args):
            raise ValueError("Every parameter must specify int")
        function = (stmt.name, tuple(a.arg for a in args.args))
        node = stmt.body[0].value
    else:
        raise ValueError("Unsupported statement")
    if (
        not isinstance(node, ast.Compare)
        or len(node.ops) != 1
        or type(node.ops[0]) not in OPERATORS
    ):
        raise ValueError("Expected one supported comparison")
    pair = [_operand(node.left, integers), _operand(node.comparators[0], integers)]
    info = dict(
        line=node.lineno,
        end_line=node.end_lineno,
        operator=OPERATORS[type(node.ops[0])][0],
        operands=pair,
        literals=[v for v in pair if isinstance(v, int)],
    )
    return function, info, OPERATORS[type(node.ops[0])][1]


def _outcome(info, test, inputs):
    left, right = (inputs[v] if isinstance(v, str) else v for v in info["operands"])
    return test(left, right)


def compare(before: str, after: str, *, integer_names: Collection[str] = ()) -> dict:
    """Compare single expressions or two matching, single-return functions.

    Pass names known to have exact built-in int values for expressions.
    A function's bare int annotations supply that conditional assumption.
    Locations are one-based and relative to the respective input snippet.
    A witness is one differing input. A boundary records the first literal
    checked for one variable, even if the two predicates agree there.
    """
    result = dict(
        origin="integer-comparison", status="Inconclusive", boundary=None, witness=None
    )
    if isinstance(integer_names, str) or any(type(n) is not str for n in integer_names):
        raise ValueError("Supply a collection of known integer names")
    try:
        old_fn, old, old_test = _predicate(before, integer_names)
        result["before"] = old
        new_fn, new, new_test = _predicate(after, integer_names)
        result["after"] = new
    except (SyntaxError, UnicodeError, RecursionError, OverflowError):
        return result | {"reason": "Cannot parse snippet"}
    except ValueError as error:
        return result | {"reason": str(error)}

    def names(info):
        return sorted({v for v in info["operands"] if isinstance(v, str)})

    keys = names(old)
    if old_fn != new_fn or keys != names(new):
        return result | {"reason": "Different functions or variable sets"}

    # One variable: each endpoint and its integer neighbors cover all
    # regions. Two variables: only less, equal and greater are possible.
    literals = list(dict.fromkeys(old["literals"] + new["literals"]))
    candidates = (
        literals + [v + d for v in literals for d in (-1, 1)] if literals else [0, 1]
    )
    for values in product(dict.fromkeys(candidates), repeat=len(keys)):
        inputs = dict(zip(keys, values, strict=True))

        a = _outcome(old, old_test, inputs)
        b = _outcome(new, new_test, inputs)
        observation = dict(inputs=inputs, before=a, after=b, differs=a != b)
        if len(keys) == 1 and values[0] in literals and result["boundary"] is None:
            result["boundary"] = observation
        if a != b:
            return result | dict(status="Different", witness=observation)
    return result | dict(status="Equivalent")
