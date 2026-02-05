"""
author:jiaodc
date:2025/7/24
"""

from tornado import web
from tornado.ioloop import IOLoop, PeriodicCallback
from project_services.apikey_module.apikey_api import ApikeyList, CreateApikey, UpdateApikeyRate, DeleteApikey, \
    GetApikeyUsage, ApikeyAuth, ApiCallLogCallback
from project_services.approve_module.approve_api import GetOrgConfig, UdpateOrgConfig, ApproveList, UpdateApprove
from project_services.msg_module.msg_api import MsgNums, MsgList, ReadAllMsg, ReadMsg, DeleteMsg, DeleteAllMsg

from project_services.system_config_module.system_config_api import ServersStatistics, ServerPageView, \
    ServerStatusStatistics, ApiResponseTime, McpInvokeStatistics, McpSubscriptionNum, McpInvokeNum
from project_services.users_module.user_api import PictureVerification, Login, EmailVerify, RegisteredOrganizations, \
    UserInfo, Logout, ForgetPassword, ManageResetPassword, CreateUser, UserList, UpdateUserRole, DeleteUser, \
    UpdateUserStatus, CreateOrganizations, GetOrganizationsList, UpdateOrganizationsStatus, ModifyPassword, \
    BatchAddUser, CreateHideUser, IsExitAuthorizationCode

from project_services.mcp_module.mcp_api import AddMcpService, GetMcpServiceList, DeleteMcpService, GetMcpServiceDetail, \
    UpdateMcpService, MySubscribeMcpList, StartOrStopMcpService, PingMcpServiceTest, McpServiceMarketList, \
    SubscribeMcpService, UnSubscribeMcpService, GetMcpToolsList, AddMcpTags, GetMcpTagsList, MaintenanceMcpService, \
    ApprovalMcpService, DeleteMcpTags, GetPublicMcpList, PvUnsubscribeMcp, PvSubscribeMcp, PvStartOrStopMcp, \
    PvUserGetMcpList
from project_services.health_check_module.health_check import health_check_running_services

