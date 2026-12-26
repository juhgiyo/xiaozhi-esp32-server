import os
import sys
import asyncio
import logging
from loguru import logger
from config.config_loader import load_config
from config.settings import check_config_file
from core.utils.cache.manager import cache_manager, CacheType

SERVER_VERSION = "0.9.9"
_logger_initialized = False

_STDLIB_NOISY_LOGGERS = ("websockets.server",)


class _StdlibLogBridge(logging.Handler):
    def emit(self, record):
        if record.name == "root" and record.levelno < logging.ERROR:
            return
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno
        logger.bind(tag=record.name).log(level, record.getMessage())


def _install_stdlib_bridge():
    """Route standard logging into the project log. Must run before funasr is imported,
    or its basicConfig overrides it."""
    root = logging.getLogger()
    for handler in list(root.handlers):
        stream = getattr(handler, "stream", None)
        if isinstance(handler, logging.StreamHandler) and stream in (
            sys.stdout,
            sys.stderr,
        ):
            root.removeHandler(handler)
    if not any(isinstance(h, _StdlibLogBridge) for h in root.handlers):
        root.addHandler(_StdlibLogBridge())
    for name in _STDLIB_NOISY_LOGGERS:
        logging.getLogger(name).setLevel(logging.WARNING)


# Installed on import, before funasr calls basicConfig
_install_stdlib_bridge()


def get_module_abbreviation(module_name, module_dict):
    """Get the abbreviation of a module name. Returns 00 if empty.
    If the name contains an underscore, returns the first two characters after it
    """
    module_value = module_dict.get(module_name, "")
    if not module_value:
        return "00"
    if "_" in module_value:
        parts = module_value.split("_")
        return parts[-1][:2] if parts[-1] else "00"
    return module_value[:2]


def build_module_string(selected_module):
    """Build the module string"""
    return (
        get_module_abbreviation("VAD", selected_module)
        + get_module_abbreviation("ASR", selected_module)
        + get_module_abbreviation("LLM", selected_module)
        + get_module_abbreviation("TTS", selected_module)
        + get_module_abbreviation("Memory", selected_module)
        + get_module_abbreviation("Intent", selected_module)
        + get_module_abbreviation("VLLM", selected_module)
    )


def formatter(record):
    """Add a default value to logs without a tag, and handle the dynamic module string"""
    record["extra"].setdefault("tag", record["name"])
    # Use the default if selected_module is not set
    record["extra"].setdefault("selected_module", "00000000000000")
    # Move selected_module from extra to the top level to support the {selected_module}
    # format
    record["selected_module"] = record["extra"]["selected_module"]
    return record["message"]


def setup_logging(config=None):
    """Read the log settings from the config file, and set the output format and level"""
    if config is None:
        check_config_file()
        # Check the cache first, to avoid awaiting load_config again in an async context
        config = cache_manager.get(CacheType.CONFIG, "main_config")
        if config is None:
            # Use asyncio.run only if the cache is also empty (should not happen in
            # theory)
            config = asyncio.run(load_config())
    log_config = config["log"]
    global _logger_initialized

    # Configure logging on first initialization
    if not _logger_initialized:
        # Initialize with the default module string
        logger.configure(
            extra={
                "selected_module": log_config.get("selected_module", "00000000000000"),
            }
        )

        log_format = log_config.get(
            "log_format",
            "<green>{time:YYMMDD HH:mm:ss}</green>[{version}_{extra[selected_module]}][<light-blue>{extra[tag]}</light-blue>]-<level>{level}</level>-<light-green>{message}</light-green>",
        )
        log_format_file = log_config.get(
            "log_format_file",
            "{time:YYYY-MM-DD HH:mm:ss} - {version}_{extra[selected_module]} - {name} - {level} - {extra[tag]} - {message}",
        )
        log_format = log_format.replace("{version}", SERVER_VERSION)
        log_format_file = log_format_file.replace("{version}", SERVER_VERSION)

        log_level = log_config.get("log_level", "INFO")
        log_dir = log_config.get("log_dir", "tmp")
        log_file = log_config.get("log_file", "server.log")
        data_dir = log_config.get("data_dir", "data")

        os.makedirs(log_dir, exist_ok=True)
        os.makedirs(data_dir, exist_ok=True)

        # Configure log output
        logger.remove()

        # Output to the console
        logger.add(sys.stdout, format=log_format, level=log_level, filter=formatter)

        # Output to files - one directory, rotated by size
        # Full log file path
        log_file_path = os.path.join(log_dir, log_file)

        # Add the log handler
        logger.add(
            log_file_path,
            format=log_format_file,
            level=log_level,
            filter=formatter,
            rotation="10 MB",  # At most 10 MB per file
            retention="30 days",  # Keep for 30 days
            compression=None,
            encoding="utf-8",
            enqueue=True,  # Async-safe
            backtrace=True,
            diagnose=True,
        )
        _logger_initialized = True  # Mark as initialized

    return logger


def create_connection_logger(selected_module_str):
    """Create a separate logger for the connection, bound to a specific module string"""
    return logger.bind(selected_module=selected_module_str)
