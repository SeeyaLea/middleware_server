"""
author: UnPuzzle Module
date: 2025/11/19
UnPuzzle 模型部署视图处理逻辑
"""

from datetime import datetime
import traceback
import requests
import json
import os

from project_services.models.service import ServiceTable, UserServiceTable
from project_services.models.tag import DomainTag, ServiceDomainTagMapping, TagGroup
from project_services.database.pg_connection import DBSession
from project_services.utils.public_tools import (
    RE_FAILED,
    result_json,
    RE_SUCCESS,
)
from project_services.database.redis_connection import redis_connection_method
from project_services.services.os_logs import LogSprint
from project_services.config import (
    PUZZLEVISION_DEPLOY_BASE_URL,
    PUZZLEOMNI_DEPLOY_BASE_URL,
    DEPLOY_REGISTER_URL,
    DEPLOY_UNLOAD_MODEL_URL,
    DEPLOY_LOAD_MODEL_URL
)
from project_services.services.unpuzzle_service import send_unpuzzle_register_request
from project_services.services.approve_service import process_service_register_approval


class UnPuzzleView(object):
    """
    UnPuzzle 模型部署视图类

    提供 UnPuzzle 模型的部署功能，包括：
    - 将服务信息写入数据库
    - 向 MCP 部署服务端发送注册请求
    """

    def __init__(self):
        """
        初始化 UnPuzzle_View 实例

        创建数据库会话和 Redis 连接
        """
        self._con = redis_connection_method()
        self.session01 = DBSession()

    def deploy_unpuzzle_model(self, body):
        """
        部署 UnPuzzle 模型

        Args:
            body (dict): 包含部署信息的字典，必须包含以下字段：
                - res_data: 包含组织信息和用户ID的数据结构
                    - org_info: 组织相关信息
                        - org_id (str): 组织ID
                    - user_id (str): 用户ID（即服务提供者）
                - server_name (str): 服务名称
                - server_desc (str): 服务描述
                - visibility (str): 可见性设置 (PUBLIC/SELF/ORG)
                - server_tag (list): 服务标签
                - logo_img (str): logo图片路径或标识
                - server_version (str): 服务版本号
                - model_weight_path (str): 模型权重路径
                - data_type (str): 数据类型
                - task_type (str): 任务类型

        Returns:
            dict: 标准响应结果，包含操作是否成功的标志及提示信息
        """
        try:
            # 获取用户和组织信息
            org_id = body["res_data"]["org_info"]["org_id"]
            user_id = body["res_data"]["user_id"]
            if user_id == "01khadjtm97q9c3dbpf7hd135f":
                base_url = PUZZLEOMNI_DEPLOY_BASE_URL
            else:
                base_url = PUZZLEVISION_DEPLOY_BASE_URL


            # 获取请求参数
            server_type = body.get("server_type", "")
            server_name = body.get("server_name", "")
            server_desc = body.get("server_desc", "")
            visibility = body.get("visibility", "PUBLIC")
            server_tag = body.get("server_tag", [])
            logo_img = body.get("logo_img", "")
            server_version = body.get("server_version", "1.0.0")
            model_weight_path = body.get("model_weight_path", "")
            model_config_path = body.get("model_config_path", None)
            data_type = body.get("data_type", "").upper()
            task_type = body.get("task_type", "").lower()
            extra_info = body.get("extra_info", {})

            # 根据 model_config_path 构建 model_config_path
            if not model_config_path:
                if model_weight_path:
                    model_weight_dir = os.path.dirname(model_weight_path)
                    parent_dir = os.path.dirname(model_weight_dir)
                    model_config_path = os.path.join(parent_dir, "model_config.yaml")

            # 参数校验
            if not server_name:
                return result_json(RE_FAILED, "服务名称不能为空")
            if not model_weight_path:
                return result_json(RE_FAILED, "模型权重路径不能为空")

            # 检查同组织内是否存在同名服务
            existing_service = (
                self.session01.query(ServiceTable)
                .filter(
                    ServiceTable.org_id == org_id,
                    ServiceTable.service_name == server_name,
                )
                .first()
            )

            if existing_service:
                return result_json(RE_FAILED, "组织内已存在同名服务")

            # 创建服务记录，状态为 DRAFT
            service_info = ServiceTable(
                org_id=org_id,
                provider_id=user_id,
                service_name=server_name,
                service_type=server_type,
                service_subtype=task_type,
                is_internal=True,
                description=server_desc,
                logo_img=logo_img,
                visibility=visibility,
                version=server_version,
                status="DRAFT",
                create_date=datetime.strftime(datetime.now(), "%Y-%m-%d %H:%M:%S"),
                update_date=datetime.strftime(datetime.now(), "%Y-%m-%d %H:%M:%S"),
                extra_info=extra_info
            )

            self.session01.add(service_info)
            self.session01.flush()

            service_id = service_info.service_id

            # 验证并绑定前端传入的服务标签
            if server_tag:
                existing_tags = (
                    self.session01.query(DomainTag.id)
                    .filter(DomainTag.id.in_(server_tag))
                    .all()
                )
                existing_ids = {t.id for t in existing_tags}
                invalid_ids = set(server_tag) - existing_ids
                if invalid_ids:
                    self.session01.rollback()
                    return result_json(
                        RE_FAILED, f"标签ID不存在: {list(invalid_ids)}"
                    )
                for tag_id in server_tag:
                    self.session01.add(
                        ServiceDomainTagMapping(
                            service_id=service_id, domain_tag_id=tag_id
                        )
                    )

            # 根据 data_type 自动绑定数据类型标签
            if data_type:
                data_type_group = (
                    self.session01.query(TagGroup)
                    .filter(TagGroup.group_key == "data_type")
                    .first()
                )
                if data_type_group:
                    data_type_tag = (
                        self.session01.query(DomainTag)
                        .filter(
                            DomainTag.group_id == data_type_group.id,
                            DomainTag.tag_value == data_type,
                        )
                        .first()
                    )
                    if data_type_tag:
                        if not server_tag or data_type_tag.id not in server_tag:
                            self.session01.add(
                                ServiceDomainTagMapping(
                                    service_id=service_id,
                                    domain_tag_id=data_type_tag.id,
                                )
                            )
                    else:
                        LogSprint.warning(
                            "data_type '%s' 在 data_type 标签分组中未找到对应标签，跳过自动绑定",
                            data_type,
                        )
                else:
                    LogSprint.warning(
                        "tag_groups 中未找到 group_key='data_type' 的分组，跳过自动绑定"
                    )

            # 向部署服务端发送注册请求
            success, response_data = send_unpuzzle_register_request(
                deploy_url=base_url + DEPLOY_REGISTER_URL,
                service_id=service_id,
                data_type=data_type,
                task_type=task_type,
                server_name=server_name,
                server_desc=server_desc,
                server_type=server_type,
                model_weight_path=model_weight_path,
                model_config_path=model_config_path,
            )

            if success:
                # 注册成功后，提交数据库事务
                self.session01.commit()
                return result_json(
                    RE_SUCCESS,
                    f"{server_type}模型部署请求已提交",
                    {"service_id": service_id, "register_response": response_data},
                )
            else:
                # 注册失败，回滚数据库事务
                self.session01.rollback()
                return result_json(RE_FAILED, response_data)

        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            self.session01.rollback()
            return result_json(RE_FAILED, f"部署 UnPuzzle 模型失败: {str(e)}")
        finally:
            self.session01.close()

    def handle_deploy_callback(self, body):
        """
        处理 UnPuzzle 部署回调

        接收 UnPuzzle 注册服务端部署成功后的回调通知，更新服务状态和相关信息

        Args:
            body (dict): 包含回调信息的字典，必须包含以下字段：
                - server_id (str): 服务ID
                - success (bool): 是否部署成功
                - message (str): 回调消息
                - server_url (str): 部署后的服务URL
                - credential_type (str): 凭证类型
                - secret_encrypted (str): 加密凭证

        Returns:
            dict: 标准响应结果，包含操作是否成功的标志及提示信息
        """
        try:
            # 获取回调参数
            server_id = body.get("server_id")
            success = body.get("success", False)
            message = body.get("message", "")
            server_url = body.get("server_url", "")
            credential_type = body.get("credential_type", "")
            secret_encrypted = body.get("secret_encrypted", "")

            # 参数校验
            if not server_id:
                return result_json(RE_FAILED, "server_id 不能为空")

            # 查找服务记录
            service_info = (
                self.session01.query(ServiceTable)
                .filter(ServiceTable.service_id == server_id)
                .first()
            )

            if not service_info:
                LogSprint.error(
                    f"UnPuzzle 回调失败: 未找到服务记录, server_id={server_id}"
                )
                return result_json(RE_FAILED, f"未找到服务记录: {server_id}")

            if success:
                service_info.model_status = "UNLOADED"
                service_info.service_url = server_url
                service_info.credential_type = credential_type
                service_info.secret_encrypted = secret_encrypted
                service_info.update_date = datetime.strftime(
                    datetime.now(), "%Y-%m-%d %H:%M:%S"
                )

                post_commit_actions = []
                process_service_register_approval(
                    service_info.provider_id,
                    service_info.org_id,
                    service_info,
                    post_commit_actions,
                )

                # 若服务所属组织为PuzzleOmni，自动为指定用户订阅该服务
                auto_subscribe_org_id = "01khaehgphp7bfstftezavm29f"
                auto_subscribe_user_id = "01khadjtm97q9c3dbpf7hd135f"
                if service_info.org_id == auto_subscribe_org_id:
                    existing_subscription = (
                        self.session01.query(UserServiceTable)
                        .filter(
                            UserServiceTable.service_id == service_info.service_id,
                            UserServiceTable.user_id == auto_subscribe_user_id,
                        )
                        .first()
                    )
                    if not existing_subscription:
                        new_subscription = UserServiceTable(
                            service_id=service_info.service_id,
                            user_id=auto_subscribe_user_id,
                            subscribe_status="APPROVED",
                            subscribe_date=datetime.strftime(
                                datetime.now(), "%Y-%m-%d %H:%M:%S"
                            ),
                        )
                        self.session01.add(new_subscription)
                        LogSprint.info(
                            f"自动订阅: 用户 {auto_subscribe_user_id} 已订阅服务 {service_info.service_id}"
                        )

                self.session01.commit()

                for action in post_commit_actions:
                    try:
                        action()
                    except Exception as e:
                        LogSprint.error("commit 后副作用执行失败: %s", str(e))

                LogSprint.info(
                    f"UnPuzzle 部署成功回调处理完成: server_id={server_id}, status={service_info.status}"
                )
                return result_json(
                    RE_SUCCESS,
                    "部署成功，服务已进入审批流程",
                    {
                        "server_id": server_id,
                        "status": service_info.status,
                        "model_status": "UNLOADED",
                    },
                )
            else:
                # 部署失败，删除 service_info 记录
                failed_server_id = server_id
                failed_status = service_info.status
                self.session01.delete(service_info)
                self.session01.commit()

                LogSprint.error(
                    f"UnPuzzle 部署失败回调: server_id={failed_server_id}, message={message}，已删除服务记录"
                )
                return result_json(
                    RE_FAILED,
                    f"部署失败: {message}",
                    {"server_id": failed_server_id, "status": failed_status},
                )

        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            self.session01.rollback()
            return result_json(RE_FAILED, f"处理部署回调失败: {str(e)}")
        finally:
            self.session01.close()

    def load_model(self, body):
        """
        加载 UnPuzzle 模型

        通过 service_id 查询 service_url，向 UnPuzzle 服务端发送加载模型请求

        Args:
            body (dict): 包含加载信息的字典，必须包含以下字段：
                - service_id (int): 服务ID

        Returns:
            dict: 标准响应结果，包含操作是否成功的标志及提示信息
        """
        try:
            # 获取请求参数
            service_id = body.get("service_id")

            user_id = body["res_data"]["user_id"]
            if user_id == "01khadjtm97q9c3dbpf7hd135f":
                base_url = PUZZLEOMNI_DEPLOY_BASE_URL
            else:
                base_url = PUZZLEVISION_DEPLOY_BASE_URL

            # 参数校验
            if not service_id:
                return result_json(RE_FAILED, "service_id 不能为空")

            # 查找服务记录
            service_info = (
                self.session01.query(ServiceTable)
                .filter(ServiceTable.service_id == service_id)
                .first()
            )

            if not service_info:
                LogSprint.error(
                    f"加载模型失败: 未找到服务记录, service_id={service_id}"
                )
                return result_json(RE_FAILED, f"未找到服务记录: {service_id}")

            if not service_info.is_internal:
                return result_json(RE_FAILED, "该服务不是内部部署服务，不支持加载模型")

            service_url = service_info.service_url
            if not service_url:
                return result_json(RE_FAILED, "服务URL为空，请先完成模型部署")

            if service_info.model_status == "LOADED":
                return result_json(RE_FAILED, "模型已处于加载状态")

            service_info.model_status = "LOADING"
            service_info.update_date = datetime.strftime(
                datetime.now(), "%Y-%m-%d %H:%M:%S"
            )
            self.session01.commit()

            # 向 UnPuzzle 服务端发送加载请求
            load_data = {"server_id": str(service_id)}
            LogSprint.info(f"UnPuzzle 加载模型请求数据: {load_data}")

            try:
                response = requests.post(
                    base_url + DEPLOY_LOAD_MODEL_URL,
                    json=load_data,
                    headers={"Content-Type": "application/json"},
                    timeout=60,
                )

                if response.status_code == 200:
                    response_data = response.json()
                    LogSprint.info(f"UnPuzzle 加载模型请求成功: {response_data}")

                    # 更新模型状态为已加载
                    service_info.model_status = "LOADED"
                    service_info.update_date = datetime.strftime(
                        datetime.now(), "%Y-%m-%d %H:%M:%S"
                    )
                    self.session01.commit()

                    return result_json(
                        RE_SUCCESS,
                        "模型加载成功",
                        {
                            "service_id": service_id,
                            "model_status": "LOADED",
                            "response": response_data,
                        },
                    )
                else:
                    # 加载失败，恢复模型状态
                    service_info.model_status = "FAILED"
                    service_info.update_date = datetime.strftime(
                        datetime.now(), "%Y-%m-%d %H:%M:%S"
                    )
                    self.session01.commit()

                    LogSprint.error(
                        f"UnPuzzle 加载模型失败, 状态码: {response.status_code}, 响应: {response.text}"
                    )
                    return result_json(RE_FAILED, f"加载模型失败: {response.text}")

            except requests.exceptions.Timeout:
                service_info.model_status = "FAILED"
                self.session01.commit()
                LogSprint.error("UnPuzzle 加载模型请求超时")
                return result_json(RE_FAILED, "加载模型请求超时，请稍后重试")
            except requests.exceptions.ConnectionError:
                service_info.model_status = "FAILED"
                self.session01.commit()
                LogSprint.error("UnPuzzle 服务端连接失败")
                return result_json(RE_FAILED, "无法连接到 UnPuzzle 服务端，请稍后重试")
            except Exception as req_e:
                service_info.model_status = "FAILED"
                self.session01.commit()
                LogSprint.error(f"UnPuzzle 加载模型请求异常: {str(req_e)}")
                return result_json(RE_FAILED, f"加载模型请求异常: {str(req_e)}")

        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            self.session01.rollback()
            return result_json(RE_FAILED, f"加载模型失败: {str(e)}")
        finally:
            self.session01.close()

    def unload_model(self, body):
        """
        卸载 UnPuzzle 模型

        通过 service_id 查询 service_url，向 UnPuzzle 服务端发送卸载模型请求

        Args:
            body (dict): 包含卸载信息的字典，必须包含以下字段：
                - service_id (int): 服务ID

        Returns:
            dict: 标准响应结果，包含操作是否成功的标志及提示信息
        """
        try:
            # 获取请求参数
            service_id = body.get("service_id")
            user_id = body["res_data"]["user_id"]
            if user_id == "01khadjtm97q9c3dbpf7hd135f":
                base_url = PUZZLEOMNI_DEPLOY_BASE_URL
            else:
                base_url = PUZZLEVISION_DEPLOY_BASE_URL

            # 参数校验
            if not service_id:
                return result_json(RE_FAILED, "service_id 不能为空")

            # 查找服务记录
            service_info = (
                self.session01.query(ServiceTable)
                .filter(ServiceTable.service_id == service_id)
                .first()
            )

            if not service_info:
                LogSprint.error(
                    f"卸载模型失败: 未找到服务记录, service_id={service_id}"
                )
                return result_json(RE_FAILED, f"未找到服务记录: {service_id}")

            if not service_info.is_internal:
                return result_json(RE_FAILED, "该服务不是内部部署服务，不支持卸载模型")

            service_url = service_info.service_url
            if not service_url:
                return result_json(RE_FAILED, "服务URL为空，请先完成模型部署")

            if service_info.model_status == "UNLOADED":
                return result_json(RE_FAILED, "模型已处于卸载状态")

            # 向 UnPuzzle 服务端发送卸载请求
            unload_data = {"server_id": str(service_id)}
            LogSprint.info(f"UnPuzzle 卸载模型请求数据: {unload_data}")

            try:
                response = requests.post(
                    base_url + DEPLOY_UNLOAD_MODEL_URL,
                    json=unload_data,
                    headers={"Content-Type": "application/json"},
                    timeout=60,
                )

                if response.status_code == 200:
                    response_data = response.json()
                    LogSprint.info(f"UnPuzzle 卸载模型请求成功: {response_data}")

                    # 更新模型状态为已卸载
                    service_info.model_status = "UNLOADED"
                    service_info.update_date = datetime.strftime(
                        datetime.now(), "%Y-%m-%d %H:%M:%S"
                    )
                    self.session01.commit()

                    return result_json(
                        RE_SUCCESS,
                        "模型卸载成功",
                        {
                            "service_id": service_id,
                            "model_status": "UNLOADED",
                            "response": response_data,
                        },
                    )
                else:
                    LogSprint.error(
                        f"UnPuzzle 卸载模型失败, 状态码: {response.status_code}, 响应: {response.text}"
                    )
                    return result_json(RE_FAILED, f"卸载模型失败: {response.text}")

            except requests.exceptions.Timeout:
                LogSprint.error("UnPuzzle 卸载模型请求超时")
                return result_json(RE_FAILED, "卸载模型请求超时，请稍后重试")
            except requests.exceptions.ConnectionError:
                LogSprint.error("UnPuzzle 服务端连接失败")
                return result_json(RE_FAILED, "无法连接到 UnPuzzle 服务端，请稍后重试")
            except Exception as req_e:
                LogSprint.error(f"UnPuzzle 卸载模型请求异常: {str(req_e)}")
                return result_json(RE_FAILED, f"卸载模型请求异常: {str(req_e)}")

        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            self.session01.rollback()
            return result_json(RE_FAILED, f"卸载模型失败: {str(e)}")
        finally:
            self.session01.close()

    def update_model_status(self, body):
        """
        更新 UnPuzzle 模型状态

        Args:
            body (dict): 包含更新信息的字典，必须包含以下字段：
                - service_id (int): 服务ID
                - model_status (str): 模型状态，可选值：
                    - UNLOADED: 未加载
                    - LOADING: 加载中
                    - LOADED: 已加载
                    - FAILED: 加载失败

        Returns:
            dict: 标准响应结果，包含操作是否成功的标志及提示信息
        """
        try:
            # 获取参数
            service_id = body.get("server_id")
            model_status = body.get("model_status")

            # 参数验证
            if not service_id:
                return result_json(RE_FAILED, "服务ID不能为空")

            if not model_status:
                return result_json(RE_FAILED, "模型状态不能为空")

            # 验证状态值
            valid_statuses = ["UNLOADED", "LOADING", "LOADED", "FAILED"]
            if model_status not in valid_statuses:
                return result_json(
                    RE_FAILED,
                    f"无效的模型状态，必须是以下之一: {', '.join(valid_statuses)}",
                )

            # 查询服务
            service = (
                self.session01.query(ServiceTable)
                .filter(ServiceTable.service_id == service_id)
                .first()
            )

            if not service:
                return result_json(RE_FAILED, f"服务ID {service_id} 不存在")

            if not service.is_internal:
                return result_json(RE_FAILED, "该服务不是内部部署服务，不支持更新模型状态")

            # 记录旧状态
            old_status = service.model_status

            # 更新状态
            service.model_status = model_status
            service.update_date = datetime.strftime(datetime.now(), "%Y-%m-%d %H:%M:%S")

            self.session01.commit()

            LogSprint.info(
                "更新服务 %s 的模型状态: %s -> %s",
                service_id,
                old_status or "None",
                model_status,
            )

            return result_json(
                RE_SUCCESS,
                "模型状态更新成功",
                {
                    "service_id": service_id,
                    "old_status": old_status,
                    "new_status": model_status,
                },
            )

        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            self.session01.rollback()
            return result_json(RE_FAILED, f"更新模型状态失败: {str(e)}")
        finally:
            self.session01.close()
