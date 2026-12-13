"""Centralised LangSmith observability configuration.

LangChain and LangGraph automatically send traces to LangSmith once the
``LANGSMITH_*`` environment variables are present.  This module is the single
place that loads those values from ``.env``, applies sane defaults and keeps
the legacy ``LANGCHAIN_*`` names in sync so every agent is traced without
extra code.

Docs: https://docs.langchain.com/langsmith/trace-with-langchain
"""

import os

from dotenv import load_dotenv
from langsmith import traceable

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ENV_FILE = os.path.join(PROJECT_ROOT, ".env")

DEFAULT_PROJECT = "dataaiagent"
DEFAULT_ENDPOINT = "https://api.smith.langchain.com"

# Values that mean "the user has not filled in a real key yet".
_PLACEHOLDER_KEYS = {
    "",
    "api keys",
    "api_key",
    "your_langsmith_api_key",
    "your_langsmith_api_key_here",
    "lsv2_pt_your_langsmith_api_key_here",
    "changeme",
}

_configured = False
_enabled = False


def _clean(value: str | None) -> str:
    return (value or "").strip()


def _has_valid_key(key: str) -> bool:
    return key.lower() not in _PLACEHOLDER_KEYS


def configure_langsmith() -> bool:
    """Load ``.env`` and configure LangSmith tracing.

    Returns ``True`` when tracing is active.  Calling this function multiple
    times is safe; the configuration is only applied once.
    """

    global _configured, _enabled

    if _configured:
        return _enabled

    # Explicit path so it also works when scripts are launched from anywhere.
    load_dotenv(dotenv_path=ENV_FILE, override=False)

    api_key = _clean(os.getenv("LANGSMITH_API_KEY") or os.getenv("LANGCHAIN_API_KEY"))
    project = _clean(
        os.getenv("LANGSMITH_PROJECT") or os.getenv("LANGCHAIN_PROJECT")
    ) or DEFAULT_PROJECT
    endpoint = _clean(
        os.getenv("LANGSMITH_ENDPOINT") or os.getenv("LANGCHAIN_ENDPOINT")
    ) or DEFAULT_ENDPOINT

    tracing_requested = _clean(
        os.getenv("LANGSMITH_TRACING") or os.getenv("LANGCHAIN_TRACING_V2")
    ).lower() != "false"

    tracing_enabled = tracing_requested and _has_valid_key(api_key)

    # LangSmith >= 0.2 names.
    os.environ["LANGSMITH_PROJECT"] = project
    os.environ["LANGSMITH_ENDPOINT"] = endpoint
    os.environ["LANGSMITH_TRACING"] = "true" if tracing_enabled else "false"

    # Legacy names kept in sync for older LangChain versions.
    os.environ["LANGCHAIN_PROJECT"] = project
    os.environ["LANGCHAIN_ENDPOINT"] = endpoint
    os.environ["LANGCHAIN_TRACING_V2"] = "true" if tracing_enabled else "false"

    if tracing_enabled:
        os.environ["LANGSMITH_API_KEY"] = api_key
        os.environ["LANGCHAIN_API_KEY"] = api_key
    else:
        # Never send half-configured traces (e.g. empty key) to LangSmith.
        os.environ.pop("LANGSMITH_API_KEY", None)
        os.environ.pop("LANGCHAIN_API_KEY", None)

    if tracing_requested and not tracing_enabled:
        print(
            "[langsmith] Tracing is disabled: set LANGSMITH_API_KEY in "
            f"{ENV_FILE} to enable it."
        )

    _configured = True
    _enabled = tracing_enabled

    return _enabled


def langsmith_enabled() -> bool:
    """Return whether LangSmith tracing is currently enabled."""

    return _enabled


def tracing_config(run_name: str, **metadata) -> dict:
    """Build a LangChain ``config`` dict with a readable run name.

    Example:
        agent.invoke(payload, config=tracing_config("data-agent"))
    """

    return {
        "run_name": run_name,
        "tags": ["dataaiagent"],
        "metadata": {"project": os.getenv("LANGSMITH_PROJECT", DEFAULT_PROJECT), **metadata},
    }


__all__ = [
    "configure_langsmith",
    "langsmith_enabled",
    "tracing_config",
    "traceable",
]
