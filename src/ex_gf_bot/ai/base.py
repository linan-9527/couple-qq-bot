"""
AI 后端抽象基类

所有 AI 后端必须实现此接口。
"""

from abc import ABC, abstractmethod


class AIBackend(ABC):
    """AI 后端基类"""

    @abstractmethod
    async def chat(
        self,
        messages: list[dict[str, str]],
        system_prompt: str,
        temperature: float = 0.8,
        max_tokens: int = 512,
    ) -> str:
        """
        发送对话请求并返回 AI 回复。

        Args:
            messages: 对话历史 [{"role": "user/assistant", "content": "..."}]
            system_prompt: 系统提示词 (人格设定)
            temperature: 生成温度 (0-2)
            max_tokens: 最大生成长度

        Returns:
            AI 的回复文本
        """
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """后端名称"""
        ...
