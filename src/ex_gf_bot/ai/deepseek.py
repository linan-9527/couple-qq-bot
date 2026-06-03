"""
DeepSeek API 后端

DeepSeek API 与 OpenAI 完全兼容，性价比极高：
- 输入: ¥1 / 1M tokens
- 输出: ¥2 / 1M tokens

注册: https://platform.deepseek.com/
文档: https://platform.deepseek.com/api-docs
"""

from openai import AsyncOpenAI

from .base import AIBackend
from ..config import DEEPSEEK_API_KEY, DEEPSEEK_MODEL, DEEPSEEK_BASE_URL


class DeepSeekBackend(AIBackend):
    """DeepSeek AI 后端"""

    def __init__(self):
        self.client = AsyncOpenAI(
            api_key=DEEPSEEK_API_KEY,
            base_url=DEEPSEEK_BASE_URL + "/v1",
        )
        self._model = DEEPSEEK_MODEL

    @property
    def name(self) -> str:
        return f"DeepSeek ({self._model})"

    async def chat(
        self,
        messages: list[dict[str, str]],
        system_prompt: str,
        temperature: float = 0.8,
        max_tokens: int = 512,
    ) -> str:
        """调用 DeepSeek Chat API"""
        full_messages = [{"role": "system", "content": system_prompt}] + messages

        response = await self.client.chat.completions.create(
            model=self._model,
            messages=full_messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return response.choices[0].message.content or ""
