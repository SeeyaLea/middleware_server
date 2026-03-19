"""
author:jiaodc
date:2025/11/19
提供MCP服务的添加、删除、更新、查询、订阅、审核等完整生命周期管理功能，
    包括服务状态控制、标签管理、用户订阅管理及相关辅助操作。
"""

from datetime import datetime
import traceback
import json
import os
import random
import string
from typing import Dict
from pydantic import ValidationError
import requests
from sqlalchemy import or_, and_

from project_services.services.apikey_service import _generate_pv_api_key
from project_services.services.approve_service import (
    get_org_auto_config,
    add_approved_record,
    add_approve,
    process_service_register_approval,
)
from project_services.services.mcp_ping import (
    ping_mcp_service,
    ping_mcp_ser,
    get_mcp_tools,
)
from project_services.models.service import (
    ServiceTable,
    McpToolsTable,
    UserServiceTable,
)
from project_services.models.tag import (
    ServiceDomainTagMapping,
    DomainTag,
    TagGroup
)
from project_services.models.user import OrganizationsTable
from project_services.schema.user_service_view import t_user_service_view
from project_services.schema import service as service_schema
from project_services.services.msg_service import send_approve_msg, send_request_msg
from project_services.database.pg_connection import DBSession
from project_services.utils.public_tools import (
    RE_FAILED,
    result_json,
    RE_SUCCESS,
)
from project_services.database.redis_connection import redis_connection_method
from project_services.services.os_logs import LogSprint, generate_logs
from project_services.services.user_service import token_auth, add_hide_user
from project_services.services.unpuzzle_service import (
    send_unpuzzle_register_request,
    send_unpuzzle_unregister_request,
)
from project_services.config import (
    PUZZLEVISION_DEPLOY_BASE_URL,
    PUZZLEOMNI_DEPLOY_BASE_URL,
    DEPLOY_UNREGISTER_URL,
)
from project_services.services.llm import test_openai_connectivity_sync


