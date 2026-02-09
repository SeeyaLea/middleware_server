"""
视图逻辑模块
"""
from project_services.views.service.add_service import add_service
from project_services.views.service.tags import get_service_tag_list

__all__ = ["add_service", "get_service_tag_list"]
