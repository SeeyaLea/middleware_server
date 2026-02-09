"""
author: the Dawn
date: 2025/12/09
超管禁止调用的API
"""

ADMIN_DENY_API = [
    # apikey
    "CreateApikey",  # 创建API密钥
    "UpdateApikeyRate",  # 更新API密钥速率
    "DeleteApikey",  # 删除API密钥
    # mcp服务
    "AddService",  # 添加服务
    "DeleteService",  # 删除服务
    "UpdateService",  # 更新服务
    # 用户订阅
    "SubscribeService",  # 订阅服务
]
