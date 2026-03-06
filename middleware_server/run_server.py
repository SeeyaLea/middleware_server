"""
author:jiaodc
date:2025/7/24
"""

from tornado import web
from tornado.ioloop import IOLoop, PeriodicCallback
from project_services import api
# from project_services.services.health_check import health_check_running_services

if __name__ == "__main__":
    print("服务启动成功...")
    application = web.Application(
        handlers=[
            # 消息模块
            ("/mid/Msg/MsgNums", api.MsgNums),
            ("/mid/Msg/MsgList", api.MsgList),
            ("/mid/Msg/ReadAllMsg", api.ReadAllMsg),
            ("/mid/Msg/ReadMsg", api.ReadMsg),
            ("/mid/Msg/DeleteMsg", api.DeleteMsg),
            ("/mid/Msg/DeleteAllMsg", api.DeleteAllMsg),
            # 审批模块
            ("/mid/approve/config", api.OrgConfig),
            ("/mid/approve/list", api.ApproveList),
            ("/mid/approve/UpdateApprove", api.UpdateApprove),
            # apikey模块
            ("/mid/Apikey/ApikeyList", api.ApikeyList),
            ("/mid/Apikey/CreateApikey", api.CreateApikey),
            ("/mid/Apikey/UpdateApikeyRate", api.UpdateApikeyRate),
            ("/mid/Apikey/DeleteApikey", api.DeleteApikey),
            ("/mid/Apikey/GetApikeyUsage", api.GetApikeyUsage),
            ("/mid/ApikeyAuth", api.ApikeyAuth),
            ("/mid/ApiCallLogCallback", api.ApiCallLogCallback),
            # 用户模块
            ("/mid/User/PictureVerification", api.PictureVerification),
            ("/mid/User/Login", api.Login),
            ("/mid/User/EmailVerify", api.EmailVerify),
            ("/mid/User/RegisteredOrganizations", api.RegisteredOrganizations),
            ("/mid/User/UserInfo", api.UserInfo),
            ("/mid/User/Logout", api.Logout),
            ("/mid/User/ForgetPassword", api.ForgetPassword),
            ("/mid/User/ManageResetPassword", api.ManageResetPassword),
            ("/mid/User/ModifyPassword", api.ModifyPassword),
            ("/mid/User/CreateUser", api.CreateUser),
            ("/mid/User/BatchAddUser", api.BatchAddUser),
            ("/mid/User/UserList", api.UserList),
            ("/mid/User/UpdateUserRole", api.UpdateUserRole),
            ("/mid/User/DeleteUser", api.DeleteUser),
            ("/mid/User/UpdateUserStatus", api.UpdateUserStatus),
            ("/mid/User/CreateOrganizations", api.CreateOrganizations),
            ("/mid/User/GetOrganizationsList", api.GetOrganizationsList),
            ("/mid/User/UpdateOrganizationsStatus", api.UpdateOrganizationsStatus),
            ("/mid/User/CreateHideUser", api.CreateHideUser),
            ("/mid/User/DeleteHideUser", api.DeleteHideUser),
            ("/mid/User/IsExitAuthorizationCode", api.IsExitAuthorizationCode),
            # 系统统计模块
            ("/mid/system/ServersStatistics", api.ServersStatistics),
            ("/mid/system/ServerPageView", api.ServerPageView),
            ("/mid/system/ServerStatusStatistics", api.ServerStatusStatistics),
            ("/mid/system/ApiResponseTime", api.ApiResponseTime),
            ("/mid/system/ServiceInvokeStatistics", api.ServiceInvokeStatistics),
            # 服务模块
            ("/mid/service", api.AddService),
            ("/mid/service/DeleteService", api.DeleteService),
            ("/mid/service/UpdateService", api.UpdateService),
            ("/mid/service/list", api.GetServiceList),
            ("/mid/service/detail", api.GetServiceDetail),
            ("/mid/service/market/list", api.ServiceMarketList),
            ("/mid/service/GetMcpToolsList", api.GetMcpToolsList),
            ("/mid/service/ping", api.PingServiceTest),
            ("/mid/service/StartOrStopService", api.StartOrStopService),
            ("/mid/service/MaintenanceService", api.MaintenanceService),
            ("/mid/service/ApprovalService", api.ApprovalService),
            ("/mid/service/subscription", api.SubscribeService),  # 订阅服务
            ("/mid/service/subscription/list", api.MySubscribeList), # 订阅列表
            ("/mid/service/subscription/tools", api.SubscriptionTools), # 获取订阅服务的工具列表
            ("/mid/service/subscription/([^/]+)", api.SubscribeService),  # 取消订阅
            # 标签管理
            ("/mid/service/tag-group", api.TagGroup),
            ("/mid/service/tags", api.ServiceTags),
            ("/mid/service/tags/list", api.GetServiceTagsList),

            ("/mid/service/ServiceSubscriptionNum", api.ServiceSubscriptionNum), # MCP订阅量统计图
            ("/mid/service/ServiceInvokeNum", api.ServiceInvokeNum), # MCP调用量统计图
            # PV系统API
            (
                "/mid/mcp_service/PvManageGetMcpList",
                api.PvManageGetMcpList,
            ),  # pv管理端获取MCP服务列表
            (
                "/mid/mcp_service/PvUserGetMcpList",
                api.PvUserGetMcpList,
            ),  # pv用户端获取MCP服务列表
            ("/mid/mcp_service/UserGetModuleList", api.UserGetModuleList),  # 模型列表  ->  我的订阅
            ("/mid/mcp_service/PvSubscribeMcp", api.PvSubscribeMcp),  # 订阅MCP服务
            (
                "/mid/mcp_service/PvUnsubscribeMcp",
                api.PvUnsubscribeMcp,
            ),  # 取消订阅MCP服务
            (
                "/mid/mcp_service/PvStartOrStopMcp",
                api.PvStartOrStopMcp,
            ),  # 启动、停止MCP服务
            # UnPuzzle API
            ("/mid/service/deploy", api.DeployUnPuzzleModel),
            ("/mid/service/deploy/callback", api.UnPuzzleDeployCallback),
            ("/mid/service/model/load", api.LoadUnPuzzleModel),
            ("/mid/service/model/unload", api.UnloadUnPuzzleModel),
            ("/mid/service/model/status", api.UpdateModelStatus),
        ],
        static_path="./static",
        autoreload=True,
        debug=False,
    )

    application.listen(13301)
    # # 启动MCP服务健康检查定时任务，每隔60分钟执行一次
    # health_check_callback = PeriodicCallback(
    #     health_check_running_services,
    #     3600000  # 60分钟（毫秒）
    # )
    # health_check_callback.start()
    #
    # # 服务启动时立即执行一次健康检查
    # health_check_running_services()
    IOLoop.instance().start()
