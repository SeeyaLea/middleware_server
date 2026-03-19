"""
服务视图相关的 Pydantic Schema 模型
用于请求参数验证和响应数据序列化
"""

from typing import Any, List, Literal, Optional, Union
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class RoleInfo(BaseModel):
    """角色信息"""

    id: int
    role_name: str
    role_identity: str


class ResDataUser(BaseModel):
    """用户信息"""

    user_id: str
    org_id: Optional[str] = None
    org_name: Optional[str] = None
    role_info: List[RoleInfo] = Field(default_factory=list)

    model_config = ConfigDict(extra="allow")


class AddServiceRequest(BaseModel):
    """注册服务请求参数模型"""

    res_data: ResDataUser
    service_name: str
    description: str
    version: str
    service_type: Literal["mcp", "llm"] | None = None
    service_subtype: Literal["cls", "seg", "reg", "general", "vlm", "llm"] | None = None
    is_internal: bool = False
    service_url: Optional[str] = None
    logo_img: Optional[str] = None
    visibility: Literal["PUBLIC", "SELF", "ORG"] | None = None
    credential_type: Optional[str] = None
    secret_encrypted: Optional[str] = None
    change_log: Optional[str] = None
    status: (
        Literal["DRAFT", "PENDING", "RUNNING", "MAINTENANCE", "REJECTED", "STOPPED"]
        | None
    ) = None
    service_tag: List[int] = Field(default_factory=list, description="domain_tag_id 列表")

    def model_dump(self, **kwargs):
        """模型序列化"""
        data = super().model_dump(**kwargs)
        data["org_id"] = self.res_data.org_id
        data["provider_id"] = self.res_data.user_id
        data.pop("res_data")
        data.pop("service_tag", None)
        return data


class DeleteServiceRequest(BaseModel):
    """删除服务请求参数模型"""

    res_data: ResDataUser
    current_role: str
    service_id: int


class UpdateServiceRequest(BaseModel):
    """更新服务请求参数模型"""

    res_data: ResDataUser
    service_id: int
    service_name: Optional[str] = None
    description: Optional[str] = None
    service_type: Literal["mcp", "llm"] | None = None
    service_subtype: Literal["cls", "seg", "reg", "general", "vlm", "llm"] | None = None
    is_internal: Optional[bool] = None
    service_url: Optional[str] = None
    logo_img: Optional[str] = None
    visibility: Literal["PUBLIC", "SELF", "ORG"] | None = None
    version: Optional[str] = None
    change_log: Optional[str] = None
    credential_type: Optional[str] = None
    secret_encrypted: Optional[str] = None
    service_tag: Optional[List[int]] = None


class GetServiceDetailRequest(BaseModel):
    """获取服务详情请求参数模型"""

    res_data: ResDataUser
    service_id: int


class ServiceMarketListIndexs(BaseModel):
    """服务市场列表查询条件"""

    search: Optional[str] = Field(default="", description="服务名称搜索关键词")
    role: Literal["admin", "org_admin", "user", "service_provider"] = Field(
        ..., description="当前角色"
    )
    subs_status: Optional[Literal["all", "not_subscribed"]] = Field(
        default="all", description="订阅状态筛选，all(全部)、not_subscribed(未订阅)"
    )
    visibility: Optional[Literal["all", "public", "org",]] = Field(
        default="all",
        description="public(公共)、org(本组织)、all(全部)",
    )
    service_type: Literal["all", "mcp", "llm"] = Field(
        ..., description="服务类型"
    )
    service_subtype: Optional[str] = Field(
        default="all", description="服务子类型筛选，如 cls/seg/reg/general/vlm/llm，all 表示全部"
    )
    deploy_type: Literal["all", "public", "local"] = Field(
        ..., description="服务部署方式，全部/公网/本地"
    )

    model_config = ConfigDict(extra="allow")


class ServiceMarketListRequest(BaseModel):
    """服务市场列表请求参数"""

    page: int = Field(default=1, ge=1, description="页码，从1开始")
    page_size: int = Field(default=20, ge=1, le=100, description="每页条数，最大100")
    indexs: ServiceMarketListIndexs
    res_data: Optional[Any] = Field(default=None, description="用户认证信息")

    model_config = ConfigDict(extra="allow")

    @field_validator("page")
    @classmethod
    def validate_page(cls, v: int) -> int:
        if v < 1:
            raise ValueError("页码必须大于等于1")
        return v

    @field_validator("page_size")
    @classmethod
    def validate_page_size(cls, v: int) -> int:
        if v < 1 or v > 100:
            raise ValueError("每页条数必须在1-100之间")
        return v


class GetServiceListIndexs(BaseModel):
    """获取服务列表查询条件模型"""

    role: str
    search: str = ""
    service_type: Literal["mcp", "llm"] = Field(
        ..., description="服务类型"
    )
    visibility: Union[List[str], str] = Field(default_factory=list)
    status: Union[List[str], str] = "all"

    model_config = ConfigDict(extra="allow")

    @field_validator("visibility", "status", mode="before")
    @classmethod
    def ensure_list_or_str(cls, v):
        """确保 visibility 和 status 是列表或字符串，不是 set"""
        if isinstance(v, set):
            return list(v)
        return v


