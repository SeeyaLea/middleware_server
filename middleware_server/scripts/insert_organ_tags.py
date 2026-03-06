"""
将 organ_dict_table 中的 name_zh 字段批量插入 domain_tags 表。

流程：
  1. 检查 tag_groups 表中是否存在 group_name = '器官' 的记录。
     - 不存在：插入新分组（group_key=organ，display_order 按当前最大值递增，
               created_by=01kgs699cz938rd4gvj1ax9q1b），并取得新 group_id。
     - 已存在：直接取 group_id。
  2. 以该 group_id 将器官数据批量插入 domain_tags 表。
"""

import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from sqlalchemy import func

from project_services.database.pg_connection import get_db_session
from project_services.models.tag import DomainTag, TagGroup

DATA_FILE = os.path.join(os.path.dirname(__file__), "organ_dict_table_202602281641.json")

GROUP_KEY = "organ"
GROUP_NAME = "器官"
TAG_KEY = "器官"
CREATED_BY = "01kgs699cz938rd4gvj1ax9q1b"


def main():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    organs = [item["name_zh"] for item in data["organ_dict_table"]]
    print(f"共读取 {len(organs)} 条器官数据")

    with get_db_session() as session:
        existing_group = session.query(TagGroup).filter_by(group_name=GROUP_NAME).first()

        if existing_group:
            group_id = existing_group.id
            print(f"tag_groups 中已存在 group_name='{GROUP_NAME}'，group_id={group_id}，跳过插入分组。")
        else:
            max_order = session.query(func.max(TagGroup.display_order)).scalar() or 0
            new_group = TagGroup(
                group_key=GROUP_KEY,
                group_name=GROUP_NAME,
                display_order=max_order + 1,
                created_by=CREATED_BY,
            )
            session.add(new_group)
            session.flush()
            group_id = new_group.id
            print(f"已插入新分组：group_key={GROUP_KEY}, group_name={GROUP_NAME}, "
                  f"display_order={new_group.display_order}, group_id={group_id}")

        tags = [
            DomainTag(
                group_id=group_id,
                tag_key=TAG_KEY,
                tag_value=name_zh,
                display_order=idx + 1,
                created_by=CREATED_BY,
            )
            for idx, name_zh in enumerate(organs)
        ]
        session.add_all(tags)

    print(f"成功插入 {len(tags)} 条记录到 domain_tags 表")
    print(f"  group_id      = {group_id}")
    print(f"  tag_key       = {TAG_KEY}")
    print(f"  created_by    = {CREATED_BY}")
    print(f"  display_order = 1 ~ {len(tags)}")


if __name__ == "__main__":
    main()
