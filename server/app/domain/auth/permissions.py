from enum import Enum


class Permission(str, Enum):
    APPROVE_SERVICE = "approve_service"
    DEPLOY_SERVICE = "deploy_service"
    DELETE_SERVICE = "delete_service"


ALL_SERVICE_PERMISSIONS = {
    Permission.APPROVE_SERVICE,
    Permission.DEPLOY_SERVICE,
    Permission.DELETE_SERVICE,
}
