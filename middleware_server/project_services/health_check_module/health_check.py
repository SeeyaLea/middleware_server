"""
author: Lidd
date: 2025/12/09
MCP服务健康检查
    遍历数据库中status为RUNNING的服务，向service_url发起ping请求，
    若status_code不等于200，则更新status为STOPPED，并向服务提供者和订阅用户发送告警消息
"""
import traceback
import requests
import json
from datetime import datetime

from project_services.mcp_module.models import McpServiceTable, UserServiceTable
from project_services.msg_module.models import MsgTable
from project_services.public_module.pg_connection import DBSession
from project_services.public_module.public_tools import make_now_datetime
from project_services.system_config_module.os_logs import LogSprint


def ping_service(service_url, credential_type, secret_encrypted, timeout=5):
    """
    向MCP服务发起ping请求
    
    Args:
        service_url: 服务地址
        credential_type: 凭证类型
        secret_encrypted: 凭证密文
        timeout: 请求超时时间（秒），默认5秒
    
    Returns:
        bool: 如果status_code为200返回True，否则返回False
    """
    try:
        # 构建Authorization header
        auth_header = f"{credential_type} {secret_encrypted}" if credential_type else secret_encrypted
        
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json, text/event-stream',
            'Authorization': auth_header,
        }
        
        params = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "ping",
        }
        
        response = requests.post(
            service_url,
            headers=headers,
            data=json.dumps(params),
            timeout=timeout
        )
        
        return response.status_code == 200
        
    except requests.exceptions.Timeout:
        LogSprint.warning(f"服务 {service_url} ping请求超时")
        return False
    except requests.exceptions.RequestException as e:
        LogSprint.warning(f"服务 {service_url} ping请求失败: {str(e)}")
        return False
    except Exception as e:
        LogSprint.error(f"服务 {service_url} ping请求发生异常: {str(e)}")
        return False


def send_service_alert(service_id: int, service_name:str, provider_id:int):
    """
    向服务提供者和订阅用户发送服务停止告警消息
    
    Args:
        service_id: 服务ID
        service_name: 服务名称
        provider_id: 服务提供者ID
    
    Returns:
        dict: 包含发送消息的统计信息
    """
    session = DBSession()
    sent_count = 0
    
    try:
        # 构建告警消息
        title = f"MCP服务健康检查告警"
        content = f"MCP服务 [{service_name}] 健康检查失败，服务状态已更新为“已停止”，请及时处理。"
        create_date = make_now_datetime()
        
        # 获取需要发送消息的用户列表
        user_ids = set()
        
        # 1. 添加服务提供者
        if provider_id:
            user_ids.add(provider_id)
        
        # 2. 获取所有已订阅该服务的用户（subscribe_status为APPROVED）
        subscribed_users = session.query(UserServiceTable).filter(
            UserServiceTable.service_id == service_id,
            UserServiceTable.subscribe_status == "APPROVED"
        ).all()
        
        for user in subscribed_users:
            if user.user_id:
                user_ids.add(user.user_id)
        
        # 发送消息给所有相关用户
        for user_id in user_ids:
            try:
                msg = MsgTable()
                msg.user_id = user_id
                msg.title = title
                msg.content = content
                msg.create_date = create_date
                msg.status = "unread"
                session.add(msg)
                sent_count += 1
            except Exception as e:
                LogSprint.error(
                    f"向用户 {user_id} 发送告警消息失败: {str(e)}",
                    exc_info=True
                )
        
        if sent_count > 0:
            session.commit()
            # LogSprint.info(
            #     f"服务 [ID: {service_id}, 名称: {service_name}] 告警消息已发送给 {sent_count} 个用户"
            # )
        
        return {
            "sent_count": sent_count,
            "provider_id": provider_id,
            "subscribed_users_count": len(subscribed_users),
            "success": True
        }
        
    except Exception as e:
        LogSprint.error(
            f"\033[1;31m 发送服务告警消息时发生错误: {str(e)} \033[0m",
            exc_info=True
        )
        session.rollback()
        return {
            "sent_count": sent_count,
            "success": False,
            "error": str(e)
        }
    finally:
        session.close()


def health_check_running_services():
    """
    遍历数据库中的RUNNING状态的MCP服务，进行健康检查
    如果ping请求返回的status_code不等于200，则更新status为STOPPED，
    并向服务提供者和订阅用户发送告警消息
    """
    session = DBSession()
    checked_count = 0
    stopped_count = 0
    
    try:
        # 只查询status为RUNNING的MCP服务
        services = session.query(McpServiceTable).filter(
            McpServiceTable.status == "RUNNING" 
        ).all()
        
        # LogSprint.info(f"开始健康检查，共找到 {len(services)} 个RUNNING状态的服务")
        
        for service in services:
            checked_count += 1
            service_id = service.service_id
            service_name = service.service_name
            service_url = service.service_url
            credential_type = service.credential_type or ""
            secret_encrypted = service.secret_encrypted or ""
            current_status = service.status
            
            # LogSprint.info(f"检查服务 [ID: {service_id}, 名称: {service_name}, URL: {service_url}]")
            
            # 执行ping请求
            is_healthy = ping_service(service_url, credential_type, secret_encrypted)
            
            if not is_healthy:
                # 如果ping失败，更新status为STOPPED
                if current_status != "STOPPED":
                    service.status = "STOPPED"
                    service.update_date = datetime.now()
                    session.commit()
                    stopped_count += 1
                    LogSprint.warning(
                        f"服务 [ID: {service_id}, 名称: {service_name}] 健康检查失败，"
                        f"状态已从 {current_status} 更新为 STOPPED"
                    )
                    # 发送告警消息给服务提供者和订阅用户
                    provider_id = service.provider_id
                    alert_result = send_service_alert(service_id, service_name, provider_id)
                    if alert_result.get("success"):
                        # LogSprint.info(
                        #     f"服务 [ID: {service_id}] 告警消息发送成功，"
                        #     f"共发送给 {alert_result.get('sent_count', 0)} 个用户"
                        # )
                        pass
                    else:
                        LogSprint.error(
                            f"服务 [ID: {service_id}] 告警消息发送失败: {alert_result.get('error', '未知错误')}"
                        )
                else:
                    # LogSprint.info(
                    #     f"服务 [ID: {service_id}, 名称: {service_name}] 健康检查失败，"
                    #     f"状态已为 STOPPED，无需更新"
                    # )
                    pass
            else:
                # LogSprint.info(
                #     f"服务 [ID: {service_id}, 名称: {service_name}] 健康检查通过"
                # )
                pass
        
        # LogSprint.info(
        #     f"健康检查完成: 共检查 {checked_count} 个服务，"
        #     f"其中 {stopped_count} 个服务状态被更新为 STOPPED"
        # )
        
        return {
            "checked_count": checked_count,
            "stopped_count": stopped_count,
            "success": True
        }
        
    except Exception as e:
        LogSprint.error(
            f"\033[1;31m 在 {__file__} 的第 {traceback.extract_stack()[-1].lineno} 行发生错误: {str(e)} \033[0m",
            exc_info=True
        )
        session.rollback()
        return {
            "checked_count": checked_count,
            "stopped_count": stopped_count,
            "success": False,
            "error": str(e)
        }
    finally:
        session.close()
