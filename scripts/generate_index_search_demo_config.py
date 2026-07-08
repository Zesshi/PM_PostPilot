import json
import os
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT / ".env"
OUTPUT_PATH = ROOT / "docs" / "presentation-260708" / "index_search_demo.config.js"


def load_simple_dotenv(path: Path) -> None:
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()

        if value and value[0] == value[-1] and value[0] in {'"', "'"}:
            value = value[1:-1]

        os.environ.setdefault(key, value)


def read_env(name: str, fallback: str | None = None) -> str:
    value = os.environ.get(name, fallback)
    if value is None:
        return ""
    value = value.strip()
    if value.startswith("${") and value.endswith("}"):
        return ""
    return value


def derive_service_name(endpoint: str) -> str:
    host = urlparse(endpoint).hostname or endpoint
    return host.split(".")[0] if host else ""


def require_demo_config() -> dict[str, str]:
    index_name = read_env("POSTPILOT_INDEX_SEARCH_DEMO_INDEX") or read_env("POSTPILOT_SEARCH_INDEX_NAME")
    query_key = read_env("POSTPILOT_INDEX_SEARCH_DEMO_QUERY_KEY") or read_env("POSTPILOT_SEARCH_API_KEY")
    service_name = read_env("POSTPILOT_INDEX_SEARCH_DEMO_SERVICE")

    if not service_name:
        service_name = derive_service_name(read_env("POSTPILOT_SEARCH_ENDPOINT"))

    missing = [
        name
        for name, value in (
            ("POSTPILOT_INDEX_SEARCH_DEMO_INDEX or POSTPILOT_SEARCH_INDEX_NAME", index_name),
            ("POSTPILOT_INDEX_SEARCH_DEMO_QUERY_KEY or POSTPILOT_SEARCH_API_KEY", query_key),
            ("POSTPILOT_INDEX_SEARCH_DEMO_SERVICE or POSTPILOT_SEARCH_ENDPOINT", service_name),
        )
        if not value
    ]

    if missing:
        joined = ", ".join(missing)
        raise RuntimeError(f"Missing demo search configuration: {joined}")

    return {
        "index": index_name,
        "queryKey": query_key,
        "service": service_name,
        "dnsSuffix": "search.windows.net",
    }


def main() -> None:
    load_simple_dotenv(ENV_PATH)
    config = require_demo_config()
    output = "window.POSTPILOT_INDEX_SEARCH_DEMO_CONFIG = " + json.dumps(config, indent=2) + ";\n"
    OUTPUT_PATH.write_text(output, encoding="utf-8")
    print(f"Wrote {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
