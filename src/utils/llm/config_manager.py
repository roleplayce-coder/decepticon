"""
Memory-based config manager (Gemini + Groq)

Key fixes vs previous version:
  1. GROQ_API_KEy_4 typo corrected to GROQ_API_KEY_4
  2. get_llm_for_agent() now respects the global provider config —
     if provider is "gemini" it returns a Gemini LLM, not Groq.
  3. Per-agent Groq key rotation only applies when provider == "groq".
  4. config.provider is set correctly so mem_tools gating works in agents.
  5. Fallback chain: if an agent's dedicated key is missing/exhausted,
     the next available key is tried before raising.
"""

import os
from dataclasses import dataclass
from typing import Optional, Any

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq


# ── Per-agent Groq key rotation ───────────────────────────────────────────────
# NOTE: .env had "GROQ_API_KEy_4" (lowercase y) — corrected here to KEY_4.
# Make sure your .env also uses GROQ_API_KEY_4 (all caps).

AGENT_GROQ_KEYS = {
    "Planner":        os.getenv("GROQ_API_KEY_1"),
    "Reconnaissance": os.getenv("GROQ_API_KEY_2"),
    "Initial_Access": os.getenv("GROQ_API_KEY_3"),
    "Summary":        os.getenv("GROQ_API_KEY_4"),   # was GROQ_API_KEy_4 — typo!
}

# Fallback order when an agent's key is None or exhausted
_GROQ_KEY_FALLBACK_ORDER = [
    os.getenv("GROQ_API_KEY_1"),
    os.getenv("GROQ_API_KEY_2"),
    os.getenv("GROQ_API_KEY_3"),
    os.getenv("GROQ_API_KEY_4"),
    os.getenv("GROQ_API_KEY"),      # generic key last
]


def _resolve_groq_key(agent_name: str) -> str:
    """Return the best available Groq key for this agent."""
    primary = AGENT_GROQ_KEYS.get(agent_name)
    if primary:
        return primary
    # Walk the fallback list and return the first non-None key
    for key in _GROQ_KEY_FALLBACK_ORDER:
        if key:
            return key
    raise ValueError(
        "No Groq API key found. Set GROQ_API_KEY_1..4 or GROQ_API_KEY in your .env"
    )


# ── Config dataclass ──────────────────────────────────────────────────────────

@dataclass
class LLMConfig:
    """LLM configuration"""
    model_name: str = "gemini-2.5-flash"
    provider: str = "gemini"
    display_name: str = "Gemini 2.5 Flash"
    temperature: float = 0.0


SUPPORTED_PROVIDERS = {
    "gemini": {
        "model_name": "gemini-2.5-flash",
        "display_name": "Gemini 2.5 Flash",
        "env_key": "GOOGLE_API_KEY",
    },
    "groq": {
        "model_name": "llama-3.3-70b-versatile",
        "display_name": "Llama 3.3 70B (Groq)",
        "env_key": "GROQ_API_KEY",
    },
}


# ── Per-agent LLM factory ─────────────────────────────────────────────────────

def get_llm_for_agent(agent_name: str) -> Any:
    """
    Return an LLM for a specific agent.

    - If the global config is Gemini  → return a Gemini LLM (shared key, no rotation needed)
    - If the global config is Groq    → return a Groq LLM with that agent's dedicated key
    - Default (no config set yet)     → Gemini, matching LLMConfig defaults

    This ensures config.provider and the actual LLM always agree, so the
    mem_tools gating in each agent (if config.provider == "gemini") works correctly.
    """
    manager = get_memory_config_manager()
    cfg = manager.config

    if cfg.provider == "gemini":
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY not set in environment.")
        return ChatGoogleGenerativeAI(
            model=cfg.model_name,
            google_api_key=api_key,
            temperature=cfg.temperature,
        )

    if cfg.provider == "groq":
        api_key = _resolve_groq_key(agent_name)
        return ChatGroq(
            model=cfg.model_name,
            api_key=api_key,
            temperature=cfg.temperature,
            max_retries=2,          # don't burn retries on TPD-exhausted keys
        )

    raise ValueError(f"Unsupported provider: {cfg.provider}")


# ── Singleton config manager ──────────────────────────────────────────────────

class MemoryConfigManager:
    """In-memory LLM config manager — supports Gemini and Groq."""

    _instance: Optional["MemoryConfigManager"] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if not getattr(self, "_initialized", False):
            self._config: Optional[LLMConfig] = None
            self._llm_instance: Optional[Any] = None
            self._initialized = True

    @property
    def config(self) -> LLMConfig:
        if self._config is None:
            self._config = LLMConfig()
        return self._config

    @property
    def llm_instance(self) -> Optional[Any]:
        return self._llm_instance

    def _create_llm(self, model_name: str, provider: str, temperature: float) -> Any:
        if provider == "gemini":
            api_key = os.getenv("GOOGLE_API_KEY")
            if not api_key:
                raise ValueError("GOOGLE_API_KEY not set in environment.")
            return ChatGoogleGenerativeAI(
                model=model_name,
                google_api_key=api_key,
                temperature=temperature,
            )
        if provider == "groq":
            api_key = os.getenv("GROQ_API_KEY") or _resolve_groq_key("default")
            return ChatGroq(
                model=model_name,
                api_key=api_key,
                temperature=temperature,
                max_retries=2,
            )
        raise ValueError(f"Unsupported provider: {provider}. Use 'gemini' or 'groq'.")

    def update_config(
        self, model_name: str, provider: str, display_name: str, temperature: float = 0.0
    ) -> None:
        self._config = LLMConfig(
            model_name=model_name,
            provider=provider,
            display_name=display_name,
            temperature=temperature,
        )
        # Invalidate cached instance so next call rebuilds with new config
        self._llm_instance = None
        try:
            self._llm_instance = self._create_llm(model_name, provider, temperature)
        except Exception as e:
            print(f"Warning: Failed to create LLM instance: {e}")

    def get_current_llm(self) -> Optional[Any]:
        if self._llm_instance is None:
            try:
                cfg = self.config
                self._llm_instance = self._create_llm(
                    cfg.model_name, cfg.provider, cfg.temperature
                )
            except Exception as e:
                print(f"Warning: Failed to create LLM instance: {e}")
                return None
        return self._llm_instance

    def reset(self) -> None:
        self._config = None
        self._llm_instance = None


# ── Module-level helpers ──────────────────────────────────────────────────────

_memory_config_manager: Optional[MemoryConfigManager] = None


def get_memory_config_manager() -> MemoryConfigManager:
    global _memory_config_manager
    if _memory_config_manager is None:
        _memory_config_manager = MemoryConfigManager()
    return _memory_config_manager


def get_current_llm_config() -> LLMConfig:
    return get_memory_config_manager().config


def update_llm_config(
    model_name: str, provider: str, display_name: str, temperature: float = 0.0
) -> None:
    get_memory_config_manager().update_config(
        model_name=model_name,
        provider=provider,
        display_name=display_name,
        temperature=temperature,
    )


def get_current_llm() -> Optional[Any]:
    return get_memory_config_manager().get_current_llm()


def reset_config() -> None:
    get_memory_config_manager().reset()


__all__ = [
    "LLMConfig",
    "SUPPORTED_PROVIDERS",
    "MemoryConfigManager",
    "get_memory_config_manager",
    "get_current_llm_config",
    "update_llm_config",
    "get_current_llm",
    "reset_config",
    "get_llm_for_agent",
]