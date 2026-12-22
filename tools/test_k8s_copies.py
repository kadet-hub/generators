"""The k8s.py copies of the generators run the same code (docs/specs/check.md CHK-15)."""

import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OWN_BODY = {"certmanager", "rook-ceph", "strimzi"}


def methods(path):
    """{method: code}, without comments, docstrings and type annotations."""
    code = {}
    for node in ast.walk(ast.parse(path.read_text(), str(path))):
        if isinstance(node, ast.FunctionDef):
            node.returns = None
            for arg in node.args.args:
                arg.annotation = None
            if ast.get_docstring(node):
                del node.body[0]
            code[node.name] = ast.unparse(node)
    return code


class Copies(unittest.TestCase):
    def test_same_code(self):
        expected = methods(ROOT / "kubernetes/k8s.py")
        self.assertIn("body", expected)
        for path in sorted(ROOT.glob("*/k8s.py")):
            generator = path.parent.name
            with self.subTest(generator):
                own = {"body"} if generator in OWN_BODY else set()
                found = methods(path)
                self.assertEqual(found.keys(), expected.keys())
                for name in expected.keys() - own:
                    self.assertEqual(found[name], expected[name])


if __name__ == "__main__":
    unittest.main()
