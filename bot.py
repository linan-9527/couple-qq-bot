"""
前任 QQ Bot — 入口文件

使用 NoneBot2 + OneBot V11 协议连接 QQ。
通过 LLOneBot / NapCatQQ 等适配器接入 NTQQ。

启动方式:
    python bot.py
"""

import nonebot
from nonebot.adapters.onebot.v11 import Adapter as OneBotV11Adapter

# 初始化 NoneBot
nonebot.init(
    command_start={"／", "！", "/", "!"},
    command_sep={" ", "　"},
)

# 注册 OneBot V11 适配器
driver = nonebot.get_driver()
driver.register_adapter(OneBotV11Adapter)

# 加载插件
nonebot.load_plugins("src/ex_gf_bot/plugins")

if __name__ == "__main__":
    nonebot.run()
