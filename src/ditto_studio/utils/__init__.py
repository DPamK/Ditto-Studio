"""Shared, dependency-light utilities used across Ditto Studio."""

from ditto_studio.utils.config import DittoConfig, LogConfig, get_config
from ditto_studio.utils.logging import configure_logging, get_logger

__all__ = [
    "DittoConfig",
    "LogConfig",
    "configure_logging",
    "get_config",
    "get_logger",
]
