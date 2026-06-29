# GenerativeUI — Dynamic UI MCP Server

**标签：** 2026.05 · 独立开发 · 2,200行 + 41 tests

**技术栈：** React 18 · TypeScript · Vite · MCP 协议 · iframe sandbox · Vitest

## 项目详情

- **协议优先**：定义 host_ready / tool_result / ui_action 三类消息通信闭环，让 AI Agent 从"返回文字"升级为"返回可交互界面"
- **useReducer 状态机**驱动 Runtime 生命周期（idle→waiting→rendering→error），纯函数状态转换 100% 可测试
- 实现 **三层安全隔离**：postMessage origin 白名单→字段白名单→6 种组件白名单渲染；4 层异常兜底覆盖超时/坏 Schema/非法来源/组件崩溃
