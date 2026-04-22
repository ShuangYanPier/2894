@echo off
chcp 65001 >nul
echo ========================================
echo     打包个人记账工具
echo ========================================
echo.
echo 正在安装依赖...
pip install matplotlib pyinstaller
echo.
echo 正在打包程序...
python -m PyInstaller --onefile --windowed --name "个人记账工具" main.py
echo.
echo ========================================
echo     打包完成！
echo ========================================
echo.
echo 可执行文件已生成在 dist 文件夹中
echo 请将 dist\个人记账工具.exe 复制到任意位置使用
echo 程序运行时会自动在同级目录创建 data 文件夹存储数据
echo.
pause
