#系统说明

## 版本 v0.1
MCP Middleware
主要功能：MCP 服务的统一网关、管理和监控。
开始时间 2025年7月
仓库地址

---
###表结构
用户表
- user_id
- username
- password
- email
- phone
- user_type(1超管、2子管、3普通用户)
- company_id
- status
- create_time
- update_time
- description


角色表
- role_id
- role_name
- parent_id
- status
- description
- create_time
- update_time

菜单信息表
- menu_id
- menu_name
- parent_id

权限策略表
用户-角色绑定表
菜单-权限策略绑定表
日志表


## 版本 v0.2
Omni Middleware
**Features**
* 集成 UnPuzzle 训练模型的部署
* 集成 vLLM 的统一网关、管理和监控
开始时间：2026.2.5

### 数据库
```
docker run -d \
  --name omni_middleware_psql \
  -p 13302:5432 \
  -e POSTGRES_USER=omni \
  -e POSTGRES_PASSWORD=bLOxxdhOUAINIhNKpN \
  -e POSTGRES_DB=omni_middleware \
  -v postgres-data:/var/lib/postgresql/omni_middleware \
  postgres:16.10
```

### redis
```
docker run -d \
  --name omni_middleware_redis \
  -p 13303:6379 \
  -e REDIS_PASSWORD=lBiXeCrN9sGzb \
  redis:8.0.3 /bin/sh -c 'redis-server --requirepass ${REDIS_PASSWORD}'
```

### 项目结构
之前的项目结构如下，一个功能点对应一个模块。这样的项目结构适合团队协作，但同时每个模块的导入繁重，也容易引起循环导入的问题。
```
project_services
├── apikey_module
├── approve_module
├── config.py
├── health_check_module
├── msg_module
├── public_module
├── service_module
├── system_config_module
├── unpuzzle_module
└── users_module
```
故重构为以下项目结构。