if __name__ == '__main__':
    print("服务启动成功...")
    application = web.Application(
        handlers=[
            # 消息模块  wl
            ("/mid/Msg/MsgNums", MsgNums),  # 获取未读消息数量
            ("/mid/Msg/MsgList", MsgList),  # 获取消息列表
            ("/mid/Msg/ReadAllMsg", ReadAllMsg),  # 标记所有消息为已读
            ("/mid/Msg/ReadMsg", ReadMsg),  # 标记指定消息为已读
            ("/mid/Msg/DeleteMsg", DeleteMsg),  # 删除指定消息
            ("/mid/Msg/DeleteAllMsg", DeleteAllMsg),  # 删除所有消息
            # 审批模块
            ("/mid/Approve/GetOrgConfig", GetOrgConfig),  # 获取组织审批配置
            ("/mid/Approve/UdpateOrgConfig", UdpateOrgConfig),  # 更新组织审批配置
            ("/mid/Approve/ApproveList", ApproveList),  # 获取审批列表
            ("/mid/Approve/UpdateApprove", UpdateApprove),  # 更新审批状态
            # apikey
            ("/mid/Apikey/ApikeyList", ApikeyList),  # 获取API密钥列表
            ("/mid/Apikey/CreateApikey", CreateApikey),  # 创建API密钥
            ("/mid/Apikey/UpdateApikeyRate", UpdateApikeyRate),  # 更新API密钥速率
            ("/mid/Apikey/DeleteApikey", DeleteApikey),  # 删除API密钥
            ("/mid/Apikey/GetApikeyUsage", GetApikeyUsage),  # 获取API密钥使用情况
            # 鉴权和回调
            (r"/mid/ApikeyAuth", ApikeyAuth),  # API密钥认证
            (r"/mid/ApiCallLogCallback", ApiCallLogCallback),  # API调用日志回调
            # 用户模块 wu
            ("/mid/User/PictureVerification", PictureVerification),  # 获取图片验证码
            ("/mid/User/Login", Login),  # 登录
            ("/mid/User/EmailVerify", EmailVerify),  # 获取邮箱验证码
            ("/mid/User/RegisteredOrganizations", RegisteredOrganizations),  # 注册组织
            ("/mid/User/UserInfo", UserInfo),  # 获取用户信息
            ("/mid/User/Logout", Logout),  # 退出登录
            ("/mid/User/ForgetPassword", ForgetPassword),  # 忘记密码
            ("/mid/User/ManageResetPassword", ManageResetPassword),  # 管理员重置密码
            ("/mid/User/ModifyPassword", ModifyPassword),  # 用户修改密码
            ("/mid/User/CreateUser", CreateUser),  # 创建用户
            ("/mid/User/BatchAddUser", BatchAddUser),  # 批量创建用户
            ("/mid/User/UserList", UserList),  # 用户列表
            ("/mid/User/UpdateUserRole", UpdateUserRole),  # 更新用户角色
            ("/mid/User/DeleteUser", DeleteUser),  # 删除用户
            ("/mid/User/UpdateUserStatus", UpdateUserStatus),  # 修改用户状态
            ("/mid/User/CreateOrganizations", CreateOrganizations),  # 创建组织
            ("/mid/User/GetOrganizationsList", GetOrganizationsList),  # 获取组织列表
            ("/mid/User/UpdateOrganizationsStatus", UpdateOrganizationsStatus),  # 修改组织状态
            ("/mid/system/ServersStatistics", ServersStatistics),  # 服务各状态统计
            ("/mid/system/ServerPageView", ServerPageView),  # MCP服务访问量趋势
            ("/mid/system/ServerStatusStatistics", ServerStatusStatistics),  # 服务状态概览
            ("/mid/system/ApiResponseTime", ApiResponseTime),  # API响应时间分布
            ("/mid/system/McpInvokeStatistics", McpInvokeStatistics),  # MCP总体调用情况

            # WSI文件模块 jiao
            ("/mid/mcp_service/AddMcpService", AddMcpService),  # 添加mcp服务
            ("/mid/mcp_service/DeleteMcpService", DeleteMcpService),  # 删除mcp服务
            ("/mid/mcp_service/UpdateMcpService", UpdateMcpService),  # 更新mcp服务
            ("/mid/mcp_service/GetMcpServiceList", GetMcpServiceList),  # 获取mcp服务列表
            ("/mid/mcp_service/GetMcpServiceDetail", GetMcpServiceDetail),  # 获取mcp服务详情

            ("/mid/mcp_service/MySubscribeMcpList", MySubscribeMcpList),  # 我的订阅mcp服务列表
            ("/mid/mcp_service/McpServiceMarketList", McpServiceMarketList),  # mcp服务市场列表
            ("/mid/mcp_service/GetMcpToolsList", GetMcpToolsList),  # mcp服务工具列表

            ("/mid/mcp_service/PingMcpServiceTest", PingMcpServiceTest),  # mcp服务联通测试
            ("/mid/mcp_service/StartOrStopMcpService", StartOrStopMcpService),  # 启动、停止mcp服务
            ("/mid/mcp_service/MaintenanceMcpService", MaintenanceMcpService),  # 维护mcp服务
            ("/mid/mcp_service/ApprovalMcpService", ApprovalMcpService),  # 审核mcp服务
            # 订阅
            ("/mid/mcp_service/SubscribeMcpService", SubscribeMcpService),  # 订阅mcp服务
            ("/mid/mcp_service/UnSubscribeMcpService", UnSubscribeMcpService),  # 取消订阅mcp服务
            #
            ("/mid/mcp_service/AddMcpTags", AddMcpTags),  # 添加标签
            ("/mid/mcp_service/DeleteMcpTags", DeleteMcpTags),  # 删除标签
            ("/mid/mcp_service/GetMcpTagsList", GetMcpTagsList),  # 获取标签列表

            ("/mid/mcp_service/McpSubscriptionNum", McpSubscriptionNum),  # MCP订阅量统计图
            ("/mid/mcp_service/McpInvokeNum", McpInvokeNum),  # MCP调用量统计图

            # PV系统所需API
            ("/mid/mcp_service/GetPublicMcpList", GetPublicMcpList),  # pv管理端获取MCP服务列表
            ("/mid/mcp_service/PvUserGetMcpList", PvUserGetMcpList),  # pv用户端获取MCP服务列表
            ("/mid/mcp_service/PvSubscribeMcp", PvSubscribeMcp),  # 订阅MCP服务
            ("/mid/mcp_service/PvUnsubscribeMcp", PvUnsubscribeMcp),  # 取消订阅MCP服务
            ("/mid/mcp_service/PvStartOrStopMcp", PvStartOrStopMcp),  # 启动、停止MCP服务
            ("/mid/mcp_service/PvGetApiKey", PvStartOrStopMcp),  # 获取APIkey

            ("/mid/User/CreateHideUser", CreateHideUser),  # 提供给PuzzleVision_v1 创建隐藏用户
            ("/mid/User/IsExitAuthorizationCode", IsExitAuthorizationCode),  # 提供给PuzzleVision_v1 判断授权码是否存在

        ],
        static_path="./static",
        autoreload=True,
        debug=True)

    application.listen(10069)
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
