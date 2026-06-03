"""
Ollama 本地模型后端

完全免费，无需 API Key，数据完全本地。
需要先安装 Ollama 并拉取模型:
    ollama pull qwen2.5:7b

模型推荐:
- qwen2.5:7b  — 中文好，轻量 (推荐)
- qwen2.5:14b — 效果更好，需要更多显存
- llama3.1:8b — 英文好

文档: https://ollama.com/
"""

import httpx
from loguru import logger

from .base import AIBackend
from ..config import OLLAMA_HOST, OLLAMA_MODEL


class OllamaBackend(AIBackend):
    """Ollama 本地后端"""

    def __init__(self):
        self._host = OLLAMA_HOST
        self._model = OLLAMA_MODEL
        self._client = httpx.AsyncClient(timeout=60.0)

    @property
    def name(self) -> str:
        return f"Ollama ({self._model})"

    async def chat(
        self,
        messages: list[dict[str, str]],
        system_prompt: str,
        temperature: float = 0.8,
        max_tokens: int = 512,
    ) -> str:
        """调用 Ollama Chat API"""
        ollama_messages = [{"role": "system", "content": system_prompt}]
        for msg in messages:
            ollama_messages.append(msg)

        try:
            response = await self._client.post(
                f"{self._host}/api/chat",
                json={
                    "model": self._model,
                    "messages": ollama_messages,
                    "stream": False,
                    "options": {
                        "temperature": temperature,
                        "num_predict": max_tokens,
                    },
                },
            )
            response.raise_for_status()
            data = response.json()
            return data.get("message", {}).get("content", "")

        except httpx.ConnectError:
            logger.error(f"无法连接到 Ollama ({self._host})，请确认 Ollama 已启动")
            return "（我刚走神了...再说一遍？）"
        except Exception as e:
            logger.error(f"Ollama 调用失败: {e}")
            return "（信号不太好...你刚说什么？）"
