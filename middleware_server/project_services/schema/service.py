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
    service_type: Literal["mcp", "unpuzzle_mcp", "vlm", "llm"] | None = None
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
    service_tag: List[Any] = Field(default_factory=list)
    mcp_service_type: Optional[str] = None
    onnx_path: Optional[str] = None
    model_config_path: Optional[str] = None
    data_type: Optional[str] = None
    task_type: Optional[str] = None

    @model_validator(mode="after")
    def validate_service_type(self):
        """验证服务类型"""
        if self.service_type == "mcp" and not self.mcp_service_type:
            raise ValueError("MCP服务类型不能为空")
        if self.service_type == "unpuzzle_mcp":
            if not self.onnx_path:
                raise ValueError("UnPuzzle MCP的ONNX路径不能为空")
            if not self.model_config_path:
                raise ValueError("UnPuzzle MCP的模型配置路径不能为空")
            if not self.data_type:
                raise ValueError("UnPuzzle MCP的数据类型不能为空")
            if not self.task_type:
                raise ValueError("UnPuzzle MCP的任务类型不能为空")
        return self

    def model_dump(self, **kwargs):
        """模型序列化"""
        data = super().model_dump(**kwargs)
        data["org_id"] = self.res_data.org_id
        data["provider_id"] = self.res_data.user_id
        data.pop("res_data")
        return data


class DeleteServiceRequest(BaseModel):
    """删除服务请求参数模型"""

    res_data: ResDataUser
    current_role: str
    service_id: int


class UpdateServiceRequest(BaseModel):
    """更新服务请求参数模型"""

    service_id: int
    service_name: str
    description: str
    service_url: str
    logo_img: str
    visibility: str
    version: str
    credential_type: Optional[str] = ""
    secret_encrypted: Optional[str] = ""
    service_tag: List[Any] = Field(default_factory=list)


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
    status: Optional[Literal["all", "not_subscribed"]] = Field(
        default="all", description="订阅状态筛选，all(全部)、not_subscribed(未订阅)"
    )
    visibility: Optional[Literal["self", "org", "all"]] = Field(
        default="all",
        description="可见性筛选，self(仅自己)、org(本组织)、all(全部可见)",
    )
    service_type: Literal["mcp", "unpuzzle_mcp", "vlm", "llm"] = Field(
        ..., description="服务类型"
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
    service_type: Literal["mcp", "unpuzzle_mcp", "vlm", "llm"] = Field(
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
    status: str = ""

    model_config = ConfigDict(extra="allow")


class MySubscribeListRequest(BaseModel):
    """我的订阅列表请求参数模型"""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1)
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
    service_name: str
    secret_encrypted: str = ""
    credential_type: str = ""
    service_url: str


class GetToolListRequest(BaseModel):
    """获取工具列表请求参数模型"""

    service_id: int


class AddServiceTagRequest(BaseModel):
    """添加服务标签请求参数模型"""

    tag_name: str
    res_data: ResDataUser


class GetServiceTagListRequest(BaseModel):
    """获取服务标签列表请求参数模型"""

    res_data: ResDataUser


class DeleteServiceTagRequest(BaseModel):
    """删除服务标签请求参数模型"""

    tag_id: int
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
