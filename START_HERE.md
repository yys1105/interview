# Interview Project Start Here

这个目录是姚焱舒的面试准备工作区。下次进入项目时，先读本文件，再按目标选择对应材料。

## 当前候选人定位

- 求职方向：前端开发 / AI 全栈开发
- 核心叙事：9 年前端工程化经验 + 近两年 AI 全栈落地，擅长用协议、约定、自动化和安全边界管理复杂系统。
- 主推技术栈：React 18、Redux Toolkit、RTK Query、TypeScript、Python FastAPI、Redis、MCP、AI Agent 工具链。
- 回答风格关键词：诚实区分已实现和未实现、讲清约束与取舍、用工程化结果证明能力。

## 下次快速进入顺序

1. 读 `prep/面试信息.md`：候选人完整画像、经历、项目和技能。
2. 读 `prep/知识体系总览.md`：把前端、Python、SQL、AI 串成统一面试叙事。
3. 读 `prep/项目到知识点映射.md`：遇到基础题时知道该挂回哪个项目。
4. 读 `prep/30天面试补强路线.md`：按天补齐前端、Python、SQL、AI。
5. 读 `prep/面试准备手册.md`：三个核心项目的电梯演讲、预测追问、基础题速查。
6. 读 `memory/interview/stories.json`：STAR 故事库，可直接用于行为面和项目深挖。
7. 根据目标岗位选择项目材料：
   - AI 全栈 / AI 公司：`projects/GenerativeUI.md` + `projects/Wind.QC.AI.Service.md`
   - 前端架构 / 中后台：`projects/Woodpecker.md` + `projects/GenerativeUI.md`
   - 全栈 / 平台中台：`projects/Wind.QC.AI.Service.md` + `projects/Woodpecker.md`
8. 如果要模拟面试，读 `prep/面试模拟提示词.md`，优先使用模式 B 或模式 D。

## 目录结构

| 目录 | 用途 |
| --- | --- |
| `prep/` | 主复习资料：候选人信息、准备手册、模拟提示词。 |
| `projects/` | 四个项目卡片：Woodpecker、Wind.QC.AI.Service、GenerativeUI、workout-script。 |
| `mock-records/deep-dives/` | 单项目深挖模拟记录。 |
| `mock-records/full-sessions/` | 完整多轮模拟记录。 |
| `resumes/` | 原始简历 PDF 与目标简历。 |
| `resumes/targeted/` | 已生成的目标岗位/城市简历 PDF 和 DOCX。 |
| `code/` | 简历生成脚本、代码题示例和测试。 |
| `memory/interview/` | 本地面试记忆库，目前主要是 STAR 故事库。 |
| `skills/` | 本地面试、简历、求职相关 skills。 |

## 文件说明

| 文件 | 用途 |
| --- | --- |
| `prep/面试信息.md` | 主简历信息源，包含基本信息、工作经历、核心项目、技能和自我评价。 |
| `prep/知识体系总览.md` | 把前端、Python、SQL、AI 串成 AI 全栈应用能力的总览。 |
| `prep/30天面试补强路线.md` | 每天 60-90 分钟的系统复习路线，按周补齐主线、基础和抗追问。 |
| `prep/前端核心知识背诵卡.md` | React、状态管理、权限路由、性能、测试、CI/CD、AI 辅助研发。 |
| `prep/Python后端知识背诵卡.md` | FastAPI、Pydantic、异步、Redis、API Key、安全鉴权、MCP 热重载。 |
| `prep/SQL数据库知识背诵卡.md` | SQL 基础、JOIN、索引、事务、慢查询、分页、数据质检场景。 |
| `prep/AI全栈前沿背诵卡.md` | Agent、Tools、MCP、RAG、Guardrails、Tracing、Evals、动态 UI。 |
| `prep/项目到知识点映射.md` | 将 Woodpecker、Wind.QC.AI.Service、GenerativeUI、workout-script 映射到面试知识点。 |
| `prep/面试准备手册.md` | 主复习材料，包含项目电梯演讲、预测追问、陷阱题、React/JS/安全/性能基础题。 |
| `prep/面试模拟提示词.md` | 模拟面试提示词模板，包含项目深挖、混合面试、压力面试、AI 全栈专项等模式。 |
| `mock-records/full-sessions/面试问答记录-模式A-四场完整版.md` | 四个项目的深挖模拟记录，适合复盘项目追问和压力问题。 |
| `mock-records/full-sessions/面试问答记录-模式B-混合面试.md` | 自我介绍、项目深挖、基础题、场景设计的综合模拟记录。 |
| `mock-records/deep-dives/面试记录-*.md` | 单项目深挖记录，按项目拆分保存。 |
| `projects/GenerativeUI.md` | Dynamic UI MCP Server 项目卡片。 |
| `projects/Wind.QC.AI.Service.md` | AI 质检中台项目卡片。 |
| `projects/Woodpecker.md` | 质检管理系统项目卡片。 |
| `projects/workout-script.md` | 工单自动化同步脚本项目卡片。 |
| `resumes/姚焱舒-前端AI全栈开发.pdf` | 原始简历 PDF。 |
| `resumes/targeted/` | 已生成的目标简历，包含上海 25-30K、苏州 18-22K 的 PDF 和 DOCX。 |
| `code/generate_target_resumes.py` | 定制简历生成脚本，输出到 `resumes/targeted/`。 |
| `code/autoRetry.ts` / `code/autoRetry.test.ts` | TypeScript 自动重试示例和测试，可能用于手写题或代码能力展示。 |
| `.claude/`、`.clawhub/` | 工具配置目录。通常不用手动读。 |
| `node_modules/` | 依赖目录。通常不用手动读。 |