class GetServiceListRequest(BaseModel):
    """获取服务列表请求参数模型"""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1)
    indexs: GetServiceListIndexs
    res_data: Optional[ResDataUser] = None


class MySubscribeListIndexs(BaseModel):
    """我的订阅列表查询条件模型"""

    search: str = ""
    status: Literal["all", "pending", "approved", "rejected", "stopped"] = Field(
        default="all", description="订阅状态筛选"
    )
    service_type: Literal["all", "mcp", "llm"] = Field(
        default="all", description="服务类型"
    )
    service_subtype: Optional[str] = Field(
        default="all", description="服务子类型筛选，如 cls/seg/reg/general/vlm/llm，all 表示全部"
    )

    model_config = ConfigDict(extra="allow")


class MySubscribeListRequest(BaseModel):
    """我的订阅列表请求参数模型"""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1)
    get_tools: bool = Field(default=False, description="是否返回服务的工具列表")
    indexs: MySubscribeListIndexs
    res_data: ResDataUser


class PublicServiceListIndexs(BaseModel):
    """公开服务列表查询条件模型"""

    search: str = ""
    role: str
    status: str = ""

    model_config = ConfigDict(extra="allow")


class PublicServiceListRequest(BaseModel):
    """公开服务列表请求参数模型"""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1)
    indexs: PublicServiceListIndexs
    res_data: ResDataUser


class StartOrStopServiceRequest(BaseModel):
    """启动或停止服务请求参数模型"""

    service_id: int
    status: str
    res_data: ResDataUser


class ApprovalServiceRequest(BaseModel):
    """审批服务请求参数模型"""

    service_id: int
    res_data: ResDataUser


class PingServiceRequest(BaseModel):
    """Ping服务请求参数模型"""

    service_id: Optional[int] = None
    # service_name: str
    secret_encrypted: Optional[str] = None
    credential_type: Optional[str] = None
    # service_url: str
    service_type: str
    model_name: Optional[str] = None  # LLM服务专用：模型名称


class GetToolListRequest(BaseModel):
    """获取工具列表请求参数模型"""

    service_id: int


class AddServiceTagRequest(BaseModel):
    """添加服务标签请求参数模型"""

    group_id: int
    tag_key: str
    tag_value: str
    res_data: ResDataUser


class GetServiceTagListRequest(BaseModel):
    """获取服务标签列表请求参数模型"""

    tag_group_id: Optional[int] = None
    res_data: ResDataUser


class DeleteServiceTagRequest(BaseModel):
    """删除服务标签请求参数模型"""

    tag_id: int
    res_data: ResDataUser


class AddTagGroupRequest(BaseModel):
    """添加标签分组请求参数模型"""

    group_key: str
    group_name: str
    display_order: int = 0
    res_data: ResDataUser


class DeleteTagGroupRequest(BaseModel):
    """删除标签分组请求参数模型"""

    group_id: int
    res_data: ResDataUser


class GetTagGroupRequest(BaseModel):
    """查询标签分组请求参数模型"""

    res_data: ResDataUser


class UserSubscribeServiceRequest(BaseModel):
    """用户订阅服务请求参数模型"""

    service_id: int
    res_data: ResDataUser


class UserCancelSubscribeServiceRequest(BaseModel):
    service_id: int
    res_data: ResDataUser


class PvStartOrStopRequest(BaseModel):
    """PV启动或停止请求参数模型"""

    user_id: str
    service_ids: List[int]
    pv_status: int


class PvUnsubscribeRequest(BaseModel):
    """PV取消订阅请求参数模型"""

    user_id: str
    service_ids: List[int]


class PvSubscribeRequest(BaseModel):
    """PV订阅请求参数模型"""

    user_id: str
    user_email: str
    api_key: str
    service_ids: List[int]


class PublicServiceListIndexsExt(BaseModel):
    """公开服务列表查询条件扩展模型"""

    service_name: str = ""
    service_type: str = ""
    sub_status: str = ""
    pv_status: int = 2

    model_config = ConfigDict(extra="allow")


class PublicServiceList1Request(BaseModel):
    """公开服务列表1请求参数模型"""

    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    user_id: str = ""
    hide_user_id: str = ""
    auth_code: str
    indexs: PublicServiceListIndexsExt


class PublicServiceList2Request(BaseModel):
    """公开服务列表2请求参数模型"""

    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    user_id: str = ""
    hide_user_id: str = ""
    indexs: PublicServiceListIndexsExt


class SubscribeServiceListIndexs(BaseModel):
    """订阅服务列表查询条件模型"""

    service_name: str = ""
    service_type: str = ""

    model_config = ConfigDict(extra="allow")


class SubscribeServiceListRequest(BaseModel):
    """订阅服务列表请求参数模型"""

    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    user_id: str = ""
    hide_user_id: str = ""
    indexs: SubscribeServiceListIndexs


class GetSubscriptionToolsRequest(BaseModel):
    """获取用户订阅服务的工具列表请求参数模型"""

    res_data: ResDataUser
    organ: Optional[str] = None
    data_type: Optional[str] = None
