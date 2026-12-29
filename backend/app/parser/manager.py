"""Parser manager for dispatching files to the correct language parser."""

import logging
import os
from typing import Optional

from app.parser.base import BaseParser, ParseResult
from app.parser.javascript_parser import JavaScriptParser
from app.parser.python_parser import PythonParser

logger = logging.getLogger(__name__)


class ParserManager:
    """Manages language parsers and routes files to the correct parser."""

    def __init__(self):
        from app.parser.extra import ExtraParser

        self._parsers: dict[str, BaseParser] = {}

        # Initialize available parsers
        for lang in ("java", "html", "css", "documentation"):
            self._parsers[lang] = ExtraParser(lang)
        try:
            self._parsers["python"] = PythonParser()
        except Exception as e:
            logger.error("Failed to initialize Python parser: %s", e)

        try:
            self._parsers["javascript"] = JavaScriptParser(
                is_typescript=False, is_tsx=False
            )
            self._parsers["typescript"] = JavaScriptParser(
                is_typescript=True, is_tsx=False
            )
            self._parsers["tsx"] = JavaScriptParser(is_typescript=True, is_tsx=True)
        except Exception as e:
            logger.error("Failed to initialize JS/TS parsers: %s", e)

    def get_parser(self, extension: str) -> Optional[BaseParser]:
        """Get the appropriate parser for a file extension."""
        ext_map = {
            ".java": "java",
            ".html": "html",
            ".css": "css",
            ".md": "documentation",
            ".rst": "documentation",
            ".txt": "documentation",
            ".cjs": "javascript",
            ".mjs": "javascript",
            ".py": "python",
            ".js": "javascript",
            ".jsx": "javascript",
            ".ts": "typescript",
            ".tsx": "tsx",
        }
        lang = ext_map.get(extension, extension.lower())
        return self._parsers.get(lang)

    def parse_file(self, file_path: str, repo_path: str) -> ParseResult:
        """Parse a source file and return extracted entities."""
        abs_path = os.path.join(repo_path, file_path)
        ext = os.path.splitext(file_path)[1].lower()

        parser = self.get_parser(ext)
        if not parser:
            return ParseResult(
                file_path=file_path,
                language="unknown",
                success=False,
                errors=["No parser available for extension"],
            )

        try:
            with open(abs_path, "r", encoding="utf-8", errors="replace") as f:
                source_code = f.read()

            return parser.parse(file_path, source_code)
        except Exception as e:
            logger.error("Failed to read or parse file %s: %s", file_path, e)
            return ParseResult(
                file_path=file_path, language="unknown", success=False, errors=[str(e)]
            )
