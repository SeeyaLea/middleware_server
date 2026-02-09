import sys
import os

# 添加项目路径到sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from project_services.database.pg_connection import DBSession
from project_services.utils.public_tools import (
    generate_ulid,
    get_md5,
    make_now_datetime,
)
from project_services.models.user import UsersTable, UserRoleTable
from project_services.services.user_service import create_table_if_not_exists
from project_services.services.os_logs import LogSprint


def create_super_admin(email, password, user_name):
    """
    创建角色

    Returns:
        bool: 创建成功返回True，失败返回False
    """
    session = DBSession()
    try:
        # 检查邮箱是否已存在
        existing_user = (
            session.query(UsersTable)
            .filter(UsersTable.user_email == email, UsersTable.status != "deleted")
            .first()
        )

        if existing_user:
            print(f"❌ 错误：邮箱 {email} 已存在，用户ID: {existing_user.user_id}")
            # 检查是否已经是超级管理员
            admin_role = (
                session.query(UserRoleTable)
                .filter(
                    UserRoleTable.user_id == existing_user.user_id,
                    UserRoleTable.role_identity == "admin",
                )
                .first()
            )
            if admin_role:
                print(f"✅ 该用户已经是超级管理员")
            else:
                print(f"⚠️  该用户存在但不是超级管理员，可以手动添加admin角色")
            return False

        # 生成用户ID和授权码
        user_id = generate_ulid()
        user_authorization_code = generate_ulid()

        # 创建用户记录
        new_user = UsersTable(
            user_id=user_id,
            user_name=user_name,
            user_email=email,
            password=get_md5(get_md5(password)),  # 双重MD5加密
            org_id="",  # 超级管理员不需要组织，使用空字符串
            status="enable",
        )

        session.add(new_user)
        session.commit()

        # 创建超级管理员角色
        admin_role = UserRoleTable(
            user_id=user_id,
            org_id="",  # 超级管理员不需要组织，使用空字符串
            role_identity="admin",
            role_name="超管",
        )

        session.add(admin_role)
        session.commit()

        # 创建用户分表
        create_table_result = create_table_if_not_exists(user_id)
        if create_table_result == 0:
            print("⚠️  警告：创建用户分表失败，但不影响用户创建")

        print(f"✅ 超级管理员创建成功！")
        print(f"   用户ID: {user_id}")
        print(f"   用户名: {user_name}")
        print(f"   邮箱: {email}")
        print(f"   密码: {password}")
        print(f"   角色: 超管 (admin)")

        return True

    except Exception as e:
        session.rollback()
        print(f"❌ 创建超级管理员失败: {str(e)}")
        LogSprint.error(
            "\033[1;31m An error occurred in create_super_admin: %s\033[0m",
            str(e),
            exc_info=True,
        )
        return False
    finally:
        session.close()


if __name__ == "__main__":
    print("=" * 50)
    print("创建超级管理员")
    print("=" * 50)

    # 默认参数
    email = "admin@qq.com"
    password = "123456"
    user_name = "超级管理员"

    # 可以通过命令行参数覆盖默认值
    if len(sys.argv) > 1:
        email = sys.argv[1]
    if len(sys.argv) > 2:
        password = sys.argv[2]
    if len(sys.argv) > 3:
        user_name = sys.argv[3]

    print(f"邮箱: {email}")
    print(f"密码: {password}")
    print(f"用户名: {user_name}")
    print("-" * 50)

    success = create_super_admin(email=email, password=password, user_name=user_name)

    if success:
        print("\n✅ 脚本执行成功！")
        sys.exit(0)
    else:
        print("\n❌ 脚本执行失败！")
        sys.exit(1)
