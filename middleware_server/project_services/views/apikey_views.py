#!/usr/bin python
# -*- coding:utf-8-*-
"""
author: the Dawn
date: 2025/12/09
API密钥视图模块
    提供API密钥的增删改查、认证和使用统计等功能，包括：
    1. 获取API密钥列表
    2. 创建新的API密钥
    3. 更新API密钥速率限制
    4. 删除API密钥
    5. 获取API密钥使用情况统计
    6. API密钥认证和授权
    7. 处理API调用日志回调
"""

import ast
import json
import time
import _thread
import traceback
from datetime import datetime, timedelta
from sqlalchemy import func
from sqlalchemy import or_, and_

from project_services.services.apikey_service import (
    _apikey_call_log,
    _response_log,
    _user_api_call_log,
    NOT_EDIT_API_KEY,
)
from project_services.models.apikey import ApiKeysTable
from project_services.schema.user_service_tools_view import (
    t_user_service_tools_view,
)
from project_services.models.service import McpToolsTable, ServiceTable
from project_services.database.pg_connection import DBSession, AK_DBSession
from project_services.utils.public_tools import (
    RE_EXCEPT,
    RE_SUCCESS,
    result_json,
    make_now_datetime,
    generate_ulid,
)
from project_services.database.redis_connection import redis_connection_method
from project_services.models.system_config import UserApiCallLogsTable
from project_services.services.os_logs import LogSprint
from project_services.services.user_service import (
    get_ak_table,
    create_table_if_not_exists,
)


