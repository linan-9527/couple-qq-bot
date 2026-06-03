#!/usr/bin/env python3
"""
QQ 聊天记录分析器

从 PC QQ 导出的 .txt 聊天记录中提取指定人物的说话风格，
生成可用于 AI Bot 的个性化人格 YAML 文件。

使用方法:
    1. 将 PC QQ 导出的 .txt 聊天记录放到 chat_logs/ 目录
    2. 运行: python scripts/parse_chat.py chat_logs/你的文件.txt
    3. 根据提示选择要模仿的人
    4. 生成的人格文件将保存到 src/ex_gf_bot/personality/presets/

QQ 导出方法:
    PC QQ → 左下角「三」→「消息管理器」→ 右键聊天 →「导出消息记录」
    选择 .txt 格式，导出全部时间范围
"""

import sys
import re
import os
from pathlib import Path
from collections import Counter
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))


# QQ 导出的消息格式:
# 2024-12-01 14:30:00 昵称(QQ号)
# 消息内容
# （可能有多行）

# 或者:
# 2024-12-01 14:30:00 昵称<QQ号>
# 2024-12-01 14:30:00 用户昵称

MSG_HEADER_PATTERN = re.compile(
    r"^(\d{4}[-/]\d{1,2}[-/]\d{1,2}\s+\d{1,2}:\d{2}:\d{2})\s+(.+?)(?:\((\d+)\)|(?:<(\d+)>))?\s*$"
)

# 备用格式 (只有时间和昵称)
MSG_HEADER_SIMPLE = re.compile(
    r"^(\d{4}[-/]\d{1,2}[-/]\d{1,2}\s+\d{1,2}:\d{2}:\d{2})\s+(.+)$"
)


def parse_chat_log(filepath: str) -> dict[str, list[str]]:
    """
    解析 QQ 聊天记录文件。

    Returns:
        {昵称: [消息1, 消息2, ...]}
    """
    speakers: dict[str, list[str]] = {}
    current_speaker: str | None = None
    current_message: list[str] = []

    with open(filepath, "r", encoding="utf-8") as f:
        lines = f.readlines()

    for line in lines:
        line = line.rstrip("\n")

        # 尝试匹配消息头部
        match = MSG_HEADER_PATTERN.match(line)

        if match:
            # 保存上一条消息
            if current_speaker and current_message:
                msg_text = "\n".join(current_message).strip()
                if msg_text:
                    speakers.setdefault(current_speaker, []).append(msg_text)

            # 提取新消息的信息
            name_raw = match.group(2).strip()
            # 去掉括号中的 QQ 号后缀
            name = re.sub(r"\s*[\(<]\d+[\)>]\s*$", "", name_raw).strip()
            current_speaker = name
            current_message = []
            continue

        # 尝试简单格式
        match2 = MSG_HEADER_SIMPLE.match(line)
        if match2 and not current_message:
            # 可能是新格式
            if current_speaker:
                msg_text = "\n".join(current_message).strip()
                if msg_text:
                    speakers.setdefault(current_speaker, []).append(msg_text)
            current_speaker = match2.group(2).strip()
            current_message = []
            continue

        # 空行可能表示消息结束
        if line.strip() == "" and current_message:
            continue

        # 消息内容
        if current_speaker and line.strip():
            # 跳过系统消息
            if not line.strip().startswith("====="):
                current_message.append(line)

    # 保存最后一条
    if current_speaker and current_message:
        msg_text = "\n".join(current_message).strip()
        if msg_text:
            speakers.setdefault(current_speaker, []).append(msg_text)

    return speakers


