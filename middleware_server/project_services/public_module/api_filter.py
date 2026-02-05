"""
author: the Dawn
date: 2025/12/09
超管禁止调用的API
"""

ADMIN_DENY_API = [
    # apikey
    "CreateApikey", # 创建API密钥
    "UpdateApikeyRate", # 更新API密钥速率
    "DeleteApikey", # 删除API密钥
    # mcp服务
    "AddMcpService", # 添加MCP服务
    "DeleteMcpService", # 删除MCP服务
    "UpdateMcpService", # 更新MCP服务
    # 用户订阅
    "SubscribeMcpService", # 订阅MCP服务
]