## 核心项目优先级

### 1. Woodpecker

- 定位：大型 React 中后台 / 前端架构项目。
- 亮点：70+ 模块、85 个 RTK Query API 自动注册、权限驱动路由、KeepAlive 标签页、多层 API 拦截器链、AI 参与研发全流程、CI/CD 多环境构建。
- 面试价值：证明大型前端工程化、复杂度治理、团队协作、AI 辅助研发落地和持续交付能力。

### 2. Wind.QC.AI.Service

- 定位：AI 质检中台 / Python FastAPI 后端 / MCP Server 管理。
- 亮点：API Key 生命周期、AES-256-GCM、HMAC、compare_digest、防时序攻击、声明式权限、Redis 双缓存、MCP 热重载。
- 面试价值：证明 AI 全栈、安全设计、后端异步链路和平台化能力。

### 3. GenerativeUI

- 定位：MCP + React + iframe sandbox 的动态 UI Runtime。
- 亮点：host_ready / tool_result / ui_action 三类协议、useReducer 状态机、三层安全隔离、4 层异常兜底、41 tests。
- 面试价值：证明 AI-Native 应用理解、协议设计、前端安全和独立探索能力。

### 4. workout-script

- 定位：浏览器端自动化同步脚本。
- 亮点：Tampermonkey、Vite、Cron、任务队列、CI 自动部署、并发控制。
- 面试价值：适合作为解决实际业务问题、自动化提效和方案退出时机的补充案例。

## 已知强项

- 项目叙事完整，能从背景、架构、难点、权衡、结果讲清楚。
- 回答压力追问时能诚实承认边界，例如测试覆盖不足、热重载旧引用漂移、缓存一致性延迟。
- 有一句强辨识度表达：不把正确性寄托在人的自觉上，而是用协议、约定、自动化和安全边界把规则放进系统。

## 已知薄弱点 / 下次优先补

- 基础题不能跳过。重点补 React hooks、usePrevious、事件循环、Promise、XSS/CSRF、性能优化。
- 一些业务价值数字还可补强，例如 Woodpecker 日活、工单量、性能提升、接口 QPS、P99、团队规模。
- AI 全栈方向可继续补 RAG、Function Calling、Agent 编排、评测与可观测性等内容。

## 推荐下次任务

- 要复习：从 `prep/面试准备手册.md` 第 5 章基础题开始。
- 要补体系：先读 `prep/知识体系总览.md`，再读 `prep/项目到知识点映射.md`，最后按方向刷背诵卡。
- 要模拟：使用 `prep/面试模拟提示词.md` 的模式 B，或针对 AI 岗位使用模式 D。
- 要改简历：看 `resumes/targeted/` 现有定制版本，再改 `code/generate_target_resumes.py`。
- 要新增故事：更新 `memory/interview/stories.json`，保持 STAR 格式。
