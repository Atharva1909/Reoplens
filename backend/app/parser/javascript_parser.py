"""JavaScript and TypeScript parser using tree-sitter."""

import logging
from typing import Optional

from tree_sitter import Language, Node, Parser

from app.parser.base import BaseParser, CodeEntity, CodeReference, ParseResult

logger = logging.getLogger(__name__)

try:
    import tree_sitter_javascript as tsjs
    import tree_sitter_typescript as tsts

    JS_LANGUAGE = Language(tsjs.language())
    TS_LANGUAGE = Language(tsts.language_typescript())
    TSX_LANGUAGE = Language(tsts.language_tsx())
except ImportError:
    JS_LANGUAGE = None
    TS_LANGUAGE = None
    TSX_LANGUAGE = None
    logger.warning("tree-sitter-javascript/typescript not installed")


class JavaScriptParser(BaseParser):
    """Tree-sitter based JS/TS parser."""

    def __init__(self, is_typescript: bool = False, is_tsx: bool = False):
        self.is_typescript = is_typescript
        self.is_tsx = is_tsx

        lang = JS_LANGUAGE
        if is_tsx and TSX_LANGUAGE:
            lang = TSX_LANGUAGE
        elif is_typescript and TS_LANGUAGE:
            lang = TS_LANGUAGE

        if lang:
            self._parser = Parser(lang)
        else:
            self._parser = None

    def get_language(self) -> str:
        return "typescript" if self.is_typescript else "javascript"

    def parse(self, file_path: str, source_code: str) -> ParseResult:
        lang_str = self.get_language()
        result = ParseResult(file_path=file_path, language=lang_str)

        if self._parser is None:
            result.errors.append(f"tree-sitter-{lang_str} not available")
            result.success = False
            return result

        try:
            tree = self._parser.parse(source_code.encode("utf-8"))
            if tree.root_node.has_error:
                result.errors.append("Syntax recovery used")
            self._walk_tree(
                tree.root_node, file_path, source_code, result, parent_id=None
            )
        except Exception as e:
            result.errors.append(f"Parse error: {str(e)}")
            result.success = False
            logger.error("Failed to parse %s: %s", file_path, e)

        return result

    def _walk_tree(
        self,
        node: Node,
        file_path: str,
        source_code: str,
        result: ParseResult,
        parent_id: Optional[str],
    ) -> None:
        if node.type in (
            "function_declaration",
            "generator_function_declaration",
            "method_definition",
            "arrow_function",
        ):
            entity = self._extract_function(node, file_path, source_code, parent_id)
            if entity:
                result.entities.append(entity)
                body = node.child_by_field_name("body")
                if body:
                    self._extract_calls(body, entity.id, file_path, result)
                    for child in body.named_children:
                        self._walk_tree(
                            child, file_path, source_code, result, parent_id=entity.id
                        )
            return

        elif node.type in (
            "class_declaration",
            "interface_declaration",
            "type_alias_declaration",
        ):
            entity = self._extract_class(node, file_path, source_code, parent_id)
            if entity:
                result.entities.append(entity)
                for part in node.named_children:
                    if part.type == "class_heritage" and part.named_children:
                        result.references.append(
                            CodeReference(
                                entity.id,
                                part.named_children[0].text.decode().split()[-1],
                                "inherits",
                                entity.start_line,
                            )
                        )
                body = node.child_by_field_name("body")
                if body:
                    for child in body.named_children:
                        self._walk_tree(
                            child, file_path, source_code, result, parent_id=entity.id
                        )
            return

        elif node.type == "import_statement":
            entities = self._extract_import(node, file_path, source_code, parent_id)
            result.entities.extend(entities)
            return

        elif (
            node.type in ("lexical_declaration", "variable_declaration")
            and parent_id is None
        ):
            for child in node.named_children:
                if child.type == "variable_declarator":
                    entity = self._extract_variable(
                        child, file_path, source_code, parent_id
                    )
                    if entity:
                        result.entities.append(entity)

                        # Arrow functions assigned to variables
                        val = child.child_by_field_name("value")
                        if val and val.type == "arrow_function":
                            self._walk_tree(
                                val, file_path, source_code, result, parent_id=entity.id
                            )
            return

        elif node.type == "export_statement":
            for child in node.named_children:
                self._walk_tree(child, file_path, source_code, result, parent_id)
            return

        for child in node.named_children:
            self._walk_tree(child, file_path, source_code, result, parent_id)

    def _extract_function(
        self, node: Node, file_path: str, source_code: str, parent_id: Optional[str]
    ) -> Optional[CodeEntity]:
        name_node = node.child_by_field_name("name")
        name = name_node.text.decode("utf-8") if name_node else "<anonymous>"

        # If it's an arrow function without a name, try to find parent declarator
        if (
            name == "<anonymous>"
            and node.parent
            and node.parent.type == "variable_declarator"
        ):
            n = node.parent.child_by_field_name("name")
            if n:
                name = n.text.decode("utf-8")

        start_line = node.start_point[0] + 1
        end_line = node.end_point[0] + 1

        entity_type = "method" if node.type == "method_definition" else "function"
        is_async = any(c.type == "async" for c in node.children if not c.is_named)

        params_node = node.child_by_field_name("parameters")
        parameters = params_node.text.decode("utf-8") if params_node else "()"

        # Extract TS return type if present
        return_type = None
        ret_node = node.child_by_field_name("return_type")
        if ret_node:
            return_type = ret_node.text.decode("utf-8").lstrip(": ")

        eid = self._generate_entity_id(file_path, name, entity_type, start_line)
        return CodeEntity(
            id=eid,
            name=name,
            type=entity_type,
            file_path=file_path,
            start_line=start_line,
            end_line=end_line,
            language=self.get_language(),
            code_snippet=self._extract_snippet(source_code, start_line, end_line),
            parent_id=parent_id,
            parameters=parameters,
            return_type=return_type,
            is_async=is_async,
        )

    def _extract_class(
        self, node: Node, file_path: str, source_code: str, parent_id: Optional[str]
    ) -> Optional[CodeEntity]:
        name_node = node.child_by_field_name("name")
        if not name_node:
            return None

        name = name_node.text.decode("utf-8")
        start_line = node.start_point[0] + 1
        end_line = node.end_point[0] + 1

        entity_type = (
            "interface"
            if node.type in ("interface_declaration", "type_alias_declaration")
            else "class"
        )
        eid = self._generate_entity_id(file_path, name, entity_type, start_line)

        return CodeEntity(
            id=eid,
            name=name,
            type=entity_type,
            file_path=file_path,
            start_line=start_line,
            end_line=end_line,
            language=self.get_language(),
            code_snippet=self._extract_snippet(source_code, start_line, end_line),
            parent_id=parent_id,
        )

    def _extract_import(
        self, node: Node, file_path: str, source_code: str, parent_id: Optional[str]
    ) -> list[CodeEntity]:
        entities = []
        source_node = node.child_by_field_name("source")
        if not source_node:
            return entities

        import_src = source_node.text.decode("utf-8").strip("'\"")
        start_line = node.start_point[0] + 1
        end_line = node.end_point[0] + 1
        text = node.text.decode("utf-8")

        # Look for import clauses
        for child in node.named_children:
            if child.type == "import_clause":
                for item in child.named_children:
                    if item.type in ("identifier", "named_imports"):
                        if item.type == "identifier":
                            name = item.text.decode("utf-8")
                            eid = self._generate_entity_id(
                                file_path, name, "import", start_line
                            )
                            entities.append(
                                CodeEntity(
                                    id=eid,
                                    name=name,
                                    type="import",
                                    file_path=file_path,
                                    start_line=start_line,
                                    end_line=end_line,
                                    language=self.get_language(),
                                    code_snippet=text,
                                    import_source=import_src,
                                    parent_id=parent_id,
                                )
                            )
                        elif item.type == "named_imports":
                            for spec in item.named_children:
                                if spec.type == "import_specifier":
                                    name_n = spec.child_by_field_name("name")
                                    alias_n = spec.child_by_field_name("alias")
                                    name = (alias_n or name_n).text.decode("utf-8")
                                    eid = self._generate_entity_id(
                                        file_path, name, "import", start_line
                                    )
                                    entities.append(
                                        CodeEntity(
                                            id=eid,
                                            name=name,
                                            type="import",
                                            file_path=file_path,
                                            start_line=start_line,
                                            end_line=end_line,
                                            language=self.get_language(),
                                            code_snippet=text,
                                            import_source=import_src,
                                            parent_id=parent_id,
                                        )
                                    )
        return entities

    def _extract_variable(
        self, node: Node, file_path: str, source_code: str, parent_id: Optional[str]
    ) -> Optional[CodeEntity]:
        name_node = node.child_by_field_name("name")
        if not name_node:
            return None

        name = name_node.text.decode("utf-8")
        start_line = node.start_point[0] + 1
        end_line = node.end_point[0] + 1
        eid = self._generate_entity_id(file_path, name, "variable", start_line)

        return CodeEntity(
            id=eid,
            name=name,
            type="variable",
            file_path=file_path,
            start_line=start_line,
            end_line=end_line,
            language=self.get_language(),
            code_snippet=self._extract_snippet(source_code, start_line, end_line),
            parent_id=parent_id,
        )

    def _extract_calls(
        self, node: Node, caller_id: str, file_path: str, result: ParseResult
    ) -> None:
        if node.type == "call_expression":
            func_node = node.child_by_field_name("function")
            if func_node:
                target_name = func_node.text.decode("utf-8")
                # Strip out property access objects (e.g. `console.log` -> `log`)
                if func_node.type == "member_expression":
                    prop = func_node.child_by_field_name("property")
                    if prop:
                        target_name = prop.text.decode("utf-8")

                result.references.append(
                    CodeReference(
                        source_entity_id=caller_id,
                        target_name=target_name,
                        type="calls",
                        line=node.start_point[0] + 1,
                    )
                )

        for child in node.named_children:
            self._extract_calls(child, caller_id, file_path, result)
