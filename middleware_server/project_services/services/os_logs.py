#!/usr/bin python
# -*- coding:utf-8-*-

"""
author: WuZhengJin
date: 2025/12/09
系统日志模块
    提供系统日志的记录和管理功能，包括：
    - 日志记录到文件
    - 按时间分割日志文件
    - 支持不同日志级别（INFO、ERROR、EXCEPTION）
    - 可配置是否记录特定API的日志
"""

import logging
import os
from logging.handlers import TimedRotatingFileHandler

# <<----系统日志配置---->>
from project_services.utils.log_white import NOT_WRITE_LOG
from project_services.config import (
    LOG_FILE_NAME,
    LOG_DIR_NAME,
    LOG_FORMAT,
    LOG_BACKUP_COUNT,
)

# 构建日志文件路径
abs_path = os.path.dirname(os.path.abspath(__file__))
abs_path = os.path.join(abs_path, LOG_DIR_NAME)
if not os.path.exists(abs_path):
    os.makedirs(abs_path)
filename = os.path.join(abs_path, LOG_FILE_NAME)

# 创建一个按时间分割的日志处理器
log_handler = TimedRotatingFileHandler(
    filename, when="midnight", interval=1, backupCount=LOG_BACKUP_COUNT
)
log_handler.setFormatter(logging.Formatter(LOG_FORMAT))

# 设置日志记录器
logger = logging.getLogger()
logger.setLevel(logging.INFO)
logger.addHandler(log_handler)

logging.basicConfig(
    level=logging.INFO, format=LOG_FORMAT, filename=filename, filemode="a+"
)
LogSprint = logger


def generate_logs(data, api_name=None, log_type="info"):
    """
    生成日志记录

    Args:
        data: 要记录的日志数据
        api_name: API名称，用于区分不同API的日志
        log_type: 日志类型，可选值："info"、"error"、"except"

    Returns:
        int: 1表示日志记录成功，0表示日志记录失败或不需要记录
    """
    if api_name in NOT_WRITE_LOG:
        return 0
    if api_name:
        split_line = "=====" * 5 + str(api_name) + "=====" * 5
        logging.info("\033[1;37m %s \033[0m", split_line)  # 白色日志
        log_data = {k: v for k, v in data.items() if k != "logo_img"} if isinstance(data, dict) else data
        logging.info("\033[1;36m %s \033[0m", str(log_data))  # 蓝色日志
        return 1
    elif log_type == "error":  # 错误，红色日志
        logging.error('\033[1;31m "%s" \033[0m', str(data))  # 红色日志
        return 1
    elif log_type == "except":  # 错误，红色日志
        logging.error('\033[1;31m "%s" \033[0m', str(data))  # 红色日志
        return 1
    else:
        return 0
