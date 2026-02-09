"""
author:jiaodc
date:2025/7/24
"""

import os
import importlib


def init_all_modules():
    """
    自动发现并导入 project_services/models 下所有模型文件
    以确保服务启动时所有数据库表都会被自动创建
    """
    # 获取 models 目录路径
    models_dir = os.path.join(os.path.dirname(__file__), "models")

    if not os.path.isdir(models_dir):
        print("[Init] models 目录不存在")
        return

    # 遍历 models 目录下的所有 .py 文件
    for item in os.listdir(models_dir):
        if item.endswith(".py") and not item.startswith("__"):
            module_name = f"project_services.models.{item[:-3]}"
            try:
                importlib.import_module(module_name)
                print(f"[Init] 已加载模块: {module_name}")
            except Exception as e:
                print(f"[Init] 加载模块失败 {module_name}: {e}")
