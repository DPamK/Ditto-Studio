import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

_DEFAULT_HOST = "127.0.0.1"
_DEFAULT_PORT = 8666
_DEFAULT_LOG_LEVEL = "INFO"
_DEFAULT_LOG_FILE = "~/.ditto/logs/core.log"
_DEFAULT_LOG_FORMAT = "text"
_DEFAULT_LOG_CONSOLE = True
_DEFAULT_LOG_MAX_BYTES = 200 * 1024 * 1024
_DEFAULT_LOG_BACKUP_COUNT = 5
_DEFAULT_CONFIG_PATH = "~/.ditto/config.toml"


@dataclass
class LogConfig:
    level: str = _DEFAULT_LOG_LEVEL
    file: str = _DEFAULT_LOG_FILE
    format: str = _DEFAULT_LOG_FORMAT  # "json" or "text"
    console: bool = _DEFAULT_LOG_CONSOLE
    max_bytes: int = _DEFAULT_LOG_MAX_BYTES
    backup_count: int = _DEFAULT_LOG_BACKUP_COUNT


@dataclass
class DittoConfig:
    host: str = _DEFAULT_HOST
    port: int = _DEFAULT_PORT
    logging: LogConfig = field(default_factory=LogConfig)


def get_config():
    config = DittoConfig()
    load_dotenv()  # Load environment variables from .env file if it exists
    config_path = os.getenv("DITTO_CONFIG_PATH", _DEFAULT_CONFIG_PATH)
    config_path = Path(config_path).expanduser()

    if config_path.exists():
        try:
            with open(config_path, "rb") as f:
                data = tomllib.load(f)
        except tomllib.TOMLDecodeError as e:
            raise SystemExit(f"Config parse error ({config_path}): {e}") from e

        _apply_toml(config, data)

    _apply_env(config)
    _validate_config(config)

    return config


def _apply_toml(config: DittoConfig, data: dict[str, Any]) -> None:
    unknown = set(data.keys()) - {"core", "logging"}
    if unknown:
        raise SystemExit(f"Unknown top-level config keys: {', '.join(sorted(unknown))}")

    if "core" in data:
        core = data["core"]
        if not isinstance(core, dict):
            raise SystemExit("Config error: [core] must be a table")
        unknown_core: set[str] = set(core.keys()) - {"host", "port"}
        if unknown_core:
            raise SystemExit(f"Unknown [core] keys: {', '.join(sorted(unknown_core))}")
        if "host" in core:
            val = core["host"]
            if not isinstance(val, str):
                raise SystemExit("Config error: core.host must be a string")
            config.host = val
        if "port" in core:
            val = core["port"]
            if not isinstance(val, int):
                raise SystemExit("Config error: core.port must be an integer")
            config.port = val

    if "logging" in data:
        log = data["logging"]
        if not isinstance(log, dict):
            raise SystemExit("Config error: [logging] must be a table")
        unknown_log: set[str] = set(log.keys()) - {
            "level",
            "file",
            "format",
            "console",
            "max_bytes",
            "backup_count",
        }
        if unknown_log:
            raise SystemExit(f"Unknown [logging] keys: {', '.join(sorted(unknown_log))}")
        for key in ("level", "file", "format"):
            if key in log:
                val = log[key]
                if not isinstance(val, str):
                    raise SystemExit(f"Config error: logging.{key} must be a string")
                setattr(config.logging, key, val)
        if "console" in log:
            val = log["console"]
            if not isinstance(val, bool):
                raise SystemExit("Config error: logging.console must be a boolean")
            config.logging.console = val
        for key in ("max_bytes", "backup_count"):
            if key in log:
                val = log[key]
                if not isinstance(val, int):
                    raise SystemExit(f"Config error: logging.{key} must be an integer")
                setattr(config.logging, key, val)


def _apply_env(config: DittoConfig) -> None:
    env_vars = {
        "DITTO_CORE_HOST": "host",
        "DITTO_CORE_PORT": "port",
        "DITTO_LOG_LEVEL": "logging.level",
        "DITTO_LOG_FILE": "logging.file",
        "DITTO_LOG_FORMAT": "logging.format",
        "DITTO_LOG_CONSOLE": "logging.console",
        "DITTO_LOG_MAX_BYTES": "logging.max_bytes",
        "DITTO_LOG_BACKUP_COUNT": "logging.backup_count",
    }

    for env_var, attr_path in env_vars.items():
        if env_var in os.environ:
            value = os.environ[env_var]
            if attr_path == "host":
                config.host = value
            elif attr_path == "port":
                try:
                    config.port = int(value)
                except ValueError:
                    raise SystemExit(f"Environment variable {env_var} must be an integer") from None
            elif attr_path.startswith("logging."):
                log_attr = attr_path.split(".")[1]
                if log_attr == "console":
                    setattr(config.logging, log_attr, _parse_env_bool(env_var, value))
                elif log_attr in {"max_bytes", "backup_count"}:
                    try:
                        setattr(config.logging, log_attr, int(value))
                    except ValueError:
                        message = f"Environment variable {env_var} must be an integer"
                        raise SystemExit(message) from None
                else:
                    setattr(config.logging, log_attr, value)


def _parse_env_bool(env_var: str, value: str) -> bool:
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise SystemExit(f"Environment variable {env_var} must be a boolean")


def _validate_config(config: DittoConfig) -> None:
    if config.port <= 0 or config.port > 65535:
        raise SystemExit("Config error: core.port must be between 1 and 65535")
    if config.logging.format not in {"text", "json"}:
        raise SystemExit("Config error: logging.format must be 'text' or 'json'")
    if config.logging.max_bytes < 0:
        raise SystemExit("Config error: logging.max_bytes must be greater than or equal to 0")
    if config.logging.backup_count < 0:
        raise SystemExit("Config error: logging.backup_count must be greater than or equal to 0")
