from sqlalchemy import Column, DateTime, Integer, MetaData, String, Table, Text

metadata = MetaData()


t_user_service_view = Table(
    "user_service_view",
    metadata,
    Column("id", Integer),
    Column("subscribe_date", DateTime),
    Column("subscribe_status", String(255)),
    Column("user_id", String(255)),
    Column("service_id", Integer),
    Column("org_id", String(255)),
    Column("provider_id", String(255)),
    Column("service_name", String(255)),
    Column("description", Text),
    Column("service_url", Text),
    Column("service_type", Text),
    Column("service_subtype", Text),
    Column("logo_img", Text),
    Column("credential_type", String(255)),
    Column("secret_encrypted", Text),
    Column("visibility", String(255)),
    Column("version", String(255)),
    Column("change_log", Text),
    Column("status", String(255)),
    Column("disable_by", String(255)),
    Column("approve_by", String(255)),
    Column("approve_date", DateTime),
    Column("create_date", DateTime),
    Column("update_date", DateTime),
    Column("subscribed_num", Integer),
    Column("org_name", String(255)),
)
