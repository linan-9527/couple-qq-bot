"""
AI 后端工厂

根据配置创建对应的 AI 后端实例。
"""

from loguru import logger

from .base import AIBackend
from .. import config


_backend_instance: AIBackend | None = None


def get_backend() -> AIBackend:
    """获取 AI 后端实例（单例）"""
    global _backend_instance

    if _backend_instance is not None:
        return _backend_instance

    backend_type = config.AI_BACKEND

    if backend_type == "deepseek":
        from .deepseek import DeepSeekBackend

        _backend_instance = DeepSeekBackend()
        logger.info(f"✅ 使用 AI 后端: DeepSeek ({config.DEEPSEEK_MODEL})")

    elif backend_type == "openai_compat":
        from .openai_compat import OpenAICompatBackend

        _backend_instance = OpenAICompatBackend()
        logger.info(f"✅ 使用 AI 后端: OpenAI Compat ({config.OPENAI_MODEL})")

    elif backend_type == "ollama":
        from .ollama import OllamaBackend

        _backend_instance = OllamaBackend()
        logger.info(f"✅ 使用 AI 后端: Ollama ({config.OLLAMA_MODEL})")

    else:
        raise ValueError(f"不支持的 AI 后端: {backend_type}")

    return _backend_instance


def reload_backend(backend_type: str) -> AIBackend:
    """热切换 AI 后端"""
    global _backend_instance

    config.AI_BACKEND = backend_type  # type: ignore
    _backend_instance = None
    return get_backend()
