from sqlalchemy import Column, Integer, MetaData, String, Table, Text

metadata = MetaData()


t_user_service_tools_view = Table(
    "user_service_tools_view",
    metadata,
    Column("user_service_table_id", Integer),
    Column("service_id", Integer),
    Column("user_id", String(255)),
    Column("subscribe_status", String(255)),
    Column("service_name", String(255)),
    Column("service_type", String(255)),
    Column("service_url", Text),
    Column("credential_type", String(255)),
    Column("secret_encrypted", Text),
    Column("server_status", String(255)),
    Column("tool_id", Integer),
    Column("tool_name", String(255)),
    Column("tool_desc", Text),
    Column("input_schema", Text),
    Column("output_schema", Text),
)
