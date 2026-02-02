#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MTK Camera Pipeline 模拟器
==========================

模拟 MTK 平台从 App 到 Framework 到 HAL 到 Sensor 的完整 Camera 流程。

支持:
- ISP6 / ISP7 / ISP7s 三个版本
- 预览(Preview)和拍照(Capture)两种流程
- 节点详情查看（功能描述、代码位置、ISP差异）
- 调试方法指南（内存、性能、稳定性、Dump）

使用方法:
    python main.py

作者: Camera HAL Developer
"""

import sys
import os

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)


def check_dependencies():
    """检查依赖"""
    try:
        import tkinter
        return True
    except ImportError:
        print("错误: 未找到 tkinter 模块")
        print("请安装 tkinter: pip install tk")
        return False


def main():
    """主函数"""
    print("=" * 60)
    print("   MTK Camera Pipeline 模拟器")
    print("   支持 ISP6 / ISP7 / ISP7s")
    print("=" * 60)
    print()
    
    if not check_dependencies():
        sys.exit(1)
    
    # 导入并启动GUI
    try:
        from gui import MainWindow
        
        print("正在启动模拟器...")
        print("- 点击节点查看详细信息")
        print("- 选择ISP版本查看差异")
        print("- 运行模拟查看数据流")
        print()
        
        app = MainWindow()
        app.run()
        
    except Exception as e:
        print(f"启动失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
