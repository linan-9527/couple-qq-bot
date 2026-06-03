@echo off
chcp 65001 >nul
title 情侣 AI Bot (最小化即可，勿关闭)

echo ================================
echo   情侣 AI Bot
echo   窗口最小化即可，不要关闭
echo ================================
echo.
echo 正在启动...

:loop
cd /d E:\ex-gf-qq-bot
D:\StarRailCopilot_0.5.7_full\StarRailCopilot\toolkit\python.exe bot.py
echo.
echo [%time%] Bot 已停止，5秒后自动重启...
timeout /t 5 /nobreak >nul
goto loop
