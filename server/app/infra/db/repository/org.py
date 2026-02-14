"""
组织的增删改查
author: lidd
version: 2026-02-10
"""

from datetime import datetime
from typing import Optional

from app.infra.db.models.user_org import OrganizationsTable, UserRoleTable
from app.infra.db.session import get_db_session


class OrgRepository:
    """组织数据访问层。"""

    # ==================== 查询 ====================

    def query(
        self,
        org_id: Optional[str] = None,
        org_name: Optional[str] = None,
        status: Optional[str] = None,
        offset: int = 0,
        limit: Optional[int] = None,
        count_only: bool = False,
    ) -> OrganizationsTable | list[OrganizationsTable] | int | None:
        """
        通用查询方法。

        Args:
            org_id: 组织ID（传入后返回单条）
            org_name: 组织名称
            status: 组织状态
            offset: 分页偏移量
            limit: 分页大小
            count_only: 仅返回数量

        Returns:
            - 传入 org_id 时返回单条或 None
            - count_only=True 时返回 int
            - 否则返回 list
        """
        with get_db_session() as session:
            query = session.query(OrganizationsTable)

            if org_id is not None:
                return query.filter(OrganizationsTable.org_id == org_id).first()

            if org_name is not None:
                query = query.filter(OrganizationsTable.org_name == org_name)
            if status is not None:
                query = query.filter(OrganizationsTable.status == status)

            if count_only:
                return query.count()

            query = query.order_by(OrganizationsTable.create_at.desc()).offset(offset)
            if limit is not None:
                query = query.limit(limit)
            return query.all()

    def exists(self, org_id: str) -> bool:
        """判断组织是否存在"""
        with get_db_session() as session:
            return (
                session.query(OrganizationsTable)
                .filter(OrganizationsTable.org_id == org_id)
                .first()
            ) is not None

    def get_status(self, org_id: str) -> Optional[str]:
        """获取组织状态"""
        with get_db_session() as session:
            org = (
                session.query(OrganizationsTable)
                .filter(OrganizationsTable.org_id == org_id)
                .first()
            )
            return org.status if org else None

    # ==================== 新增 ====================

    def create(
        self,
        org_id: str,
        org_name: str,
        create_by: str,
        status: str = "enable",
        authorization_code: Optional[str] = None,
    ) -> OrganizationsTable:
        """创建组织"""
        with get_db_session() as session:
            org = OrganizationsTable(
                org_id=org_id,
                org_name=org_name,
                status=status,
                create_by=create_by,
                authorization_code=authorization_code,
            )
            session.add(org)
            session.flush()
            return org

    # ==================== 更新 ====================

    def update(
        self,
        org_id: str,
        org_name: Optional[str] = None,
        status: Optional[str] = None,
        authorization_code: Optional[str] = None,
    ) -> bool:
        """更新组织信息"""
        with get_db_session() as session:
            org = (
                session.query(OrganizationsTable)
                .filter(OrganizationsTable.org_id == org_id)
                .first()
            )
            if not org:
                return False

            if org_name is not None:
                org.org_name = org_name
            if status is not None:
                org.status = status
            if authorization_code is not None:
                org.authorization_code = authorization_code
            return True

    def update_status(self, org_id: str, status: str) -> bool:
        """更新组织状态"""
        with get_db_session() as session:
            org = (
                session.query(OrganizationsTable)
                .filter(OrganizationsTable.org_id == org_id)
                .first()
            )
            if not org:
                return False
            org.status = status
            return True


class UserRoleRepository:
    """用户角色绑定数据访问层。"""

    def query(
        self,
        user_id: Optional[str] = None,
        org_id: Optional[str] = None,
        role_identity: Optional[str] = None,
        count_only: bool = False,
    ) -> list[UserRoleTable] | int:
        """查询用户角色"""
        with get_db_session() as session:
            query = session.query(UserRoleTable)

            if user_id is not None:
                query = query.filter(UserRoleTable.user_id == user_id)
            if org_id is not None:
                query = query.filter(UserRoleTable.org_id == org_id)
            if role_identity is not None:
                query = query.filter(UserRoleTable.role_identity == role_identity)

            if count_only:
                return query.count()
            return query.all()

    def get_user_roles(self, user_id: str) -> list[str]:
        """获取用户的角色标识列表"""
        with get_db_session() as session:
            roles = (
                session.query(UserRoleTable)
                .filter(UserRoleTable.user_id == user_id)
                .all()
            )
            return [r.role_identity for r in roles]

    def count_org_admins(self, org_id: str) -> int:
        """统计组织内管理员数量"""
        with get_db_session() as session:
            return (
                session.query(UserRoleTable)
                .filter(UserRoleTable.org_id == org_id)
                .filter(UserRoleTable.role_identity == "org_admin")
                .count()
            )

    def create(
        self,
        user_id: str,
        org_id: str,
        role_identity: str,
        role_name: str,
    ) -> UserRoleTable:
        """创建用户角色绑定"""
        with get_db_session() as session:
            role = UserRoleTable(
                user_id=user_id,
                org_id=org_id,
                role_identity=role_identity,
                role_name=role_name,
            )
            session.add(role)
            session.flush()
            return role

    def delete_by_user(self, user_id: str) -> int:
        """删除用户的所有角色绑定"""
        with get_db_session() as session:
            rows = (
                session.query(UserRoleTable)
                .filter(UserRoleTable.user_id == user_id)
                .delete(synchronize_session=False)
            )
            return rows

    def delete(self, user_id: str, role_identity: str) -> bool:
        """删除用户的指定角色"""
        with get_db_session() as session:
            rows = (
                session.query(UserRoleTable)
                .filter(UserRoleTable.user_id == user_id)
                .filter(UserRoleTable.role_identity == role_identity)
                .delete(synchronize_session=False)
            )
            return rows > 0
