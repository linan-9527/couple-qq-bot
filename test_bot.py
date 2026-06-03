"""
无需 QQ 的 Bot 命令行测试工具
直接在终端里和 AI 伴侣聊天
"""

import sys
sys.path.insert(0, 'src')
import asyncio
from ex_gf_bot.ai.factory import get_backend
from ex_gf_bot.memory.store import get_memory
from ex_gf_bot.personality.manager import get_personality_manager

async def main():
    print("=" * 50)
    print(" AI 伴侣 Bot - 命令行测试")
    print("=" * 50)

    manager = get_personality_manager()
    personalities = manager.list_all()

    print("\n可用人格:")
    for i, p in enumerate(personalities, 1):
        print(f"  {i}. {p.name} - {p.description}")

    choice = input(f"\n选择人格 (1-{len(personalities)}，默认1): ").strip()
    idx = int(choice) - 1 if choice else 0
    personality = personalities[idx]

    print(f"\n当前人格: {personality.name}")
    print(f"温度: {personality.temperature}")
    print("输入 'quit' 退出, 'reset' 清空记忆, 'switch' 切换人格\n")
    print("-" * 50)

    backend = get_backend()
    memory = get_memory()
    user_id = "test_user"
    memory.clear(user_id)

    while True:
        try:
            user_input = input("\n你: ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not user_input:
            continue

        if user_input.lower() == 'quit':
            print("再见~")
            break

        if user_input.lower() == 'reset':
            memory.clear(user_id)
            print("[记忆已清空]")
            continue

        if user_input.lower() == 'switch':
            print("可用人格:")
            for i, p in enumerate(personalities, 1):
                print(f"  {i}. {p.name}")
            choice = input("选择: ").strip()
            if choice:
                personality = personalities[int(choice) - 1]
                print(f"[已切换: {personality.name}]")
            continue

        history = memory.get_history(user_id)
        memory.add_message(user_id, "user", user_input)
        history.append({"role": "user", "content": user_input})

        print("\nTA: ", end="", flush=True)
        try:
            reply = await backend.chat(
                messages=history,
                system_prompt=personality.system_prompt,
                temperature=personality.temperature,
                max_tokens=personality.max_tokens,
            )
            print(reply)
        except Exception as e:
            print(f"[错误: {e}]")
            reply = "（信号不好...）"

        memory.add_message(user_id, "assistant", reply)

if __name__ == "__main__":
    asyncio.run(main())