class ApikeyViews(object):
    """
    API密钥视图类

    提供API密钥的增删改查、认证和使用统计等功能
    """

    def __init__(self):
        """
        初始化ApikeyViews实例

        创建数据库会话和Redis连接

        Args:
            无

        Returns:
            无
        """
        self._con = redis_connection_method()
        self.session01 = DBSession()
        self.ak_session = AK_DBSession()

    def apikey_list(self, body):
        """
        获取API密钥列表

        根据用户ID和查询条件获取API密钥列表，支持分页查询

        Args:
            body: 请求参数，包含user_id、title、page、page_size等
                - user_id: 用户ID，通过body['res_data']['user_id']获取
                - title: 查询关键词，可选
                - page: 页码，默认1
                - page_size: 每页数量，默认100

        Returns:
            JSON格式的响应结果，包含API密钥列表数据
        """
        try:
            title = "%" + body.get("title", "") + "%"
            page = body.get("page", 1)
            page_size = body.get("page_size", 100)
            page_num = (page - 1) * page_size
            temp_list = (
                self.session01.query(ApiKeysTable)
                .filter(ApiKeysTable.user_id == body["res_data"]["user_id"])
                .filter(ApiKeysTable.name.like(title))
                .filter(ApiKeysTable.status != "deleted")
                .order_by(ApiKeysTable.api_key_id.desc())
                .offset(page_num)
                .limit(page_size)
                .all()
            )
            total = (
                self.session01.query(ApiKeysTable)
                .filter(ApiKeysTable.user_id == body["res_data"]["user_id"])
                .filter(ApiKeysTable.status != "deleted")
                .filter(ApiKeysTable.name.like(title))
                .count()
            )
            data_list = []
            UserTable = get_ak_table(body["res_data"]["user_id"])
            for item in temp_list:
                temp = item.__dict__
                temp.pop("_sa_instance_state")
                temp001 = (
                    self.ak_session.query(UserTable)
                    .filter(UserTable.c.api_key_id == temp["api_key_id"])
                    .order_by(UserTable.c.request_time.desc())
                    .first()
                )
                if temp001:
                    temp["update_date"] = temp001.request_time
                data_list.append(temp)
            data = {
                "page": page,
                "page_size": page_size,
                "total": total,
                "records": data_list,
            }
            return result_json(RE_SUCCESS, "查询成功", data)
        except Exception as e:
            print(e.__str__())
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

    def create_apikey(self, body):
        """
        创建API密钥

        根据用户ID和名称创建新的API密钥

        Args:
            body: 请求参数，包含user_id和name
                - user_id: 用户ID，通过body['res_data']['user_id']获取
                - name: API密钥名称

        Returns:
            JSON格式的响应结果，包含新创建的API密钥
        """
        try:
            name = body["name"]
            user_id = body["res_data"]["user_id"]
            role_info = body["res_data"]["role_info"]
            role_list = [item["role_identity"] for item in role_info]
            if "admin" in role_list:
                return result_json(RE_EXCEPT, "超管无法创建apikey")
            temp01 = (
                self.session01.query(ApiKeysTable)
                .filter(ApiKeysTable.user_id == user_id)
                .filter(ApiKeysTable.name == name)
                .filter(ApiKeysTable.status != "deleted")
                .first()
            )
            if temp01:
                return result_json(RE_EXCEPT, "名称已存在")
            apikey = "ak_" + generate_ulid()
            new_key = ApiKeysTable(
                name=name,
                user_id=user_id,
                key_hash="",
                masked_key=apikey,
                status="enable",
                rate_limit=500,
                create_date=make_now_datetime(),
                update_date=make_now_datetime(),
            )
            self.session01.add(new_key)
            self.session01.commit()
            return result_json(RE_SUCCESS, "创建成功", apikey)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "创建异常")
        finally:
            self.session01.close()

    def update_apikey_rate(self, body):
        """
        更新API密钥速率限制

        根据API密钥ID和用户ID更新API密钥的速率限制

        Args:
            body: 请求参数，包含user_id、api_key_id和rate_limit
                - user_id: 用户ID，通过body['res_data']['user_id']获取
                - api_key_id: API密钥ID
                - rate_limit: 新的速率限制值

        Returns:
            JSON格式的响应结果，包含更新结果信息
        """
        try:
            key_id = body["api_key_id"]
            user_id = body["res_data"]["user_id"]
            rate_limit = body["rate_limit"]
            self.session01.query(ApiKeysTable).filter(
                ApiKeysTable.api_key_id == key_id
            ).filter(ApiKeysTable.user_id == user_id).update(
                {"rate_limit": rate_limit, "update_date": make_now_datetime()}
            )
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
            return result_json(RE_EXCEPT, "修改异常")
        finally:
            self.session01.close()

    def delete_apikey(self, body):
        """
        删除API密钥

        根据API密钥ID和用户ID删除API密钥（软删除）

        Args:
            body: 请求参数，包含user_id和api_key_id
                - user_id: 用户ID，通过body['res_data']['user_id']获取
                - api_key_id: API密钥ID

        Returns:
            JSON格式的响应结果，包含删除结果信息
        """
        try:
            key_id = body["api_key_id"]
            user_id = body["res_data"]["user_id"]
            temp = (
                self.session01.query(ApiKeysTable)
                .filter(ApiKeysTable.api_key_id == key_id)
                .filter(ApiKeysTable.user_id == user_id)
                .first()
            )
            if temp.name in NOT_EDIT_API_KEY:
                return result_json(RE_EXCEPT, "系统内置密钥无法删除")
            self.session01.query(ApiKeysTable).filter(
                ApiKeysTable.api_key_id == key_id
            ).filter(ApiKeysTable.user_id == user_id).update({"status": "deleted"})
            self.session01.commit()
            return result_json(RE_SUCCESS, "删除成功")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "删除异常")
        finally:
            self.session01.close()

    def get_apikey_usage(self, body):
        """
        获取API密钥使用情况

        根据API密钥ID、用户ID和天数获取API密钥的使用统计数据

        Args:
            body: 请求参数，包含user_id、api_key_id和days
                - user_id: 用户ID，通过body['res_data']['user_id']获取
                - api_key_id: API密钥ID
                - days: 统计天数

        Returns:
            JSON格式的响应结果，包含API密钥使用情况统计数据
        """
        try:
            api_key_id = body["api_key_id"]
            user_id = body["res_data"]["user_id"]
            days = body["days"]
            # 计算日期范围
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days - 1)
            # 将日期转换为字符串格式
            start_date_str = start_date.strftime("%Y-%m-%d")
            end_date_str = end_date.strftime("%Y-%m-%d")
            # 使用数据库聚合查询，按日期分组统计
            result = (
                self.session01.query(
                    UserApiCallLogsTable.create_date,
                    func.sum(UserApiCallLogsTable.num).label("total_calls"),
                    func.sum(UserApiCallLogsTable.failed_num).label("failed_calls"),
                )
                .filter(
                    UserApiCallLogsTable.api_key_id == api_key_id,
                    UserApiCallLogsTable.user_id == user_id,
                    UserApiCallLogsTable.create_date >= start_date_str,
                    UserApiCallLogsTable.create_date <= end_date_str,
                )
                .group_by(UserApiCallLogsTable.create_date)
                .all()
            )
            # 将查询结果转换为字典
            date_stats = {}
            for row in result:
                date_str = row.create_date
                total_calls = row.total_calls or 0
                failed_calls = row.failed_calls or 0
                success_calls = total_calls - failed_calls

                date_stats[date_str] = {
                    "total_calls": total_calls,
                    "failed_calls": failed_calls,
                    "success_calls": success_calls,
                    "success_rate": round(success_calls / total_calls * 100, 2)
                    if total_calls > 0
                    else 0,
                }

            # 构建完整日期范围的数据
            data = []
            current_date = start_date
            total_nums = 0
            failed_nums = 0
            while current_date <= end_date:
                date_str = current_date.strftime("%Y-%m-%d")
                if date_str in date_stats:
                    stats = date_stats[date_str]
                    total_nums += stats["total_calls"]
                    failed_nums += stats["failed_calls"]
                    data.append(
                        {
                            "date": date_str,
                            "total_calls": stats["total_calls"],
                            "failed_calls": stats["failed_calls"],
                            "success_calls": stats["success_calls"],
                            "success_rate": stats["success_rate"],
                        }
                    )
                else:
                    # 如果没有数据，返回0值
                    data.append(
                        {
                            "date": date_str,
                            "total_calls": 0,
                            "failed_calls": 0,
                            "success_calls": 0,
                            "success_rate": 0,
                        }
                    )
                current_date += timedelta(days=1)
            result = {
                "total_nums": total_nums,
                "failed_nums": failed_nums,
                "success_nums": total_nums - failed_nums,
                "success_rate": round((total_nums - failed_nums) / total_nums * 100, 2)
                if total_nums > 0
                else 0,
                "data": data,
            }
            return result_json(RE_SUCCESS, "获取成功", result)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "获取异常")
        finally:
            self.session01.close()

    def apikey_auth(self, body):
        """
        API密钥认证

        验证API密钥的有效性，并根据请求方法返回相应数据

        Args:
            body: 请求参数，包含apikey、request_mothod和tool_name
                - apikey: API密钥
                - request_mothod: 请求方法，如'tools/list'或'tools/call'
                - tool_name: 工具名称，可选

        Returns:
            JSON格式的响应结果，包含认证结果或请求的数据
        """
        try:
            apikey = body["apikey"]
            request_mothod = body.get("request_method", "")
            tool_name = body.get("tool_name", "")
            # 首先获取apikey信息
            apikey_info = (
                self.session01.query(ApiKeysTable)
                .filter(ApiKeysTable.masked_key == apikey)
                .filter(ApiKeysTable.status == "enable")
                .first()
            )
            if not apikey_info:
                return result_json(RE_EXCEPT, "apikey不可用")
            user_id = apikey_info.user_id
            if request_mothod == "tools/list":
                temp_list = (
                    self.session01.query(t_user_service_tools_view)
                    .filter(t_user_service_tools_view.c.user_id == user_id)
                    .filter(t_user_service_tools_view.c.subscribe_status == "APPROVED")
                    .filter(
                        or_(
                            t_user_service_tools_view.c.service_type == "mcp",
                            t_user_service_tools_view.c.service_type == "unpuzzle_mcp"
                        )
                    )
                    .filter(
                        or_(
                            t_user_service_tools_view.c.server_status == "RUNNING",
                            t_user_service_tools_view.c.server_status == "APPROVED",
                        )
                    )
                    .all()
                )
                tools = []
                for item in temp_list:
                    temp01 = dict(item._mapping)
                    tool_info = {
                        "tool_id": temp01["tool_id"],
                        "tool_name": temp01["tool_name"]
                        + "_"
                        + str(temp01["service_id"]),
                        "tool_original_name": temp01["tool_name"],
                        "tool_desc": temp01["tool_desc"],
                        "input_schema": json.loads(temp01["input_schema"]),
                        "output_schema": json.loads(temp01["output_schema"]),
                    }
                    tools.append(tool_info)
                return result_json(RE_SUCCESS, "获取成功", tools)
            elif request_mothod == "tools/call":
                # 判断是否到每分钟最大调用次数
                if not self._check_sliding_window_rate_limit(
                    apikey, apikey_info.rate_limit
                ):
                    return result_json(RE_EXCEPT, "每分钟调用次数已达上限")
                # 获取工具对应的服务id
                tool_list = tool_name.split("_")
                service_id = tool_list[-1]
                temp_info = (
                    self.session01.query(t_user_service_tools_view)
                    .filter(t_user_service_tools_view.c.service_id == service_id)
                    .first()
                )
                service_info = {
                    "service_id": temp_info.service_id,
                    "service_url": temp_info.service_url,
                    "credential_type": temp_info.credential_type,
                    "secret_encrypted": temp_info.secret_encrypted,
                    "tool_original_name": temp_info.tool_name,
                }
                return result_json(RE_SUCCESS, "获取成功", service_info)
            elif request_mothod == "llm/call":
                # 判断是否到每分钟最大调用次数
                if not self._check_sliding_window_rate_limit(
                    apikey, apikey_info.rate_limit
                ):
                    return result_json(RE_EXCEPT, "每分钟调用次数已达上限")
                # 根据 service_name 查询服务信息
                temp_info = (
                    self.session01.query(t_user_service_tools_view)
                    .filter(t_user_service_tools_view.c.user_id == user_id)
                    .filter(t_user_service_tools_view.c.subscribe_status == "APPROVED")
                    .filter(t_user_service_tools_view.c.service_name == tool_name)
                    .filter(
                        t_user_service_tools_view.c.service_type.in_(("vlm", "llm"))
                    )
                    .first()
                )
                if not temp_info:
                    return result_json(RE_EXCEPT, f"未找到已订阅的服务: {tool_name}")
                service_info = {
                    "service_id": temp_info.service_id,
                    "service_name": temp_info.service_name,
                    "service_url": temp_info.service_url,
                    "credential_type": temp_info.credential_type,
                    "secret_encrypted": temp_info.secret_encrypted,
                }
                return result_json(RE_SUCCESS, "获取成功", service_info)
            else:
                return result_json(RE_SUCCESS, "通过")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "校验异常")
        finally:
            self.session01.close()

    def api_call_log_callback(self, body):
        """
        API调用日志回调

        处理API调用日志回调请求，记录调用日志

        Args:
            body: 请求参数，包含apikey、response_msec、request_params等
                - apikey: API密钥
                - response_msec: 响应时间（毫秒）
                - request_params: 请求参数
                - request_time: 请求时间
                - response_code: 响应代码
                - error_type: 错误类型
                - service_id: 服务ID
                - tool_name: 工具名称

        Returns:
            JSON格式的响应结果，包含日志处理结果信息
        """
        try:

            apikey = body["apikey"]
            temp01 = (
                self.session01.query(ApiKeysTable)
                .filter(ApiKeysTable.masked_key == apikey)
                .first()
            )
            if not temp01:
                return result_json(RE_EXCEPT, "apikey不存在")
            log_info = {
                "api_key_id": temp01.api_key_id,
                "user_id": temp01.user_id,
                "response_msec": body.get("response_msec", 0),
                "request_method": "tools/call",
                "request_params": body.get("request_params", {}),
                "request_time": body.get("request_time", make_now_datetime()),
                "response_code": body.get("response_code", ""),
                "error_type": body.get("error_type", 0),
                "service_id": body.get("service_id", ""),
                "tool_name": body.get("tool_name", ""),
            }
            # 先查询服务类型
            service_info = (
                self.session01.query(ServiceTable)
                .filter(ServiceTable.service_id == log_info["service_id"])
                .first()
            )
            if not service_info:
                return result_json(RE_EXCEPT, "服务不存在")

            # 仅 mcp 和 unpuzzle_mcp 类型需要查询工具表
            if service_info.service_type in ("mcp", "unpuzzle_mcp"):
                temp02 = (
                    self.session01.query(McpToolsTable)
                    .filter(McpToolsTable.service_id == log_info["service_id"])
                    .filter(McpToolsTable.tool_name == log_info["tool_name"])
                    .first()
                )
                if not temp02:
                    return result_json(RE_EXCEPT, "工具不存在")
                log_info["tool_id"] = temp02.tool_id
            else:
                # vlm/llm 类型服务无工具 ID
                log_info["tool_id"] = None
            _thread.start_new_thread(_apikey_call_log, (log_info,))
            _thread.start_new_thread(_response_log, (log_info,))
            _thread.start_new_thread(_user_api_call_log, (log_info,))
            return result_json(RE_SUCCESS, "处理成功")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "处理异常")
        finally:
            self.session01.close()

    def _check_sliding_window_rate_limit(self, hash_key, rate_limit):
        """
        滑动窗口速率限制检查

        使用Redis实现滑动窗口算法，检查API密钥的调用速率是否超过限制

        Args:
            hash_key: API密钥
            rate_limit: 速率限制值（每分钟最大调用次数）

        Returns:
            bool: 如果调用速率未超过限制返回True，否则返回False
        """
        apikey = hash_key
        window_seconds = 60  # 1分钟窗口
        if rate_limit <= 0:
            return True
        current_time = int(time.time())
        window_start = current_time - window_seconds
        redis_key = f"api:sliding_window:{apikey}"
        try:
            pipe = self._con.pipeline()
            pipe.zremrangebyscore(redis_key, 0, window_start)
            pipe.zcard(redis_key)
            pipe_result = pipe.execute()
            current_count = pipe_result[1]  # zcard的结果
            if current_count >= rate_limit:
                return False
            pipe2 = self._con.pipeline()
            pipe2.zadd(redis_key, {str(current_time): current_time})
            pipe2.expire(redis_key, window_seconds + 1)  # 设置过期时间
            pipe2.zcard(redis_key)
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
