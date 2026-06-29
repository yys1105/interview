# Wind.QC.AI.Service — 万得 AI 质检中台

**标签：** FastAPI · MCP · 核心模块

**技术栈：** Python 3 · FastAPI · MCP · Redis · httpx · AES-256-GCM · Pydantic

## 项目详情

- **API Key 安全体系**：从零设计 Key 完整生命周期管理（sk-qc.{KeyID}.{Secret}），密文 AES-256-GCM 加密（AAD 绑定防篡改），数据库仅存 HMAC-SHA256 哈希（加 pepper 盐），hmac.compare_digest 防时序攻击；覆盖对外 API 网关全链路鉴权
- **声明式权限管控**：通过 @access_api 装饰器声明接口所需权限，启动时自动扫描构建 PermissionRegistry，支持 AND/OR 逻辑组合；Redis 双缓存（HIT/MISS 防穿透）保护鉴权热点
- **MCP Server 管理**：实现 McpServerManager 动态 importlib 加载、热重载（数据库下载代码→卸载旧版→加载新版，不重启服务）、工具调用鉴权中间件
- FastAPI 异步全链路：Uvicorn 生产部署、httpx 异步客户端、Redis 连接池、asyncio.create_task 异步任务 + 轮询模式
