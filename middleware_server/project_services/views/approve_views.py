#!/usr/bin python
# -*- coding:utf-8-*-
"""
author: the Dawn
date: 2025/12/09
审批视图模块
    提供审批相关的视图功能，包括：
    1. 获取组织的审批配置信息
    2. 更新组织的审批配置信息
    3. 获取审批列表，支持分页和条件查询
    4. 更新审批状态并执行相应的业务逻辑
"""

import json
import traceback
from sqlalchemy import or_, and_
from project_services.services.approve_service import approve_type_dict
from project_services.models.approve import ApprovalTable
from project_services.services.mcp_service import (
    change_service_status,
    change_user_subscribe_status,
)
from project_services.services.msg_service import send_approve_msg
from project_services.database.pg_connection import DBSession
from project_services.utils.public_tools import (
    RE_EXCEPT,
    RE_SUCCESS,
    result_json,
    make_now_datetime,
)
from project_services.services.os_logs import LogSprint
from project_services.models.user import OrgConfigTable, UsersTable
from project_services.services.user_service import create_org


class ApproveViews(object):
    def __init__(self):
        """
        初始化ApproveViews实例

        创建数据库会话对象，用于后续的数据库操作

        Args:
            无

        Returns:
            无
        """
        self.session01 = DBSession()

    def get_org_config(self, body):
        """
        获取组织的审批配置信息

        根据组织ID查询组织的审批配置，如果不存在则返回默认配置

        Args:
            body: 包含请求信息的字典
                - res_data: 响应数据
                    - org_info: 组织信息
                        - org_id: 组织ID

        Returns:
            dict: 包含配置信息的JSON响应
                - code: 响应代码
                - message: 响应消息
                - data: 配置数据，包含service_register_auto、service_subscribe_auto、org_register_auto三个字段
        """
        try:
            org_id = body["res_data"]["org_info"]["org_id"]
            if not org_id:
                org_id = body["org_id"]
            org_config = (
                self.session01.query(OrgConfigTable)
                .filter(OrgConfigTable.org_id == org_id)
                .first()
            )
            if org_config:
                data = json.loads(org_config.config)
            else:
                data = {
                    "service_register_auto": 0,
                    "service_subscribe_auto": 0,
                    "org_register_auto": 0,
                }
            return result_json(RE_SUCCESS, "查询成功", data)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "查询异常")
        finally:
            self.session01.close()

    def udpate_org_config(self, body):
        """
        更新组织的审批配置信息

        根据组织ID更新或创建组织的审批配置

        Args:
            body: 包含请求信息的字典
                - res_data: 响应数据
                    - org_info: 组织信息
                        - org_id: 组织ID
                - config: 要更新的配置信息

        Returns:
            dict: 包含操作结果的JSON响应
                - code: 响应代码
                - message: 响应消息
        """
        try:
            org_id = body["res_data"]["org_info"]["org_id"]
            config = body["config"]
            if not org_id:
                org_id = body["org_id"]
            org_config = (
                self.session01.query(OrgConfigTable)
                .filter(OrgConfigTable.org_id == org_id)
                .first()
            )
            if org_config:
                org_config.config = json.dumps(config)
                self.session01.commit()
            else:
                new_config = OrgConfigTable()
                new_config.org_id = org_id
                new_config.config = json.dumps(config)
                self.session01.add(new_config)
                self.session01.commit()
            return result_json(RE_SUCCESS, "修改成功")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "查询异常")
        finally:
            self.session01.close()

    def approve_list(self, body):
        """
        获取审批列表

        根据用户角色、组织ID、审批状态等条件查询审批列表，并支持分页

        Args:
            body: 包含请求信息的字典
                - res_data: 响应数据
                    - user_id: 用户ID
                    - org_info: 组织信息
                        - org_id: 组织ID
                        - org_name: 组织名称
                - indexs: 查询条件
                    - current_role: 当前用户角色
                    - title: 审批内容标题
                    - status: 审批状态
                - page: 页码，默认1
                - page_size: 每页大小，默认100

        Returns:
            dict: 包含审批列表的JSON响应
                - code: 响应代码
                - message: 响应消息
                - data: 审批列表数据
                    - page: 当前页码
                    - page_size: 每页大小
                    - total: 总记录数
                    - records: 审批记录列表
        """
        try:
            user_id = body["res_data"]["user_id"]
            org_id = body["res_data"]["org_info"]["org_id"]
            current_role = body["indexs"]["current_role"]
            title = "%" + body["indexs"]["title"] + "%"
            status = body["indexs"]["status"]
            page = body.get("page", 1)
            page_size = body.get("page_size", 100)
            page_num = (page - 1) * page_size
            query = self.session01.query(ApprovalTable).filter(
                ApprovalTable.content.like(title)
            )
            if status == "PENDING":
                query = query.filter(ApprovalTable.status == "PENDING")
            elif status == "PROCESSED":
                query = query.filter(
                    or_(
                        ApprovalTable.status == "APPROVED",
                        ApprovalTable.status == "REJECTED",
                    )
                )
            elif status == "APPROVED":
                query = query.filter(ApprovalTable.status == "APPROVED")
            elif status == "REJECTED":
                query = query.filter(ApprovalTable.status == "REJECTED")

            if current_role == "admin":
                query = query.filter(ApprovalTable.req_type == "org_register")
            elif current_role == "org_admin":
                query = query.filter(
                    and_(
                        ApprovalTable.req_type != "org_register",
                        ApprovalTable.org_id == org_id,
                    )
                )
            elif current_role == "service_provider":
                query = query.filter(
                    and_(
                        ApprovalTable.req_type == "service_approve",
                        ApprovalTable.submitted_by == user_id,
                    )
                )
            else:
                query = query.filter(
                    and_(
                        ApprovalTable.req_type == "subscribe",
                        ApprovalTable.submitted_by == user_id,
                    )
                )
            temp_list = (
                query.order_by(ApprovalTable.id.desc())
                .offset(page_num)
                .limit(page_size)
                .all()
            )
            total = query.count()
            data_list = []
            for item in temp_list:
                temp = item.__dict__
                temp.pop("_sa_instance_state")
                temp["params"] = json.loads(temp["params"])
                if current_role == "admin":
                    temp["org_name"] = temp["params"]["org_name"]
                else:
                    temp["org_name"] = body["res_data"]["org_info"]["org_name"]
                user_info = (
                    self.session01.query(UsersTable)
                    .filter(UsersTable.user_id == temp["submitted_by"])
                    .first()
                )
                print(user_info)
                temp["user_name"] = user_info.user_name if user_info else None
                temp["req_type_name"] = approve_type_dict.get(temp["req_type"], "")
                data_list.append(temp)
            data = {
                "page": page,
                "page_size": page_size,
                "total": total,
                "records": data_list,
            }
            return result_json(RE_SUCCESS, "查询成功", data)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "查询异常")
        finally:
            self.session01.close()

    def update_approve(self, body):
        """
        更新审批状态

        根据审批ID更新审批状态（同意或拒绝），并根据审批类型执行相应的业务逻辑

        Args:
            body: 包含请求信息的字典
                - res_data: 响应数据
                    - user_id: 用户ID
                - status: 审批状态（APPROVED或REJECTED）
                - reason: 审批原因
                - id: 审批ID

        Returns:
            dict: 包含操作结果的JSON响应
                - code: 响应代码
                - message: 响应消息
        """
        try:
            status = body["status"]
            reason = body["reason"]
            approve_id = body["id"]
            approve_info = (
                self.session01.query(ApprovalTable)
                .filter(ApprovalTable.id == approve_id)
                .first()
            )
            approve_info.status = status
            approve_info.reviewed_by = body["res_data"]["user_id"]
            approve_info.reviewed_date = make_now_datetime()
            approve_info.reason = reason
            self.session01.commit()
            if status == "APPROVED":
                if approve_info.req_type == "org_register":
                    send_approve_msg(
                        approve_info.submitted_by, approve_info.req_type, status
                    )
                    create_org(True, json.loads(approve_info.params))
                elif approve_info.req_type == "service_approve":
                    send_approve_msg(
                        approve_info.submitted_by, approve_info.req_type, "RUNNING"
                    )
                    params = json.loads(approve_info.params)
                    service_id = params["service_id"]
                    change_service_status(service_id, status, approve_info.reviewed_by)
                elif approve_info.req_type == "subscribe":
                    send_approve_msg(
                        approve_info.submitted_by, approve_info.req_type, status
                    )
                    params = json.loads(approve_info.params)
                    service_id = params["service_id"]
                    change_user_subscribe_status(
                        approve_info.submitted_by, service_id, status
                    )
            else:
                send_approve_msg(
                    approve_info.submitted_by, approve_info.req_type, "REJECTED"
                )
                if approve_info.req_type == "org_register":
                    send_approve_msg(
                        approve_info.submitted_by, approve_info.req_type, status
                    )
                    create_org(False, json.loads(approve_info.params))
                elif approve_info.req_type == "service_approve":
                    send_approve_msg(
                        approve_info.submitted_by, approve_info.req_type, status
                    )
                    params = json.loads(approve_info.params)
                    service_id = params["service_id"]
                    change_service_status(service_id, status, approve_info.reviewed_by)
                elif approve_info.req_type == "subscribe":
                    send_approve_msg(
                        approve_info.submitted_by, approve_info.req_type, status
                    )
                    params = json.loads(approve_info.params)
                    service_id = params["service_id"]
                    change_user_subscribe_status(
                        approve_info.submitted_by, service_id, status
                    )
            return result_json(RE_SUCCESS, "审核成功")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "审核异常")
        finally:
            self.session01.close()
