"""The k8s.py copies of the generators run the same code (docs/specs/check.md CHK-15)."""

import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OWN_BODY = {"certmanager", "rook-ceph", "strimzi"}


def code(path):
    """(code around body(), code in body() with its `import re`), without comments, docstrings and annotations."""
    tree = ast.parse(path.read_text(), str(path))
    body = [node for node in tree.body if ast.unparse(node) == "import re"]
    tree.body = [node for node in tree.body if node not in body]
    functions = (ast.FunctionDef, ast.AsyncFunctionDef)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, *functions)) and ast.get_docstring(node, False) is not None:
            del node.body[0]
        for _, value in ast.iter_fields(node):
            if isinstance(value, list):
                value[:] = [
                    ast.Assign([n.target], n.value, lineno=n.lineno) if isinstance(n, ast.AnnAssign) else n
                    for n in value
                    if not isinstance(n, ast.AnnAssign) or n.value
                ]
        if isinstance(node, ast.arg):
            node.annotation = None
        if isinstance(node, functions):
            node.returns = None
            if node.name == "body":
                body += node.body
                node.body = []
    return ast.unparse(tree), "\n".join(map(ast.unparse, body))


class Copies(unittest.TestCase):
    def test_same_code(self):
        expected, expected_body = code(ROOT / "kubernetes/k8s.py")
        self.assertIn("def body", expected)
        for path in sorted(ROOT.glob("*/k8s.py")):
            generator = path.parent.name
            with self.subTest(generator):
                found, found_body = code(path)
                self.assertEqual(found, expected)
                if generator not in OWN_BODY:
                    self.assertEqual(found_body, expected_body)
                else:
                    self.assertEqual("import re" in found_body.split("\n"), "re.fullmatch(" in found_body)


if __name__ == "__main__":
    unittest.main()
