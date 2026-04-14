"""
LLM Model Loader (Gemini + Optional Ollama)
"""

import os
import requests
from enum import Enum
from typing import List, Dict, Any
from dataclasses import dataclass


class ModelProvider(str, Enum):
    """Supported Providers"""
    GEMINI = "gemini"
    OLLAMA = "ollama"


@dataclass
class ModelInfo:
    """Model Info"""
    display_name: str
    model_name: str
    provider: ModelProvider
    api_key_available: bool = False


# 🔥 Gemini Models (hardcoded - simple)
def load_gemini_models() -> List[ModelInfo]:
    """Return Gemini models"""
    return [
        ModelInfo(
            display_name="Gemini 2.5 Flash",
            model_name="gemini-2.5-flash",
            provider=ModelProvider.GEMINI,
            api_key_available=validate_api_key(ModelProvider.GEMINI)
        ),
        ModelInfo(
            display_name="Gemini 1.5 Pro",
            model_name="gemini-1.5-pro",
            provider=ModelProvider.GEMINI,
            api_key_available=validate_api_key(ModelProvider.GEMINI)
        ),
    ]


# 🔥 Ollama models (optional)
def get_ollama_models() -> List[ModelInfo]:
    """Get installed Ollama models"""
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=3)
        if response.status_code == 200:
            models_data = response.json().get("models", [])
            return [
                ModelInfo(
                    display_name=f"{model['name']} (Local)",
                    model_name=model["name"],
                    provider=ModelProvider.OLLAMA,
                    api_key_available=True
                )
                for model in models_data
            ]
    except requests.RequestException:
        pass

    return []


# 🔥 API Key validation
def validate_api_key(provider: ModelProvider) -> bool:
    if provider == ModelProvider.GEMINI:
        return bool(os.getenv("GOOGLE_API_KEY"))

    if provider == ModelProvider.OLLAMA:
        try:
            response = requests.get("http://localhost:11434/api/tags", timeout=3)
            return response.status_code == 200
        except requests.RequestException:
            return False

    return False


# 🔥 List all available models
def list_available_models() -> List[Dict[str, Any]]:
    models = []

    # Gemini models
    models.extend(load_gemini_models())

    # Optional: Ollama models
    models.extend(get_ollama_models())

    return [
        {
            "display_name": model.display_name,
            "model_name": model.model_name,
            "provider": model.provider.value,
            "api_key_available": model.api_key_available
        }
        for model in models
    ]


# 🔥 Load actual LLM
def load_llm_model(model_name: str, provider: str, temperature: float = 0.0):
    try:
        provider_enum = ModelProvider(provider)
    except ValueError:
        raise ValueError(f"Unsupported provider: {provider}")

    # ✅ Gemini
    if provider_enum == ModelProvider.GEMINI:
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=model_name,
            temperature=temperature
        )

    # ✅ Ollama (optional)
    elif provider_enum == ModelProvider.OLLAMA:
        from langchain_ollama import ChatOllama

        return ChatOllama(
            model=model_name,
            temperature=temperature
        )

    else:
        raise ValueError(f"Unsupported provider: {provider}")


# 🔥 Optional: check Ollama connection
def check_ollama_connection() -> Dict[str, Any]:
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=3)
        if response.status_code == 200:
            models = response.json().get("models", [])
            return {
                "connected": True,
                "models": [m.get("name", "") for m in models],
                "count": len(models)
            }
    except requests.RequestException as e:
        return {
            "connected": False,
            "error": str(e),
            "models": [],
            "count": 0
        }

    return {
        "connected": False,
        "models": [],
        "count": 0
    }


__all__ = [
    "load_llm_model",
    "list_available_models",
    "validate_api_key",
    "check_ollama_connection",
    "ModelProvider",
    "ModelInfo",
]