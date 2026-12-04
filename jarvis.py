"""Jarvis, a small offline terminal assistant. Requires Python 3.8+."""
import argparse
import ast
import math
import operator
import os
import platform
import tempfile
from datetime import datetime
from pathlib import Path

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.Mod: operator.mod}

def calculate(expression):
    """Evaluate a short arithmetic expression without executing Python code."""
    if len(expression) > 180:
        raise ValueError("Expression too long.")
    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return float(node.value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            value = visit(node.operand)
            return -value if isinstance(node.op, ast.USub) else value
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            return OPS[type(node.op)](visit(node.left), visit(node.right))
        raise ValueError("Use numbers, parentheses and + - * / %.")
    value = visit(ast.parse(expression, mode="eval").body)
    if not math.isfinite(value):
        raise ValueError("Result is outside the supported range.")
    return format(value, ".12g")

def answer(command):
    action, _, arg = command.strip().partition(" ")
    action = action.lower()
    if action in ("help", "?"):
        return "time | system | calc (12 + 8) / 4 | note TEXT | notes | quit"
    if action == "time":
        return datetime.now().astimezone().isoformat(timespec="seconds")
    if action == "system":
        return f"{platform.system()} {platform.release()} | {platform.machine()} | Python {platform.python_version()}"
    if action == "calc":
        return calculate(arg)
    if action in ("note", "notes"):
        folder = Path.home() / ".jarvis-cli" / "notes"
        if action == "notes":
            return "\n".join(p.read_text(encoding="utf-8") for p in sorted(folder.glob("*.txt"))) or "No notes yet."
        if not arg.strip():
            raise ValueError("Type note followed by your text.")
        folder.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=folder, delete=False, mode="w", encoding="utf-8") as temp:
            temp.write(arg.strip())
        os.replace(temp.name, folder / (datetime.now().strftime("%Y%m%d%H%M%S%f") + "-" + Path(temp.name).name + ".txt"))
        return "Saved."
    raise ValueError("Unknown command. Type help.")

def run(command):
    try:
        print(answer(command))
        return 0
    except (ValueError, SyntaxError, ArithmeticError, OSError) as exc:
        print(f"Jarvis: {exc}")
        return 1

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="*", help="Omit to start interactive mode.")
    args = parser.parse_args()
    if args.command:
        return run(" ".join(args.command))
    print("Jarvis | offline terminal assistant. Type help to see commands.")
    while True:
        try:
            command = input("jarvis> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if command.lower() in ("exit", "quit"):
            break
        if command:
            run(command)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
