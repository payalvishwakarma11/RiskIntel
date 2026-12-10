from pathlib import Path

from analyzer.dependency_graph import _resolve_import, _text_imports


def test_resolves_python_module_by_unique_basename():
    modules = {"backend.angle_calculator": "backend.angle_calculator"}
    basenames = {"angle_calculator": ["backend.angle_calculator"]}
    resolved = _resolve_import(
        "angle_calculator",
        Path("backend/main.py"),
        modules,
        basenames,
    )
    assert resolved == "backend.angle_calculator"


def test_resolves_relative_typescript_import():
    modules = {"src/utils/format": "src/utils/format"}
    basenames = {"format": ["src/utils/format"]}
    resolved = _resolve_import(
        "./utils/format",
        Path("src/components/view.tsx"),
        modules,
        basenames,
    )
    assert resolved == "src/utils/format"


def test_extracts_javascript_import_forms():
    source = '''
import { helper } from "./helper";
const service = require("../services/service");
const lazy = import("./lazy");
'''
    imports = _text_imports(Path("src/app.js"), source)
    assert "./helper" in imports
    assert "../services/service" in imports
    assert "./lazy" in imports


def test_extracts_java_and_go_imports():
    java_imports = _text_imports(
        Path("src/Main.java"),
        "import com.example.service.UserService;\\n",
    )
    go_imports = _text_imports(
        Path("main.go"),
        'import (\\n "fmt"\\n "example.com/app/core"\\n)\\n',
    )
    assert "com.example.service.UserService" in java_imports
    assert "fmt" in go_imports
    assert "example.com/app/core" in go_imports
