"""Repository scanner — traverses directories, detects source files, collects metadata."""

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass
class ScannedFile:
    """Metadata for a single scanned source file."""

    path: str
    relative_path: str
    extension: str
    language: str
    size: int
    line_count: int


@dataclass
class ScanResult:
    """Complete scan result for a repository."""

    repo_path: str
    files: list[ScannedFile] = field(default_factory=list)
    unsupported_files: list[str] = field(default_factory=list)
    skipped_large_files: list[str] = field(default_factory=list)
    ignored_dirs: list[str] = field(default_factory=list)
    total_files_found: int = 0
    scan_errors: list[str] = field(default_factory=list)

    @property
    def success(self):
        return not self.scan_errors

    @property
    def supported_file_count(self) -> int:
        return len(self.files)

    @property
    def language_distribution(self) -> dict[str, int]:
        dist: dict[str, int] = {}
        for f in self.files:
            dist[f.language] = dist.get(f.language, 0) + 1
        return dist


class RepositoryScanner:
    """Scans a repository directory tree and detects supported source files."""

    def __init__(
        self,
        ignored_dirs: Optional[list[str]] = None,
        supported_extensions: Optional[dict[str, str]] = None,
        max_file_size: int = 0,
    ):
        self.ignored_dirs = set(ignored_dirs or settings.ignored_directories)
        self.supported_extensions = (
            supported_extensions or settings.supported_extensions
        )
        self.max_file_size = max_file_size or settings.max_file_size

    def scan(self, repo_path: str) -> ScanResult:
        """Scan a repository directory and return results.

        Args:
            repo_path: Absolute path to the repository root.

        Returns:
            ScanResult with detected files and metadata.
        """
        repo_path = os.path.abspath(repo_path)
        result = ScanResult(repo_path=repo_path)

        if not os.path.isdir(repo_path):
            result.scan_errors.append(f"Repository path does not exist: {repo_path}")
            logger.error("Repository path does not exist: %s", repo_path)
            return result

        logger.info("Scanning repository: %s", repo_path)

        for root, dirs, filenames in os.walk(
            repo_path, onerror=lambda e: result.scan_errors.append(str(e))
        ):
            # Filter out ignored directories (modifies dirs in-place to prune traversal)
            original_dirs = dirs[:]
            dirs[:] = [
                d
                for d in dirs
                if not self._should_ignore_dir(d)
                and not os.path.islink(os.path.join(root, d))
                and not getattr(os.path, "isjunction", lambda _: False)(
                    os.path.join(root, d)
                )
            ]
            for ignored in set(original_dirs) - set(dirs):
                result.ignored_dirs.append(os.path.join(root, ignored))

            for filename in filenames:
                result.total_files_found += 1
                file_path = os.path.join(root, filename)
                relative_path = os.path.relpath(file_path, repo_path).replace("\\", "/")
                ext = os.path.splitext(filename)[1].lower()

                if (
                    os.path.islink(file_path)
                    or not os.path.isfile(file_path)
                    or not Path(file_path)
                    .resolve()
                    .is_relative_to(Path(repo_path).resolve())
                ):
                    continue
                if filename.lower() == "readme":
                    ext = ".md"
                # Check if supported
                if ext not in self.supported_extensions:
                    result.unsupported_files.append(relative_path)
                    continue

                # Check file size
                try:
                    file_size = os.path.getsize(file_path)
                except OSError as e:
                    result.scan_errors.append(f"Cannot read {relative_path}: {e}")
                    continue

                if file_size > self.max_file_size:
                    result.skipped_large_files.append(relative_path)
                    logger.warning(
                        "Skipping large file (%d bytes): %s", file_size, relative_path
                    )
                    continue

                # Count lines
                line_count = self._count_lines(file_path)

                language = self.supported_extensions[ext]
                scanned = ScannedFile(
                    path=file_path,
                    relative_path=relative_path,
                    extension=ext,
                    language=language,
                    size=file_size,
                    line_count=line_count,
                )
                result.files.append(scanned)

        logger.info(
            "Scan complete: %d supported files, %d unsupported, %d skipped (large)",
            result.supported_file_count,
            len(result.unsupported_files),
            len(result.skipped_large_files),
        )
        return result

    def _should_ignore_dir(self, dirname: str) -> bool:
        """Check if a directory should be ignored."""
        return dirname in self.ignored_dirs or dirname.startswith(".")

    def _count_lines(self, file_path: str) -> int:
        """Count lines in a file, handling encoding errors gracefully."""
        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                return sum(1 for _ in f)
        except Exception:
            return 0
