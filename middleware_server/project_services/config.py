# ===== 会话时间配置 =====
TOKEN_EXPIRE = 60 * 60 * 24  # 登录会话周期，默认24小时， 单位秒
QUOTA_EXPIRE = 60 * 60 * 24  # 配额缓存周期，默认24小时

# ===== 日志配置 =====
IS_WRITE_LOG = True  # 是否写入日志
LOG_FILE_NAME = "server_v2.log"  # 日志文件名
LOG_DIR_NAME = "/home/workenv/omni_middleware/middleware_server/logs"  # 日志目录名
LOG_FORMAT = "%(asctime)s - %(filename)s[line:%(lineno)d] - %(levelname)s: %(message)s"  # 日志格式
LOG_BACKUP_COUNT = 30  # 日志备份保留天数

# ===== JWT配置 =====
# 前端用户JWT密钥
USER_JWT_SECRET = "9kC6x7icTxxG8nWE"
USER_JWT_ALGORITHM = "HS256"

# 服务间JWT密钥（与其他服务约定）
SERVICE_JWT_SECRET = "S2v8KxPmQ7wR3jN5"
SERVICE_JWT_ALGORITHM = "HS256"

# 接口加密密钥
API_SECRET = "2FC17EB26DF8678DB23A31803218F09AB69D7469PV"

# 是否允许多账号登录
ALLOW_MULTIPLE_LOGIN = True

# ===== pg数据库配置 =====
# 主业务数据库连接信息
MYDB_USER = "omni"
MYDB_PASSWD = "bLOxxdhOUAINIhNKpN"
MYDB_ADRESS = "10.201.0.11"
MYDB_PORT = "13302"
MYDB_NAME = "omni_middleware"

# 分表数据库连接信息
AK_USER = "omni"
AK_PASSWD = "bLOxxdhOUAINIhNKpN"
AK_ADRESS = "10.201.0.11"
AK_PORT = "13302"
AK_NAME = "apikey_call_logs"

# ===== redis配置 =====
sentinel_info = ""  # 保持打开

# 单机版：
REDISE_ADDR = "10.201.0.11"
REDISE_PORT = "13303"
REDISE_PASSWORD = "lBiXeCrN9sGzb"

# ===== 短信配置 =====
sms_send_url = "http://sh2.cshxsp.com/sms.aspx"  # 接口地址：根据接口文档填写
account = "jkwl261"  # account为实际账户名;查看用户名：登录用户中心->验证码通知短信>产品总览->API接口信息->APIID
sms_password = "8nNB2JxjaDc="  # 为实际短信发送密码;查看密码：登录用户中心->验证码通知短信>产品总览->API接口信息->APIKEY
sms_host = "http://wwwip400.cc/"  # 短信平台地址，暂时没有用到，这里用的是华信短信服务。
sms_sign = "【华信】（贵州翔明科技）"
IS_SMS = False  # 是否开启短信验证

# ===== 发送邮件配置 =====
IS_EMAIL = False  # 是否开启邮箱验证
EMAIL_TYPE = 2  # 发送方式，1为翔明邮箱，2为163邮箱
EMAIL_HOST = "smtp.163.com"  # 发送服务器地址
EMAIL_PORT = 465  # 端口 有时候是25
EMAIL_HOST_USER = "xmkj_zabbix@163.com"  # 发出邮箱用户
EMAIL_HOST_PASSWORD = "XQSJULKJABVWVQDK"  # 开启SMTP服务的密码
EMAIL_USE_TLS = False
EMAIL_FROM = "xmkj_zabbix@163.com"  # 发出的邮箱

# ===== 统一登录认证url =====
AUTH_URL = "http://10.201.0.10:10099"

# ===== UnPuzzle MCP部署服务地址 =====
UNPUZZLE_MCP_BASE_URL = "http://10.100.2.228:13550"
UNPUZZLE_MCP_REGISTER_URL = f"{UNPUZZLE_MCP_BASE_URL}/register_server"
UNPUZZLE_MCP_UNREGISTER_URL = f"{UNPUZZLE_MCP_BASE_URL}/unregister_mcp"
UNPUZZLE_MCP_LOAD_MODEL_URL = f"{UNPUZZLE_MCP_BASE_URL}/user_load_model"
UNPUZZLE_MCP_UNLOAD_MODEL_URL = f"{UNPUZZLE_MCP_BASE_URL}/user_unload_model"
