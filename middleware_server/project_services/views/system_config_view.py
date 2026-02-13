"""

author: WuZhengJin

date: 2025/12/09

系统配置视图模块

包含控制台统计功能，提供各种系统统计数据，主要包括：
1. 服务各状态统计（订阅量、在线数、维护数、待审核数、驳回数、已停用数）
2. MCP服务访问量趋势（最近7天的访问量趋势）
3. 服务状态统计（在线数、维护数、停用数）
4. API响应时间分布统计
5. 系统资源使用情况统计

所有统计功能均支持多角色权限控制（管理员、组织管理员、服务提供者、普通用户），根据不同角色返回相应范围内的统计数据。

"""

import traceback
from datetime import datetime, timedelta, time

from sqlalchemy import func

from project_services.models.approve import ApprovalTable
from project_services.models.service import ServiceTable, UserServiceTable
from project_services.database.pg_connection import DBSession
from project_services.utils.public_tools import result_json, RE_SUCCESS, RE_EXCEPT

from project_services.models.system_config import (
    UserApiCallLogsTable,
    ResponseTimeLogsTable,
)
from project_services.services.os_logs import LogSprint
from project_services.models.user import UsersTable


class ConsoleStatistics(object):
    """
    控制台统计类，用于提供各种系统统计数据
    """

    def __init__(self):
        """
        初始化ConsoleStatistics类
        """
        self.session01 = DBSession()

    def servers_statistics(self, body):
        """
        服务各状态统计

        Args:
            body: 请求体，包含当前用户角色和用户信息

        Returns:
            dict: 服务各状态统计结果，包含订阅量、在线数、维护数等信息
        """
        try:
            current_role = body["current_role"]
            user_id = body["res_data"]["user_id"]
            if current_role == "admin":
                # 服务订阅量，统计所有审核通过的服务订阅数
                subscription_count = (
                    self.session01.query(UserServiceTable)
                    .filter(UserServiceTable.subscribe_status == "APPROVED")
                    .count()
                )
                # 服务在线数量，统计所有在线的服务
                online_count = (
                    self.session01.query(ServiceTable)
                    .filter(ServiceTable.status == "RUNNING")
                    .count()
                )
                # 服务维护数量，统计所有处于维护状态的服务
                maintenance_count = (
                    self.session01.query(ServiceTable)
                    .filter(ServiceTable.status == "MAINTENANCE")
                    .count()
                )
                # 待审核数，统计组织注册待审核数
                pending_count = (
                    self.session01.query(ApprovalTable)
                    .filter(
                        ApprovalTable.status == "PENDING",
                        ApprovalTable.req_type == "org_register",
                    )
                    .count()
                )
                # 驳回数，最近一个月，驳回的注册申请
                month_ago_date = (datetime.now() - timedelta(days=30)).date()
                month_ago = f"{month_ago_date} 00:00:00"
                rejected_count = (
                    self.session01.query(ApprovalTable)
                    .filter(
                        ApprovalTable.status == "REJECTED",
                        ApprovalTable.reviewed_date >= month_ago,
                        ApprovalTable.req_type == "org_register",
                    )
                    .count()
                )
                # 已停用数，整个平台已停用的服务数
                stop_count = (
                    self.session01.query(ServiceTable)
                    .filter(ServiceTable.status == "STOPPED")
                    .count()
                )
                server_info = {
                    "subscription_count": subscription_count,
                    "online_count": online_count,
                    "maintenance_count": maintenance_count,
                    "pending_count": pending_count,
                    "rejected_count": rejected_count,
                    "stop_count": stop_count,
                }
                return result_json(RE_SUCCESS, "服务各状态统计", server_info)
            elif current_role == "org_admin":
                # 服务订阅量，组织内所有服务的订阅量
                org_id = (
                    self.session01.query(UsersTable)
                    .filter(UsersTable.user_id == user_id)
                    .first()
                    .org_id
                )
                servers = (
                    self.session01.query(ServiceTable)
                    .filter(ServiceTable.org_id == org_id)
                    .all()
                )
                server_ids = [item.service_id for item in servers]
                subscription_count = (
                    self.session01.query(UserServiceTable)
                    .filter(
                        UserServiceTable.service_id.in_(server_ids),
                        UserServiceTable.subscribe_status == "APPROVED",
                    )
                    .count()
                )
                # 服务在线数量，组织内运行中的服务
                online_count = (
                    self.session01.query(ServiceTable)
                    .filter(
                        ServiceTable.org_id == org_id, ServiceTable.status == "RUNNING"
                    )
                    .count()
                )
                # 服务维护数量，组织内维护中的服务
                maintenance_count = (
                    self.session01.query(ServiceTable)
                    .filter(
                        ServiceTable.org_id == org_id,
                        ServiceTable.status == "MAINTENANCE",
                    )
                    .count()
                )
                # 待审核数，统计组织内待审核的服务
                pending_count = (
                    self.session01.query(ServiceTable)
                    .filter(
                        ServiceTable.status == "PENDING",
                        ServiceTable.org_id == org_id,
                    )
                    .count()
                )
                # 驳回数，最近一个月，驳回的订阅申请，驳回的创建MCP服务申请
                month_ago_date = (datetime.now() - timedelta(days=30)).date()
                month_ago = f"{month_ago_date} 00:00:00"
                rejected_subscription_count = (
                    self.session01.query(ApprovalTable)
                    .filter(
                        ApprovalTable.status == "REJECTED",
                        ApprovalTable.reviewed_by == user_id,
                        ApprovalTable.reviewed_date >= month_ago,
                        ApprovalTable.req_type == "service_register",
                    )
                    .count()
                )
                rejected_service_count = (
                    self.session01.query(ApprovalTable)
                    .filter(
                        ApprovalTable.status == "REJECTED",
                        ApprovalTable.reviewed_by == user_id,
                        ApprovalTable.reviewed_date >= month_ago,
                        ApprovalTable.req_type == "service_register",
                    )
                    .count()
                )
                rejected_count = rejected_subscription_count + rejected_service_count
                # 已停用数，组织内已停用的服务数
                stop_count = (
                    self.session01.query(ServiceTable)
                    .filter(
                        ServiceTable.org_id == org_id, ServiceTable.status == "STOPPED"
                    )
                    .count()
                )
                server_info = {
                    "subscription_count": subscription_count,
                    "online_count": online_count,
                    "maintenance_count": maintenance_count,
                    "pending_count": pending_count,
                    "rejected_count": rejected_count,
                    "stop_count": stop_count,
                }
                return result_json(RE_SUCCESS, "服务各状态统计", server_info)
            elif current_role == "service_provider":
                # 服务订阅量，创建的服务的订阅量
                services = (
                    self.session01.query(ServiceTable)
                    .filter(ServiceTable.provider_id == user_id)
                    .all()
                )
                server_ids = [item.service_id for item in services]
                subscription_count = (
                    self.session01.query(UserServiceTable)
                    .filter(
                        UserServiceTable.service_id.in_(server_ids),
                        UserServiceTable.subscribe_status == "APPROVED",
                    )
                    .count()
                )
                # 服务在线数量，创建的运行中的服务
                online_count = (
                    self.session01.query(ServiceTable)
                    .filter(
                        ServiceTable.provider_id == user_id,
                        ServiceTable.status == "RUNNING",
                    )
                    .count()
                )
                # 服务维护数量，创建的维护中的服务
                maintenance_count = (
                    self.session01.query(ServiceTable)
                    .filter(
                        ServiceTable.provider_id == user_id,
                        ServiceTable.status == "MAINTENANCE",
                    )
                    .count()
                )
                # 待审核数，创建的待审核的服务
                pending_count = (
                    self.session01.query(ServiceTable)
                    .filter(
                        ServiceTable.status == "PENDING",
                        ServiceTable.provider_id == user_id,
                    )
                    .count()
                )
                # 创建被驳回的服务，最近一个月
                month_ago_date = (datetime.now() - timedelta(days=30)).date()
                month_ago = f"{month_ago_date} 00:00:00"
                rejected_count = (
                    self.session01.query(ApprovalTable)
                    .filter(
                        ApprovalTable.status == "REJECTED",
                        ApprovalTable.reviewed_by == user_id,
                        ApprovalTable.reviewed_date >= month_ago,
                        ApprovalTable.req_type == "service_register",
                    )
                    .count()
                )
                # 已停用数，创建的已停用的服务
                stop_count = (
                    self.session01.query(ServiceTable)
                    .filter(
                        ServiceTable.provider_id == user_id,
                        ServiceTable.status == "STOPPED",
                    )
                    .count()
                )
                server_info = {
                    "subscription_count": subscription_count,
                    "online_count": online_count,
                    "maintenance_count": maintenance_count,
                    "pending_count": pending_count,
                    "rejected_count": rejected_count,
                    "stop_count": stop_count,
                }
                return result_json(RE_SUCCESS, "服务各状态统计", server_info)
            elif current_role == "user":
                # 服务订阅量，订阅的服务数量
                subscription_count = (
                    self.session01.query(UserServiceTable)
                    .filter(
                        UserServiceTable.user_id == user_id,
                        UserServiceTable.subscribe_status == "APPROVED",
                    )
                    .count()
                )
                # 服务在线数量，已订阅运行中的服务数量
                servers = (
                    self.session01.query(UserServiceTable)
                    .filter(
                        UserServiceTable.user_id == user_id,
                        UserServiceTable.subscribe_status == "APPROVED",
                    )
                    .all()
                )
                server_ids = [item.service_id for item in servers]
                online_count = (
                    self.session01.query(ServiceTable)
                    .filter(
                        ServiceTable.service_id.in_(server_ids),
                        ServiceTable.status == "RUNNING",
                    )
                    .count()
                )
                # 服务维护数量，已订阅的维护中的服务数量
                maintenance_count = (
                    self.session01.query(ServiceTable)
                    .filter(
                        ServiceTable.service_id.in_(server_ids),
                        ServiceTable.status == "MAINTENANCE",
                    )
                    .count()
                )
                # 待审核数，待审核的订阅服务数量
                pending_count = (
                    self.session01.query(UserServiceTable)
                    .filter(
                        UserServiceTable.user_id == user_id,
                        UserServiceTable.subscribe_status == "PENDING",
                    )
                    .count()
                )
                # 被驳回的订阅，最近一个月
                month_ago_date = (datetime.now() - timedelta(days=30)).date()
                month_ago = f"{month_ago_date} 00:00:00"
                rejected_count = (
                    self.session01.query(UserServiceTable)
                    .filter(
                        UserServiceTable.subscribe_status == "REJECTED",
                        UserServiceTable.user_id == user_id,
                    )
                    .count()
                )
                # 已停用数，已订阅的已停用的服务数量
                stop_count = (
                    self.session01.query(ServiceTable)
                    .filter(
                        ServiceTable.service_id.in_(server_ids),
                        ServiceTable.status == "STOPPED",
                    )
                    .count()
                )
                server_info = {
                    "subscription_count": subscription_count,
                    "online_count": online_count,
                    "maintenance_count": maintenance_count,
                    "pending_count": pending_count,
                    "rejected_count": rejected_count,
                    "stop_count": stop_count,
                }
                return result_json(RE_SUCCESS, "服务各状态统计", server_info)
            else:
                return result_json(RE_EXCEPT, "角色错误")
        except Exception as e:
            print(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
            )
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "获取服务各状态统计异常")
        finally:
            self.session01.close()

    def server_page_view(self, body):
        """
        MCP服务访问量趋势

        Args:
            body: 请求体，包含当前用户角色和用户信息

        Returns:
            dict: MCP服务访问量趋势数据，包含最近7天的访问量趋势
        """
        try:
            user_id = body["res_data"]["user_id"]
            org_id = body["res_data"]["org_info"]["org_id"]
            current_role = body["current_role"]
            seven_date_ago_str = (datetime.now().date() - timedelta(days=6)).strftime(
                "%Y-%m-%d"
            )
            seven_date_ago = datetime.now().date() - timedelta(days=6)
            res_data = {}
            x_data = []
            total_y_data = []
            total_server_data = []
            if current_role == "admin":
                four_server = (
                    self.session01.query(
                        UserApiCallLogsTable.mcp_id,
                        func.sum(UserApiCallLogsTable.num).label("total_num"),
                    )
                    .filter(UserApiCallLogsTable.create_date >= seven_date_ago_str)
                    .group_by(UserApiCallLogsTable.mcp_id)
                    .order_by(func.sum(UserApiCallLogsTable.num).desc())
                    .limit(4)
                    .all()
                )
            elif current_role == "org_admin":
                servers = (
                    self.session01.query(ServiceTable)
                    .filter(ServiceTable.org_id == org_id)
                    .all()
                )
                server_ids = [item.service_id for item in servers]
                four_server = (
                    self.session01.query(
                        UserApiCallLogsTable.mcp_id,
                        func.sum(UserApiCallLogsTable.num).label("total_num"),
                    )
                    .filter(
                        UserApiCallLogsTable.create_date >= seven_date_ago_str,
                        UserApiCallLogsTable.mcp_id.in_(server_ids),
                    )
                    .group_by(UserApiCallLogsTable.mcp_id)
                    .order_by(func.sum(UserApiCallLogsTable.num).desc())
                    .limit(4)
                    .all()
                )
            elif current_role == "service_provider":
                servers = (
                    self.session01.query(ServiceTable)
                    .filter(ServiceTable.provider_id == user_id)
                    .all()
                )
                server_ids = [item.service_id for item in servers]
                four_server = (
                    self.session01.query(
                        UserApiCallLogsTable.mcp_id,
                        func.sum(UserApiCallLogsTable.num).label("total_num"),
                    )
                    .filter(
                        UserApiCallLogsTable.create_date >= seven_date_ago_str,
                        UserApiCallLogsTable.mcp_id.in_(server_ids),
                    )
                    .group_by(UserApiCallLogsTable.mcp_id)
                    .order_by(func.sum(UserApiCallLogsTable.num).desc())
                    .limit(4)
                    .all()
                )
            elif current_role == "user":
                servers = (
                    self.session01.query(UserServiceTable)
                    .filter(UserServiceTable.user_id == user_id)
                    .all()
                )
                server_ids = [item.service_id for item in servers]
                four_server = (
                    self.session01.query(
                        UserApiCallLogsTable.mcp_id,
                        func.sum(UserApiCallLogsTable.num).label("total_num"),
                    )
                    .filter(
                        UserApiCallLogsTable.create_date >= seven_date_ago_str,
                        UserApiCallLogsTable.mcp_id.in_(server_ids),
                    )
                    .group_by(UserApiCallLogsTable.mcp_id)
                    .order_by(func.sum(UserApiCallLogsTable.num).desc())
                    .limit(4)
                    .all()
                )
            else:
                return result_json(RE_EXCEPT, "角色错误")
            if four_server:
                for item in four_server:
                    total_server_info = {}
                    y_data = []
                    server_name = (
                        self.session01.query(ServiceTable)
                        .filter(ServiceTable.service_id == item.mcp_id)
                        .first()
                        .service_name
                    )
                    total_server_info["server_name"] = server_name
                    total_server_info["total_num"] = item.total_num
                    total_server_data.append(total_server_info)
                    for i in range(7):
                        server_date = (seven_date_ago + timedelta(days=i)).strftime(
                            "%Y-%m-%d"
                        )
                        if len(x_data) < 7:
                            x_data.append(server_date)
                        server_page_count = (
                            self.session01.query(
                                UserApiCallLogsTable.mcp_id,
                                func.sum(UserApiCallLogsTable.num).label("total_num"),
                            )
                            .filter(
                                UserApiCallLogsTable.create_date == server_date,
                                UserApiCallLogsTable.mcp_id == item.mcp_id,
                            )
                            .group_by(UserApiCallLogsTable.mcp_id)
                            .first()
                        )
                        if server_page_count:
                            y_data.append(server_page_count.total_num)

                        else:
                            y_data.append(0)
                    y_info = {"server_name": server_name, "data": y_data}
                    total_y_data.append(y_info)
                    res_data["x_data"] = x_data
                    res_data["y_data"] = total_y_data
                    res_data["total_server_data"] = total_server_data
                    return result_json(RE_SUCCESS, "MCP服务访问量趋势", res_data)
            else:
                return result_json(RE_SUCCESS, "MCP服务访问量趋势", {})
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "获取MCP服务访问量趋势异常")
        finally:
            self.session01.close()

    def server_status_statistics(self, body):
        """
        服务状态统计

        Args:
            body: 请求体，包含当前用户角色和用户信息

        Returns:
            dict: 服务状态统计结果，包含在线数、维护数、停用数等信息
        """
        try:
            current_role = body["current_role"]
            org_id = body["res_data"]["org_info"]["org_id"]
            user_id = body["res_data"]["user_id"]
            if current_role == "admin":
                servers = self.session01.query(ServiceTable)
            elif current_role == "org_admin":
                servers = self.session01.query(ServiceTable).filter(
                    ServiceTable.org_id == org_id
                )
            elif current_role == "service_provider":
                servers = self.session01.query(ServiceTable).filter(
                    ServiceTable.provider_id == user_id
                )
            elif current_role == "user":
                servers = self.session01.query(ServiceTable).filter(
                    ServiceTable.service_id.in_(
                        [
                            item.service_id
                            for item in self.session01.query(UserServiceTable)
                            .filter(UserServiceTable.user_id == user_id)
                            .all()
                        ]
                    )
                )
            else:
                return result_json(RE_EXCEPT, "角色错误")
            online_num = servers.filter(ServiceTable.status == "RUNNING").count()
            maintenance_num = servers.filter(
                ServiceTable.status == "MAINTENANCE"
            ).count()
            stopped_num = servers.filter(ServiceTable.status == "STOPPED").count()
            # total = online_num + maintenance_num + stopped_num
            # online_num = '%.2f' % (online_num/total * 100)
            # maintenance_num = '%.2f' % (maintenance_num/total * 100)
            # stopped_num = '%.2f' % (stopped_num/total * 100)
            server_status_info = {
                "online_num": f"{online_num}",
                "maintenance_num": f"{maintenance_num}",
                "stopped_num": f"{stopped_num}",
            }
            return result_json(RE_SUCCESS, "服务状态统计", server_status_info)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "获取服务状态统计异常")
        finally:
            self.session01.close()

    def api_response_time(self, body):
        """
        API响应时间分布统计

        Args:
            body: 请求体，包含当前用户角色信息

        Returns:
            dict: API响应时间分布统计结果，包含不同时间区间的请求数量
        """
        try:
            current_role = body["current_role"]
            res_time = self.session01.query(ResponseTimeLogsTable).first()
            if res_time:
                res_data = {
                    "under_100": res_time.under_100,
                    "from_100_to_200": res_time.from_100_to_200,
                    "from_200_to_500": res_time.from_200_to_500,
                    "from_500_to_1000": res_time.from_500_to_1000,
                    "over_1000": res_time.over_1000,
                    "total_num": res_time.total_num,
                }
                return result_json(RE_SUCCESS, "获取API响应时间分布成功", res_data)
            else:
                res_data = {
                    "under_100": 0,
                    "from_100_to_200": 0,
                    "from_200_to_500": 0,
                    "from_500_to_1000": 0,
                    "over_1000": 0,
                    "total_num": 0,
                }
                return result_json(RE_SUCCESS, "获取API响应时间分布成功", res_data)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "获取API响应时间异常")
        finally:
            self.session01.close()

    def mcp_invoke_statistics(self, body):
        """
        MCP调用统计

        Args:
            body: 请求体，包含当前用户角色信息

        Returns:
            dict: MCP调用统计结果，包含平均响应时间、失败率、成功率等信息
        """
        try:
            current_role = body["current_role"]
            now_date = datetime.now().date().strftime("%Y-%m-%d")
            res_time = self.session01.query(ResponseTimeLogsTable).first()
            average_time = 0
            # 取每个时间段的中间值乘次数再除以总次数
            if res_time:
                if res_time.total_num == 0:
                    average_time = 0
                else:
                    average_time = int(
                        (
                            50 * res_time.under_100
                            + 150 * res_time.from_100_to_200
                            + 350 * res_time.from_200_to_500
                            + 750 * res_time.from_500_to_1000
                            + 1000 * res_time.over_1000
                        )
                        / res_time.total_num
                    )
            invoke_num = (
                self.session01.query(
                    func.sum(UserApiCallLogsTable.num).label("total_num"),
                    func.sum(UserApiCallLogsTable.failed_num).label("total_failed_num"),
                )
                .filter(UserApiCallLogsTable.create_date == now_date)
                .first()
            )
            mcp_invoke_num = (
                self.session01.query(
                    func.sum(UserApiCallLogsTable.num).label("total_num")
                )
                .filter(UserApiCallLogsTable.create_date == now_date)
                .first()
            )
            if current_role == "user":
                invoke_num = (
                    self.session01.query(
                        func.sum(UserApiCallLogsTable.num).label("total_num"),
                        func.sum(UserApiCallLogsTable.failed_num).label(
                            "total_failed_num"
                        ),
                    )
                    .filter(
                        UserApiCallLogsTable.user_id == body["res_data"]["user_id"],
                        UserApiCallLogsTable.create_date == now_date,
                    )
                    .first()
                )
                mcp_invoke_num = (
                    self.session01.query(
                        func.sum(UserApiCallLogsTable.num).label("total_num")
                    )
                    .filter(UserApiCallLogsTable.create_date == now_date)
                    .filter(UserApiCallLogsTable.user_id == body["res_data"]["user_id"])
                    .first()
                )
            org_id = body["res_data"]["org_info"]["org_id"]
            if current_role == "org_admin":
                mcp_ids = (
                    self.session01.query(ServiceTable.service_id)
                    .filter(ServiceTable.org_id == org_id)
                    .all()
                )
                mcp_ids = [mcp_id[0] for mcp_id in mcp_ids]
                invoke_num = (
                    self.session01.query(
                        func.sum(UserApiCallLogsTable.num).label("total_num"),
                        func.sum(UserApiCallLogsTable.failed_num).label(
                            "total_failed_num"
                        ),
                    )
                    .filter(
                        UserApiCallLogsTable.mcp_id.in_(mcp_ids),
                        UserApiCallLogsTable.create_date == now_date,
                    )
                    .first()
                )
                mcp_invoke_num = (
                    self.session01.query(
                        func.sum(UserApiCallLogsTable.num).label("total_num")
                    )
                    .filter(UserApiCallLogsTable.create_date == now_date)
                    .filter(UserApiCallLogsTable.mcp_id.in_(mcp_ids))
                    .first()
                )
            if current_role == "service_provider":
                mcp_ids = (
                    self.session01.query(ServiceTable.service_id)
                    .filter(ServiceTable.provider_id == body["res_data"]["user_id"])
                    .all()
                )
                mcp_ids = [mcp_id[0] for mcp_id in mcp_ids]
                invoke_num = (
                    self.session01.query(
                        func.sum(UserApiCallLogsTable.num).label("total_num"),
                        func.sum(UserApiCallLogsTable.failed_num).label(
                            "total_failed_num"
                        ),
                    )
                    .filter(
                        UserApiCallLogsTable.mcp_id.in_(mcp_ids),
                        UserApiCallLogsTable.create_date == now_date,
                    )
                    .first()
                )
                mcp_invoke_num = (
                    self.session01.query(
                        func.sum(UserApiCallLogsTable.num).label("total_num")
                    )
                    .filter(UserApiCallLogsTable.create_date == now_date)
                    .filter(UserApiCallLogsTable.mcp_id.in_(mcp_ids))
                    .first()
                )
            if invoke_num.total_num == 0 or invoke_num.total_num is None:
                failure_rate_str = "0.00%"
                success_rate_str = "0.00%"
            else:
                failure_rate = (
                    invoke_num.total_failed_num / invoke_num.total_num
                ) * 100
                failure_rate = "%.2f" % failure_rate
                success_rate = (1 - float(failure_rate) / 100) * 100
                failure_rate_str = f"{failure_rate}%"
                success_rate_str = "%.2f" % success_rate
            if mcp_invoke_num.total_num == 0 or mcp_invoke_num.total_num is None:
                average_time = 0
            res_data = {
                "average_time": average_time,
                "failure_rate": failure_rate_str,
                "success_rate": success_rate_str,
                "mcp_invoke_num": mcp_invoke_num.total_num
                if mcp_invoke_num.total_num
                else 0,
            }
            return result_json(RE_SUCCESS, "获取MCP调用统计成功", res_data)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "获取MCP调用统计异常")
        finally:
            self.session01.close()

    def mcp_subscription_num(self, body):
        """
        MCP订阅数量统计

        Args:
            body: 请求体，包含service_id等信息

        Returns:
            dict: MCP订阅数量统计结果，包含最近30天的订阅趋势数据
        """
        try:
            server_id = body["service_id"]
            today = datetime.now().date()
            start_date = today - timedelta(days=29)
            start_time = datetime.combine(start_date, time.min)
            end_time = datetime.combine(today, time.max)

            # 一次查询获取30天内每天的订阅数量
            date_col = func.date(UserServiceTable.subscribe_date)
            results = (
                self.session01.query(
                    date_col.label("sub_date"),
                    func.count().label("sub_count"),
                )
                .filter(
                    UserServiceTable.service_id == server_id,
                    UserServiceTable.subscribe_date >= start_time,
                    UserServiceTable.subscribe_date <= end_time,
                )
                .group_by(date_col)
                .all()
            )

            # 将查询结果转为 {日期字符串: 订阅数} 的字典
            date_count_map = {str(row.sub_date): row.sub_count for row in results}

            # 按日期顺序生成 x_data 和 y_data，无数据的日期填 0
            x_data = []
            y_data = []
            for i in range(30):
                day = start_date + timedelta(days=i)
                day_str = day.strftime("%Y-%m-%d")
                x_data.append(day_str)
                y_data.append(date_count_map.get(day_str, 0))

            res_data = {"x_data": x_data, "y_data": y_data}
            return result_json(RE_SUCCESS, "获取MCP订阅数量成功", res_data)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "获取MCP订阅数量异常")
        finally:
            self.session01.close()

    def mcp_invoke_num(self, body):
        """
        MCP调用数量统计

        Args:
            body: 请求体，包含service_id等信息

        Returns:
            dict: MCP调用数量统计结果，包含最近30天的调用趋势数据
        """
        try:
            server_id = body["service_id"]
            today = datetime.now().date()
            start_date = today - timedelta(days=29)

            # 一次查询获取30天内所有日期的调用总量
            results = (
                self.session01.query(
                    UserApiCallLogsTable.create_date,
                    func.sum(UserApiCallLogsTable.num).label("total_num"),
                )
                .filter(
                    UserApiCallLogsTable.mcp_id == server_id,
                    UserApiCallLogsTable.create_date >= start_date.strftime("%Y-%m-%d"),
                    UserApiCallLogsTable.create_date <= today.strftime("%Y-%m-%d"),
                )
                .group_by(UserApiCallLogsTable.create_date)
                .all()
            )

            # 将查询结果转为 {日期字符串: 调用量} 的字典
            date_num_map = {str(row.create_date): row.total_num for row in results}

            # 按日期顺序生成 x_data 和 y_data，无数据的日期填 0
            x_data = []
            y_data = []
            for i in range(30):
                day = start_date + timedelta(days=i)
                day_str = day.strftime("%Y-%m-%d")
                x_data.append(day_str)
                y_data.append(date_num_map.get(day_str, 0))

            res_data = {"x_data": x_data, "y_data": y_data}
            return result_json(RE_SUCCESS, "获取MCP调用数量成功", res_data)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "获取MCP调用数量异常")
        finally:
            self.session01.close()
