#!/usr/bin python
# -*- coding:utf-8-*-
"""

author: the Dawn

date: 2025/12/09

消息发送模块

提供系统消息发送功能，主要包括：
1. 发送审批请求消息给相关管理员
2. 发送审批结果消息给申请用户
3. 查询所有超级管理员和组织管理员的用户ID

"""

import traceback
from project_services.database.pg_connection import DBSession
from project_services.utils.public_tools import make_now_datetime
from project_services.services.os_logs import LogSprint
from project_services.models.msg import MsgTable
from project_services.models.user import UserRoleTable


# 发送请求消息
def send_request_msg(req_type, org_id=""):
    # 注册组织发送消息给超管
    # 用户订阅发给组织管理员
    # mcp服务商创建mcp发送给组织管理员
    """
    发送请求消息给相关管理员

    根据不同的请求类型，将消息发送给对应的管理员（超管或组织管理员）

    Args:
        req_type: 请求类型，可选值：org_register(组织注册), service_approve(服务注册), subscribe(订阅服务)
        org_id: 组织ID，当req_type为service_approve或subscribe时需要提供

    Returns:
        bool: 发送成功返回True，失败返回False
    """
    session01 = DBSession()
    try:
        if req_type == "org_register":
            msg = "新组织申请注册，需审核"
            user_ids = find_all_super_amdin()
        elif req_type == "service_approve":
            msg = "新的服务注册申请，需审核"
            user_ids = find_all_org_admin(org_id)
        else:
            msg = "新的服务订阅申请，需审核"
            user_ids = find_all_org_admin(org_id)
        for item in user_ids:
            temp01 = MsgTable()
            temp01.user_id = item
            temp01.title = msg
            temp01.content = msg
            temp01.create_date = make_now_datetime()
            temp01.status = "unread"
            session01.add(temp01)
            session01.commit()
        return True
    except Exception as e:
        LogSprint.error(
            "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
            __file__,
            traceback.extract_stack()[-1].lineno,
            str(e),
            exc_info=True,
        )
        return False
    finally:
        session01.close()


# org_register: 组织注册申请
# service_approve: 服务注册申请
# subscribe: 订阅服务申请
# 通过: APPROVED
# 发送审批消息
def send_approve_msg(user_id, req_type, status=""):
    """
    发送审批结果消息给用户

    通知用户审批申请的结果（成功或失败）

    Args:
        user_id: 接收消息的用户ID
        req_type: 请求类型，可选值：org_register(组织注册), service_approve(服务注册), subscribe(订阅服务)
        status: 审批状态，APPROVED表示成功，其他值表示失败

    Returns:
        bool: 发送成功返回True，失败返回False
    """
    session01 = DBSession()
    try:
        result = "成功" if status == "APPROVED" else "失败"
        if req_type == "org_register":
            msg = f"组织注册申请{result}"
        elif req_type == "service_approve":
            msg = f"服务注册申请{result}"
        else:
            msg = f"服务订阅申请{result}"
        temp01 = MsgTable()
        temp01.user_id = user_id
        temp01.title = msg
        temp01.content = msg
        temp01.create_date = make_now_datetime()
        temp01.status = "unread"
        session01.add(temp01)
        session01.commit()
        return True
    except Exception as e:
        LogSprint.error(
            "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
            __file__,
            traceback.extract_stack()[-1].lineno,
            str(e),
            exc_info=True,
        )
        return False
    finally:
        session01.close()


def find_all_super_amdin():
    """
    查询所有超管用户ID

    从用户角色表中查询所有具有超管角色的用户ID

    Args:
        无

    Returns:
        list: 超管用户ID列表
    """
    session01 = DBSession()
    try:
        temp_list = (
            session01.query(UserRoleTable)
            .filter(UserRoleTable.role_identity == "admin")
            .all()
        )
        if temp_list:
            return [item.user_id for item in temp_list]
        else:
            return []
    except Exception as e:
        LogSprint.error(
            "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
            __file__,
            traceback.extract_stack()[-1].lineno,
            str(e),
            exc_info=True,
        )


def find_all_org_admin(org_id):
    """
    查询指定组织的所有管理员ID

    从用户角色表中查询指定组织的所有管理员ID

    Args:
        org_id: 组织ID

    Returns:
        list: 组织管理员ID列表
    """
    session01 = DBSession()
    try:
        temp_list = (
            session01.query(UserRoleTable)
            .filter(UserRoleTable.role_identity == "org_admin")
            .filter(UserRoleTable.org_id == org_id)
            .all()
        )
        if temp_list:
            return [item.user_id for item in temp_list]
        else:
            return []
    except Exception as e:
        LogSprint.error(
            "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
            __file__,
            traceback.extract_stack()[-1].lineno,
            str(e),
            exc_info=True,
        )
