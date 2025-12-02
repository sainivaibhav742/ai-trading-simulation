"""
Logging System
"""
import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler
from datetime import datetime

from .config import LOGS_PATH, LOG_LEVEL, LOG_FORMAT

def setup_logger(name: str = "trading_ai", log_file: str = None, level: str = None) -> logging.Logger:
    """
    Set up logger with file and console handlers
    
    Args:
        name: Logger name
        log_file: Optional log file path
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    
    Returns:
        Configured logger instance
    """
    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(level or LOG_LEVEL)
    
    # Avoid duplicate handlers
    if logger.handlers:
        return logger
    
    # Create formatters
    formatter = logging.Formatter(LOG_FORMAT)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler with rotation
    if log_file is None:
        log_file = LOGS_PATH / f"{name}_{datetime.now().strftime('%Y%m%d')}.log"
    
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=10 * 1024 * 1024,  # 10 MB
        backupCount=5
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    return logger

# Create default logger
logger = setup_logger()

def get_logger(name: str) -> logging.Logger:
    """Get or create a logger with the given name"""
    return setup_logger(name)

# Convenience functions
def log_info(message: str, logger_name: str = "trading_ai"):
    """Log info message"""
    get_logger(logger_name).info(message)

def log_debug(message: str, logger_name: str = "trading_ai"):
    """Log debug message"""
    get_logger(logger_name).debug(message)

def log_warning(message: str, logger_name: str = "trading_ai"):
    """Log warning message"""
    get_logger(logger_name).warning(message)

def log_error(message: str, logger_name: str = "trading_ai", exc_info: bool = False):
    """Log error message"""
    get_logger(logger_name).error(message, exc_info=exc_info)

def log_critical(message: str, logger_name: str = "trading_ai"):
    """Log critical message"""
    get_logger(logger_name).critical(message)

if __name__ == "__main__":
    # Test logging
    test_logger = setup_logger("test")
    test_logger.info("This is an info message")
    test_logger.debug("This is a debug message")
    test_logger.warning("This is a warning message")
    test_logger.error("This is an error message")
    print(f"✓ Logs written to: {LOGS_PATH}")
