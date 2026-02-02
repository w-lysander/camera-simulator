#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
打包脚本 - 将 MTK Camera Pipeline 模拟器打包为独立 exe
"""
import subprocess
import sys
import os

def main():
    print("=" * 60)
    print("   MTK Camera Pipeline 模拟器 - 打包工具")
    print("=" * 60)
    print()
    
    # 检查 PyInstaller
    try:
        import PyInstaller
        print(f"✓ PyInstaller 已安装: {PyInstaller.__version__}")
    except ImportError:
        print("✗ PyInstaller 未安装，正在安装...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
        print("✓ PyInstaller 安装完成")
    
    # 获取当前目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    
    print(f"\n工作目录: {script_dir}")
    print("\n开始打包...")
    
    # PyInstaller 命令
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name=MTK_Camera_Simulator",
        "--onefile",              # 打包成单个exe
        "--windowed",             # 无控制台窗口 (GUI程序)
        "--noconfirm",            # 覆盖已有文件
        "--clean",                # 清理临时文件
        # 添加数据文件
        f"--add-data=data;data",
        f"--add-data=gui;gui", 
        f"--add-data=simulator;simulator",
        # 隐藏导入
        "--hidden-import=tkinter",
        "--hidden-import=tkinter.ttk",
        # 入口文件
        "main.py"
    ]
    
    print(f"\n执行命令:")
    print(" ".join(cmd))
    print()
    
    # 执行打包
    result = subprocess.run(cmd)
    
    if result.returncode == 0:
        exe_path = os.path.join(script_dir, "dist", "MTK_Camera_Simulator.exe")
        print("\n" + "=" * 60)
        print("✓ 打包成功!")
        print(f"✓ 可执行文件位置: {exe_path}")
        print("=" * 60)
    else:
        print("\n✗ 打包失败，请检查错误信息")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
