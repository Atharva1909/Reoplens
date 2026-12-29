"""Additional Tree-sitter grammars and line-addressable documentation chunks."""

from importlib import import_module

from tree_sitter import Language, Parser

from app.parser.base import BaseParser, CodeEntity, CodeReference, ParseResult


class ExtraParser(BaseParser):
    def __init__(self, language):
        self.language = language
        if language != "documentation":
            self.parser = Parser(
                Language(import_module("tree_sitter_" + language).language())
            )

    def get_language(self):
        return self.language

    def parse(self, file_path, source_code):
        result = ParseResult(file_path, self.language)

        def add(name, kind, start, end, snippet, parent=None):
            entity = CodeEntity(
                str(len(result.entities)),
                name[:180],
                kind,
                file_path,
                start,
                end,
                self.language,
                snippet[:5000],
                parent,
            )
            result.entities.append(entity)
            return entity

        if self.language == "documentation":
            lines = source_code.splitlines()
            for i in range(0, len(lines), 32):
                chunk = lines[i : i + 32]
                add(
                    next((x.strip("# ") for x in chunk if x.strip()), file_path),
                    "document",
                    i + 1,
                    i + len(chunk),
                    "\n".join(chunk),
                )
            return result

        def visit(n, parent=None):
            kind = {
                "class_declaration": "class",
                "interface_declaration": "interface",
                "enum_declaration": "enum",
                "record_declaration": "record",
                "method_declaration": "method",
                "constructor_declaration": "method",
                "import_declaration": "import",
                "rule_set": "selector",
                "element": "element",
                "script_element": "element",
                "style_element": "element",
            }.get(n.type)
            name = n.child_by_field_name("name")
            line = n.start_point.row + 1
            if kind:
                text = n.text.decode()
                label = (
                    name.text.decode()
                    if name
                    else text.split("{")[0].split(">")[0].strip()
                )
                if kind == "import":
                    label = text.rstrip(";").split()[-1]
                ent = add(
                    label.split(".")[-1] if kind == "import" else label,
                    kind,
                    line,
                    n.end_point.row + 1,
                    text,
                    parent,
                )
                parent = ent.id
                if kind == "import":
                    ent.import_source = label
                base = n.child_by_field_name("superclass")
                if base:
                    result.references.append(
                        CodeReference(
                            parent, base.text.decode().split()[-1], "inherits", line
                        )
                    )
            elif n.type == "method_invocation" and name and parent is not None:
                result.references.append(
                    CodeReference(parent, name.text.decode(), "calls", line)
                )
            for child in n.named_children:
                visit(child, parent)

        root = self.parser.parse(source_code.encode()).root_node
        if root.has_error:
            result.errors.append("Syntax recovery used")
        visit(root)
        return result
