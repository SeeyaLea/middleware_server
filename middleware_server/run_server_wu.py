"""
author:WuZhengJin
date:2025/11/19
"""
from tornado import web
from tornado.ioloop import IOLoop

from project_services.apikey_module.apikey_api import ApikeyList, CreateApikey, UpdateApikeyRate, DeleteApikey, \
    GetApikeyUsage, ApikeyAuth, ApiCallLogCallback
from project_services.approve_module.approve_api import GetOrgConfig, UdpateOrgConfig, ApproveList, UpdateApprove
from project_services.mcp_module.mcp_api import DeleteMcpService, UpdateMcpService, GetMcpServiceList, \
    GetMcpServiceDetail, PingMcpServiceTest, StartOrStopMcpService, SubscribeMcpService, UnSubscribeMcpService, \
    MySubscribeMcpList, McpServiceMarketList, AddMcpService
from project_services.msg_module.msg_api import MsgNums, MsgList, ReadAllMsg, ReadMsg, DeleteMsg, DeleteAllMsg
from project_services.system_config_module.system_config_api import ServersStatistics, ServerPageView, \
    ServerStatusStatistics, ApiResponseTime, McpInvokeStatistics, McpSubscriptionNum, McpInvokeNum
from project_services.users_module.user_api import PictureVerification, Login, EmailVerify, RegisteredOrganizations, \
    UserInfo, Logout, ForgetPassword, ManageResetPassword, CreateUser, UserList, UpdateUserRole, DeleteUser, \
    UpdateUserStatus, CreateOrganizations, GetOrganizationsList, UpdateOrganizationsStatus, ModifyPassword, \
    BatchAddUser, GetUserAuthorizationCode, GetOrgAuthorizationCode, CreateHideUser, IsExitAuthorizationCode

if __name__ == '__main__':
    application = web.Application(
        handlers=[
            ("/mid/User/PictureVerification", PictureVerification),#获取图片验证码
            ("/mid/User/Login", Login),#登录
            ("/mid/User/EmailVerify", EmailVerify),#获取邮箱验证码
            ("/mid/User/RegisteredOrganizations", RegisteredOrganizations),#注册组织
            ("/mid/User/UserInfo", UserInfo),#获取用户信息
            ("/mid/User/Logout", Logout),#退出登录
            ("/mid/User/ForgetPassword", ForgetPassword),#忘记密码
            ("/mid/User/ManageResetPassword", ManageResetPassword),#管理员重置密码
            ("/mid/User/ModifyPassword", ModifyPassword),#用户修改密码
            ("/mid/User/CreateUser", CreateUser),#创建用户
            ("/mid/User/BatchAddUser", BatchAddUser),#批量创建用户
            ("/mid/User/UserList", UserList),#用户列表
            ("/mid/User/UpdateUserRole", UpdateUserRole),#更新用户角色
            ("/mid/User/DeleteUser", DeleteUser),#删除用户
            ("/mid/User/UpdateUserStatus", UpdateUserStatus),#修改用户状态
            ("/mid/User/CreateOrganizations", CreateOrganizations),#创建组织
            ("/mid/User/GetOrganizationsList", GetOrganizationsList),#获取组织列表
            ("/mid/User/UpdateOrganizationsStatus", UpdateOrganizationsStatus),#修改组织状态
            ("/mid/User/GetUserAuthorizationCode", GetUserAuthorizationCode),  # 获取用户授权码
            ("/mid/User/GetOrgAuthorizationCode", GetOrgAuthorizationCode),  # 获取组织授权码
            ("/mid/User/CreateHideUser", CreateHideUser),  # 提供给PuzzleVision_v1 创建隐藏用户
            ("/mid/User/IsExitAuthorizationCode", IsExitAuthorizationCode),  # 提供给PuzzleVision_v1 判断授权码是否存在
            ("/mid/system/ServersStatistics", ServersStatistics),#服务各状态统计
            ("/mid/system/ServerPageView", ServerPageView),#MCP服务访问量趋势
            ("/mid/system/ServerStatusStatistics", ServerStatusStatistics),#服务状态概览
            ("/mid/system/ApiResponseTime", ApiResponseTime),#API响应时间分布
            ("/mid/system/McpInvokeStatistics", McpInvokeStatistics),#MCP总体调用情况



            #mcp模块表,
            ("/mid/mcp_service/McpSubscriptionNum", McpSubscriptionNum),#MCP订阅量统计图
            ("/mid/mcp_service/McpInvokeNum", McpInvokeNum),#MCP调用量统计图
            ("/mid/mcp_service/AddMcpService", AddMcpService),  # 添加mcp服务
            ("/mid/mcp_service/DeleteMcpService", DeleteMcpService),  # 删除mcp服务
            ("/mid/mcp_service/UpdateMcpService", UpdateMcpService),  # 更新mcp服务
            ("/mid/mcp_service/GetMcpServiceList", GetMcpServiceList),  # 获取mcp服务列表
            ("/mid/mcp_service/GetMcpServiceDetail", GetMcpServiceDetail),  # 获取mcp服务详情

            ("/mid/mcp_service/PingMcpServiceTest", PingMcpServiceTest),  # mcp服务联通测试
            ("/mid/mcp_service/StartOrStopMcpService", StartOrStopMcpService),  # 启动、停止mcp服务
            # 订阅
            ("/mid/mcp_service/SubscribeMcpService", SubscribeMcpService),  # 订阅mcp服务
            ("/mid/mcp_service/UnSubscribeMcpService", UnSubscribeMcpService),  # 取消订阅mcp服务

            ("/mid/mcp_service/MySubscribeMcpList", MySubscribeMcpList),  # 我的订阅mcp服务列表
            ("/mid/mcp_service/McpServiceMarketList", McpServiceMarketList),  # mcp服务市场列表

            # 消息模块
            ("/mid/Msg/MsgNums", MsgNums),
            ("/mid/Msg/MsgList", MsgList),
            ("/mid/Msg/ReadAllMsg", ReadAllMsg),
            ("/mid/Msg/ReadMsg", ReadMsg),
            ("/mid/Msg/DeleteMsg", DeleteMsg),
            ("/mid/Msg/DeleteAllMsg", DeleteAllMsg),
            # 审批模块
            ("/mid/Approve/GetOrgConfig", GetOrgConfig),
            ("/mid/Approve/UdpateOrgConfig", UdpateOrgConfig),
            ("/mid/Approve/ApproveList", ApproveList),
            ("/mid/Approve/UpdateApprove", UpdateApprove),
            # apikey
            ("/mid/Apikey/ApikeyList", ApikeyList),
            ("/mid/Apikey/CreateApikey", CreateApikey),
            ("/mid/Apikey/UpdateApikeyRate", UpdateApikeyRate),
            ("/mid/Apikey/DeleteApikey", DeleteApikey),
            ("/mid/Apikey/GetApikeyUsage", GetApikeyUsage),
            # 鉴权和回调
            (r"/mid/ApikeyAuth", ApikeyAuth),
            (r"/mid/ApiCallLogCallback", ApiCallLogCallback),
        ],
        debug=True
        )
    application.listen(10067)
    IOLoop.current().start()