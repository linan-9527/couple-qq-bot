"""
OpenAI 兼容后端

支持任何兼容 OpenAI API 格式的服务，例如：
- 智谱 GLM: https://open.bigmodel.cn/
- 通义千问 (DashScope): https://dashscope.aliyun.com/
- 本地 vLLM / Ollama OpenAI 兼容端点
- 任何自定义代理

用法: 在 .env 中设置 AI_BACKEND=openai_compat
"""

from openai import AsyncOpenAI

from .base import AIBackend
from ..config import OPENAI_API_KEY, OPENAI_MODEL, OPENAI_BASE_URL


class OpenAICompatBackend(AIBackend):
    """OpenAI 兼容后端"""

    def __init__(self):
        self.client = AsyncOpenAI(
            api_key=OPENAI_API_KEY,
            base_url=OPENAI_BASE_URL,
        )
        self._model = OPENAI_MODEL

    @property
    def name(self) -> str:
        return f"OpenAI Compat ({self._model})"

    async def chat(
        self,
        messages: list[dict[str, str]],
        system_prompt: str,
        temperature: float = 0.8,
        max_tokens: int = 512,
    ) -> str:
        """调用兼容 API"""
        full_messages = [{"role": "system", "content": system_prompt}] + messages

        response = await self.client.chat.completions.create(
            model=self._model,
            messages=full_messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return response.choices[0].message.content or ""
