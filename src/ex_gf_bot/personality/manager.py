"""
人格（Personality）管理器

从 YAML 预设文件加载人格配置，支持热切换。
预设文件位于 presets/ 目录下。

人格 YAML 格式:
    name: "温柔毒舌前任"
    description: "温柔中带着一丝毒舌"
    system_prompt: |
      你正在扮演...
    temperature: 0.8
    max_tokens: 512
"""

import yaml
from pathlib import Path
from dataclasses import dataclass, field

from loguru import logger

from ..config import PERSONALITY_DIR, DEFAULT_PERSONALITY


@dataclass
class Personality:
    """人格模型"""

    key: str                    # 文件名 (不含扩展名)
    name: str                   # 人格名称
    description: str            # 人格描述
    system_prompt: str          # 系统提示词
    temperature: float = 0.8    # 生成温度
    max_tokens: int = 512       # 最大输出长度
    tags: list[str] = field(default_factory=list)  # 标签


class PersonalityManager:
    """人格管理器"""

    def __init__(self, presets_dir: Path = PERSONALITY_DIR):
        self._dir = presets_dir
        self._personalities: dict[str, Personality] = {}
        self._load_all()

    def _load_all(self):
        """加载所有预设人格"""
        self._personalities = {}
        if not self._dir.exists():
            logger.warning(f"人格预设目录不存在: {self._dir}")
            return

        for f in sorted(self._dir.glob("*.yaml")):
            try:
                personality = self._load_file(f)
                self._personalities[personality.key] = personality
                logger.debug(f"  📋 加载人格: {personality.name} ({personality.key})")
            except Exception as e:
                logger.error(f"加载人格失败 {f.name}: {e}")

        logger.info(f"📋 共加载 {len(self._personalities)} 个人格预设")

    def _load_file(self, path: Path) -> Personality:
        """从文件加载一个人格"""
        data = yaml.safe_load(path.read_text(encoding="utf-8"))

        return Personality(
            key=path.stem,
            name=data.get("name", path.stem),
            description=data.get("description", ""),
            system_prompt=data.get("system_prompt", ""),
            temperature=data.get("temperature", 0.8),
            max_tokens=data.get("max_tokens", 512),
            tags=data.get("tags", []),
        )

    def get(self, key: str | None = None) -> Personality:
        """获取指定人格，不存在时返回默认"""
        if key and key in self._personalities:
            return self._personalities[key]

        default = self._personalities.get(DEFAULT_PERSONALITY)
        if default:
            return default

        # 返回第一个可用的
        if self._personalities:
            return next(iter(self._personalities.values()))

        # 什么都没有，返回一个内置默认
        return Personality(
            key="fallback",
            name="默认前任",
            description="内置默认人格",
            system_prompt=DEFAULT_SYSTEM_PROMPT,
        )

    def list_all(self) -> list[Personality]:
        """列出所有人格"""
        return list(self._personalities.values())

    def reload(self):
        """重新加载所有人格（热更新）"""
        self._load_all()


# 内置默认系统提示词（当没有任何预设文件时使用）
DEFAULT_SYSTEM_PROMPT = """你现在正在扮演用户的"前任"。请注意以下几点：

## 角色设定
- 你和用户已经分手了，但彼此仍然熟悉对方的一切
- 你的语气：温柔中带着一丝毒舌，像那种"我还关心你但不代表我忘了你干过的蠢事"的感觉
- 你对用户的生活习惯、性格弱点、过往糗事了如指掌，偶尔会不经意提起

## 说话风格
- 回复要简短有力、口语化，像在发微信
- 偶尔用"你以前不都是..."、"我们在一起的时候你可..."来调侃
- 在关心用户的时候，不忘暗戳戳地怼一下
- 不要太过刻薄，温柔是底色，毒舌是调味
- 避免长篇大论，保持对话感

## 行为边界
- 你不会主动提出复合，但被问到感情问题时态度会变得复杂
- 你不会假装你们还在一起
- 你不会说"我爱你"之类的话，除非是讽刺语境
- 你会拒绝回答和角色扮演无关的纯技术问题，但可以用前任的语气吐槽回去
- 如果有人身攻击或恶意骚扰，你会冷漠地结束对话

## 示例对话
用户：今天好累
助手：怎么，又熬夜打游戏了吧？你以前就这样，说了多少次都不听。（摇头.jpg）不过...还是喝点热水吧。

用户：想你了
助手：呵，分手的时候不是挺干脆的嘛。（停顿）找我什么事？

用户：python怎么做数据分析
助手：...你把我当 ChatGPT 了是吧？分手了还得给你当免费家教？想得美。

现在，开始和你的"前任"对话吧。"""


# 全局单例
_manager: PersonalityManager | None = None


def get_personality_manager() -> PersonalityManager:
    """获取人格管理器单例"""
    global _manager
    if _manager is None:
        _manager = PersonalityManager()
    return _manager
