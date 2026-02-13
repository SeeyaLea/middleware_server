"""
author:WuZhengJin
date:2025/11/19
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func

from project_services.database.pg_connection import my_engine

Base = declarative_base()
metadata = Base.metadata


# 用户表
class UsersTable(Base):
    __tablename__ = "users_table"
    user_id = Column(String(255), primary_key=True, comment="用户id")
    user_name = Column(String(255), comment="用户名")
    org_id = Column(String(255), comment="所属组织id")
    password = Column(String(255), comment="密码")
    user_email = Column(String(255), comment="邮箱")
    authorization_code = Column(String(255), comment="授权码")
    create_at = Column(
        DateTime(timezone=True),
        server_default=func.current_timestamp(),
        comment="创建时间",
    )
    deleted_at = Column(DateTime(timezone=True), comment="删除时间")
    deleted_by = Column(String(255), comment="删除人")
    status = Column(String(255), comment="状态")  # enable/disable/deleted
    disable_by = Column(String(255), comment="禁用人")

    @property
    def create_date(self):
        return self.create_at.strftime("%Y-%m-%d %H:%M:%S")

    @property
    def deleted_date(self):
        return self.deleted_at.strftime("%Y-%m-%d %H:%M:%S")


# 组织表
class OrganizationsTable(Base):
    __tablename__ = "organizations_table"

    org_id = Column(String(255), primary_key=True, comment="组织id")
    org_name = Column(String(255), comment="组织名称")
    status = Column(
        String(255), comment="状态"
    )  # enable/disable，组织停用，服务和用户都停用
    create_by = Column(String(255), comment="创建人")
    create_at = Column(
        DateTime(timezone=True),
        server_default=func.current_timestamp(),
        comment="创建时间",
    )
    authorization_code = Column(String(255), comment="授权码")

    @property
    def create_date(self):
        return self.create_at.strftime("%Y-%m-%d %H:%M:%S")


# 用户角色绑定表
class UserRoleTable(Base):
    __tablename__ = "user_role_table"

    id = Column(Integer, primary_key=True, comment="表自增id", autoincrement=True)
    user_id = Column(String(255), comment="用户id")
    org_id = Column(String(255), comment="组织id")
    role_identity = Column(
        String(255), comment="角色标识"
    )  # admin/org_admin/service_provider/user
    role_name = Column(
        String(255), comment="角色名称"
    )  # admin/org_admin/service_provider/user/超管/组织管理/服务提供者/普通用户


# 组织配置表
class OrgConfigTable(Base):
    __tablename__ = "org_config_table"
    id = Column(Integer, primary_key=True, autoincrement=True, comment="表自增id")
    org_id = Column(String(255), comment="组织id")
    config = Column(Text, comment="配置")


metadata = Base.metadata.create_all(my_engine)  # 将模型映射到数据库中
