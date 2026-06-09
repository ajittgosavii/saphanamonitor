"""Central configuration + provider-availability detection.

Keys are read from environment variables (loaded from a local .env in dev,
or from Streamlit secrets on Streamlit Community Cloud). Nothing here raises if
keys are missing — the app degrades gracefully into MOCK_MODE.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:  # python-dotenv optional at runtime
    pass


def _secret(name: str, default: str = "") -> str:
    """Read a value from env first, then Streamlit secrets if available."""
    val = os.environ.get(name)
    if val:
        return val
    try:
        import streamlit as st

        if name in st.secrets:
            return str(st.secrets[name])
    except Exception:
        pass
    return default


@dataclass(frozen=True)
class Settings:
    anthropic_api_key: str
    openai_api_key: str
    claude_model: str
    openai_embed_model: str
    mock_mode: bool

    @property
    def claude_available(self) -> bool:
        return bool(self.anthropic_api_key) and not self.mock_mode

    @property
    def openai_available(self) -> bool:
        return bool(self.openai_api_key) and not self.mock_mode


def load_settings() -> Settings:
    mock = _secret("MOCK_MODE", "false").strip().lower() in ("1", "true", "yes")
    return Settings(
        anthropic_api_key=_secret("ANTHROPIC_API_KEY") or _secret("ANTHROPIC_KEY"),
        # Accept the canonical name plus common misspellings/aliases.
        openai_api_key=(_secret("OPENAI_API_KEY") or _secret("OPEN_API_KEY")
                        or _secret("OPENAI_KEY")),
        claude_model=_secret("CLAUDE_MODEL", "claude-opus-4-8"),
        openai_embed_model=_secret("OPENAI_EMBED_MODEL", "text-embedding-3-small"),
        mock_mode=mock,
    )


SETTINGS = load_settings()

# Claude input/output pricing ($ per 1M tokens) for the token-cost estimate in
# the ROI model. Matches claude-opus-4-8 published rates.
CLAUDE_PRICE_IN_PER_M = 5.0
CLAUDE_PRICE_OUT_PER_M = 25.0
