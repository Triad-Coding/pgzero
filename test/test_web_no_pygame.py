"""No module of the package imports pygame: in the browser there is none."""
import ast
import os
import unittest

PACKAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pgzero")


class NoPygameTest(unittest.TestCase):
    def test_no_module_imports_pygame(self):
        found = []
        for folder, _, files in os.walk(PACKAGE):
            for name in files:
                if not name.endswith(".py"):
                    continue
                path = os.path.join(folder, name)
                with open(path, encoding="utf8") as f:
                    tree = ast.parse(f.read(), path)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        modules = [alias.name for alias in node.names]
                    elif isinstance(node, ast.ImportFrom) and node.level == 0:
                        modules = [node.module or ""]
                    else:
                        continue
                    for module in modules:
                        if module == "pygame" or module.startswith("pygame."):
                            found.append("{}:{} imports {}".format(
                                os.path.relpath(path, PACKAGE), node.lineno, module))
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
