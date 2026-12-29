"""Python parser using tree-sitter for AST-based entity extraction."""

import logging
from typing import Optional

from tree_sitter import Language, Node, Parser

from app.parser.base import BaseParser, CodeEntity, CodeReference, ParseResult

logger = logging.getLogger(__name__)

try:
    import tree_sitter_python as tspython

    PY_LANGUAGE = Language(tspython.language())
except ImportError:
    PY_LANGUAGE = None
    logger.warning("tree-sitter-python not installed, Python parsing disabled")


class PythonParser(BaseParser):
    """Tree-sitter based Python parser."""

    def __init__(self):
        if PY_LANGUAGE is not None:
            self._parser = Parser(PY_LANGUAGE)
        else:
            self._parser = None

    def get_language(self) -> str:
        return "python"

    def parse(self, file_path: str, source_code: str) -> ParseResult:
        """Parse Python source code and extract entities."""
        result = ParseResult(file_path=file_path, language="python")

        if self._parser is None:
            result.errors.append("tree-sitter-python not available")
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
        """Recursively walk the AST and extract entities."""

        if node.type == "function_definition":
            entity = self._extract_function(node, file_path, source_code, parent_id)
            if entity:
                result.entities.append(entity)
                # Extract function calls within this function
                body = node.child_by_field_name("body")
                if body:
                    self._extract_calls(body, entity.id, file_path, result)
                    # Recurse into body for nested functions
                    for child in body.named_children:
                        self._walk_tree(
                            child, file_path, source_code, result, parent_id=entity.id
                        )
            return  # Don't recurse into function children again

        elif node.type == "class_definition":
            entity = self._extract_class(node, file_path, source_code, parent_id)
            if entity:
                result.entities.append(entity)
                body = node.child_by_field_name("body")
                if body:
                    for child in body.named_children:
                        self._walk_tree(
                            child, file_path, source_code, result, parent_id=entity.id
                        )
                # Extract inheritance
                superclasses = node.child_by_field_name("superclasses")
                if superclasses:
                    self._extract_inheritance(
                        superclasses, entity.id, file_path, result
                    )
            return

        elif node.type == "decorated_definition":
            # Find the actual definition inside the decorator wrapper
            for child in node.children:
                if child.type in ("function_definition", "class_definition"):
                    self._walk_tree(child, file_path, source_code, result, parent_id)
            return

        elif node.type in ("import_statement", "import_from_statement"):
            entities = self._extract_import(node, file_path, source_code, parent_id)
            result.entities.extend(entities)
            return

        elif node.type == "expression_statement":
            # Module-level assignments
            if parent_id is None:
                child = node.named_children[0] if node.named_children else None
                if child and child.type == "assignment":
                    entity = self._extract_variable(
                        child, file_path, source_code, parent_id
                    )
                    if entity:
                        result.entities.append(entity)
            return

        elif node.type == "assignment" and parent_id is None:
            entity = self._extract_variable(node, file_path, source_code, parent_id)
            if entity:
                result.entities.append(entity)
            return

        # Recurse into children for other node types
        for child in node.named_children:
            self._walk_tree(child, file_path, source_code, result, parent_id)

    def _extract_function(
        self, node: Node, file_path: str, source_code: str, parent_id: Optional[str]
    ) -> Optional[CodeEntity]:
        """Extract a function/method entity from a function_definition node."""
        name_node = node.child_by_field_name("name")
        if not name_node:
            return None

        name = name_node.text.decode("utf-8")
        start_line = node.start_point[0] + 1
        end_line = node.end_point[0] + 1

        # Determine if method (has parent class)
        entity_type = (
            "method"
            if parent_id
            and "class" in (parent_id.split("__")[1] if "__" in parent_id else "")
            else "function"
        )

        # Parameters
        params_node = node.child_by_field_name("parameters")
        parameters = params_node.text.decode("utf-8") if params_node else "()"

        # Return type
        return_type_node = node.child_by_field_name("return_type")
        return_type = (
            return_type_node.text.decode("utf-8").lstrip("-> ").strip()
            if return_type_node
            else None
        )

        # Async
        is_async = any(c.type == "async" for c in node.children if not c.is_named)

        # Docstring
        docstring = self._extract_docstring(node)

        entity_id = self._generate_entity_id(file_path, name, entity_type, start_line)

        return CodeEntity(
            id=entity_id,
            name=name,
            type=entity_type,
            file_path=file_path,
            start_line=start_line,
            end_line=end_line,
            language="python",
            code_snippet=self._extract_snippet(source_code, start_line, end_line),
            parent_id=parent_id,
            parameters=parameters,
            return_type=return_type,
            is_async=is_async,
            docstring=docstring,
        )

    def _extract_class(
        self, node: Node, file_path: str, source_code: str, parent_id: Optional[str]
    ) -> Optional[CodeEntity]:
        """Extract a class entity."""
        name_node = node.child_by_field_name("name")
        if not name_node:
            return None

        name = name_node.text.decode("utf-8")
        start_line = node.start_point[0] + 1
        end_line = node.end_point[0] + 1

        entity_id = self._generate_entity_id(file_path, name, "class", start_line)
        docstring = self._extract_docstring(node)

        return CodeEntity(
            id=entity_id,
            name=name,
            type="class",
            file_path=file_path,
            start_line=start_line,
            end_line=end_line,
            language="python",
            code_snippet=self._extract_snippet(source_code, start_line, end_line),
            parent_id=parent_id,
            docstring=docstring,
        )

    def _extract_import(
        self, node: Node, file_path: str, source_code: str, parent_id: Optional[str]
    ) -> list[CodeEntity]:
        """Extract import entities."""
        entities = []
        start_line = node.start_point[0] + 1
        end_line = node.end_point[0] + 1
        text = node.text.decode("utf-8")

        if node.type == "import_statement":
            # import foo, bar
            for child in node.named_children:
                if child.type == "dotted_name":
                    name = child.text.decode("utf-8")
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
                            language="python",
                            code_snippet=text,
                            import_source=name,
                            parent_id=parent_id,
                        )
                    )
                elif child.type == "aliased_import":
                    dotted = child.child_by_field_name("name")
                    if dotted:
                        name = dotted.text.decode("utf-8")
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
                                language="python",
                                code_snippet=text,
                                import_source=name,
                                parent_id=parent_id,
                            )
                        )

        elif node.type == "import_from_statement":
            # from foo import bar, baz
            module_node = node.child_by_field_name("module_name")
            module_name = module_node.text.decode("utf-8") if module_node else ""

            for child in node.named_children:
                if child.type == "dotted_name" and child != module_node:
                    name = child.text.decode("utf-8")
                    import_src = f"{module_name}.{name}" if module_name else name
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
                            language="python",
                            code_snippet=text,
                            import_source=import_src,
                            parent_id=parent_id,
                        )
                    )
                elif child.type == "aliased_import":
                    dotted = child.child_by_field_name("name")
                    if dotted:
                        name = dotted.text.decode("utf-8")
                        import_src = f"{module_name}.{name}" if module_name else name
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
                                language="python",
                                code_snippet=text,
                                import_source=import_src,
                                parent_id=parent_id,
                            )
                        )

            # If no specific imports found (e.g., from foo import *), add module import
            if not entities and module_name:
                eid = self._generate_entity_id(
                    file_path, module_name, "import", start_line
                )
                entities.append(
                    CodeEntity(
                        id=eid,
                        name=module_name,
                        type="import",
                        file_path=file_path,
                        start_line=start_line,
                        end_line=end_line,
                        language="python",
                        code_snippet=text,
                        import_source=module_name,
                        parent_id=parent_id,
                    )
                )

        return entities

    def _extract_variable(
        self, node: Node, file_path: str, source_code: str, parent_id: Optional[str]
    ) -> Optional[CodeEntity]:
        """Extract a module-level variable assignment."""
        left = node.child_by_field_name("left")
        if not left or left.type != "identifier":
            return None

        name = left.text.decode("utf-8")
        # Skip private/dunder variables
        if name.startswith("_") and not name.startswith("__"):
            return None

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
            language="python",
            code_snippet=self._extract_snippet(source_code, start_line, end_line),
            parent_id=parent_id,
        )

    def _extract_calls(
        self, node: Node, caller_id: str, file_path: str, result: ParseResult
    ) -> None:
        """Extract function call references from a code block."""
        if node.type == "call":
            func_node = node.child_by_field_name("function")
            if func_node:
                if func_node.type == "identifier":
                    target_name = func_node.text.decode("utf-8")
                elif func_node.type == "attribute":
                    target_name = func_node.text.decode("utf-8")
                else:
                    target_name = func_node.text.decode("utf-8")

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

    def _extract_inheritance(
        self,
        superclasses_node: Node,
        class_id: str,
        file_path: str,
        result: ParseResult,
    ) -> None:
        """Extract class inheritance references."""
        for child in superclasses_node.named_children:
            if child.type in ("identifier", "attribute"):
                parent_name = child.text.decode("utf-8")
                result.references.append(
                    CodeReference(
                        source_entity_id=class_id,
                        target_name=parent_name,
                        type="inherits",
                        line=child.start_point[0] + 1,
                    )
                )

    def _extract_docstring(self, node: Node) -> Optional[str]:
        """Extract docstring from a function or class definition."""
        body = node.child_by_field_name("body")
        if not body:
            return None

        for child in body.named_children:
            if child.type == "expression_statement":
                expr = child.named_children[0] if child.named_children else None
                if expr and expr.type == "string":
                    raw = expr.text.decode("utf-8")
                    # Strip triple quotes
                    for q in ('"""', "'''", '"', "'"):
                        if raw.startswith(q) and raw.endswith(q):
                            raw = raw[len(q) : -len(q)]
                            break
                    return raw.strip()
            break  # Docstring must be first statement
        return None
