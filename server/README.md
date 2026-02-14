# Omni Middleware

## 目录边界
handlers：只收发请求，不写业务规则。
facade：编排流程（鉴权、事务、幂等、调用状态机）。
domain：状态迁移和业务规则唯一真源。
infra：数据库/Redis/外部系统实现。
workers：异步部署和补偿任务。