"""Site configuration module for AI Doctor."""

from .base import AISiteConfig
from .deepseek import DEEPSEEK
from .claude import CLAUDE
from .grok import GROK
from .chatgpt import CHATGPT
from .gemini import GEMINI

ALL_SITES: dict[str, AISiteConfig] = {
    "DeepSeek": DEEPSEEK,
    "Claude": CLAUDE,
    "Grok": GROK,
    "ChatGPT": CHATGPT,
    "Gemini": GEMINI,
}

__all__ = ["AISiteConfig", "ALL_SITES"]