class ServiceView:
    """
    服务管理视图类

    提供服务的添加、删除、更新、查询、订阅、审核等完整生命周期管理功能，
    包括服务状态控制、标签管理、用户订阅管理及相关辅助操作。
    """

    def __init__(self):
        """
        初始化Service_View实例

        创建数据库会话和Redis连接，用于服务管理的数据持久化和缓存操作
        """
        self._con = redis_connection_method()
        self.session01 = DBSession()

    def _validate_body(self, body, model_cls):
        try:
            return model_cls(**body), None
        except ValidationError as validation_error:
            LogSprint.error("参数验证失败: %s", validation_error.errors())
            return None, validation_error.errors()

    def _get_service_tags(self, service_id):
        """通过 ServiceDomainTagMapping + DomainTag 获取单个服务的标签"""
        return self._get_service_tags_batch([service_id]).get(service_id, [])

    def _get_service_tags_batch(self, service_ids):
        """批量获取多个服务的标签，返回 {service_id: [{"tag_id": ..., ""tag_key": ..., "tag_value": ...}, ...]}"""
        if not service_ids:
            return {}
        try:
            rows = (
                self.session01.query(
                    ServiceDomainTagMapping.service_id,
                    DomainTag.id,
                    DomainTag.tag_key,
                    DomainTag.tag_value,
                )
                .join(DomainTag, ServiceDomainTagMapping.domain_tag_id == DomainTag.id)
                .filter(ServiceDomainTagMapping.service_id.in_(service_ids))
                .all()
            )
            result = {}
            for sid, tag_id, key, value in rows:
                result.setdefault(sid, []).append({"tag_id":tag_id, "tag_key": key, "tag_value": value})
            return result
        except Exception:
            return {}

    def _get_user_names_batch(self, user_ids):
        """批量获取用户名，返回 {user_id: user_name}"""
        if not user_ids:
            return {}
        try:
            from project_services.models.user import UsersTable

            unique_ids = [uid for uid in set(user_ids) if uid and uid != "auto"]
            rows = (
                self.session01.query(UsersTable.user_id, UsersTable.user_name)
                .filter(
                    UsersTable.user_id.in_(unique_ids),
                    UsersTable.status != "deleted",
                )
                .all()
            )
            result = {r.user_id: r.user_name for r in rows}
            result["auto"] = "自动审核"
            return result
        except Exception:
            return {"auto": "自动审核"}

    def _save_service_tags(self, service_id, domain_tag_ids):
        """保存服务标签映射（先删后增）"""
        self.session01.query(ServiceDomainTagMapping).filter(
            ServiceDomainTagMapping.service_id == service_id,
        ).delete()
        for tag_id in domain_tag_ids:
            self.session01.add(
                ServiceDomainTagMapping(service_id=service_id, domain_tag_id=tag_id)
            )

    def add_service(self, request: service_schema.AddServiceRequest):
        """添加服务"""
        # 用于记录 commit 之后需要执行的副作用操作（消息发送、线程启动等）
        post_commit_actions = []
        try:
            org_id = request.res_data.org_id
            user_id = request.res_data.user_id

            # 非草稿状态需要验证服务可用性
            if request.status != "DRAFT":
                if request.service_type == "llm":
                    # VLM/LLM 服务：测试 OpenAI 兼容接口连通性
                    success, message, _ = test_openai_connectivity_sync(
                        request.service_url,
                        request.secret_encrypted,
                        request.service_name,
                    )
                    if not success:
                        return result_json(RE_FAILED, message)
                else:
                    ping_result = ping_mcp_ser(
                        request.secret_encrypted,
                        request.credential_type,
                        request.service_url,
                    )
                    if not ping_result:
                        return result_json(RE_FAILED, "服务无法访问,提交无效")

            # 创建服务记录
            service_info = ServiceTable(
                **request.model_dump(),
            )
            self.session01.add(service_info)
            self.session01.flush()  # 获取service_id但不提交事务

            # 保存服务标签映射
            if request.service_tag:
                self._save_service_tags(service_info.service_id, request.service_tag)

            if request.status != "DRAFT":
                process_service_register_approval(
                    user_id, org_id, service_info, post_commit_actions
                )

            # 提交事务
            self.session01.commit()

            # 事务提交成功后，执行 消息发送、获取mcp工具
            for action in post_commit_actions:
                try:
                    action()
                except Exception as e:
                    LogSprint.error("commit 后副作用执行失败: %s", str(e))

            return result_json(RE_SUCCESS, "添加服务成功")

        except ValidationError as validation_error:
            self.session01.rollback()
            LogSprint.error("参数验证失败: %s", validation_error.errors())
            return result_json(RE_FAILED, "参数验证失败", validation_error.errors())
        except Exception as e:
            self.session01.rollback()
            LogSprint.error(
                "在 %s 的第 %d 行发生错误: %s",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "添加服务失败")
        finally:
            self.session01.close()

    # 删除服务
    def delete_service(self, body):
        """
        删除服务（级联删除）

        删除服务时会级联删除：
        1. 服务下的所有工具（McpToolsTable）
        2. 用户的订阅记录（UserServiceTable）
        3. UnPuzzle MCP服务需要先注销

        Args:
            body (dict): 包含删除信息的字典，必须包含以下字段：
                - res_data: 包含组织信息和用户ID的数据结构
                    - org_info: 组织相关信息
                        - org_id (str): 组织ID
                    - user_id (str): 用户ID（即服务提供者）
                - service_id (str): 要删除的服务ID
                - current_role (str): 当前用户角色，用于权限控制

        Returns:
            dict: 标准响应结果，包含操作是否成功的标志及提示信息
        """
        try:
            request, error = self._validate_body(
                body, service_schema.DeleteServiceRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            user_id = request.res_data.user_id
            if user_id == "01khadjtm97q9c3dbpf7hd135f":
                base_url = PUZZLEOMNI_DEPLOY_BASE_URL
            else:
                base_url = PUZZLEVISION_DEPLOY_BASE_URL

            current_role = request.current_role
            service_id = request.service_id

            # 查询要删除的服务，根据角色权限过滤
            service_query = self.session01.query(ServiceTable).filter(
                ServiceTable.service_id == service_id,
            )

            if current_role == "admin":
                pass  # 管理员可以删除任何服务
            elif current_role == "org_admin":
                service_query = service_query.filter(
                    ServiceTable.org_id == request.res_data.org_id
                )
            elif current_role == "service_provider":
                service_query = service_query.filter(
                    ServiceTable.provider_id == user_id
                )
            else:
                return result_json(RE_FAILED, "用户权限不足")

            services_to_delete = service_query.all()

            if not services_to_delete:
                return result_json(RE_FAILED, "服务不存在或无权限删除")

            # 第一步：对 unpuzzle_mcp 类型的服务发送注销请求
            failed_services = []
            for service in services_to_delete:
                if service.service_type == "mcp" and service.is_internal:
                    success, response_data = send_unpuzzle_unregister_request(
                        deploy_url=base_url + DEPLOY_UNREGISTER_URL,
                        service_id=service.service_id
                    )
                    if not success:
                        LogSprint.error(
                            "服务 %s (ID: %s) 注销请求失败: %s",
                            service.service_name,
                            service.service_id,
                            response_data,
                        )
                        failed_services.append(
                            {
                                "service_id": service.service_id,
                                "service_name": service.service_name,
                                "error": response_data,
                            }
                        )

                    if user_id == "01khadjtm97q9c3dbpf7hd135f":
                        # 向 Puzzle omni 删除模型
                        try:
                            model_id = getattr(service.extra_info, "model_id", None)
                            if not model_id:
                                raise Exception("model id is not found.")
                            delete_model_url = f"http://10.201.0.12:15021/models/deleteModel/{model_id}"
                            resp = requests.delete(delete_model_url, timeout=10)
                            if resp.status_code != 200:
                                LogSprint.error(
                                    "服务 %s (ID: %s) 删除模型请求失败, model_id: %s, 状态码: %s, 响应: %s",
                                    service.service_name,
                                    service.service_id,
                                    model_id,
                                    resp.status_code,
                                    resp.text,
                                )
                        except Exception as del_e:
                            LogSprint.error(
                                "服务 %s (ID: %s) 删除模型请求异常, model_id: %s, 错误: %s",
                                service.service_name,
                                service.service_id,
                                model_id,
                                str(del_e),
                            )


            if failed_services:
                return result_json(
                    RE_FAILED, "UnPuzzle 服务注销失败，无法删除服务", failed_services
                )

            # 第二步：级联删除关联数据
            deleted_stats = {
                "services": 0,
                "tools": 0,
                "subscriptions": 0
            }

            for service in services_to_delete:
                # 删除服务下的所有工具
                tools_deleted = self.session01.query(McpToolsTable).filter(
                    McpToolsTable.service_id == service.service_id
                ).delete(synchronize_session=False)
                deleted_stats["tools"] += tools_deleted

                # 删除用户的订阅记录
                subscriptions_deleted = self.session01.query(UserServiceTable).filter(
                    UserServiceTable.service_id == service.service_id
                ).delete(synchronize_session=False)
                deleted_stats["subscriptions"] += subscriptions_deleted

                LogSprint.info(
                    "服务 %s (ID: %s) 级联删除: %d 个工具, %d 条订阅记录",
                    service.service_name,
                    service.service_id,
                    tools_deleted,
                    subscriptions_deleted
                )

            # 第三步：删除服务本身
            service_query.delete(synchronize_session=False)
            deleted_stats["services"] = len(services_to_delete)

            # 提交事务
            self.session01.commit()

            LogSprint.info(
                "删除服务成功，统计: %d 个服务, %d 个工具, %d 条订阅记录",
                deleted_stats["services"],
                deleted_stats["tools"],
                deleted_stats["subscriptions"]
            )

            return result_json(
                RE_SUCCESS,
                "删除服务成功"
            )

        except Exception as e:
            self.session01.rollback()
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, f"删除服务失败: {str(e)}")
        finally:
            self.session01.close()

    def update_service(self, body):  # 修改服务
        """
        更新服务信息

        Args:
            body (dict): 包含更新信息的字典，必须包含以下字段：
                - service_id (str): 要更新的服务ID
                - service_name (str): 服务名称
                - description (str): 服务描述
                - service_url (str): 服务访问地址
                - logo_img (str): 服务Logo图片路径或标识
                - visibility (str): 可见性设置
                - version (str): 服务版本号
                - credential_type (str, optional): 访问凭证类型
                - secret_encrypted (str, optional): 加密后的访问凭证
                - service_tag (list, optional): 服务标签

        Returns:
            dict: 标准响应结果，包含操作是否成功的标志及提示信息
        """

        try:
            request, error = self._validate_body(
                body, service_schema.UpdateServiceRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            result = (
                self.session01.query(ServiceTable)
                .filter(ServiceTable.service_id == request.service_id)
                .first()
            )
            if not result:
                return result_json(RE_FAILED, "组织内不存在该MCP服务")

            updatable = {
                "service_name": request.service_name,
                "description": request.description,
                "service_type": request.service_type,
                "service_subtype": request.service_subtype,
                "is_internal": request.is_internal,
                "service_url": request.service_url,
                "logo_img": request.logo_img,
                "visibility": request.visibility,
                "version": request.version,
                "change_log": request.change_log,
            }
            for attr, value in updatable.items():
                if value is not None:
                    setattr(result, attr, value)

            if request.credential_type and request.secret_encrypted:
                result.credential_type = request.credential_type
                result.secret_encrypted = request.secret_encrypted

            if request.service_tag is not None:
                self._save_service_tags(request.service_id, request.service_tag)

            result.update_date = datetime.strftime(
                datetime.now(), "%Y-%m-%d %H:%M:%S"
            )
            self.session01.commit()
            get_mcp_tools({"service_id": request.service_id})
            return result_json(RE_SUCCESS, "更新服务成功")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "更新服务失败")
        finally:
            self.session01.close()

    def get_service_detail(self, body):
        """
        获取服务的详细信息

        Args:
            body (dict): 包含查询信息的字典，必须包含以下字段：
                - res_data: 包含用户信息的数据结构
                    - user_id (str): 用户ID
                - service_id (str): 服务ID

        Returns:
            dict: 包含服务详细信息的响应结果，包括服务基本信息、订阅状态、工具数量等
        """
        try:
            request, error = self._validate_body(
                body, service_schema.GetServiceDetailRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            user_id = request.res_data.user_id
            result = (
                self.session01.query(ServiceTable)
                .filter(ServiceTable.service_id == request.service_id)
                .first()
            )
            if result:
                _info = (
                    self.session01.query(UserServiceTable)
                    .filter(
                        UserServiceTable.service_id == request.service_id,
                        UserServiceTable.subscribe_status.in_(["PENDING", "APPROVED"]),
                        UserServiceTable.user_id == user_id,
                    )
                    .first()
                )
                if _info:
                    status = _info.subscribe_status
                else:
                    if result.status in ["DRAFT", "MAINTENANCE", "STOPPED"]:
                        status = result.status
                    else:
                        status = "NOT_SUBSCRIBE"
                tools_num = (
                    self.session01.query(McpToolsTable)
                    .filter(McpToolsTable.service_id == request.service_id)
                    .count()
                )

                # 获取组织名称
                org_name = self._get_org_name(result.org_id)
                _detail_tags = self._get_service_tags(result.service_id)
                ser_dict = {
                    "service_id": result.service_id,
                    "logo_img": result.logo_img,
                    "service_name": result.service_name,
                    "service_type": result.service_type,
                    "service_subtype": result.service_subtype,
                    "subscribed_num": result.subscribed_num,  # 下载次数,订阅次数
                    "version": result.version,
                    "tools_num": tools_num,
                    "update_date": datetime.strftime(
                        result.update_date, "%Y-%m-%d %H:%M:%S"
                    ),
                    "description": result.description,
                    "service_url": result.service_url,
                    # "service_tag": self.get_service_tag_name(_detail_tags),
                    "service_tag": _detail_tags,
                    "visibility": result.visibility,
                    "status": status,
                    "org_name": org_name,
                    "change_log": result.change_log,  # 更新日志
                    "provider_name": self.get_user_name(
                        result.provider_id
                    ),  # 服务提供者id
                    "approve_by": self.get_user_name(result.approve_by),  # 审核人
                }
                return result_json(RE_SUCCESS, "查询服务成功", ser_dict)
            return result_json(RE_FAILED, "组织内不存在该MCP服务")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "查询服务失败")
        finally:
            self.session01.close()

    def _build_service_dict(self, ser, subscribe_map=None):
        """构建服务字典"""
        if subscribe_map and ser.service_id in subscribe_map:
            sub_entries = subscribe_map[ser.service_id]
            # 优先取 user 的订阅状态展示，无 user 则取 hide_user
            user_entry = next((e for e in sub_entries if e["subs_from"] == "user"), None)
            primary = user_entry or sub_entries[0]
            sub_status = primary["status"].lower()
            subs_from = [e["subs_from"] for e in sub_entries]
        else:
            sub_status = "not_subscribed"
            subs_from = []

        # 获取服务标签
        service_tags = self._get_service_tags(ser.service_id)
        try:
            ser_tag_name = self.get_service_tag_name(service_tags)
        except:
            ser_tag_name = []
        result = {
            "service_id": ser.service_id,
            "logo_img": ser.logo_img,
            "service_name": ser.service_name,
            "service_type": ser.service_type,
            "service_subtype": ser.service_subtype,
            "service_desc": ser.description,
            "service_tag": ser_tag_name,
            "version": ser.version,
            "sub_status": sub_status,
            "subs_from": subs_from,
            "subscribed_num": ser.subscribed_num,
            "create_date": datetime.strftime(ser.create_date, "%Y-%m-%d %H:%M:%S"),
        }
        # 根据 org_id 查询 org_name
        org_id = ser.org_id
        org_query_result = (
            self.session01.query(OrganizationsTable)
            .filter(
                OrganizationsTable.org_id == org_id
            )
            .first()
        )
        result["org_name"] = org_query_result.org_name if org_query_result else None
        return result

    def _get_user_subscribe_map(self, user_id=None, hide_user_id=None):
        """
        获取用户的服务订阅状态映射
        返回 {service_id: [{"status": subscribe_status, "subs_from": "user" | "hide_user"}, ...]}
        同一 service_id 若 user 和 hide_user 均有订阅，两条记录均保留
        """
        if hide_user_id == user_id:
            user_id = None

        subscribe_map = {}
        LogSprint.info(f"_get_user_subscribe_map\nuser_id: {user_id}\nhide_user_id:{hide_user_id}")

        if hide_user_id:
            hide_sub_list = (
                self.session01.query(UserServiceTable)
                .filter(
                    UserServiceTable.user_id == hide_user_id,
                    UserServiceTable.subscribe_status != "CANCELLED",
                )
                .all()
            )

            for ser in hide_sub_list:
                LogSprint.info(f"hide user subcs: {ser.service_id}")
                subscribe_map.setdefault(ser.service_id, []).append({
                    "status": ser.subscribe_status,
                    "subs_from": "hide_user",
                })

        if user_id:
            user_sub_list = (
                self.session01.query(UserServiceTable)
                .filter(
                    UserServiceTable.user_id == user_id,
                    UserServiceTable.subscribe_status != "CANCELLED",
                )
                .all()
            )
            for ser in user_sub_list:
                LogSprint.info(f"user subcs: {ser.service_id}")
                subscribe_map.setdefault(ser.service_id, []).append({
                    "status": ser.subscribe_status,
                    "subs_from": "user",
                })

        return subscribe_map

    def service_market_list(self, body: dict):  # 服务市场列表
        """
        获取服务市场列表，根据查询条件筛选服务

        基础查询 (名称模糊匹配 + RUNNING状态)
                │
                ▼
        按 service_type 筛选 (mcp / llm / all)
                │
                ▼
        按 deploy_type 筛选 (public / local / all，对应 is_internal)
                │
                ▼
        按 visibility 筛选 (public / org / all)
                │
                ▼
        按订阅状态筛选 (all / not_subscribed)
                │
                ▼
            分页返回结果
        """
        try:
            request, error = self._validate_body(
                body, service_schema.ServiceMarketListRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            page = request.page
            page_size = request.page_size
            indexs = request.indexs
            current_role = indexs.role

            # 基础查询：服务名称模糊搜索 + 运行中的服务
            result = self.session01.query(ServiceTable).filter(
                ServiceTable.service_name.like("%" + indexs.search + "%"),
                ServiceTable.status == "RUNNING",
            )

            # 按服务类型筛选
            if indexs.service_type != "all":
                result = result.filter(
                    ServiceTable.service_type == indexs.service_type
                )

            # 按部署方式筛选：public → 非内部(is_internal=False)，local → 内部(is_internal=True)
            if indexs.deploy_type == "public":
                result = result.filter(
                    or_(ServiceTable.is_internal == False, ServiceTable.is_internal.is_(None))
                )
            elif indexs.deploy_type == "local":
                result = result.filter(ServiceTable.is_internal == True)

            # 按服务子类型筛选
            if indexs.service_subtype and indexs.service_subtype != "all":
                result = result.filter(
                    ServiceTable.service_subtype == indexs.service_subtype
                )

            if current_role == "admin":
                result = result.filter(ServiceTable.visibility == "PUBLIC")
                file_count = result.count()
                services = result.offset((page - 1) * page_size).limit(page_size).all()
                ser_list = [self._build_service_dict(ser) for ser in services]
            elif current_role in ("org_admin", "user", "service_provider"):
                user_id = request.res_data["user_id"]
                hide_user_id = request.res_data.get("hide_user_id", "")
                visibility = indexs.visibility.upper()
                subs_status = indexs.subs_status

                # 按可见范围筛选
                if visibility != "ALL":
                    result = result.filter(ServiceTable.visibility == visibility)

                # 按订阅状态筛选
                subscribe_map = self._get_user_subscribe_map(user_id, hide_user_id)
                if subs_status == "not_subscribed":
                    result = result.filter(
                        ~ServiceTable.service_id.in_(subscribe_map.keys())
                    )

                file_count = result.count()
                services = result.offset((page - 1) * page_size).limit(page_size).all()
                ser_list = [
                    self._build_service_dict(ser, subscribe_map) for ser in services
                ]
            else:
                return result_json(RE_FAILED, "用户权限不足")

            data = {
                "page": page,
                "page_size": page_size,
                "total": file_count,
                "records": ser_list,
            }
            return result_json(RE_SUCCESS, "查询MCP服务列表成功", data)

        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "查询MCP服务列表失败")
        finally:
            self.session01.close()

    def get_service_list(self, body):
        """
        获取服务列表
        Args:
            body (dict): 包含查询条件的字典，包含以下字段：
                - page (int, optional): 页码，默认为1
                - page_size (int, optional): 每页条数，默认为20
                - indexs: 包含查询参数的字典
                    - role (str): 当前用户角色
                    - search (str, optional): 服务名称搜索关键词
                    - visibility (list, optional): 可见性筛选条件
                    - status (list, optional): 服务状态筛选条件

        Returns:
            dict: 包含服务列表、总条数、页码等信息的分页响应结果
        """
        try:
            request, error = self._validate_body(
                body, service_schema.GetServiceListRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")
            page = request.page
            page_size = request.page_size
            current_role = request.indexs.role
            service_type = request.indexs.service_type
            service_name = request.indexs.search
            visibility = request.indexs.visibility
            status = request.indexs.status

            result = self.session01.query(ServiceTable).filter(
                ServiceTable.service_type == service_type,
                ServiceTable.service_name.like("%" + service_name + "%")
            )
            if visibility and visibility != "all":
                result = result.filter(ServiceTable.visibility.in_(visibility))
            if status and status != "all":
                result = result.filter(ServiceTable.status.in_(status))
            if current_role == "admin":
                file_count = result.count()
            elif current_role == "org_admin":
                org_id = request.res_data.org_id
                result = result.filter(ServiceTable.org_id == org_id)
                file_count = result.count()
            elif current_role == "service_provider":
                user_id = request.res_data.user_id
                result = result.filter(ServiceTable.provider_id == user_id)
                file_count = result.count()
            else:
                return result_json(RE_FAILED, "用户权限不足")
            result = result.offset((page - 1) * page_size).limit(page_size).all()
            tags_map = self._get_service_tags_batch([s.service_id for s in result])
            user_ids = []
            for s in result:
                user_ids.extend([s.provider_id, s.approve_by])
            names_map = self._get_user_names_batch(user_ids)
            ser_list = []
            for ser in result:
                if (
                    ser.status == "PENDING"
                    or ser.status == "REJECTED"
                    or ser.status == "DRAFT"
                ):
                    approve_date = ""
                else:
                    approve_date = (
                        datetime.strftime(ser.approve_date, "%Y-%m-%d %H:%M:%S")
                        if ser.approve_date
                        else ""
                    )
                service_tags = tags_map.get(ser.service_id, [])

                ser_list.append(
                    {
                        "service_id": ser.service_id,
                        "service_name": ser.service_name,
                        "service_type": ser.service_type,
                        "deploy_type": "LOCAL" if ser.is_internal else "PUBLIC",
                        "description": ser.description,
                        # "service_url": ser.service_url,
                        # "service_tag": service_tags,
                        # "ser_tag_name": self.get_service_tag_name(service_tags),
                        # "logo_img": ser.logo_img,
                        "visibility": ser.visibility,
                        "status": ser.status,
                        "model_status": ser.model_status,
                        "version": ser.version,
                        "provider_name": names_map.get(ser.provider_id, "--"),
                        "approve_by": names_map.get(ser.approve_by, "--"),
                        "create_date": datetime.strftime(
                            ser.create_date, "%Y-%m-%d %H:%M:%S"
                        ),
                        "approve_date": approve_date,
                    }
                )
            data = {
                "page": page,
                "page_size": page_size,
                "total": file_count,
                "records": ser_list,
            }
            # print(data)
            return result_json(RE_SUCCESS, "查询服务列表成功", data)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "查询服务列表失败")

    def my_subscribe_service_list(self, body):  # 我的订阅服务列表
        """
        获取当前用户订阅的服务列表

        Args:
            body (dict): 包含查询条件的字典，包含以下字段：
                - page (int, optional): 页码，默认为1
                - page_size (int, optional): 每页条数，默认为10
                - get_tools (bool, optional): 是否返回服务的工具列表，默认为False
                - indexs: 包含查询参数的字典
                    - search (str, optional): 服务名称搜索关键词
                    - status (str, optional): 订阅状态筛选，可选值为 "all"、"pending"、"approved"、"rejected"、"stopped"
                    - service_type (str, optional): 服务类型筛选，可选值为 "all"、"mcp"、"llm"
                    - service_subtype (str, optional): 服务子类型筛选，如 cls/seg/reg/general/vlm/llm，"all" 表示全部

        Returns:
            dict: 包含订阅服务列表、总条数、页码等信息的分页响应结果；当 get_tools 为 True 时，每条记录额外包含 tool_list 字段
        """
        try:
            request, error = self._validate_body(
                body, service_schema.MySubscribeListRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            page = request.page
            page_size = request.page_size
            get_tools = request.get_tools
            indexs = request.indexs
            service_name = indexs.search
            _status = indexs.status
            service_type = indexs.service_type
            service_subtype = indexs.service_subtype
            user_id = request.res_data.user_id

            query = self.session01.query(t_user_service_view).filter(
                t_user_service_view.columns["user_id"] == user_id,
                t_user_service_view.columns["service_name"].like(
                    "%" + service_name + "%"
                ),
                t_user_service_view.columns["subscribe_status"] != "CANCELLED",
            )

            if service_type and service_type != "all":
                query = query.filter(
                    t_user_service_view.columns["service_type"] == service_type
                )

            if service_subtype and service_subtype != "all":
                query = query.filter(
                    t_user_service_view.columns["service_subtype"] == service_subtype
                )

            status_map = {
                "pending": ("subscribe_status", "PENDING"),
                "approved": ("subscribe_status", "APPROVED"),
                "rejected": ("subscribe_status", "REJECTED"),
                "stopped": ("status", "STOPPED"),
            }
            if _status != "all" and _status in status_map:
                col_name, col_val = status_map[_status]
                query = query.filter(
                    t_user_service_view.columns[col_name] == col_val
                )

            file_count = query.count()
            subscribe_list = (
                query.order_by(t_user_service_view.c.subscribed_num.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
                .all()
            )
            tags_map = self._get_service_tags_batch(
                [ser.service_id for ser in subscribe_list]
            )

            tool_map = {}
            if get_tools:
                service_ids = [ser.service_id for ser in subscribe_list]
                if service_ids:
                    tools = (
                        self.session01.query(McpToolsTable)
                        .filter(McpToolsTable.service_id.in_(service_ids))
                        .all()
                    )
                    for item in tools:
                        tool_map.setdefault(item.service_id, []).append(
                            {
                                "tool_id": item.tool_id,
                                "tool_name": item.tool_name,
                                "tool_desc": item.tool_desc,
                                "input_schema": json.loads(item.input_schema) if item.input_schema else {},
                                "output_schema": json.loads(item.output_schema) if item.output_schema else {},
                            }
                        )

            ser_list = []
            for ser in subscribe_list:
                if _status == "stopped":
                    status = ser.status
                else:
                    status = ser.subscribe_status
                _ser_tags = tags_map.get(ser.service_id, [])
                item = {
                    "service_id": ser.service_id,
                    "service_name": ser.service_name,
                    "description": ser.description,
                    "service_tag": self.get_service_tag_name(_ser_tags),
                    "org_name": ser.org_name,
                    "subscribed_num": ser.subscribed_num,
                    "logo_img": ser.logo_img,
                    "status": status,
                    "version": ser.version,
                    "subscribe_date": datetime.strftime(
                        ser.subscribe_date, "%Y-%m-%d %H:%M:%S"
                    ),
                }
                if get_tools:
                    item["tool_list"] = tool_map.get(ser.service_id, [])
                ser_list.append(item)
            data = {
                "page": page,
                "page_size": page_size,
                "total": file_count,
                "records": ser_list,
            }
            return result_json(RE_SUCCESS, "获取订阅列表成功", data)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "获取订阅列表失败")
        finally:
            self.session01.close()

    def public_service_list(self, body):  # 服务市场列表  需改进
        """
        获取公开服务列表，根据查询条件筛选服务

        Args:
            body (dict): 包含查询条件的字典，包含以下字段：
                - page (int, optional): 页码，默认为1
                - page_size (int, optional): 每页条数，默认为20
                - indexs: 包含查询参数的字典
                    - search (str, optional): 服务名称搜索关键词
                    - role (str): 当前角色，可选值为"admin"、"org_admin"、"user"、"service_provider"
                    - status (str, optional): 服务状态筛选条件，可选值为"RUNNING"、"MAINTENANCE"、"STOPPED"、"all"

        Returns:
            dict: 包含服务列表、总条数、页码等信息的分页响应结果
        """
        try:
            request, error = self._validate_body(
                body, service_schema.PublicServiceListRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            page = request.page
            page_size = request.page_size
            indexs = request.indexs
            service_name = indexs.search
            current_role = indexs.role
            _status = indexs.status  # my_org, other_org, all, not_subscribed未订阅

            result = self.session01.query(ServiceTable).filter(
                ServiceTable.service_name.like("%" + service_name + "%"),
                ServiceTable.status == "RUNNING",
            )
            ser_list = []
            if current_role == "admin":
                file_count = result.count()
                result = (
                    result.filter(ServiceTable.visibility == "PUBLIC")
                    .offset((page - 1) * page_size)
                    .limit(page_size)
                    .all()
                )
                tags_map = self._get_service_tags_batch(
                    [s.service_id for s in result]
                )
                for ser in result:
                    _ser_tags = tags_map.get(ser.service_id, [])
                    ser_list.append(
                        {
                            "service_id": ser.service_id,
                            "logo_img": ser.logo_img,
                            "service_name": ser.service_name,
                            "status": ser.status,
                            "description": ser.description,
                            "service_tag": _ser_tags,
                            "ser_tag_name": self.get_service_tag_name(_ser_tags),
                            "service_url": ser.service_url,
                            "subscribed_num": ser.subscribed_num,
                            "create_date": datetime.strftime(
                                ser.create_date, "%Y-%m-%d %H:%M:%S"
                            ),
                        }
                    )
                data = {
                    "page": page,
                    "page_size": page_size,
                    "total": file_count,
                    "records": ser_list,
                }
                return result_json(RE_SUCCESS, "查询MCP服务列表成功", data)
            elif (
                current_role == "org_admin"
                or current_role == "user"
                or current_role == "service_provider"
            ):
                org_name = request.res_data.org_info.org_name
                # 获取已订阅的MCP服务列表
                sub_list = (
                    self.session01.query(UserServiceTable)
                    .filter(
                        UserServiceTable.user_id == request.res_data.user_id,
                        UserServiceTable.subscribe_status == "APPROVED",
                    )
                    .all()
                )
                ser_ids = [ser.service_id for ser in sub_list]
                org_id = request.res_data.org_info.org_id
                if _status == "all":
                    # result = result.filter(ServiceTable.visibility == "PUBLIC")
                    result = result.filter(
                        or_(
                            ServiceTable.org_id == org_id,
                            and_(
                                ServiceTable.org_id != org_id,
                                ServiceTable.visibility == "PUBLIC",
                            ),
                        )
                    )
                    file_count = result.count()
                    # print(123, file_count)
                elif _status == "my_org":
                    result = result.filter(ServiceTable.org_id == org_id)
                    file_count = result.count()
                elif _status == "other_org":
                    result = result.filter(
                        ServiceTable.org_id != org_id,
                        ServiceTable.visibility == "PUBLIC",
                    )
                    file_count = result.count()
                elif _status == "not_subscribed":
                    result = result.filter(
                        or_(
                            ServiceTable.org_id == org_id,
                            and_(
                                ServiceTable.org_id != org_id,
                                ServiceTable.visibility == "PUBLIC",
                            ),
                        )
                    ).filter(ServiceTable.service_id not in ser_ids)
                    file_count = result.count()
                else:
                    return result_json(RE_FAILED, "用户权限不足")
                result = result.offset((page - 1) * page_size).limit(page_size).all()
                tags_map = self._get_service_tags_batch(
                    [s.service_id for s in result]
                )
                for ser in result:
                    if ser.service_id in ser_ids:
                        status = "APPROVED"
                    else:
                        status = ser.status
                    service_tags = tags_map.get(ser.service_id, [])
                    ser_list.append(
                        {
                            "service_id": ser.service_id,
                            "logo_img": ser.logo_img,
                            "service_name": ser.service_name,
                            "status": status,
                            "org_name": org_name,
                            "description": ser.description,
                            "service_tag": service_tags,
                            "ser_tag_name": self.get_service_tag_name(service_tags),
                            "service_url": ser.service_url,
                            "subscribed_num": ser.subscribed_num,
                            "create_date": datetime.strftime(
                                ser.create_date, "%Y-%m-%d %H:%M:%S"
                            ),
                        }
                    )
                data = {
                    "page": page,
                    "page_size": page_size,
                    "total": file_count,
                    "records": ser_list,
                }
                return result_json(RE_SUCCESS, "查询MCP服务列表成功", data)
            else:
                return result_json(RE_FAILED, "用户权限不足")

        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "查询MCP服务列表失败")
        finally:
            self.session01.close()

    def start_or_stop_service(self, body):  # 启动或停止MCP服务
        """
        启动或停止指定的MCP服务

        Args:
            body (dict): 包含服务ID和状态的字典，包含以下字段：
                - service_id (str): 服务ID
                - status (str): 服务状态，可选值为"RUNNING"、"STOPPED"、"MAINTENANCE"

        Returns:
            dict: 包含操作结果的响应结果
        """
        try:
            request, error = self._validate_body(
                body, service_schema.StartOrStopServiceRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            service_id = request.service_id
            status = request.status  # RUNNING(运行中), STOPPED(已停止)
            if status not in ["RUNNING", "STOPPED", "MAINTENANCE"]:
                return result_json(RE_FAILED, "服务状态错误")
            result = (
                self.session01.query(ServiceTable)
                .filter(ServiceTable.service_id == service_id)
                .first()
            )
            if status == result.status:
                if status == "STOPPED":
                    return result_json(RE_SUCCESS, "服务状态已停止")
                if status == "MAINTENANCE":
                    return result_json(RE_SUCCESS, "服务状态已在维护中")
                return result_json(RE_SUCCESS, "服务状态已运行")

            result.status = status
            result.update_date = datetime.strftime(datetime.now(), "%Y-%m-%d %H:%M:%S")
            result.disable_by = request.res_data.user_id
            self.session01.commit()
            if status == "MAINTENANCE":
                return result_json(RE_SUCCESS, "服务状态已维护中")
            if status == "RUNNING":
                return result_json(RE_SUCCESS, "服务状态已运行")
            if status == "STOPPED":
                return result_json(RE_SUCCESS, "服务状态已停止")
            # if status == "REJECTED":
            #     return result_json(RE_SUCCESS, "服务状态已拒绝")
            return result_json(RE_SUCCESS, "服务状态变更成功")

        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "服务状态变更失败")
        finally:
            self.session01.close()

    def approval_service(self, body):  # 审核服务
        """
        审核MCP服务，根据服务ID和审核状态更新服务状态

        Args:
            body (dict): 包含服务ID和审核状态的字典，包含以下字段：
                - service_id (str): 服务ID
                - status (str): 审核状态，可选值为"APPROVED"、"REJECTED"

        Returns:
            dict: 包含操作结果的响应结果
        """
        try:
            request, error = self._validate_body(
                body, service_schema.ApprovalServiceRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            service_id = request.service_id
            user_id = request.res_data.user_id
            org_id = request.res_data.org_id
            _info = (
                self.session01.query(ServiceTable)
                .filter(ServiceTable.service_id == service_id)
                .first()
            )
            _body = {
                "service_id": service_id,
                "service_name": _info.service_name,
                "service_url": _info.service_url,
                "description": _info.description,
                "visibility": _info.visibility,
                "change_log": _info.change_log,
                "version": _info.version,
            }
            if get_org_auto_config("service_register_auto", org_id):  # 服务注册自动审核
                add_approved_record(
                    user_id, org_id, "service_approve", _body
                )  # 添加审核记录
                send_approve_msg(user_id, "service_approve", "APPROVED")  # 发送审核消息
                _info.status = "RUNNING"
                _info.approve_by = "auto"
                _info.approve_date = datetime.strftime(
                    datetime.now(), "%Y-%m-%d %H:%M:%S"
                )
            else:
                add_approve(user_id, org_id, "service_approve", _body)
                send_request_msg("service_approve", org_id)
                _info.status = "PENDING"
            self.session01.commit()
            return result_json(RE_SUCCESS, "审核MCP服务提交成功")

        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "审核MCP服务提交失败")
        finally:
            self.session01.close()

    def ping_service_test(self, body):
        """
        测试指定服务的连通性，支持MCP和LLM服务类型

        Args:
            body (dict): 包含服务参数的字典，包含以下字段：
                - service_id (str, optional): 服务ID
                - service_name (str): 服务名称
                - secret_encrypted (str, optional): 加密后的密钥，默认为None
                - credential_type (str, optional): 认证类型，默认为None
                - service_url (str): 服务URL
                - service_type (str, optional): 服务类型，"MCP"或"LLM"，默认为"MCP"
                - model_name (str, optional): LLM服务专用，模型名称

        Returns:
            dict: 包含测试结果的响应结果
        """
        try:
            request, error = self._validate_body(
                body, service_schema.PingServiceRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            service_id = request.service_id

            secret_encrypted = getattr(request, "secret_encrypted", None)
            credential_type = getattr(request, "credential_type", None)
            # service_url = request.service_url
            service_type = request.service_type
            # model_name = request.model_name
            ser = (
                self.session01.query(ServiceTable)
                .filter(ServiceTable.service_id == service_id)
                .first()
            )
            if not ser:
                return result_json(RE_FAILED, f"无服务ID: {service_id}")

            service_url = ser.service_url
            credential_type = credential_type if credential_type else ser.credential_type
            secret_encrypted = secret_encrypted if secret_encrypted else ser.secret_encrypted
            service_name = ser.service_name

            # 根据服务类型选择测试方法
            if service_type == "llm":
                # 测试LLM服务连通性
                success, message, _ = test_openai_connectivity_sync(
                    url=service_url,
                    openai_api_key=secret_encrypted,
                    model_name=service_name
                )

                if success:
                    LogSprint.info(
                        "\033[1;32m %s \033[0m", service_name + "_连通性测试成功！"
                    )
                    return result_json(RE_SUCCESS, f"测试成功：{message}")
                else:
                    return result_json(RE_FAILED, f"测试失败：{message}")

            else:
                # 测试MCP服务连通性（默认）
                result = ping_mcp_ser(
                    secret_encrypted=secret_encrypted,
                    credential_type=credential_type,
                    service_url=service_url
                )

                if not result:
                    return result_json(RE_FAILED, "测试失败：服务不能正常访问")
                else:
                    LogSprint.info(
                        "\033[1;32m %s \033[0m", service_name + "_连通性测试成功！"
                    )
                    return result_json(RE_SUCCESS, "测试成功：服务可正常访问")

        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, f"测试失败：{str(e)}")
        finally:
            self.session01.close()

    # 获取工具列表
    def get_tool_list(self, body):  # 获取服务的工具列表
        """
        获取指定MCP服务的工具列表，根据服务ID查询数据库中的工具信息

        Args:
            body (dict): 包含服务ID的字典，包含以下字段：
                - service_id (str): 服务ID

        Returns:
            dict: 包含工具列表的响应结果
        """
        try:
            request, error = self._validate_body(
                body, service_schema.GetToolListRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            service_id = request.service_id
            result = (
                self.session01.query(McpToolsTable)
                .filter(McpToolsTable.service_id == service_id)
                .all()
            )
            tool_list = []
            for item in result:
                tool_list.append(
                    {
                        "tool_id": item.tool_id,
                        "tool_name": item.tool_name,
                        "tool_desc": item.tool_desc,
                        "input_schema": json.loads(item.input_schema),
                        # "input_schema": item.input_schema,
                        "output_schema": json.loads(item.output_schema),
                        # "output_schema": item.output_schema,
                        "service_id": item.service_id,
                    }
                )

            # print(tool_list)
            return result_json(RE_SUCCESS, "获取工具列表成功", tool_list)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "获取工具列表失败")
        finally:
            self.session01.close()

    def add_service_tag(self, body):
        """
        添加领域标签

        Args:
            body (dict): 请求参数
                - group_id (int): 标签分组ID
                - tag_key (str): 标签键
                - tag_value (str): 标签值
                - res_data (dict): 用户信息
                    - user_id (str): 用户ID

        Returns:
            dict: 包含新标签ID的响应结果
        """
        try:
            request, error = self._validate_body(
                body, service_schema.AddServiceTagRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            user_id = request.res_data.user_id
            exists = (
                self.session01.query(DomainTag)
                .filter(
                    DomainTag.group_id == request.group_id,
                    DomainTag.tag_key == request.tag_key,
                    DomainTag.tag_value == request.tag_value,
                )
                .first()
            )
            if exists:
                return result_json(RE_FAILED, "标签已存在")
            tag = DomainTag(
                group_id=request.group_id,
                tag_key=request.tag_key,
                tag_value=request.tag_value,
                created_by=user_id,
            )
            self.session01.add(tag)
            self.session01.commit()
            return result_json(RE_SUCCESS, "添加标签成功", [tag.id])
        except Exception as e:
            self.session01.rollback()
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "添加标签失败", [])
        finally:
            self.session01.close()

    def get_service_tag_list(self, body):
        """
        获取领域标签列表，可按分组筛选

        Args:
            body (dict): 请求参数
                - tag_group_id (int, optional): 标签分组ID，不传则返回全部
                - res_data (dict): 用户信息

        Returns:
            dict: 包含标签列表的响应结果
        """
        try:
            request, error = self._validate_body(
                body, service_schema.GetServiceTagListRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")
            tag_group_id = getattr(request, "tag_group_id", None)
            query = self.session01.query(DomainTag)
            LogSprint.info(f"tag_group_id: {tag_group_id}")
            if tag_group_id is not None:
                query = query.filter(DomainTag.group_id == tag_group_id)
            query = query.order_by(DomainTag.display_order)
            tag_list = [
                {
                    "tag_id": item.id,
                    "group_id": item.group_id,
                    "tag_key": item.tag_key,
                    "tag_value": item.tag_value,
                }
                for item in query.all()
            ]
            return result_json(RE_SUCCESS, "获取标签列表成功", tag_list)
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
            self.session01.close()

    def delete_service_tag(self, body):
        """
        删除领域标签及其关联的服务映射

        Args:
            body (dict): 请求参数
                - tag_id (int): 标签ID
                - res_data (dict): 用户信息
                    - user_id (str): 用户ID

        Returns:
            dict: 包含操作结果的响应结果
        """
        try:
            request, error = self._validate_body(
                body, service_schema.DeleteServiceTagRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            tag_id = request.tag_id
            user_id = request.res_data.user_id
            tag = (
                self.session01.query(DomainTag)
                .filter(DomainTag.id == tag_id, DomainTag.created_by == user_id)
                .first()
            )
            if not tag:
                return result_json(RE_FAILED, "标签不存在或无权删除")
            self.session01.delete(tag)
            self.session01.commit()
            return result_json(RE_SUCCESS, "删除标签成功", [tag_id])
        except Exception as e:
            self.session01.rollback()
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "删除标签失败", [tag_id])
        finally:
            self.session01.close()

    @staticmethod
    def _is_admin(res_data):
        """判断用户是否为超级管理员"""
        role_info = getattr(res_data, "role_info", []) or []
        return any(
            (r.role_identity if hasattr(r, "role_identity") else r.get("role_identity"))
            == "admin"
            for r in role_info
        )

    def add_tag_group(self, body):
        """
        添加标签分组（仅超级管理员）

        Args:
            body (dict): 请求参数
                - group_key (str): 分组标识
                - group_name (str): 分组名称
                - display_order (int): 排序权重
                - res_data: 用户信息

        Returns:
            dict: 包含新分组ID的响应结果
        """
        try:
            request, error = self._validate_body(
                body, service_schema.AddTagGroupRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            if not self._is_admin(request.res_data):
                return result_json(RE_FAILED, "权限不足，仅超级管理员可操作")

            exists = (
                self.session01.query(TagGroup)
                .filter(TagGroup.group_key == request.group_key)
                .first()
            )
            if exists:
                return result_json(RE_FAILED, "分组标识已存在")

            group = TagGroup(
                group_key=request.group_key,
                group_name=request.group_name,
                display_order=request.display_order,
                created_by=request.res_data.user_id,
            )
            self.session01.add(group)
            self.session01.commit()
            return result_json(RE_SUCCESS, "添加标签分组成功", {"group_id": group.id})
        except Exception as e:
            self.session01.rollback()
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "添加标签分组失败")
        finally:
            self.session01.close()

    def delete_tag_group(self, body):
        """
        删除标签分组及其下所有标签和映射（仅超级管理员）

        Args:
            body (dict): 请求参数
                - group_id (int): 分组ID
                - res_data: 用户信息

        Returns:
            dict: 包含操作结果的响应
        """
        try:
            request, error = self._validate_body(
                body, service_schema.DeleteTagGroupRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            if not self._is_admin(request.res_data):
                return result_json(RE_FAILED, "权限不足，仅超级管理员可操作")

            group = (
                self.session01.query(TagGroup)
                .filter(TagGroup.id == request.group_id)
                .first()
            )
            if not group:
                return result_json(RE_FAILED, "标签分组不存在")

            self.session01.delete(group)
            self.session01.commit()
            return result_json(RE_SUCCESS, "删除标签分组成功")
        except Exception as e:
            self.session01.rollback()
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "删除标签分组失败")
        finally:
            self.session01.close()

    def get_tag_group(self, body):
        """
        查询标签分组列表

        Args:
            body (dict): 请求参数
                - res_data: 用户信息

        Returns:
            dict: 包含分组列表的响应结果
        """
        try:
            request, error = self._validate_body(
                body, service_schema.GetTagGroupRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            groups = (
                self.session01.query(TagGroup)
                .order_by(TagGroup.display_order)
                .all()
            )
            group_list = [
                {
                    "id": g.id,
                    "group_key": g.group_key,
                    "group_name": g.group_name,
                    "display_order": g.display_order,
                }
                for g in groups
            ]
            return result_json(RE_SUCCESS, "查询标签分组成功", group_list)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "查询标签分组失败")
        finally:
            self.session01.close()

    # 用户订阅服务
    def user_subscribe_service(self, body):  # 用户订阅服务
        """
        用户订阅服务，根据服务ID和用户ID创建新的订阅记录

        Args:
            body (dict): 包含服务ID和用户ID的字典，包含以下字段：
                - service_id (str): 服务ID
                - res_data (dict): 包含用户ID和组织信息的字典，包含以下字段：
                    - user_id (str): 用户ID
                    - org_info (dict): 包含组织ID和组织名称的字典，包含以下字段：
                        - org_id (str): 组织ID
                        - org_name (str): 组织名称

        Returns:
            dict: 包含操作结果的响应结果
        """
        try:
            request, error = self._validate_body(
                body, service_schema.UserSubscribeServiceRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            service_id = request.service_id
            user_id = request.res_data.user_id
            org_id = request.res_data.org_id
            org_name = request.res_data.org_name
            role_info = request.res_data.role_info
            role_list = [item.role_identity for item in role_info]
            if "admin" in role_list:
                return result_json(RE_FAILED, "超管无法订阅服务")
            # 判断是否存在该服务ID,
            ser_service = (
                self.session01.query(UserServiceTable)
                .filter(
                    UserServiceTable.user_id == user_id,
                    UserServiceTable.service_id == service_id,
                )
                .first()
            )
            if ser_service:
                if ser_service.subscribe_status == "APPROVED":
                    return result_json(RE_FAILED, "已订阅")
                elif ser_service.subscribe_status == "PENDING":
                    return result_json(RE_FAILED, "审批中")
                elif ser_service.subscribe_status in ("REJECTED", "CANCELLED"):
                    pass
                else:
                    LogSprint.error(
                        f"未处理的服务订阅状态：{ser_service.subscribe_status}"
                    )
                    return result_json(RE_FAILED, "订阅失败，请联系管理员.")
            _info = (
                self.session01.query(ServiceTable)
                .filter(
                    ServiceTable.service_id == service_id,
                    ServiceTable.status == "RUNNING",
                )
                .first()
            )
            if not _info:
                return result_json(RE_FAILED, "服务不存在")

            # 用户订阅流程：
            _body = {
                "user_id": user_id,
                "org_id": org_id,
                "org_name": org_name,
                "service_id": service_id,
                "service_name": _info.service_name,
            }
            if get_org_auto_config("service_subscribe_auto", org_id):
                add_approved_record(user_id, org_id, "subscribe", _body)
                send_approve_msg(user_id, "subscribe", "APPROVED")
                # 其他处理
                status = "APPROVED"  # 已订阅
                self.edit_subscribe_num(service_id, 1)  # 订阅后+1
            else:
                add_approve(user_id, org_id, "subscribe", _body)
                send_request_msg("subscribe", org_id)
                # 其他处理
                status = "PENDING"  # 待审核
            if ser_service:
                ser_service.subscribe_status = status
            else:
                self.session01.add(
                    UserServiceTable(
                        service_id=service_id,
                        user_id=user_id,
                        subscribe_status=status,
                        subscribe_date=datetime.strftime(
                            datetime.now(), "%Y-%m-%d %H:%M:%S"
                        ),
                    )
                )
            self.session01.commit()
            return result_json(RE_SUCCESS, "订阅请求成功，等待管理员审核。")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "用户订阅MCP服务失败")
        finally:
            self.session01.close()

    # 用户取消订阅MCP服务
    def user_cancel_subscribe_service(self, body):  # 用户取消订阅服务
        """
        用户取消订阅服务，根据服务ID和用户ID更新订阅记录为已取消状态

        Args:
            body (dict): 包含服务ID和用户ID的字典，包含以下字段：
                - service_id (str): 服务ID
                - res_data (dict): 包含用户ID的字典，包含以下字段：
                    - user_id (str): 用户ID

        Returns:
            dict: 包含操作结果的响应结果
        """
        try:
            request, error = self._validate_body(
                body, service_schema.UserCancelSubscribeServiceRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            service_id = request.service_id
            user_id = request.res_data.user_id
            # org_id = body["res_data"]["org_info"]["org_id"]
            ser_service = (
                self.session01.query(UserServiceTable)
                .filter(
                    UserServiceTable.user_id == user_id,
                    UserServiceTable.service_id == service_id,
                )
                .first()
            )
            if ser_service:
                if ser_service.subscribe_status == "PENDING":
                    return result_json(RE_FAILED, "服务正在审核，暂不支持取消订阅！")
                else:
                    ser_service.subscribe_status = "CANCELLED"  # 已取消
                    self.session01.commit()
                    self.edit_subscribe_num(service_id, -1)  # 取消订阅后减1
                    return result_json(RE_SUCCESS, "用户取消订阅MCP服务成功")
            else:
                return result_json(RE_FAILED, "用户权限不足")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "用户取消订阅MCP服务失败")
        finally:
            self.session01.close()

    def import_logo(self, files, token):  # 导入LOGO
        """
        导入服务logo，根据token验证用户权限，保存logo文件到指定目录

        Args:
            files (dict): 包含文件名和文件内容的字典，包含以下字段：
                - filename (str): 文件名
                - body (bytes): 文件内容
            token (str): 用户token，用于验证用户权限

        Returns:
            dict: 包含操作结果的响应结果
        """
        token_auth_info = token_auth(token)
        if not token_auth_info[0]:
            return result_json(RE_FAILED, message="用户权限验证失败！")
        try:
            filename = files["filename"]
            file_save_path = "staticimages"
            file_save_path = os.path.abspath(file_save_path)
            if not os.path.exists(file_save_path):
                os.makedirs(file_save_path)
            file_ext = os.path.splitext(filename)[1].lower()[1:]  # 获取文件扩展名
            current_date = datetime.now().strftime("%Y%m%d")
            random_digits = "".join(random.choices(string.digits, k=4))
            unique_filename = (
                f"{current_date}_{random_digits}.{file_ext}"  # 生成唯一文件名
            )
            file_path = os.path.join(file_save_path, unique_filename)  # 文件保存路径
            with open(file_path, "wb") as f:
                f.write(files["body"])
            LogSprint.info('\033[1;32m "{0}" \033[0m'.format("导入WSI文件成功"))
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "导入服务logo失败")
        finally:
            self.session01.close()

    def get_service_tag_name(self, service_tags:Dict):
        """从 service_tags (List[Dict]) 中提取 tag_value 列表"""
        try:
            tag_list = []
            for tag in service_tags:
                tag_key = tag.get("tag_key", "")
                tag_value = tag.get("tag_value", "")
                tag_list.append(f"{tag_key}: {tag_value}")
            return tag_list
        except Exception:
            return []

    # 提交审核（草稿状态才需要）
    # 维护 （停止状态才能维修、）

    # =====以下是辅助方法=====
    # 审核后 修改mcp 服务状态
    def change_service_status(
        self, service_id, status, approve_by
    ):  # 审核后 修改服务状态
        """
        审核后修改服务状态，根据服务ID和状态更新服务状态和审核信息

        Args:
            service_id (str): 服务ID
            status (str): 服务状态，可选值为"ACTIVE"（激活）、"STOPPED"（停止）、"MAINTENANCE"（维修）
            approve_by (str): 审核人，用于记录审核操作的用户

        Returns:
            dict: 包含操作结果的响应结果
        """
        try:
            _info = (
                self.session01.query(ServiceTable)
                .filter(ServiceTable.service_id == service_id)
                .first()
            )
            _info.approve_by = approve_by
            if status == "APPROVED":
                _info.status = "RUNNING"
            else:
                _info.status = status
            _info.approve_date = datetime.strftime(datetime.now(), "%Y-%m-%d %H:%M:%S")
            self.session01.commit()

            if status == "APPROVED" and _info.service_type == "mcp":
                get_mcp_tools({"service_id": service_id})

            return True
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return False

    # 审核后修改用户订阅状态
    def change_user_subscribe_status(
        self, user_id, service_id, status
    ):  # 审核后修改用户订阅状态
        """
        审核后修改用户订阅状态，根据用户ID、服务ID和状态更新用户订阅记录

        Args:
            user_id (str): 用户ID
            service_id (str): 服务ID
            status (str): 订阅状态，可选值为"SUBSCRIBED"（订阅）、"UNSUBSCRIBED"（取消订阅）

        Returns:
            dict: 包含操作结果的响应结果
        """
        try:
            self.session01.query(UserServiceTable).filter(
                UserServiceTable.service_id == service_id,
                UserServiceTable.user_id == user_id,
            ).update(
                {
                    "subscribe_status": status,
                    "subscribe_date": datetime.strftime(
                        datetime.now(), "%Y-%m-%d %H:%M:%S"
                    ),
                }
            )
            self.session01.commit()
            self.edit_subscribe_num(service_id, 1)
            return True
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return False

    # 编辑订阅数
    def edit_subscribe_num(self, service_id, subscribed_num=0):  # 编辑订阅数
        """
        编辑MCP服务订阅数，根据服务ID和订阅数更新服务订阅数

        Args:
            service_id (str): 服务ID
            subscribed_num (int): 订阅数，默认值为0

        Returns:
            dict: 包含操作结果的响应结果
        """
        try:
            result = (
                self.session01.query(ServiceTable)
                .filter(ServiceTable.service_id == service_id)
                .first()
            )
            result.subscribed_num = result.subscribed_num + subscribed_num
            result.status = "RUNNING"
            self.session01.commit()
            return True
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return False

    def get_user_name(self, user_id):  # 获取用户名称
        """
        获取用户名称，根据用户ID查询用户表获取用户名

        Args:
            user_id (str): 用户ID

        Returns:
            str: 用户名称，如果用户不存在或已删除则返回"--"
        """
        try:
            if user_id == "auto":
                return "自动审核"
            # print("user_id:", user_id)
            from project_services.models.user import UsersTable

            result = (
                self.session01.query(UsersTable)
                .filter(UsersTable.user_id == user_id, UsersTable.status != "deleted")
                .first()
            )
            user_name = result.user_name if result else "--"
            return user_name
        except Exception as e:
            self.session01.rollback()
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return "--"

    def _get_org_name(self, org_id):  # 获取组织名称
        """
        获取组织名称，根据组织ID查询组织表获取组织名

        Args:
            org_id (str): 组织ID

        Returns:
            str: 组织名称，如果组织不存在或已删除则返回"--"
        """
        try:
            from project_services.models.user import OrganizationsTable

            # print("org_id:", org_id)
            result = (
                self.session01.query(OrganizationsTable.org_name)
                .filter(OrganizationsTable.org_id == org_id)
                .first()
            )
            org_name = result.org_name if result else "--"
            return org_name
        except Exception as e:
            self.session01.rollback()
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return "--"

    def _get_service_ids_by_tag(self, group_key, tag_value):
        """通过标签分组key和标签值查找绑定的 service_id 集合"""
        tag_group = (
            self.session01.query(TagGroup)
            .filter(TagGroup.group_key == group_key)
            .first()
        )
        if not tag_group:
            return set()
        domain_tag = (
            self.session01.query(DomainTag)
            .filter(
                DomainTag.group_id == tag_group.id,
                DomainTag.tag_value == tag_value,
            )
            .first()
        )
        if not domain_tag:
            return set()
        rows = (
            self.session01.query(ServiceDomainTagMapping.service_id)
            .filter(ServiceDomainTagMapping.domain_tag_id == domain_tag.id)
            .all()
        )
        return {r.service_id for r in rows}

    def get_subscription_tools(self, body):
        """获取用户订阅服务的工具扁平列表，支持按 organ / data_type 标签筛选"""
        try:
            request, error = self._validate_body(
                body, service_schema.GetSubscriptionToolsRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            user_id = request.res_data.user_id
            hide_user_id = getattr(request.res_data, "hide_user_id", None) or ""

            LogSprint.info(f"get_subscription_tools\nuser_id: {user_id}\nhide_user_id:{hide_user_id}")

            # {service_id: ["user", "hide_user"]}，两者均订阅时各自保留
            subs_from_map = {}

            if user_id:
                user_subscribed = (
                    self.session01.query(UserServiceTable.service_id)
                    .filter(
                        UserServiceTable.user_id == user_id,
                        UserServiceTable.subscribe_status == "APPROVED",
                    )
                    .all()
                )
                for r in user_subscribed:
                    subs_from_map.setdefault(r.service_id, []).append("user")


            if hide_user_id:
                hide_subscribed = (
                    self.session01.query(UserServiceTable.service_id)
                    .filter(
                        UserServiceTable.user_id == hide_user_id,
                        UserServiceTable.subscribe_status == "APPROVED",
                    )
                    .all()
                )
                LogSprint.info(f"hide_subscribed: {hide_subscribed}")
                for r in hide_subscribed:
                    subs_from_map.setdefault(r.service_id, []).append("hide_user")

            service_ids = set(subs_from_map.keys())
            if not service_ids:
                return result_json(RE_SUCCESS, "获取工具列表成功", [])

            if request.organ:
                organ_sids = self._get_service_ids_by_tag("organ", request.organ)
                service_ids &= organ_sids

            if request.data_type:
                dt_sids = self._get_service_ids_by_tag("data_type", request.data_type)
                service_ids &= dt_sids

            if not service_ids:
                return result_json(RE_SUCCESS, "获取工具列表成功", [])

            services = (
                self.session01.query(ServiceTable)
                .filter(
                    ServiceTable.service_id.in_(service_ids),
                    ServiceTable.status == "RUNNING",
                )
                .all()
            )
            svc_name_map = {s.service_id: s.service_name for s in services}
            running_ids = set(svc_name_map.keys())
            if not running_ids:
                return result_json(RE_SUCCESS, "获取工具列表成功", [])

            tools = (
                self.session01.query(McpToolsTable)
                .filter(McpToolsTable.service_id.in_(running_ids))
                .all()
            )
            tool_list = []
            for t in tools:
                if t.tool_name in ["loadModel", "unloadModel"]:
                    continue
                sources = subs_from_map.get(t.service_id, [])
                base = {
                    "tool_id": t.tool_id,
                    "tool_name": t.tool_name,
                    "input_schema": json.loads(t.input_schema) if t.input_schema else {},
                    "service_id": t.service_id,
                    "service_name": svc_name_map.get(t.service_id, ""),
                }
                for source in sources:
                    tool_list.append({**base, "subs_from": source})
            return result_json(RE_SUCCESS, "获取工具列表成功", tool_list)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "获取工具列表失败")
        finally:
            self.session01.close()


class ExtCallServiceView(ServiceView):
    """
    外部调用MCP视图类

    """

    def pv_start_or_stop_mcp(self, body):
        """
        外部调用MCP启动或停止接口

        Args:
            body (dict): 启动或停止信息

        Returns:
            dict: 启动或停止结果
        """
        try:
            request, error = self._validate_body(
                body, service_schema.PvStartOrStopRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            user_id = request.user_id
            service_ids = request.service_ids
            pv_status = request.pv_status
            self.session01.query(UserServiceTable).filter(
                UserServiceTable.service_id.in_(service_ids),
                UserServiceTable.user_id == user_id,
            ).update(
                {
                    "pv_status": pv_status,
                    "subscribe_date": datetime.strftime(
                        datetime.now(), "%Y-%m-%d %H:%M:%S"
                    ),
                }
            )
            self.session01.commit()
            return result_json(RE_SUCCESS, "操作成功")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "操作失败")
        finally:
            self.session01.close()

    def pv_unsubscribe_service(self, body):
        """
        外部调用MCP取消订阅接口

        Args:
            body (dict): 请求体，包含取消订阅信息

        Returns:
            dict: 取消订阅结果
        """
        try:
            request, error = self._validate_body(
                body, service_schema.PvUnsubscribeRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            user_id = request.user_id
            service_ids = request.service_ids
            self.session01.query(UserServiceTable).filter(
                UserServiceTable.service_id.in_(service_ids),
                UserServiceTable.user_id == user_id,
            ).delete()
            self.session01.commit()
            return result_json(RE_SUCCESS, "取消订阅成功")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "取消订阅失败")
        finally:
            self.session01.close()

    def pv_subscribe_service(self, body):
        """
        外部调用MCP订阅接口

        Args:
            body (dict): 请求体，包含订阅信息


        Returns:
            dict: 订阅结果
        """
        try:
            request, error = self._validate_body(
                body, service_schema.PvSubscribeRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            # 查看user_id 是否存在
            user_id = request.user_id
            user_email = request.user_email
            add_hide_user(user_id, user_email)  # 判断或创建隐藏用户

            api_key = request.api_key
            api_key2 = _generate_pv_api_key(user_id, api_key)  # 生成API key
            if api_key2 != api_key:
                api_key = api_key2
            else:
                api_key = ""
            service_ids = request.service_ids
            _list = []
            for service_id in service_ids:
                if (
                    self.session01.query(UserServiceTable)
                    .filter(
                        UserServiceTable.service_id == service_id,
                        UserServiceTable.subscribe_status == "APPROVED",
                        UserServiceTable.user_id == user_id,
                    )
                    .count()
                ):
                    continue
                _list.append(
                    UserServiceTable(
                        service_id=service_id,
                        user_id=user_id,
                        subscribe_status="APPROVED",
                        subscribe_date=datetime.strftime(
                            datetime.now(), "%Y-%m-%d %H:%M:%S"
                        ),
                    )
                )
            self.session01.add_all(_list)
            self.session01.commit()
            return result_json(RE_SUCCESS, "订阅成功", data={"api_key": api_key})
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "订阅失败")
        finally:
            self.session01.close()

    def get_public_service_list1(self, body):
        try:
            request, error = self._validate_body(
                body, service_schema.PublicServiceList1Request
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            page = request.page
            page_size = request.page_size
            user_id = request.user_id
            hide_user_id = request.hide_user_id
            auth_code = request.auth_code
            indexs = request.indexs
            service_name = indexs.service_name
            service_type = indexs.service_type
            sub_status = indexs.sub_status
            pv_status = indexs.pv_status  # 0:停用 1:启用
            org_ids, user_ids = self.get_org_id([user_id, hide_user_id], auth_code)

            # 根据用户ID获取出订阅的mcp
            _info = (
                self.session01.query(UserServiceTable)
                .filter(
                    UserServiceTable.user_id.in_(user_ids),
                    UserServiceTable.status == "APPROVED",
                )
                .all()
            )
            user_ser = {}
            mcp_ids = []
            for item1 in _info:
                mcp_ids.append(item1.service_id)
                user_ser[item1.service_id] = [item1.pv_status]

            result = self.session01.query(ServiceTable).filter(
                or_(
                    ServiceTable.org_id.in_(org_ids),
                    ServiceTable.visibility == "PUBLIC",
                ),
                service_type.like("%" + service_type + "%"),
                ServiceTable.service_name.like("%" + service_name + "%"),
            )
            file_count = result.count()
            result = result.offset((page - 1) * page_size).limit(page_size).all()
            tags_map = self._get_service_tags_batch(
                [item.service_id for item in result]
            )
            _list = []
            for item2 in result:
                if item2.service_id in mcp_ids:
                    if sub_status == "未订阅":
                        continue
                    if item2.status == "RUNNING":
                        status = "已订阅"
                    else:
                        status = "维护中"
                    if pv_status == 1 and user_ser[item2.service_id][0] == 0:
                        continue
                    if pv_status == 0 and user_ser[item2.service_id][0] == 1:
                        continue
                    _item2_tags = tags_map.get(item2.service_id, [])
                    _list.append(
                        {
                            "service_id": item2.service_id,
                            "service_name": item2.service_name,
                            "service_tag": _item2_tags,
                            "ser_tag_name": self.get_service_tag_name(_item2_tags),
                            "logo_img": item2.logo_img,
                            "service_desc": item2.description,
                            # "service_url": item2.service_url,
                            "service_type": item2.service_type,
                            "version": item2.version,
                            "status": status,
                            "pv_status": user_ser[item2.service_id][0],
                            # "create_date": datetime.strftime(item2.create_date, "%Y-%m-%d %H:%M:%S")
                        }
                    )
                else:
                    if sub_status == "已订阅":
                        continue
                    if item2.status == "RUNNING":
                        status = "未订阅"
                    else:
                        status = "维护中"
                    _item2_tags = tags_map.get(item2.service_id, [])
                    _list.append(
                        {
                            "service_id": item2.service_id,
                            "service_name": item2.service_name,
                            "service_tag": _item2_tags,
                            "ser_tag_name": self.get_service_tag_name(_item2_tags),
                            "logo_img": item2.logo_img,
                            "service_desc": item2.description,
                            "service_url": item2.service_url,
                            "service_type": item2.service_type,
                            "version": item2.version,
                            "status": status,
                            "pv_status": 0,
                            # "create_date": datetime.strftime(item2.create_date, "%Y-%m-%d %H:%M:%S")
                        }
                    )
            data = {
                "page": page,
                "page_size": page_size,
                "total": file_count,
                "records": _list,
            }
            return result_json(RE_SUCCESS, "获取公开MCP服务列表成功", data=data)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "获取公开MCP服务列表失败")
        finally:
            self.session01.close()

    def get_public_service_list2(self, body):
        try:
            request, error = self._validate_body(
                body, service_schema.PublicServiceList2Request
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            page = request.page
            page_size = request.page_size
            user_id = request.user_id
            hide_user_id = request.hide_user_id
            indexs = request.indexs
            service_name = indexs.service_name
            service_type = indexs.service_type
            sub_status = indexs.sub_status
            pv_status = indexs.pv_status  # 0:停用 1:启用
            hide_org_ids = self.get_org_id([hide_user_id])
            user_org_ids = self.get_org_id([user_id])
            org_ids = hide_org_ids + user_org_ids
            # 根据用户ID获取出订阅的mcp
            _info = (
                self.session01.query(UserServiceTable)
                .filter(
                    UserServiceTable.user_id.in_([user_id, hide_user_id]),
                    UserServiceTable.subscribe_status == "APPROVED",
                )
                .all()
            )
            user_ser = {}
            mcp_ids = []
            for item1 in _info:
                mcp_ids.append(item1.service_id)
                user_ser[item1.service_id] = item1.pv_status

            result = self.session01.query(ServiceTable).filter(
                or_(
                    ServiceTable.org_id.in_(org_ids),
                    ServiceTable.visibility == "PUBLIC",
                ),
                ServiceTable.service_type.like("%" + service_type + "%"),
                ServiceTable.service_name.like("%" + service_name + "%"),
            )
            file_count = result.count()
            result = result.offset((page - 1) * page_size).limit(page_size).all()
            tags_map = self._get_service_tags_batch(
                [item.service_id for item in result]
            )
            _list = []
            for item2 in result:
                if item2.org_id in hide_org_ids:
                    source_type = "ORG"
                elif item2.org_id in user_org_ids:
                    source_type = "USER"
                else:
                    source_type = ""

                _item2_tags = tags_map.get(item2.service_id, [])
                if item2.service_id in mcp_ids:
                    if sub_status == "NOT_SUBSCRIBE":  # 未订阅
                        continue
                    if item2.status == "RUNNING":
                        status = "APPROVED"  # 已订阅
                    else:
                        status = "MAINTENANCE"  # 维护 中
                    if pv_status == 1 and user_ser[item2.service_id][0] == 0:
                        continue
                    if pv_status == 0 and user_ser[item2.service_id][0] == 1:
                        continue
                    _list.append(
                        {
                            "service_id": item2.service_id,
                            "service_name": item2.service_name,
                            "service_tag": _item2_tags,
                            "ser_tag_name": self.get_service_tag_name(_item2_tags),
                            "logo_img": item2.logo_img,
                            "source_type": source_type,
                            "service_desc": item2.description,
                            # "service_url": item2.service_url,
                            "service_type": item2.service_type,
                            "version": item2.version,
                            "status": status,
                            "pv_status": user_ser[item2.service_id],
                            # "create_date": datetime.strftime(item2.create_date, "%Y-%m-%d %H:%M:%S")
                        }
                    )
                else:  # 未订阅 的 服务
                    if sub_status == "APPROVED":
                        continue
                    if item2.status == "RUNNING":
                        status = "NOT_SUBSCRIBE"
                    else:
                        status = "MAINTENANCE"
                    _list.append(
                        {
                            "service_id": item2.service_id,
                            "service_name": item2.service_name,
                            "service_tag": _item2_tags,
                            "ser_tag_name": self.get_service_tag_name(_item2_tags),
                            "logo_img": item2.logo_img,
                            "source_type": source_type,
                            "service_desc": item2.description,
                            "service_url": item2.service_url,
                            "service_type": item2.service_type,
                            "version": item2.version,
                            "status": status,
                            "pv_status": 0,
                        }
                    )
            data = {
                "page": page,
                "page_size": page_size,
                "total": file_count,
                "records": _list,
            }
            return result_json(RE_SUCCESS, "获取MCP列表成功", data=data)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "获取MCP列表失败")
        finally:
            self.session01.close()

    def get_org_id(self, user_ids):
        try:
            from project_services.models.user import UsersTable

            result = (
                self.session01.query(UsersTable.org_id)
                .filter(
                    UsersTable.status != "deleted", UsersTable.user_id.in_(user_ids)
                )
                .all()
            )
            org_ids = [item.org_id for item in result]
            return org_ids
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return []

    def get_subscribe_mcp_list(self, body):
        try:
            request, error = self._validate_body(
                body, service_schema.SubscribeServiceListRequest
            )
            if error:
                return result_json(RE_FAILED, f"参数验证失败: {error}")

            page = request.page
            page_size = request.page_size
            user_id = request.user_id
            hide_user_id = request.hide_user_id
            indexs = request.indexs
            service_name = indexs.service_name
            service_type = indexs.service_type
            hide_org_ids = self.get_org_id([hide_user_id])
            user_org_ids = self.get_org_id([user_id])
            # 根据用户ID获取出订阅的mcp
            _info = (
                self.session01.query(UserServiceTable)
                .filter(
                    UserServiceTable.user_id.in_([user_id, hide_user_id]),
                    UserServiceTable.subscribe_status == "APPROVED",
                )
                .all()
            )
            user_ser = {}
            mcp_ids = []
            for item1 in _info:
                mcp_ids.append(item1.service_id)
                user_ser[item1.service_id] = item1.pv_status
            result = self.session01.query(ServiceTable).filter(
                ServiceTable.service_id.in_(mcp_ids),
                ServiceTable.service_type.like("%" + service_type + "%"),
                ServiceTable.service_name.like("%" + service_name + "%"),
            )
            file_count = result.count()
            result = result.offset((page - 1) * page_size).limit(page_size).all()
            _list = []
            for item2 in result:
                if item2.org_id in hide_org_ids:
                    source_type = "ORG"
                elif item2.org_id in user_org_ids:
                    source_type = "USER"
                else:
                    source_type = ""
                if item2.status == "RUNNING":
                    status = "APPROVED"
                else:
                    status = "MAINTENANCE"
                _list.append(
                    {
                        "service_id": item2.service_id,
                        "service_name": item2.service_name,
                        "service_desc": item2.description,
                        "service_url": item2.service_url,
                        "service_type": item2.service_type,
                        "version": item2.version,
                        "status": status,
                        "pv_status": user_ser[item2.service_id],
                        "tools_list": self._tool_list(item2.service_id, source_type),
                    }
                )
            data = {
                "page": page,
                "page_size": page_size,
                "total": file_count,
                "records": _list,
            }
            return result_json(RE_SUCCESS, "获取MCP服务及工具列表成功", data=data)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "获取MCP服务及工具列表失败")
        finally:
            self.session01.close()

    def _tool_list(self, service_id, source_type):
        try:
            result = (
                self.session01.query(McpToolsTable)
                .filter(McpToolsTable.service_id == service_id)
                .all()
            )
            tool_list = []
            for item in result:
                tool_list.append(
                    {
                        "tool_id": item.tool_id,
                        "tool_name": item.tool_name,
                        "source_type": source_type,
                        # "tool_desc": item.tool_desc,
                        "input_schema": json.loads(item.input_schema),
                        # "output_schema": json.loads(item.output_schema),
                        "service_id": item.service_id,
                    }
                )
            return tool_list
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return []
