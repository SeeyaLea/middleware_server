"""
服务标签管理
author：jiaodc, lidd
version: 2026-02-09
"""
import traceback
from typing import Dict, Any, List
from pydantic import ValidationError

from project_services.schema.service import GetServiceTagListRequest
from project_services.models.service import ServiceTagTable
from project_services.database.pg_connection import DBSession
from project_services.services.os_logs import LogSprint
from project_services.utils.public_tools import (
    RE_FAILED,
    result_json,
    RE_SUCCESS,
)


def get_service_tag_list(body: Dict[str, Any]) -> Dict[str, Any]:
    """
    获取指定用户创建的MCP服务标签列表，根据用户ID查询数据库中的标签信息
    """
    session = None
    try:
        request = GetServiceTagListRequest(**body)
        user_id = request.res_data.user_id
        session = DBSession()
        result = session.query(ServiceTagTable).filter(
            ServiceTagTable.create_by == user_id
        )
        tag_list: List[Dict[str, Any]] = []
        for item in result.all():
            tag_list.append(
                {
                    "tag_id": item.id,
                    "tag_name": item.tag_name,
                }
            )
        return result_json(RE_SUCCESS, "获取标签列表成功", tag_list)
    except ValidationError as validation_error:
        if session:
            session.rollback()
        LogSprint.error("参数验证失败: %s", validation_error.errors())
        return result_json(RE_FAILED, "参数验证失败", validation_error.errors())
    except Exception as e:
        LogSprint.error(
            "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
            __file__,
            traceback.extract_stack()[-1].lineno,
            str(e),
            exc_info=True,
        )
        return result_json(RE_FAILED, "获取标签列表失败")
    finally:
        if session:
            session.close()
