"""
author:jiaodc
date:2025/11/27
"""
from project_services.mcp_module.mcp_view import MCP_View


def change_mcp_service_status(service_id, status, approve_by):
    """
    审核后 修改mcp服务状态
    """
    # print("修改mcp服务状态", service_id, status)
    return MCP_View().change_service_status(service_id, status, approve_by)


def change_user_subscribe_status(user_id, service_id, status):
    """
    审核后 修改用户订阅状态
    """
    return MCP_View().change_user_subscribe_status(user_id, service_id, status)



