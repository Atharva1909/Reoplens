"""Test python parser."""

from app.parser.python_parser import PythonParser
from app.parser.base import ParseResult

def test_python_parser_extracts_functions():
    """Test the Python tree-sitter parser on a code snippet."""
    parser = PythonParser()
    if parser._parser is None:
        # Skip if tree-sitter-python not installed
        return
        
    code = '''
import sys
from os import path

def hello_world(name: str) -> str:
    """Say hello."""
    return f"Hello, {name}!"

class Greeter:
    def greet(self):
        print(hello_world("RepoLens"))
    '''
    
    result = parser.parse("test.py", code)
    assert result.success is True
    
    # Imports
    assert len(result.imports) == 2
    import_names = [i.name for i in result.imports]
    assert "sys" in import_names
    assert "path" in import_names
    
    # Functions
    funcs = [f for f in result.functions if f.name == "hello_world"]
    assert len(funcs) == 1
    assert funcs[0].return_type == "str"
    assert funcs[0].docstring == "Say hello."
    
    # Classes
    classes = result.classes
    assert len(classes) == 1
    assert classes[0].name == "Greeter"
    
    # Methods
    methods = result.methods
    assert len(methods) == 1
    assert methods[0].name == "greet"
    
    # Calls
    call_targets = [ref.target_name for ref in result.references if ref.type == "calls"]
    assert "hello_world" in call_targets
    assert "print" in call_targets
