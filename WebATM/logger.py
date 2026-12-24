"""
Centralized logging configuration for WebATM.

Provides standardized logging similar to TypeScript logging with:
- Different log levels (DEBUG, INFO, WARNING, ERROR, CRITICAL)
- Automatic filename prefixes: [FileName] log information
- Consistent formatting across all Python modules
"""

import logging
import sys
from pathlib import Path


class FileNameFormatter(logging.Formatter):
    """Custom formatter that adds filename prefix to log messages."""

    def format(self, record):
        # Special handling for werkzeug (Flask's HTTP server) logs
        if record.name == "werkzeug":
            filename = "Werkzeug"
        else:
            # Get the filename without extension
            filename = Path(record.pathname).stem
            # Capitalize first letter for consistency
            filename = filename.replace("_", " ").title().replace(" ", "")

        # Add filename prefix to message. Restore record.msg afterwards: a record
        # is handed to every handler in turn, so mutating it in place would make
        # the second handler prefix an already-prefixed message ("[Node] [Node] ...").
        original_msg = record.msg
        record.msg = f"[{filename}] {original_msg}"
        try:
            return super().format(record)
        finally:
            record.msg = original_msg


class SafeStreamHandler(logging.StreamHandler):
    """StreamHandler that degrades un-encodable characters instead of dropping the line.

    Python's logging treats a UnicodeEncodeError from stream.write() as a handler
    error: it prints "--- Logging error ---" to stderr and discards the record. On
    Windows, stdout defaults to cp1252 unless the launcher sets PYTHONUTF8 /
    PYTHONIOENCODING, and cp1252 cannot represent Vietnamese diacritics - so every
    log line containing them would be lost. Replacing the offending characters keeps
    the rest of the line readable.
    """

    def format(self, record):
        msg = super().format(record)
        encoding = getattr(self.stream, "encoding", None)
        if not encoding or encoding.replace("-", "").replace("_", "").lower() == "utf8":
            return msg
        try:
            msg.encode(encoding)
        except (UnicodeEncodeError, LookupError):
            degraded = msg.encode(encoding, errors="replace")
            msg = degraded.decode(encoding, errors="replace")
        return msg


# Global logger configuration
_loggers = {}
_log_level = logging.INFO
_log_format = "%(asctime)s - %(levelname)s - %(message)s"
_date_format = "%Y-%m-%d %H:%M:%S"


def configure_logging(
    level: int = logging.INFO,
    log_file: str | None = None,
    include_console: bool = True,
):
    """
    Configure global logging settings for WebATM.

    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Optional file path to write logs to
        include_console: Whether to include console output (default: True)
    """
    global _log_level, _loggers

    _log_level = level

    # Clear existing loggers to reconfigure them
    _loggers.clear()

    # Configure root logger
    root_logger = logging.getLogger("WebATM")
    root_logger.setLevel(level)
    root_logger.handlers.clear()

    # Create formatter
    formatter = FileNameFormatter(_log_format, datefmt=_date_format)

    # Add console handler if requested
    if include_console:
        console_handler = SafeStreamHandler(sys.stdout)
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)

    # Add file handler if requested. encoding is explicit: FileHandler otherwise
    # opens with locale.getpreferredencoding(), which is cp1252 on this machine
    # and cannot encode Vietnamese log messages.
    if log_file:
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)


def get_logger(name: str | None = None) -> logging.Logger:
    """
    Get or create a logger for a module.

    This function automatically determines the calling module's name
    and creates a logger with filename prefixes.

    Args:
        name: Optional custom name for the logger. If not provided,
              uses the calling module's filename.

    Returns:
        A configured logger instance

    Example:
        logger = get_logger()
        logger.info("Starting process")
        # Output: 2025-11-06 10:30:45 - INFO - [Main] Starting process
    """
    global _loggers

    if name is None:
        # Get the caller's filename automatically
        import inspect

        frame = inspect.currentframe()
        if frame and frame.f_back:
            caller_filename = frame.f_back.f_globals.get("__file__", "Unknown")
            name = Path(caller_filename).stem

    # Return cached logger if exists
    if name in _loggers:
        return _loggers[name]

    # Create new logger
    logger = logging.getLogger(f"WebATM.{name}")
    logger.setLevel(_log_level)

    # If no handlers are configured yet, configure default
    if not logger.handlers and not logging.getLogger("WebATM").handlers:
        configure_logging()

    _loggers[name] = logger
    return logger


# Configure default logging on import
configure_logging()
