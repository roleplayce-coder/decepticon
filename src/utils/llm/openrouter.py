"""
Gemini API support module
"""

import os
from langchain_google_genai import ChatGoogleGenerativeAI


def create_gemini_model(model_name: str = "gemini-2.5-flash", temperature: float = 0.0):
    """
    Create Gemini model (temperature fixed to 0.0)

    Args:
        model_name: Gemini model name
        temperature: temperature (default 0.0)

    Returns:
        ChatGoogleGenerativeAI instance

    Raises:
        ValueError: if GOOGLE_API_KEY not set
    """

    api_key = os.getenv("GOOGLE_API_KEY")

    if not api_key:
        raise ValueError(
            "GOOGLE_API_KEY environment variable not set. "
            "Add GOOGLE_API_KEY=your-key in .env file"
        )

    return ChatGoogleGenerativeAI(
        model=model_name,
        temperature=temperature
    )


def get_gemini_api_key() -> str:
    """Get Gemini API key"""
    return os.getenv("GOOGLE_API_KEY", "")


def is_gemini_available() -> bool:
    """Check if Gemini is available"""
    return bool(get_gemini_api_key())