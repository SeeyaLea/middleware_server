"""
API路由模块 - Tornado RequestHandler
"""

from project_services.api.apikey_api import (
    ApikeyList,
    CreateApikey,
    UpdateApikeyRate,
    DeleteApikey,
    GetApikeyUsage,
    ApikeyAuth,
    ApiCallLogCallback,
)
from project_services.api.approve_api import (
    GetOrgConfig,
    UdpateOrgConfig,
    ApproveList,
    UpdateApprove,
)
from project_services.api.msg_api import (
    MsgNums,
    MsgList,
    ReadAllMsg,
    ReadMsg,
    DeleteMsg,
    DeleteAllMsg,
)
from project_services.api.system_config_api import (
    ServersStatistics,
    ServerPageView,
    ServerStatusStatistics,
    ApiResponseTime,
    ServiceInvokeStatistics,
    ServiceSubscriptionNum,
    ServiceInvokeNum,
)
from project_services.api.user_api import (
    PictureVerification,
    Login,
    EmailVerify,
    RegisteredOrganizations,
    UserInfo,
    Logout,
    ForgetPassword,
    ManageResetPassword,
    CreateUser,
    UserList,
    UpdateUserRole,
    DeleteUser,
    UpdateUserStatus,
    CreateOrganizations,
    GetOrganizationsList,
    UpdateOrganizationsStatus,
    ModifyPassword,
    BatchAddUser,
    CreateHideUser,
    IsExitAuthorizationCode,
)
from project_services.api.service_api import (
    AddService,
    GetServiceList,
    DeleteService,
    GetServiceDetail,
    UpdateService,
    MySubscribeList,
    StartOrStopService,
    PingServiceTest,
    ServiceMarketList,
    SubscribeService,
    UnSubscribeService,
    GetMcpToolsList,
    AddServiceTags,
    GetServiceTagsList,
    MaintenanceService,
    ApprovalService,
    DeleteServiceTags,
    GetPublicServiceList,
    PvUnsubscribeMcp,
    PvSubscribeMcp,
    PvStartOrStopMcp,
    PvUserGetMcpList,
)
from project_services.api.unpuzzle_api import (
    DeployUnPuzzleModel,
    UnPuzzleDeployCallback,
    LoadUnPuzzleModel,
    UnloadUnPuzzleModel,
    UpdateModelStatus,
)
from project_services.api.puzzle_vision import (
    PvManageGetMcpList,
    PvUserGetMcpList,
    UserGetModuleList,
    PvSubscribeMcp,
    PvUnsubscribeMcp,
    PvStartOrStopMcp,
)
