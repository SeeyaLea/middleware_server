"""
author:jiaodc
date:2025/11/27
"""

from project_services.views.service_view import ServiceView


def change_service_status(service_id, status, approve_by):
    """
    审核后 修改服务状态
    """
    # print("修改服务状态", service_id, status)
    return ServiceView().change_service_status(service_id, status, approve_by)


def change_user_subscribe_status(user_id, service_id, status):
    """
    审核后 修改用户订阅状态
    """
    return ServiceView().change_user_subscribe_status(user_id, service_id, status)
