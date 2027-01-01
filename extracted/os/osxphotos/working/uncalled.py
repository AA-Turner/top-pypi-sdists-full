"""Find uncalled functions"""

import ast
import sys


def find_functions_and_calls(filename):
    with open(filename, "r") as file:
        tree = ast.parse(file.read(), filename=filename)

    functions = set()
    calls = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            functions.add(node.name)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            calls.add(node.func.id)

    return functions, calls


def main(filename):
    functions, calls = find_functions_and_calls(filename)
    uncalled_functions = functions - calls

    if uncalled_functions:
        print("Uncalled functions:")
        for func in uncalled_functions:
            print(f"- {func}")
    else:
        print("All functions are called.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python find_uncalled_functions.py <filename>")
    else:
        main(sys.argv[1])
