"""Base parser abstract class defining the parser interface."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class CodeEntity:
    """A parsed code entity (function, class, method, import, variable)."""

    id: str
    name: str
    type: str  # function, class, method, import, variable, interface
    file_path: str
    start_line: int
    end_line: int
    language: str
    code_snippet: str = ""
    parent_id: Optional[str] = None
    # For imports
    import_source: Optional[str] = None
    # For functions
    parameters: Optional[str] = None
    return_type: Optional[str] = None
    is_async: bool = False
    docstring: Optional[str] = None


@dataclass
class CodeReference:
    """A reference from one entity to another (call, import, usage)."""

    source_entity_id: str
    target_name: str
    type: str  # calls, imports, references, inherits
    line: int
    confidence: float = 1.0


@dataclass
class ParseResult:
    """Result of parsing a single source file."""

    file_path: str
    language: str
    entities: list[CodeEntity] = field(default_factory=list)
    references: list[CodeReference] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    success: bool = True

    @property
    def functions(self) -> list[CodeEntity]:
        return [e for e in self.entities if e.type == "function"]

    @property
    def classes(self) -> list[CodeEntity]:
        return [e for e in self.entities if e.type == "class"]

    @property
    def methods(self) -> list[CodeEntity]:
        return [e for e in self.entities if e.type == "method"]

    @property
    def imports(self) -> list[CodeEntity]:
        return [e for e in self.entities if e.type == "import"]

    @property
    def variables(self) -> list[CodeEntity]:
        return [e for e in self.entities if e.type == "variable"]


class BaseParser(ABC):
    """Abstract base class for language-specific parsers."""

    @abstractmethod
    def get_language(self) -> str:
        """Return the language this parser handles."""
        ...

    @abstractmethod
    def parse(self, file_path: str, source_code: str) -> ParseResult:
        """Parse source code and extract entities and references.

        Args:
            file_path: Relative path to the file.
            source_code: The source code content.

        Returns:
            ParseResult with extracted entities and references.
        """
        ...

    def _generate_entity_id(
        self, file_path: str, name: str, entity_type: str, line: int
    ) -> str:
        """Generate a stable entity ID."""
        # Use path + name + type + line for uniqueness
        safe_path = file_path.replace("/", "_").replace("\\", "_").replace(".", "_")
        return f"{safe_path}__{entity_type}__{name}__{line}"

    def _extract_snippet(
        self, source_code: str, start_line: int, end_line: int, max_lines: int = 20
    ) -> str:
        """Extract a code snippet from source code."""
        lines = source_code.split("\n")
        start = max(0, start_line - 1)
        end = min(len(lines), end_line)
        # Limit snippet size
        if end - start > max_lines:
            end = start + max_lines
        return "\n".join(lines[start:end])
