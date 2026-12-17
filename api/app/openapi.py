"""Prints the OpenAPI contract: python -m app.openapi > openapi.json."""

import json
import sys

from app.config import Settings
from app.main import create_app


def render() -> str:
    app = create_app(Settings(app_env="local", log_level="WARNING"))
    return json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n"


if __name__ == "__main__":
    sys.stdout.write(render())
