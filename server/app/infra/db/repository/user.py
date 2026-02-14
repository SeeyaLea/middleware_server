"""
用户的增删改查
author: lidd
version: 2026-02-10
"""

from datetime import datetime
from typing import Optional

from app.infra.db.models.user_org import UsersTable
from app.infra.db.session import get_db_session


class UserRepository:
    """用户数据访问层。"""

    # ==================== 查询 ====================

    def query(
        self,
        user_id: Optional[str] = None,
        user_name: Optional[str] = None,
        user_email: Optional[str] = None,
        org_id: Optional[str] = None,
        status: Optional[str] = None,
        offset: int = 0,
        limit: Optional[int] = None,
        count_only: bool = False,
    ) -> UsersTable | list[UsersTable] | int | None:
        """
        通用查询方法，支持多条件组合查询。

        Args:
            user_id: 用户ID（精确匹配，传入后返回单条）
            user_name: 用户名（精确匹配）
            user_email: 邮箱（精确匹配）
            org_id: 组织ID
            status: 用户状态（enable/disable）
            offset: 分页偏移量
            limit: 分页大小，None 表示不限制
            count_only: 仅返回数量

        Returns:
            - 传入 user_id 时返回单条 UsersTable 或 None
            - count_only=True 时返回 int
            - 否则返回 list[UsersTable]
        """
        with get_db_session() as session:
            query = session.query(UsersTable).filter(UsersTable.status != "deleted")

            if user_id is not None:
                return query.filter(UsersTable.user_id == user_id).first()

            if user_name is not None:
                query = query.filter(UsersTable.user_name == user_name)
            if user_email is not None:
                query = query.filter(UsersTable.user_email == user_email)
            if org_id is not None:
                query = query.filter(UsersTable.org_id == org_id)
            if status is not None:
                query = query.filter(UsersTable.status == status)

            if count_only:
                return query.count()

            query = query.order_by(UsersTable.create_at.desc()).offset(offset)
            if limit is not None:
                query = query.limit(limit)
            return query.all()

    def exists(self, user_email: Optional[str] = None, user_id: Optional[str] = None) -> bool:
        """判断用户是否存在"""
        with get_db_session() as session:
            query = session.query(UsersTable).filter(UsersTable.status != "deleted")
            if user_email is not None:
                query = query.filter(UsersTable.user_email == user_email)
            if user_id is not None:
                query = query.filter(UsersTable.user_id == user_id)
            return query.first() is not None

    # ==================== 新增 ====================

    def create(
        self,
        user_id: str,
        user_name: str,
        org_id: str,
        password: str,
        user_email: str,
        status: str = "enable",
    ) -> UsersTable:
        """创建用户"""
        with get_db_session() as session:
            user = UsersTable(
                user_id=user_id,
                user_name=user_name,
                org_id=org_id,
                password=password,
                user_email=user_email,
                status=status,
            )
            session.add(user)
            session.flush()
            return user

    def batch_create(self, users: list[dict]) -> list[UsersTable]:
        """批量创建用户"""
        with get_db_session() as session:
            user_objects = [
                UsersTable(
                    user_id=u["user_id"],
                    user_name=u["user_name"],
                    org_id=u["org_id"],
                    password=u["password"],
                    user_email=u["user_email"],
                    status=u.get("status", "enable"),
                )
                for u in users
            ]
            session.add_all(user_objects)
            session.flush()
            return user_objects

    # ==================== 更新 ====================

    def update(
        self,
        user_id: str,
        user_name: Optional[str] = None,
        user_email: Optional[str] = None,
        password: Optional[str] = None,
        status: Optional[str] = None,
    ) -> bool:
        """更新用户信息，返回是否更新成功"""
        with get_db_session() as session:
            user = (
                session.query(UsersTable)
                .filter(UsersTable.user_id == user_id)
                .filter(UsersTable.status != "deleted")
                .first()
            )
            if not user:
                return False

            if user_name is not None:
                user.user_name = user_name
            if user_email is not None:
                user.user_email = user_email
            if password is not None:
                user.password = password
            if status is not None:
                user.status = status
            return True

    def update_status(
        self,
        user_id: str,
        status: str,
        operator_id: Optional[str] = None,
    ) -> bool:
        """更新用户状态（enable/disable）"""
        with get_db_session() as session:
            user = (
                session.query(UsersTable)
                .filter(UsersTable.user_id == user_id)
                .filter(UsersTable.status != "deleted")
                .first()
            )
            if not user:
                return False

            user.status = status
            if status == "disable" and operator_id:
                user.disable_by = operator_id
            return True

    def update_password(self, user_id: str, new_password: str) -> bool:
        """更新用户密码"""
        with get_db_session() as session:
            user = (
                session.query(UsersTable)
                .filter(UsersTable.user_id == user_id)
                .filter(UsersTable.status != "deleted")
                .first()
            )
            if not user:
                return False
            user.password = new_password
            return True

    # ==================== 删除 ====================

    def soft_delete(self, user_id: str, operator_id: Optional[str] = None) -> bool:
        """逻辑删除用户"""
        with get_db_session() as session:
            user = (
                session.query(UsersTable)
                .filter(UsersTable.user_id == user_id)
                .filter(UsersTable.status != "deleted")
                .first()
            )
            if not user:
                return False

            user.status = "deleted"
            user.deleted_at = datetime.now()
            user.deleted_by = operator_id
            return True

    def hard_delete(self, user_id: str) -> bool:
        """物理删除用户"""
        with get_db_session() as session:
            rows = (
                session.query(UsersTable)
                .filter(UsersTable.user_id == user_id)
                .delete(synchronize_session=False)
            )
            return rows > 0