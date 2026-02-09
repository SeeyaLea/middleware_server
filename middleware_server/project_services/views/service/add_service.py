"""
注册服务
author：jiaodc, lidd
version: 2026-02-09
"""
import traceback
import threading
from datetime import datetime
from pydantic import ValidationError
from typing import Dict, Any

from project_services.schema.service import AddServiceRequest
from project_services.models.service import ServiceTable
from project_services.database.pg_connection import DBSession
from project_services.services.os_logs import LogSprint
from project_services.utils.public_tools import (
    RE_FAILED,
    result_json,
    RE_SUCCESS,
)
from project_services.services.mcp_ping import (
    ping_mcp_ser,
    get_mcp_tools,
)
from project_services.services.approve_service import (
    get_org_auto_config,
    add_approved_record,
    add_approve,
)
from project_services.services.msg_service import send_approve_msg, send_request_msg


def add_service(body: Dict[str, Any]) -> Dict[str, Any]:
    """
    添加服务

    处理流程：
        1. 参数验证
        2. 非草稿状态需要验证服务可用性
        3. 创建服务记录
        4. 根据状态处理审核流程
        5. 提交事务
        6. 返回结果
    """

    session = None
    try:
        # 参数验证
        request = AddServiceRequest(**body)
        org_id = request.res_data.org_id
        user_id = request.res_data.user_id

        # 非草稿状态需要验证服务可用性
        if request.status != "DRAFT":
            ping_result = ping_mcp_ser(
                request.secret_encrypted,
                request.credential_type,
                request.service_url,
            )
            if not ping_result:
                return result_json(RE_FAILED, "服务无法访问,提交无效")

        # 创建服务记录
        session = DBSession()
        service_info = ServiceTable(
            org_id=org_id,
            provider_id=user_id,
            **request.model_dump(),
        )
        session.add(service_info)
        session.flush()  # 获取service_id但不提交事务

        # 根据状态处理审核流程
        if request.status != "DRAFT":
            if request.service_type == "mcp" or request.service_type == "unpuzzle_mcp":
                # 异步获取MCP工具
                thread = threading.Thread(
                    target=get_mcp_tools,
                    args=({"service_id": service_info.service_id},),
                    daemon=True
                )
                thread.start()

            # 构建审核数据
            approve_body = {
                "service_id": service_info.service_id,
                "service_name": service_info.service_name,
                "service_url": service_info.service_url,
                "description": service_info.description,
                "visibility": service_info.visibility,
                "change_log": service_info.change_log,
                "version": service_info.version,
            }

            # 判断是否自动审核
            if get_org_auto_config("service_register_auto", org_id):
                # 自动审核通过
                add_approved_record(user_id, org_id, "service_approve", approve_body)
                send_approve_msg(user_id, "service_approve", "APPROVED")
                service_info.status = "RUNNING"
                service_info.approve_by = "auto"
                service_info.approve_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            else:
                # 提交审核请求
                add_approve(user_id, org_id, "service_approve", approve_body)
                send_request_msg("service_approve", org_id)
                service_info.status = "PENDING"

        # 提交事务
        session.commit()
        return result_json(RE_SUCCESS, "添加服务成功")

    except ValidationError as validation_error:
        if session:
            session.rollback()
        LogSprint.error("参数验证失败: %s", validation_error.errors())
        return result_json(RE_FAILED, "参数验证失败", validation_error.errors())
    except Exception as e:
        if session:
            session.rollback()
        LogSprint.error(
            "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
            __file__,
            traceback.extract_stack()[-1].lineno,
            str(e),
            exc_info=True,
        )
        return result_json(RE_FAILED, "添加服务失败")
    finally:
        if session:
            session.close()
