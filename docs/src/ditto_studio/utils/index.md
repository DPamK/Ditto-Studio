# Utilities

The `ditto_studio.utils` module contains shared dependency-light helper functions.

## Configuration

Use `get_config()` to load Ditto Studio settings from defaults, an optional TOML
file, and environment variables. Environment variables take precedence over the
TOML file.

```python
from ditto_studio.utils import get_config

config = get_config()
```

Default config path: `~/.ditto/config.toml`

Override the config path with:

```bash
DITTO_CONFIG_PATH=/path/to/config.toml
```

Example TOML:

```toml
[core]
host = "127.0.0.1"
port = 8666

[logging]
level = "INFO"
file = "~/.ditto/logs/core.log"
format = "text"
console = true
max_bytes = 10485760
backup_count = 5
```

Supported logging environment variables:

- `DITTO_LOG_LEVEL`
- `DITTO_LOG_FILE`
- `DITTO_LOG_FORMAT`
- `DITTO_LOG_CONSOLE`
- `DITTO_LOG_MAX_BYTES`
- `DITTO_LOG_BACKUP_COUNT`

## Logging

Use `configure_logging()` once during process startup, then use `get_logger()`
inside modules.

```python
from ditto_studio.utils import configure_logging, get_config, get_logger

configure_logging(get_config())

logger = get_logger(__name__)
logger.info("Ditto Studio started")
```

`format = "text"` writes human-readable lines. `format = "json"` writes one
compact JSON object per line for local log processing and tracing integration.

Set `max_bytes = 0` to disable file rotation and use a plain file handler.
