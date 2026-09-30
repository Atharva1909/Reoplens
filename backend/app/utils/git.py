"""Git utility wrapper."""
import subprocess
import logging

logger = logging.getLogger(__name__)

def clone_repository(url: str, dest: str) -> None:
    """Clone a git repository."""
    logger.info("Cloning %s to %s", url, dest)
    # Using subprocess securely with arguments array instead of shell=True
    process = subprocess.run(
        ["git", "clone", "--depth", "1", url, dest],
        capture_output=True,
        text=True,
        check=False
    )
    if process.returncode != 0:
        raise RuntimeError(f"Git clone failed: {process.stderr}")
