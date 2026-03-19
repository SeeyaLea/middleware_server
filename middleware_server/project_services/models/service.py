"""
author:jiaodc
date:2025/11/19
"""

from datetime import datetime

from sqlalchemy import Integer, String, Text, Column, DateTime, Boolean
from sqlalchemy.dialects.postgresql import JSONB

from project_services.database.pg_connection import my_engine
from project_services.models.base import Base


class ServiceTable(Base):
    """
    服务表
    """

    __tablename__ = "service_table"

    service_id = Column(Integer, primary_key=True, autoincrement=True, comment="服务ID")
    org_id = Column(String(255), nullable=True, comment="组织ID")
    provider_id = Column(String(255), nullable=False, comment="服务提供者ID")
    service_name = Column(String(255), nullable=False, comment="服务名称")
    service_type = Column(
        String(255), nullable=False, comment="服务类型: mcp, llm"
    )
    service_subtype = Column(
        String(255),
        nullable=True,
        default="",
        comment="服务子类型，比如mcp服务分为分类模型, 分割模型, 生存预测模型;llm 服务分为vlm 和 llm",
    )
    is_internal = Column(
        Boolean,
        nullable=True,
        comment="是内部服务"
    )
    description = Column(Text, nullable=True, comment="服务描述", default="")
    service_url = Column(Text, nullable=True, comment="服务地址", default="")
    logo_img = Column(Text, nullable=True, comment="logo图标", default="")
    credential_type = Column(String(255), nullable=True, comment="凭证类型", default="")
    secret_encrypted = Column(Text, nullable=True, comment="凭证密文", default="")
    visibility = Column(
        String(255),
        nullable=False,
        default="PUBLIC",
        comment="服务可见性: PUBLIC(公开), SELF(个人), ORG(组织)",
    )
    version = Column(String(255), nullable=False, default="1.0.0", comment="版本")
    change_log = Column(Text, nullable=True, comment="更新日志", default="")
    status = Column(
        String(255),
        nullable=False,
        default="PENDING",
        comment="服务状态: DRAFT(草稿), PENDING(审核中)， RUNNING(运行中)，REJECTED(已拒绝) "
        "STOPPED(已停止), DELETED(已删除）",
    )
    # 未被订阅：
    disable_by = Column(String(255), nullable=True, comment="停用人")
    approve_by = Column(String(255), nullable=True, comment="审核人")
    approve_date = Column(DateTime, nullable=True, comment="审核时间")
    create_date = Column(
        DateTime,
        nullable=False,
        default=datetime.strftime(datetime.now(), "%Y-%m-%d %H:%M:%S"),
        comment="创建时间",
    )
    update_date = Column(
        DateTime,
        nullable=False,
        default=datetime.strftime(datetime.now(), "%Y-%m-%d %H:%M:%S"),
        onupdate=datetime.strftime(datetime.now(), "%Y-%m-%d %H:%M:%S"),
        comment="更新时间",
    )
    subscribed_num = Column(Integer, nullable=False, default=0, comment="订阅数量")
    model_status = Column(
        String(255),
        nullable=True,
        comment="模型状态: UNLOADED(未加载), LOADING(加载中), LOADED(已加载), FAILED(加载失败)",
    )
    extra_info = Column(JSONB)


class McpToolsTable(Base):
    """
    MCP工具表

    """

    __tablename__ = "mcp_tools_table"

    tool_id = Column(Integer, primary_key=True, autoincrement=True, comment="工具id")
    service_id = Column(Integer, comment="服务id", nullable=False)
    tool_name = Column(String(255), comment="工具名称", nullable=True)
    tool_desc = Column(Text, comment="工具描述", nullable=True)
    input_schema = Column(Text, comment="输入参数", nullable=True)  # JSON格式
    output_schema = Column(Text, comment="输出参数", nullable=True)  # JSON格式


class UserServiceTable(Base):
    """
    用户订阅MCP服务
    """

    __tablename__ = "user_service_table"

    id = Column(Integer, primary_key=True, autoincrement=True, comment="主键ID")
    service_id = Column(Integer, nullable=False, comment="服务ID")
    user_id = Column(String(255), nullable=False, comment="用户ID")
    # PENDING(待审核)/APPROVED(已订阅)/REJECTED(拒绝)/CANCEL(已取消订阅)NOT_SUBSCRIBE(未订阅)
    subscribe_status = Column(
        String(255), nullable=False, default="PENDING", comment="订阅状态 "
    )
    subscribe_date = Column(
        DateTime,
        nullable=False,
        default=datetime.strftime(datetime.now(), "%Y-%m-%d %H:%M:%S"),
        comment="订阅时间",
    )


metadata = Base.metadata
