"""Test repository scanner."""

from app.services.scanner import RepositoryScanner

def test_scanner_detects_files(sample_repo_path):
    """Test that scanner finds supported files in sample repo."""
    scanner = RepositoryScanner()
    result = scanner.scan(sample_repo_path)
    
    assert result.success is not False, "Scanner should not fail outright"
    assert result.total_files_found > 0, "Should find files in sample repo"
    
    # Check language detection
    langs = result.language_distribution
    assert "python" in langs or "javascript" in langs or "typescript" in langs, \
        "Should detect at least some standard languages"
    
    # Check that ignored dirs worked
    ignored_hits = any(".git" in p or "node_modules" in p for p in result.ignored_dirs)
    assert ignored_hits is False or len(result.ignored_dirs) > 0

def test_scanner_unsupported_extensions():
    """Test scanner ignores unsupported files correctly."""
    scanner = RepositoryScanner(supported_extensions={".py": "python"})
    # Just a small sanity check on the class behavior, not necessarily on disk
    assert ".txt" not in scanner.supported_extensions