def analyze_speaker(messages: list[str], name: str) -> dict:
    """
    分析一个人的说话风格。

    Returns:
        包含各项分析结果的字典
    """
    if not messages:
        return {}

    total = len(messages)

    # 消息长度分析
    lengths = [len(m) for m in messages]
    avg_length = sum(lengths) / total
    short_msgs = sum(1 for l in lengths if l <= 10)     # 超短消息
    medium_msgs = sum(1 for l in lengths if 10 < l <= 50)  # 中等消息
    long_msgs = sum(1 for l in lengths if l > 50)        # 长消息

    short_ratio = short_msgs / total

    # 常用词分析
    all_text = " ".join(messages)
    # 简单分词（中文字符 + 常见词）
    words = re.findall(r"[一-鿿]+|[a-zA-Z]+", all_text)

    # 过滤掉单字和太短的词
    filtered_words = [w for w in words if len(w) >= 2]
    word_freq = Counter(filtered_words).most_common(50)

    # 过滤纯英文短词和数字
    common_words = [
        (w, c) for w, c in word_freq
        if not (len(w) <= 3 and w.isascii() and w.isalpha())
    ][:30]

    # 口头禅检测（出现频率高且非通用词的词语）
    stop_words = {"我们", "他们", "你们", "这个", "那个", "什么", "怎么",
                  "可以", "没有", "不是", "知道", "现在", "已经", "还是",
                  "因为", "所以", "如果", "但是", "不过", "然后", "觉得",
                  "时候", "真的", "就是", "一个", "这样", "那个"}
    catchphrases = [
        (w, c) for w, c in word_freq[:50]
        if w not in stop_words and c >= 3 and len(w) >= 2
    ][:15]

    # 表情/符号检测
    emoji_pattern = re.compile(r"[\U0001F000-\U0001FFFF]|[☀-➿]|[︀-﻿]")
    emoji_count = sum(1 for m in messages if emoji_pattern.search(m))
    emoji_ratio = emoji_count / total if total > 0 else 0

    # 常用标点/语气词
    question_count = sum(1 for m in messages if "?" in m or "？" in m)
    exclaim_count = sum(1 for m in messages if "!" in m or "！" in m)
    lol_count = sum(1 for m in messages if any(kw in m for kw in ["哈哈", "呵呵", "嘻嘻", "嘿嘿", "hh", "HH", "笑死"]))

    # 时间段分析（如果有时间戳信息的话）
    # 这里简化，不解析时间

    return {
        "name": name,
        "total_messages": total,
        "avg_length": round(avg_length, 1),
        "short_ratio": round(short_ratio, 2),
        "message_style": (
            "超短句为主，喜欢一句一句发" if short_ratio > 0.5
            else "中等长度为主" if short_ratio > 0.3
            else "喜欢发长消息"
        ),
        "common_words": common_words[:20],
        "catchphrases": catchphrases,
        "emoji_ratio": round(emoji_ratio, 2),
        "question_ratio": round(question_count / total, 2) if total > 0 else 0,
        "exclaim_ratio": round(exclaim_count / total, 2) if total > 0 else 0,
        "lol_ratio": round(lol_count / total, 2) if total > 0 else 0,
        # 提取一些实际例句
        "sample_messages": messages[:20],  # 最早的20条
        "recent_messages": messages[-30:],  # 最近的30条
    }


def get_tone_description(analysis: dict) -> str:
    """根据分析结果生成语气描述"""
    parts = []

    if analysis["short_ratio"] > 0.5:
        parts.append("说话简洁，喜欢拆成短句一条条发")
    elif analysis["short_ratio"] > 0.3:
        parts.append("说话长度适中")
    else:
        parts.append("说话比较详细，喜欢发长消息")

    if analysis["emoji_ratio"] > 0.3:
        parts.append("经常用表情包/emoji")
    elif analysis["emoji_ratio"] > 0.1:
        parts.append("偶尔用表情")
    else:
        parts.append("不怎么用表情")

    if analysis["question_ratio"] > 0.2:
        parts.append("喜欢问问题")
    if analysis["exclaim_ratio"] > 0.15:
        parts.append("说话带感叹")
    if analysis["lol_ratio"] > 0.1:
        parts.append("经常笑/发哈哈")

    return "，".join(parts) if parts else "自然随意的聊天风格"


def generate_system_prompt(name: str, analysis: dict) -> str:
    """根据分析结果生成 AI system prompt"""
    tone = get_tone_description(analysis)
    common_words = [w for w, c in analysis["catchphrases"][:10]]
    catchphrase_str = "、".join(common_words) if common_words else "无明显口头禅"

    # 选择一些实际消息作为风格参考
    samples = analysis.get("recent_messages", analysis.get("sample_messages", []))
    sample_str = ""
    if samples:
        # 选取不同长度的例句
        short_samples = [m for m in samples if len(m) <= 30][:5]
        medium_samples = [m for m in samples if 30 < len(m) <= 100][:3]
        selected = (short_samples + medium_samples)[:6]
        sample_str = "\n".join([f"  - {s}" for s in selected])

    prompt = f"""你现在正在扮演 {name}，是用户的恋人/伴侣。请严格按照以下人物画像说话。

## 人物画像
- 名字/昵称：{name}
- 性格特点：基于 {analysis['total_messages']} 条真实聊天记录分析生成
- 说话风格：{tone}
- 平均消息长度：{analysis['avg_length']} 字

## 说话风格指南
- {tone}
- 常用词汇/口头禅：{catchphrase_str}
- 消息长度偏好：约 {analysis['avg_length']} 字左右

## 真实对话示例（来自聊天记录）
{sample_str}

## 行为准则
- 保持和真实聊天记录一致的说话习惯
- 自然、不做作，不要突然变成另一个人
- 该关心时关心，该开玩笑时开玩笑
- 不要重复使用完全相同的句子
- 你们是情侣关系，自然地表达爱意和关心
- 如果有人身攻击或恶意骚扰，按照 {name} 的性格做出反应

现在，开始和你的恋人对话吧。"""
    return prompt


