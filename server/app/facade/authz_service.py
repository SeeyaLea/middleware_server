from dataclasses import dataclass, field
from typing import Iterable

from ..domain.auth.permissions import Permission


class AuthorizationDenied(Exception):
    """授权拒绝。"""


@dataclass
class AuthzService:
    """
    授权决策层（RBAC）。

    输入：用户角色（role_identity）+ 目标权限
    输出：是否允许
    """

    role_permissions: dict[str, set[Permission]] = field(
        default_factory=lambda: {
            "super_admin": {permission for permission in Permission},
            "service_admin": {
                Permission.APPROVE_SERVICE,
                Permission.DEPLOY_SERVICE,
                Permission.DELETE_SERVICE,
            },
            "service_operator": {
                Permission.APPROVE_SERVICE,
                Permission.DEPLOY_SERVICE,
            },
            "service_reviewer": {
                Permission.APPROVE_SERVICE,
            },
        }
    )

    def can(self, role_identities: Iterable[str], permission: Permission | str) -> bool:
        target_permission = Permission(permission)
        for role_identity in role_identities:
            if target_permission in self.role_permissions.get(role_identity, set()):
                return True
        return False

    def authorize(self, role_identities: Iterable[str], permission: Permission | str):
        if not self.can(role_identities, permission):
            raise AuthorizationDenied(f"permission denied: {permission}")
