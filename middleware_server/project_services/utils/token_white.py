"""
author: WuZhengJin
date: 2025/12/09
token白名单
在名单里的接口不需要刷新token
"""

# 禁止刷新token的接口
NOT_REFRESH_TOKEN = [
    "ssdd",
]

# 服务间访问控制映射表
# key: X-Auth-Type header 的合法值（服务标识）
# value: 该服务允许访问的 API 列表（按 URL 尾段名匹配）
SERVICE_ACCESS_MAP = {
    "PuzzleVision": [
        "list",
        "subscription",
        "tools"
    ],
    "APIFox": [
        "list",
        "deploy",
        "callback",
        "load",
        "unload",
        "status",
        "service"
    ],
    "PuzzleOmni":[
        "deploy",
        "load",
        "unload",
        "status",
        "service",
        "list",
        "subscription"
    ]
}