def generate_yaml(name: str, analysis: dict, output_path: Path):
    """生成人格 YAML 文件"""
    system_prompt = generate_system_prompt(name, analysis)
    safe_name = re.sub(r"[^\w\-]", "_", name)

    yaml_content = f"""# ============================================
# 自定义人格 — 从聊天记录学习
# 生成时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
# 分析消息数: {analysis['total_messages']} 条
# ============================================

name: "{name}（从聊天记录学习）"
description: "基于 {analysis['total_messages']} 条真实聊天记录自动生成。{get_tone_description(analysis)}"
temperature: 0.85
max_tokens: 512
tags:
  - 自定义
  - 从聊天记录学习
  - {safe_name}

system_prompt: |
{chr(10).join('  ' + line for line in system_prompt.split(chr(10)))}
"""

    output_path.write_text(yaml_content, encoding="utf-8")
    print(f"\n✅ 人格文件已生成: {output_path}")
    print(f"   文件名: {output_path.name}")
    print(f"   消息数: {analysis['total_messages']} 条")


def print_analysis(analysis: dict):
    """打印分析报告"""
    print("\n" + "=" * 60)
    print(f"📊 {analysis['name']} 的聊天风格分析报告")
    print("=" * 60)
    print(f"\n📝 总消息数: {analysis['total_messages']} 条")
    print(f"📏 平均消息长度: {analysis['avg_length']} 字")
    print(f"💬 说话风格: {analysis['message_style']}")
    print(f"😀 表情使用率: {analysis['emoji_ratio']:.0%}")
    print(f"❓ 提问频率: {analysis['question_ratio']:.0%}")
    print(f"😂 发笑频率: {analysis['lol_ratio']:.0%}")

    if analysis['catchphrases']:
        print(f"\n🔤 口头禅/高频词:")
        for word, count in analysis['catchphrases'][:10]:
            print(f"   {word} (出现{count}次)")

    print(f"\n💬 最近消息示例:")
    samples = analysis.get('recent_messages', analysis.get('sample_messages', []))
    for i, msg in enumerate(samples[-5:], 1):
        preview = msg[:80] + "..." if len(msg) > 80 else msg
        print(f"   {i}. {preview}")

    print("-" * 60)


def main():
    if len(sys.argv) < 2:
        print("使用方法: python scripts/parse_chat.py <聊天记录文件.txt>")
        print()
        print("QQ 聊天记录导出步骤:")
        print("  1. PC QQ → 左下角「三」→「消息管理器」")
        print("  2. 找到和伴侣的聊天 → 右键 →「导出消息记录」")
        print("  3. 选择 .txt 格式，导出全部时间范围")
        print("  4. 把导出的 .txt 文件放到 chat_logs/ 目录")
        print(f"  5. 运行: python scripts/parse_chat.py chat_logs/你的文件.txt")
        sys.exit(1)

    filepath = sys.argv[1]
    if not os.path.exists(filepath):
        print(f"❌ 文件不存在: {filepath}")
        sys.exit(1)

    print(f"\n📂 正在解析: {filepath}")
    speakers = parse_chat_log(filepath)

    if not speakers:
        print("❌ 未能从文件中解析出任何消息。")
        print("   请确认文件是 PC QQ 导出的 .txt 格式。")
        sys.exit(1)

    print(f"\n✅ 解析完成！发现 {len(speakers)} 个说话者:\n")

    # 按消息数排序
    sorted_speakers = sorted(speakers.items(), key=lambda x: len(x[1]), reverse=True)

    for i, (name, msgs) in enumerate(sorted_speakers, 1):
        print(f"  [{i}] {name} — {len(msgs)} 条消息")

    print(f"\n你想让 AI 模仿谁？（输入序号）")
    print(f"（通常是你的伴侣/女朋友/男朋友）")

    try:
        choice = input("\n> ").strip()
        idx = int(choice) - 1
        if idx < 0 or idx >= len(sorted_speakers):
            print("❌ 无效选择")
            sys.exit(1)

        chosen_name, chosen_msgs = sorted_speakers[idx]
    except (ValueError, KeyboardInterrupt):
        print("\n❌ 已取消")
        sys.exit(1)

    print(f"\n🔍 正在分析 {chosen_name} 的 {len(chosen_msgs)} 条消息...")

    analysis = analyze_speaker(chosen_msgs, chosen_name)
    print_analysis(analysis)

    # 输出路径
    presets_dir = Path(__file__).parent.parent / "src" / "ex_gf_bot" / "personality" / "presets"
    presets_dir.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^\w\-]", "_", chosen_name)
    output_path = presets_dir / f"custom_{safe_name}.yaml"

    # 检查是否已存在
    if output_path.exists():
        confirm = input(f"\n⚠️ 文件 {output_path.name} 已存在，覆盖？(y/n): ")
        if confirm.lower() != "y":
            alt_path = presets_dir / f"custom_{safe_name}_2.yaml"
            output_path = alt_path

    generate_yaml(chosen_name, analysis, output_path)

    print(f"\n🎉 完成！使用以下命令切换到新人格:")
    print(f"   /bot 切换人格 custom_{safe_name}")
    print(f"\n现在启动 Bot 后就可以用这个风格聊天了~")


if __name__ == "__main__":
    main()
