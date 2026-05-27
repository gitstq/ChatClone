"""Core package initialization."""
from .parser import parse_chat_file, detect_parser, ChatMessage
from .analyzer import StyleAnalyzer, StyleProfile, generate_system_prompt
from .persona import PersonaManager
from .llm import LLMClient, ChatSession

__all__ = [
    "parse_chat_file",
    "detect_parser",
    "ChatMessage",
    "StyleAnalyzer",
    "StyleProfile",
    "generate_system_prompt",
    "PersonaManager",
    "LLMClient",
    "ChatSession",
]
