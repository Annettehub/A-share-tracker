@echo off
chcp 65001 >nul
cd /d "%~dp0"
python "更新A股行情.py"
echo.
echo 已执行完成。上方会显示本次更新时间和全部公司行情（盘中运行会自动跳过，不写入盘中价）。
echo 也可以打开 "行情更新日志.txt" 查看结果。
pause
