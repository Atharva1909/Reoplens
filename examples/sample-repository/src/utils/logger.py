import logging

def setup_logger(name: str) -> logging.Logger:
    """Setup and return a logger."""
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        ch = logging.StreamHandler()
        ch.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
        logger.addHandler(ch)
    return logger

def log_request(method: str, path: str, status: int):
    """Log an HTTP request."""
    logger = setup_logger("request_logger")
    logger.info(f"{method} {path} - {status}")
