"""
外部调用MCP视图类
author: jiaodc
version: 2026-02-12
"""

from datetime import datetime
import traceback
import json
import ast
from sqlalchemy import or_
from project_services.services.apikey_service import _generate_pv_api_key
from project_services.models.service import UserServiceTable, ServiceTable, McpToolsTable
from project_services.utils.public_tools import (
    RE_FAILED,
    result_json,
    RE_SUCCESS,
)
from project_services.services.os_logs import LogSprint
from project_services.services.user_service import add_hide_user
from project_services.views.service_view import ServiceView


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
            user_id = body["user_id"]
            service_ids = body["service_ids"]
            pv_status = body["pv_status"]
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

    def pv_unsubscribe_mcp(self, body):
        """
        外部调用MCP取消订阅接口

        Args:
            body (dict): 请求体，包含取消订阅信息

        Returns:
            dict: 取消订阅结果
        """
        try:
            user_id = body["user_id"]
            service_ids = body["service_ids"]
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

    def pv_subscribe_mcp(self, body):
        """
        外部调用MCP订阅接口

        Args:
            body (dict): 请求体，包含订阅信息


        Returns:
            dict: 订阅结果
        """
        try:
            # 查看user_id 是否存在
            user_id = body["user_id"]
            user_email = body["user_email"]
            add_hide_user(user_id, user_email)  # 判断或创建隐藏用户

            api_key = body["api_key"]
            api_key2 = _generate_pv_api_key(user_id, api_key)  # 生成API key
            if api_key2 != api_key:
                api_key = api_key2
            else:
                api_key = ""
            service_ids = body["service_ids"]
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

    # def get_user_mcp_list(self, body):  #
    #     try:
    #         print(3333)
    #         page = body["page"]
    #         page_size = body["page_size"]
    #         user_id = body.get("user_id", "")
    #         hide_user_id = body.get("hide_user_id", "")
    #         # auth_code = body["auth_code"]
    #         indexs = body["indexs"]
    #         service_name = indexs.get("service_name", "")
    #         service_type = indexs.get("service_type", "")
    #         sub_status = indexs.get("sub_status", "已订阅")
    #         pv_status = indexs.get("pv_status", 1)  # 0:停用 1:启用
    #         hide_org_ids = self.get_org_id([hide_user_id])
    #         user_org_ids = self.get_org_id([user_id])
    #         org_ids = hide_org_ids + user_org_ids
    #
    #         # 根据用户ID获取出订阅的mcp
    #         _info = self.session01.query(UserServiceTable).filter(
    #             UserServiceTable.user_id.in_([user_id, hide_user_id]),
    #             UserServiceTable.status == "APPROVED").all()
    #         user_ser = {}
    #         mcp_ids = []
    #         for item1 in _info:
    #             mcp_ids.append(item1.service_id)
    #             user_ser[item1.service_id] = [item1.pv_status]
    #
    #         result = self.session01.query(ServiceTable).filter(
    #             or_(ServiceTable.org_id.in_(org_ids),
    #                 ServiceTable.visibility == "PUBLIC"),
    #             service_type.like("%" + service_type + "%"),
    #             ServiceTable.service_name.like("%" + service_name + "%"))
    #         file_count = result.count()
    #         result = result.offset((page - 1) * page_size).limit(page_size).all()
    #         _list = []
    #         for item2 in result:
    #             if item2.service_id in mcp_ids:
    #                 if sub_status == "未订阅":
    #                     continue
    #                 if item2.status == "RUNNING":
    #                     status = "已订阅"
    #                 else:
    #                     status = "维护中"
    #                 if pv_status == 1 and user_ser[item2.service_id][0] == 0:
    #                     continue
    #                 if pv_status == 0 and user_ser[item2.service_id][0] == 1:
    #                     continue
    #                 _list.append({
    #                     "service_id": item2.service_id,
    #                     "service_name": item2.service_name,
    #                     "service_tag": ast.literal_eval(item2.service_tag),  # 服务标签
    #                     "ser_tag_name": self.get_service_tag_name(ast.literal_eval(item2.service_tag)),
    #                     "logo_img": item2.logo_img,
    #                     "service_desc": item2.description,
    #                     # "service_url": item2.service_url,
    #                     "service_type": item2.service_type,
    #                     "version": item2.version,
    #                     "status": status,
    #                     "pv_status": user_ser[item2.service_id][0],
    #                     # "create_date": datetime.strftime(item2.create_date, "%Y-%m-%d %H:%M:%S")
    #                 })
    #             else:
    #                 if sub_status == "已订阅":
    #                     continue
    #                 if item2.status == "RUNNING":
    #                     status = "未订阅"
    #                 else:
    #                     status = "维护中"
    #                 _list.append({
    #                     "service_id": item2.service_id,
    #                     "service_name": item2.service_name,
    #                     "service_tag": ast.literal_eval(item2.service_tag),  # 服务标签
    #                     "ser_tag_name": self.get_service_tag_name(ast.literal_eval(item2.service_tag)),
    #                     "logo_img": item2.logo_img,
    #                     "service_desc": item2.description,
    #                     "service_url": item2.service_url,
    #                     "service_type": item2.service_type,
    #                     "version": item2.version,
    #                     "status": status,
    #                     "pv_status": 0,
    #                     # "create_date": datetime.strftime(item2.create_date, "%Y-%m-%d %H:%M:%S")
    #                 })
    #         data = {"page": page, "page_size": page_size, "total": file_count, "records": _list}
    #         print(data)
    #         return result_json(RE_SUCCESS, "获取公开MCP服务列表成功", data=data)
    #     except Exception as e:
    #         print(444)
    #         LogSprint.error("\033[1;31m 在%s的第%d行发生错误: %s \033[0m", __file__,
    #                         traceback.extract_stack()[-1].lineno, str(e), exc_info=True)
    #         return result_json(RE_FAILED, "获取公开MCP服务列表失败")
    #     finally:
    #         self.session01.close()

    def get_manage_mcp_list(self, body):  # 应用商店
        try:
            page = body["page"]
            page_size = body["page_size"]
            user_id = body.get("user_id", "")
            hide_user_id = body.get("hide_user_id", "")
            indexs = body["indexs"]
            service_name = indexs.get("service_name", "")
            service_type = indexs.get("service_type", "")
            sub_status = indexs.get("sub_status", "")
            pv_status = indexs.get("pv_status", 1)  # 0:停用 1:启用
            # hide_org_ids = self.get_org_id([hide_user_id])
            # user_org_ids = self.get_org_id([user_id])
            # org_ids = hide_org_ids + user_org_ids
            org_ids = self.get_org_id([hide_user_id]) + self.get_org_id([user_id])
            # 根据用户ID获取出订阅的mcp
            _info = (
                self.session01.query(UserServiceTable)
                .filter(
                    UserServiceTable.user_id.in_([user_id, hide_user_id]),
                    UserServiceTable.subscribe_status == "APPROVED",
                )
                .all()
            )
            user_ser = {}  #
            mcp_ids = []  #
            user_mcp = []
            org_mcp = []
            for item1 in _info:
                if item1.user_id == hide_user_id:
                    org_mcp.append(item1.service_id)
                if item1.user_id == user_id:
                    user_mcp.append(item1.service_id)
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
            _list = []
            for item2 in result:
                if item2.service_id in org_mcp:
                    source_type = "ORG"
                elif item2.service_id in user_mcp:
                    source_type = "USER"
                else:
                    source_type = ""

                if item2.service_id in mcp_ids:
                    if sub_status == "NOT_SUBSCRIBE":  # 未订阅
                        continue
                    if item2.status == "RUNNING":
                        status = "APPROVED"  # 已订阅
                    else:
                        status = "MAINTENANCE"  # 维护 中
                    if pv_status == 1 and user_ser[item2.service_id] == 0:
                        continue
                    if pv_status == 0 and user_ser[item2.service_id] == 1:
                        continue
                    service_tag_value = self._parse_service_tag(item2.service_tag)
                    _list.append(
                        {
                            "service_id": item2.service_id,
                            "service_name": item2.service_name,
                            "service_tag": service_tag_value,  # 服务标签
                            "ser_tag_name": self.get_service_tag_name(
                                service_tag_value
                            ),
                            "logo_img": item2.logo_img,
                            "source_type": source_type,
                            "service_desc": item2.description,
                            # "service_url": item2.service_url,
                            "service_type": item2.service_type,
                            "version": item2.version,
                            "status": status,
                            "pv_status": user_ser[item2.service_id],
                            "create_date": datetime.strftime(
                                item2.create_date, "%Y-%m-%d %H:%M:%S"
                            ),
                        }
                    )
                else:  # 未订阅 的 服务
                    if sub_status == "APPROVED":
                        continue
                    if item2.status == "RUNNING":
                        status = "NOT_SUBSCRIBE"
                    else:
                        status = "MAINTENANCE"
                    service_tag_value = self._parse_service_tag(item2.service_tag)
                    _list.append(
                        {
                            "service_id": item2.service_id,
                            "service_name": item2.service_name,
                            "service_tag": service_tag_value,  # 服务标签
                            "ser_tag_name": self.get_service_tag_name(
                                service_tag_value
                            ),
                            "logo_img": item2.logo_img,
                            "source_type": source_type,
                            "service_desc": item2.description,
                            "service_url": item2.service_url,
                            "service_type": item2.service_type,
                            "version": item2.version,
                            "status": status,
                            "pv_status": 0,
                            "create_date": datetime.strftime(
                                item2.create_date, "%Y-%m-%d %H:%M:%S"
                            ),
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

    def get_org_id(self, user_ids=[]):
        try:
            # from project_services.users_module.models import UsersTable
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

    def get_subscribe_mcp_list(self, body):  # 当作 模型列表
        try:
            page = body["page"]
            page_size = body["page_size"]
            user_id = body.get("user_id", "")
            hide_user_id = body.get("hide_user_id", "")
            indexs = body["indexs"]
            service_name = indexs.get("service_name", "")
            service_type = indexs.get("service_type", "")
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

    def get_api_key(self, body):
        try:
            pass
        except Exception as e:
            LogSprint.error(
                "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "获取MCP服务API列表失败")
        finally:
            self.session01.close()
