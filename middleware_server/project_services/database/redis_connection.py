"""
author:jiaodc
date:2025/7/29
"""

import redis
from redis.sentinel import Sentinel

from project_services import config


def redis_connection_method():  # 统一实现redis的连接
    """
    统一实现Redis的连接

    Args:
        无参数

    Returns:
        redis.Redis: Redis连接对象，如果连接失败则返回None
    """
    try:
        if config.sentinel_info:
            # 哨兵连接模式
            sentinel = Sentinel(config.sentinel_info, socket_timeout=0.5)
            redis_obj = sentinel.master_for(
                config.service_name,
                socket_timeout=0.5,
                password=config.sentinel_password,
            )
        else:
            # 单机版连接
            pool = redis.ConnectionPool(
                host=config.REDISE_ADDR,
                port=config.REDISE_PORT,
                password=config.REDISE_PASSWORD,
            )  # 实现一个连接池
            redis_obj = redis.Redis(connection_pool=pool)
        return redis_obj
    except Exception as e:
        print(e)
        return None
