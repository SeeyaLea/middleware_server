#!/usr/bin python
# -*- coding:utf-8-*-
"""
author: the Dawn
date: 2025/12/09
审批模块公共函数
    提供审批相关的公共功能，包括：
    1. 添加审批消息到数据库
    2. 添加已自动通过的审批记录
    3. 获取组织的自动审批配置
    4. 定义审批类型和状态的映射字典
"""
import json
import traceback

from project_services.approve_module.models import ApprovalTable
from project_services.public_module.pg_connection import DBSession
from project_services.public_module.public_tools import make_now_datetime
from project_services.system_config_module.os_logs import LogSprint
from project_services.users_module.models import OrgConfigTable

approve_type_dict = {
    "org_register": "组织注册申请",
    "service_approve": "服务注册申请",
    "subscribe": "订阅服务申请"
}

approve_status_dict = {
    "PENDING": "待审核",
    "APPROVED": "已同意",
    "REJECTED": "已拒绝"
}


def add_approve(user_id, org_id, req_type, params):
    """
    添加审批消息
    
    根据不同的申请类型创建对应的审批消息，并保存到数据库中
    
    Args:
        user_id: 提交审批的用户ID
        org_id: 组织ID
        req_type: 申请类型，可选值：org_register(组织注册), service_approve(服务注册), subscribe(订阅服务)
        params: 包含申请信息的字典
            - org_name: 组织名称（当req_type为org_register时）
            - service_name: 服务名称（当req_type为service_approve或subscribe时）
    
    Returns:
        bool: 添加成功返回True，失败返回False
    """
    session01 = DBSession()
    try:
        if req_type == "org_register":
            org_name = params.get("org_name", "")
            content = f"新组织\"{org_name}\"申请注册，请审核"
        elif req_type == "service_approve":
            service_name = params.get("service_name", "")
            content = f"\"{service_name}\"服务申请注册，请审核"
        elif req_type == "subscribe":
            service_name = params.get("service_name", "")
            content = f"用户申请订阅服务\"{service_name}\"，请审核"
        else:
            return False
        approve_info = ApprovalTable()
        approve_info.submitted_by = user_id
        approve_info.org_id = org_id
        approve_info.submitted_date = make_now_datetime()
        approve_info.status = "PENDING"
        approve_info.req_type = req_type
        approve_info.content = content
        approve_info.params = json.dumps(params)
        session01.add(approve_info)
        session01.commit()
        return True
    except Exception as e:
        LogSprint.error("\033[1;31m An error occurred in %s at line %d: %s\033[0m", __file__,
                        traceback.extract_stack()[-1].lineno, str(e), exc_info=True)
        return False
    finally:
        session01.close()


# 自动审批添加已通过的记录
def add_approved_record(user_id, org_id, req_type, params):
    """
    添加已自动通过的审批记录
    
    根据不同的申请类型创建已通过状态的审批记录，并保存到数据库中
    
    Args:
        user_id: 提交审批的用户ID
        org_id: 组织ID
        req_type: 申请类型，可选值：org_register(组织注册), service_approve(服务注册), subscribe(订阅服务)
        params: 包含申请信息的字典
            - org_name: 组织名称（当req_type为org_register时）
            - service_name: 服务名称（当req_type为service_approve或subscribe时）
    
    Returns:
        bool: 添加成功返回True，失败返回False
    """
    session01 = DBSession()
    try:
        if req_type == "org_register":
            org_name = params.get("org_name", "")
            content = f"新组织\"{org_name}\"申请注册，请审核"
        elif req_type == "service_approve":
            service_name = params.get("service_name", "")
            content = f"\"{service_name}\"服务申请注册，请审核"
        elif req_type == "subscribe":
            service_name = params.get("service_name", "")
            content = f"用户申请订阅服务\"{service_name}\"，请审核"
        else:
            return False
        approve_info = ApprovalTable()
        approve_info.submitted_by = user_id
        approve_info.org_id = org_id
        approve_info.submitted_date = make_now_datetime()
        approve_info.status = "APPROVED"
        approve_info.req_type = req_type
        approve_info.content = content
        approve_info.reviewed_by = "自动审批"
        approve_info.reviewed_date = make_now_datetime()
        approve_info.params = json.dumps(params)
        session01.add(approve_info)
        session01.commit()
        return True
    except Exception as e:
        LogSprint.error("\033[1;31m An error occurred in %s at line %d: %s\033[0m", __file__,
                        traceback.extract_stack()[-1].lineno, str(e), exc_info=True)
        return False
    finally:
        session01.close()


# service_register_auto: 服务注册自动审批
# service_subscribe_auto: 订阅服务自动审批
# org_register_auto: 组织注册自动审批
# 超管org_id传空
def get_org_auto_config(identity, org_id=""):
    """
    获取组织的自动审批配置
    
    根据身份标识和组织ID查询对应的自动审批配置
    
    Args:
        identity: 配置标识，可选值：service_register_auto(服务注册自动审批), service_subscribe_auto(订阅服务自动审批), org_register_auto(组织注册自动审批)
        org_id: 组织ID，超管可传空
    
    Returns:
        bool: 自动审批开启返回True，关闭返回False
    """
    session01 = DBSession()
    try:
        if not org_id:
            org_id = "admin"
        org_config = session01.query(OrgConfigTable).filter(OrgConfigTable.org_id == org_id).first()
        if org_config:
            config_info = json.loads(org_config.config)
            _auto = config_info.get(identity, False)
            auto = True if _auto == 1 else False
            return auto
        else:
            return False
    except Exception as e:
        LogSprint.error("\033[1;31m An error occurred in %s at line %d: %s\033[0m", __file__,
                        traceback.extract_stack()[-1].lineno, str(e), exc_info=True)
        return False
    finally:
        session01.close()

