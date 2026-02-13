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
            ("/mid/Approve/GetOrgConfig", api.GetOrgConfig),
            ("/mid/Approve/UdpateOrgConfig", api.UdpateOrgConfig),
            ("/mid/Approve/ApproveList", api.ApproveList),
            ("/mid/Approve/UpdateApprove", api.UpdateApprove),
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
            ("/mid/User/IsExitAuthorizationCode", api.IsExitAuthorizationCode),
            # 系统统计模块
            ("/mid/system/ServersStatistics", api.ServersStatistics),
            ("/mid/system/ServerPageView", api.ServerPageView),
            ("/mid/system/ServerStatusStatistics", api.ServerStatusStatistics),
            ("/mid/system/ApiResponseTime", api.ApiResponseTime),
            ("/mid/system/ServiceInvokeStatistics", api.ServiceInvokeStatistics),
            # MCP服务模块
            ("/mid/service/AddService", api.AddService),
            ("/mid/service/DeleteService", api.DeleteService),
            ("/mid/service/UpdateService", api.UpdateService),
            ("/mid/service/GetServiceList", api.GetServiceList),
            ("/mid/service/GetServiceDetail", api.GetServiceDetail),
            ("/mid/service/MySubscribeList", api.MySubscribeList),
            ("/mid/service/ServiceMarketList", api.ServiceMarketList),
            ("/mid/service/GetMcpToolsList", api.GetMcpToolsList),
            ("/mid/service/PingServiceTest", api.PingServiceTest),
            ("/mid/service/StartOrStopService", api.StartOrStopService),
            ("/mid/service/MaintenanceService", api.MaintenanceService),
            ("/mid/service/ApprovalService", api.ApprovalService),
            ("/mid/service/SubscribeService", api.SubscribeService),
            ("/mid/service/UnSubscribeService", api.UnSubscribeService),
            ("/mid/service/AddServiceTags", api.AddServiceTags),
            ("/mid/service/DeleteServiceTags", api.DeleteServiceTags),
            ("/mid/service/GetServiceTagsList", api.GetServiceTagsList),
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
            ("/mid/mcp_service/UserGetModuleList", api.UserGetModuleList),  # 模型列表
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
            ("/mid/unpuzzle/DeployUnPuzzleModel", api.DeployUnPuzzleModel),
            ("/mid/unpuzzle/UnPuzzleDeployCallback", api.UnPuzzleDeployCallback),
            ("/mid/unpuzzle/LoadUnPuzzleModel", api.LoadUnPuzzleModel),
            ("/mid/unpuzzle/UnloadUnPuzzleModel", api.UnloadUnPuzzleModel),
            ("/mid/unpuzzle/UpdateModelStatus", api.UpdateModelStatus),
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
