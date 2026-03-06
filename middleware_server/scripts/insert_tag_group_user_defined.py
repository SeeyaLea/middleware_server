"""
在 tag_groups 表中插入 user_defined 分组记录。

参数：
  group_key    = user_defined
  group_name   = 自定义
  display_order = 1
  created_by   = 01kgs699cz938rd4gvj1ax9q1b

插入前先检查记录是否已存在（以 group_key 为唯一标识）。
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from project_services.database.pg_connection import get_db_session
from project_services.models.tag import TagGroup

GROUP_KEY = "user_defined"
GROUP_NAME = "自定义"
DISPLAY_ORDER = 1
CREATED_BY = "01kgs699cz938rd4gvj1ax9q1b"


def main():
    with get_db_session() as session:
        existing = session.query(TagGroup).filter_by(group_key=GROUP_KEY).first()
        if existing:
            print(f"记录已存在，跳过插入。")
            print(f"  id           = {existing.id}")
            print(f"  group_key    = {existing.group_key}")
            print(f"  group_name   = {existing.group_name}")
            print(f"  display_order= {existing.display_order}")
            print(f"  created_by   = {existing.created_by}")
            print(f"  created_at   = {existing.created_at}")
            return

        record = TagGroup(
            group_key=GROUP_KEY,
            group_name=GROUP_NAME,
            display_order=DISPLAY_ORDER,
            created_by=CREATED_BY,
        )
        session.add(record)

    print("插入成功。")
    print(f"  group_key     = {GROUP_KEY}")
    print(f"  group_name    = {GROUP_NAME}")
    print(f"  display_order = {DISPLAY_ORDER}")
    print(f"  created_by    = {CREATED_BY}")


if __name__ == "__main__":
    main()
