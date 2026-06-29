# 面试问答记录 — 模式 B 混合面试

> **候选人：** 姚焱舒
> **面试模式：** 模式 B — 混合面试（自我介绍 + 项目深挖 + 基础题 + 场景设计）
> **日期：** 2026-06-05

---

## 第 1 轮：自我介绍

**面试官：** 请用 2 分钟左右做一个自我介绍——告诉我你是谁、你做过什么、你擅长什么、以及你下一阶段想做什么。

**候选人：** 你好，我叫姚焱舒，9 年前端开发经验，目前在苏州。2017 年从徐州工程学院计算机专业毕业，从一线前端做到 AI 全栈。上一份工作在万得，待了四年多。

这四年我做的最重要的事，是从 0 到 1 主导搭建了万得的质检技术体系——

前端方面，我主导了 Woodpecker 质检管理系统，一个覆盖 70 多个业务模块的大型 React 项目。我设计了"约定优于配置"的自动注册架构，模块接入从 2 小时降到 15 分钟，团队 4 人并行开发互不影响。636 个提交、223 个 PR，支撑了整个质检部门的日常运作。

后端方面，我做了 Wind.QC.AI.Service 质检中台，用 FastAPI 从零设计了一套 API Key 安全体系——AES-256-GCM 加密、HMAC 哈希验证、防时序攻击，还有声明式权限管控和 MCP Server 热重载。

独立项目方面，我开发了 GenerativeUI——一个基于 MCP 协议的动态 UI 渲染引擎，让 AI Agent 从"返回文字"升级为"返回可交互界面"，2200 行代码、41 个测试，从协议到实现到测试走了完整流程。

我擅长的东西可以用一句话概括：不把正确性寄托在人的自觉上——用协议、约定和自动化把规则烧进系统里。不管是 Woodpecker 的自动注册让"忘加配置"这件事不可能发生，还是 API Key 体系里"不加装饰器就等于默认拒绝"，还是 GenerativeUI 的三层安全白名单——我一直默认人会犯错，所以架构的职责是让错的事情在系统里根本做不了。

下一阶段我想在 AI 全栈方向走得更深。过去两年我实际上已经在做 MCP Server 和 Agent 工具链的实践，接下来想把这些积累落地到真正的 AI-Native 产品里——不只是把 AI 当成辅助工具，而是设计以 AI Agent 为核心的架构。如果团队有前端架构的沉淀需求，我九年的经验也能直接贡献。

**评分：4.0 / 5**

**面试官点评：** 结构有层次——从个人背景→核心项目→能力概括→未来方向，逻辑顺畅。"不把正确性寄托在人的自觉上"这句话做收束有力。四个项目各有代表性。两个改进点：缺少业务价值数字（"支撑了整个质检部门的日常运作"可以说得更具体——多少人？多少日均工单量？一个数字就能让"支撑"从形容词变事实）；"AI 全栈"方向说得偏虚——"落地到真正的 AI-Native 产品"具体指什么类型的公司或产品？

---

## 第 2 轮：项目深挖 — GenerativeUI 增量更新 vs 完整替换

**面试官：** 你简历里写到 host_ready / tool_result / ui_action 三类消息定义了通信闭环。那在这个协议里，如果 Agent 想把一个已经渲染的 UI 改掉——比如表格里新增了一行、表单里某个字段变灰了——它是发一个新的 tool_result 完整替换整个 UI，还是有一个"增量更新"的机制？为什么这样设计？

**候选人：** 这个问题切到了一个我还没被问过的设计细节。我先诚实说当前设计的实际情况，然后解释为什么这样选择，最后说改进方向。

当前设计：完整替换，没有增量更新机制。

tool_result 的语义是"这是当前应该渲染的完整 UI"，不是"这是对上一个 UI 的修改"。Agent 每次调用工具，返回一个全新的 UI Schema，Runtime 收到后走状态机完整渲染——rendering → waiting → rendering，旧的 UI 被完整替换。

所以你说的场景——表格新增一行、表单字段变灰——在当前协议里，Agent 会重新生成整个 Schema，包括没变的部分。Runtime 这边，整个 UI 销毁重建。

为什么这样设计——三个理由，但我承认其中两个是取舍而不是真理。

第一，状态一致性——这是最强的理由。

增量更新的核心难题不是"怎么描述变化"，而是"Agent 和 Runtime 对当前 UI 状态的理解是否一致"。

```
Agent 视角: 表格有 10 行，第 3 行是高亮的
Runtime 实际: 表格有 10 行，但用户刚才手动排序了，第 5 行是高亮的
Agent 发增量指令: "把第 11 行加到第 3 行后面"
Runtime 收到: 但第 3 行在用户视角里已经是第 7 行了
→ 插入位置错了
```

增量更新的前提是双方对"当前状态"有一致视图。但在这个系统里，Runtime 渲染的 UI 是用户可以交互的——排序、筛选、分页这些操作改变了 Runtime 的本地状态，Agent 不知道。

完整替换绕过了这个问题——Agent 不依赖"我认为 Runtime 现在长什么样"，它只描述"我希望 UI 长什么样"。Runtime 收到后用新 Schema 完整渲染，所有状态重置为 Agent 指定的初始值。状态不一致的可能性为零。

第二，协议简单性——但这是一个取舍。

三类消息，每类语义明确，没有嵌套的 diff/patch 指令。tool_result 就是一个"完整 UI 快照"——这个定义让 Runtime 的实现简单、可测试、没有"部分更新失败后 UI 处于中间态"的情况。

代价是冗余。改一个表单字段的 disabled 状态，要重传整个 Schema——包括没变的 5 个图表、3 个表格。这在 Schema 小的场景下无所谓，Schema 大了是浪费。

第三，和 LLM 的输出模式匹配——但这也是双刃剑。

LLM 输出完整 Schema 比输出 diff 更自然——LLM 擅长生成"完整的最终状态"，不擅长计算"从 A 到 B 的最小变更集"。要求它输出增量 diff 意味着 LLM 需要先理解当前 Schema、再计算差异——增加了出错概率和 token 消耗。

但反过来说，完整 Schema 也存在浪费。如果 Agent 只想在之前的 UI 基础上加一行数据，让它重新生成整个 Schema 是浪费 tokens 和时间的。

所以这是一个刻意为之的简化——用冗余换取一致性，用完整替换避免状态同步难题。

改进方向：patch 类型的 tool_result + 幂等操作

新增一种 tool_result 的子类型，mode: "full" 还是完整替换，mode: "patch" 是增量：

```
// 完整替换（现有行为）
{ type: "tool_result", mode: "full", schema: { ... 完整 UI ... } }

// 增量更新（新增）
{ type: "tool_result", mode: "patch", operations: [
  { op: "append", target: "#table-1", data: [...新行...] },
  { op: "update", target: "#field-email", props: { disabled: true } },
  { op: "remove", target: "#row-5" },
]}
```

关键设计约束——patch 操作必须是幂等的，并且相对于 Schema 声明的 target id，不是相对于"当前运行时状态"：

- target: "#table-1" 是 Schema 里声明的组件 id，不是 DOM 的位置
- op: "append" 加一个 idempotency key——{ op: "append", key: "row-uuid-123" }，Runtime 用 key 去重
- 如果 target 不存在（比如之前那个组件渲染失败了），patch 静默失败，不报错

另一个关键约束——patch 不修改 Schema 里的数据源，只修改渲染层的显示状态。真正的 Schema（Agent 认为的"完整状态"）还是 full mode 的 tool_result 来更新。patch 只用于"这个数据已经在 Schema 里了，只是展示层面要改一下"的场景。

这约束了 patch 的使用范围——不做状态同步，只做展示调整。完整替换仍然是 owner of truth，避免"一堆 patch 累加后谁也说不清 UI 应该长什么样"。

总结：当前没有增量更新，是刻意的。完整替换解决了 Agent-Runtime 状态一致性这个最棘手的问题，代价是 Schema 冗余。如果未来要加增量更新，我会用 patch mode 做补充而不是替代，同时用 id-based targeting 和 idempotency key 来保证 patch 操作的可靠性——完整替换永远是兜底的事实来源。

**评分：4.5 / 5**

**面试官点评：** 三个理由层次分明——状态一致性是硬理由（Agent 和 Runtime 对 UI 状态认知不同步），协议简单性是软理由（tradeoff 诚实承认），LLM 输出模式是外部约束。改进方向的 patch mode 设计克制——"完整替换永远是兜底的事实来源"这个约束是架构成熟度的标志。唯一可追问但没展开的点：patch 模式下如果 Agent 发了一个错误的 target id，Runtime 静默失败——用户看到 UI 没变化，Agent 也不知道——这个"沉默失败"会不会让调试比 full mode 更难？

---

## 第 3 轮：项目追问 — 旧 UI 副作用清理与竞态窗口

**面试官：** 你简历里提到 Runtime 用 useReducer 状态机驱动生命周期。如果在 rendering 状态下收到新的 tool_result——也就是在旧 UI 渲染过程中，Agent 又发了一个新 UI 过来——你之前说"先过渡到 waiting 再重新渲染"。这里有一个更细的问题：旧 UI 的渲染是有副作用的——ECharts 实例正在初始化、useEffect 正在跑、图片正在加载。你收到新 tool_result 后，旧 UI 的那些还没完成的副作用怎么处理？是中断它们还是等它们完成？如果中断——你怎么保证 ECharts 实例被正确 dispose？

**候选人：** 这个问题打到了状态机理论和 React 实际渲染之间的缝隙。让我分层说清楚。

关键前提：新旧 UI 不是"同时跑"，是"旧被卸载，新被挂载"

你问的核心是——旧 UI 的副作用还在执行中，新 UI 来了，怎么处理。

首先要澄清一个事实：我的 Runtime 不会在内存里同时保留两套组件树。

收到新 tool_result → 状态机 rendering → waiting → rendering。状态变化触发 React 重新渲染，传入新 Schema。React 看到 Schema 变了（新的 component tree 描述），执行 reconciliation——卸载旧组件树，挂载新组件树。

这不是两个并行线程竞速的并发问题，而是 React 单线程渲染模型下的"卸载→挂载"序列。副作用的中断不是靠"杀进程"，是靠 React 的 unmount 生命周期 + cleanup 函数。

旧副作用的清理：靠的是 React 的卸载机制，不是额外的中断逻辑

以 ECharts 为例，正确的组件写法应该是：

```typescript
function ChartComponent({ config }: { config: ChartConfig }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<ECharts | null>(null);

  useEffect(() => {
    // effect 开始执行 —— 副作用在这里
    const chart = echarts.init(containerRef.current!);
    chart.setOption(config);
    chartRef.current = chart;

    // cleanup 函数 —— React 在卸载时调用，或者在 effect 重新执行前调用
    return () => {
      chart.dispose();       // 释放 ECharts 实例
      chartRef.current = null;
    };
  }, [config]);

  return <div ref={containerRef} style={{ width: '100%', height: 400 }} />;
}
```

发生了什么：

```
1. Runtime 渲染 Schema A（包含 Chart）
   → ChartComponent 挂载
   → useEffect 执行: echarts.init() + setOption()
   → ECharts 实例在内存中，DOM 上有一个 <canvas>

2. 收到新 tool_result，Schema B 来了
   → 状态机: rendering → waiting → rendering
   → React reconciliation: Schema A 的组件树被 Diff，Schema B 的组件树替代
   → ChartComponent 被卸载
   → React 调用 cleanup: chart.dispose() → ECharts 实例释放
   → 新组件树挂载
```

这就是我说的——我不需要自己写中断逻辑，React 的卸载生命周期替我做了。useEffect 的 cleanup 函数是 React 契约的一部分——组件卸载时一定会调。

但真正的麻烦在"挂载和卸载之间的竞态窗口"

你问的场景更麻烦。cleanup 不是"中断正在执行的 effect"，而是"等 effect 执行完，再调 cleanup"：

```typescript
useEffect(() => {
  // 这一整段是同步的 JavaScript，不可中断
  const chart = echarts.init(container);   // ← 正在执行
  // 此时组件开始卸载，React 不会在这里插入 cleanup
  // JavaScript 的单线程模型：这段代码必须跑完
  chart.setOption(config);

  return () => chart.dispose();  // cleanup 在这段代码跑完后才注册
}, []);
```

如果 echarts.init() 已经调了，但 return () => chart.dispose() 还没注册——这时候组件开始卸载。问题：cleanup 还没注册，React 没东西可调。ECharts 实例泄漏了。

这就是真正的坑——在 init 之后、return cleanup 之前，有一个极窄窗口。React 不会在这个窗口中间插入 unmount。

我的处理方式：ref 先行注册，而不是等 return

```typescript
function ChartComponent({ config }: { config: ChartConfig }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<ECharts | null>(null);

  // 关键：cleanup 逻辑抽出来，不靠 return 注册
  const disposeChart = useCallback(() => {
    if (chartRef.current) {
      chartRef.current.dispose();
      chartRef.current = null;
    }
  }, []);

  useEffect(() => {
    const chart = echarts.init(containerRef.current!);
    chartRef.current = chart;      // ← 先注册到 ref
    chart.setOption(config);       // ← 再操作（如果此时卸载，ref 有值）

    return disposeChart;           // ← 正常路径的 cleanup
  }, [config, disposeChart]);

  // 额外防线：组件卸载时一定调
  useEffect(() => {
    return () => {
      disposeChart();  // 从 ref 读，不依赖闭包中的局部变量
    };
  }, [disposeChart]);

  return <div ref={containerRef} />;
}
```

两层防御：

- 正常路径：effect 完整执行 → return disposeChart → 卸载时调 cleanup
- 异常路径：effect 执行到一半，组件卸载 → 第二个 useEffect 的 cleanup 从 chartRef.current 拿到实例 → dispose

第二个 useEffect 会在组件挂载时就注册 cleanup，早于第一个 effect 的任何异步操作。所以即使第一个 effect 的 cleanup 还没注册，卸载时第二个 effect 的 cleanup 一定会被调。

但这解决的是库实例泄漏，不是"正在进行的异步操作"

你说"图片正在加载"——这个场景更棘手：

```html
<img src={props.imageUrl} onLoad={() => setLoaded(true)} />
```

收到新 Schema 后，`<img>` 被卸载。但 HTTP 请求已经发出去了——浏览器层面的资源加载是独立的，不会因为 DOM 节点被移除而取消。onLoad 回调不会被触发（因为组件已经卸载了），但图片请求的带宽已经被消耗了。

这里我诚实说——我没有做请求取消。当前设计中，旧 UI 已经发出但未完成的网络请求会浪费带宽但不产生 JS 错误（因为回调已经随组件卸载消失了）。

如果要解决，用 AbortController：

```typescript
useEffect(() => {
  const controller = new AbortController();

  fetch(imageUrl, { signal: controller.signal })
    .then(res => res.blob())
    .then(blob => setObjectUrl(URL.createObjectURL(blob)))
    .catch(err => {
      if (err.name === 'AbortError') return; // 取消是正常的
      throw err;
    });

  return () => controller.abort();  // 卸载 → 中断请求
}, [imageUrl]);
```

但坦白——当前 6 种白名单组件里没有需要远程加载资源的组件。Table、Form、Button、Input、Card、Chart——这些的数据全部来自 Schema 的 props，不会有"组件自己发网络请求"的场景。所以"图片加载被中断"这个问题在 GenerativeUI 的实际运行中没有出现。但如果组件市场引入了需要远程资源的组件，这就是必须解决的。

如果重来的改进——Transition 级别的卸载顺序

你问的这个问题提示了一个更根本的改进方向。当前设计中，收到新 tool_result → 旧 UI 立即开始卸载 → 新 UI 立即开始挂载。这本身没问题——单线程 JS 里不会同时有两个组件在渲染——但如果旧 UI 特别重（ECharts 大图表），卸载过程本身也有开销。

如果用 React 18 的 useTransition，可以让旧 UI 的卸载和新 UI 的挂载更优雅：

```typescript
function Runtime({ schema }: { schema: UISchema }) {
  const [currentSchema, setCurrentSchema] = useState(schema);
  const [isPending, startTransition] = useTransition();

  // 收到新 Schema 时
  useEffect(() => {
    startTransition(() => {
      setCurrentSchema(schema);  // 非紧急更新
    });
  }, [schema]);

  return (
    <div style={{ opacity: isPending ? 0.8 : 1 }}>
      <SchemaRenderer schema={currentSchema} />
    </div>
  );
}
```

startTransition 让 React 把这次更新标记为可中断的——如果又有新 Schema 来了，React 会丢弃正在进行的 reconciliation 工作，直接开始新一轮。这比直接在同步渲染里切换更不容易出现"卸载了一半又来一个"的边界情况。

总结：

| 你的问题 | 我的回答 |
|----------|----------|
| 旧副作用怎么处理 | React unmount 调 cleanup，不需要自己写中断 |
| ECharts 实例怎么保证被 dispose | ref 先行注册 + 双重 useEffect cleanup 兜底 |
| 图片/网络请求被中断 | 当前没有远程资源需求，所以没做。如果将来需要，AbortController |
| cleanup 注册和组件卸载的竞态 | ref 被设置后立即可见，第二个 effect 的 cleanup 总能用 ref 拿到实例 |
| 整体可靠性 | 单线程 JS 里不会同时挂两个树；React reconciliation 保证完整的挂载→卸载序列 |

**评分：5.0 / 5**

**面试官点评：** 这个回答展示了 React 运行时模型的扎实理解——useEffect cleanup 不是中断机制而是卸载回调、init 后 cleanup 前的竞态窗口、ref 先行注册 + 双重 useEffect 的兜底方案。最加分的是"当前 6 种白名单组件不需要远程资源，所以这个问题在实际中没有出现"——诚实区分了"理论上可能的"和"实际上发生的"。最后 useTransition 的可中断更新是主动预判改进方向。

---

## 第 4 轮：JS/React 基础题

**（候选人跳过）**

---

## 第 5 轮：场景设计 — 首屏性能优化方案

**面试官：** 场景：你接手了一个运行了两年的 React 后台管理系统（类似 Woodpecker），20 多个页面、10 个前端开发。团队反馈"首屏加载越来越慢"。你打开 Chrome DevTools Network 面板发现：

- 主 bundle 1.8MB（gzipped 后 520KB）
- 单独一个图表库（ECharts）被打进了主 bundle
- 20 个页面的组件全部在首屏加载
- 有一个 moment.js（70KB gzipped），但只有 2 个页面在用
- Redux store 在启动时发 15 个 API 请求，其中 8 个是首屏不需要的
- 没有 CDN，静态资源从源站直接发
- 所有 API 请求串行发出（A 完成后才发 B），而不是并行

请你设计一个优化方案——不是零散的优化点罗列，而是一个有优先级的、渐进式的方案。告诉我：先做什么、后做什么、每一步的预期收益、以及每一步的风险。

**候选人：** 这个场景我太熟悉了——Woodpecker 早期就踩过几乎一模一样的坑。我不会给你一个 20 个优化点的清单，而是按"投入产出比"排优先级，每一步都有明确的停止条件。

### 第一步（本周可做）：API 请求并行化 + 首屏请求精简

这是最高的 ROI——改几行代码，首屏减 3-5 秒。

**做什么：**

首屏请求拆分。把 15 个 dispatch(fetchXxx()) 按页面归属分类：

```typescript
// 改造前：App 挂载时一把梭
useEffect(() => {
  dispatch(fetchUserInfo());      // 首屏需要 ✓
  dispatch(fetchMenu());          // 首屏需要 ✓
  dispatch(fetchDashboard());     // 首屏需要 ✓
  dispatch(fetchAllUsers());      // 用户管理页才需要 ✗
  dispatch(fetchAuditLog());      // 审计页才需要 ✗
  dispatch(fetchTrainings());     // 培训页才需要 ✗
  // ... 15 个全部在这
}, []);
```

改为懒加载——每个页面只请求自己需要的数据，Redux 里有缓存就不再发：

```typescript
// 路由守卫或页面组件的 useEffect
function DashboardPage() {
  const dashboard = useSelector(state => state.dashboard);
  const dispatch = useDispatch();

  useEffect(() => {
    if (!dashboard.loaded && !dashboard.loading) {
      dispatch(fetchDashboard());
    }
  }, []);
}
```

并行化。首屏仍有 7 个必要请求——不要串行等，用 Promise.all 发：

```typescript
// 改造前：串行（A 的 .then 里才发 B）
dispatch(fetchUserInfo())
  .then(() => dispatch(fetchMenu()))
  .then(() => dispatch(fetchDashboard()));

// 改造后：并行
await Promise.all([
  dispatch(fetchUserInfo()),
  dispatch(fetchMenu()),
  dispatch(fetchDashboard()),
]);
```

如果 7 个请求每个平均 300ms，串行约 2.1s，并行约 300ms（最慢的那个）。首屏减 1.8 秒，风险几乎为零。

**风险：**

- Promise.all 同时发 7 个请求，浏览器同域名 6 连接限制——第 7 个会排队。实际收益可能略低于理论值。但这仍然比串行快得多
- 拆请求时确认后端没有"A 请求必须在 B 请求之前"的隐式依赖（比如 B 接口需要 A 返回的某个 ID）。如果有，保留这对串行，其他的并行
- 请求去重——如果用户快速切页面，同一个 endpoint 可能同时发了两次。用 RTK Query 的 subscription 机制或自己维护一个 inFlightRequests: Map\<string, Promise\> 来去重

**预期收益：** 首屏可交互时间减 2-5 秒。改代码量小（< 100 行），风险最低。

### 第二步（本月可做）：路由级代码分割 + ECharts/moment.js 拆包

**做什么：**

路由懒加载。20 个页面全部包在首屏 bundle 里是核心问题。用 React.lazy + Suspense 拆：

```typescript
// 改造前
import Dashboard from './pages/Dashboard';
import UserManagement from './pages/UserManagement';
// ... 20 个静态 import

// 改造后
const Dashboard = lazy(() => import('./pages/Dashboard'));
const UserManagement = lazy(() => import('./pages/UserManagement'));
```

如果有权限驱动路由，和动态 import 天然匹配——无权限的页面根本不会触发 import()。

ECharts 单独拆 chunk。ECharts 是最大的单库依赖（gzipped 约 200KB+），但只有 3-4 个图表页面用它：

```typescript
// 在图表组件里动态 import，不打包进主 bundle
const ChartComponent = lazy(async () => {
  const echarts = await import('echarts');
  return { default: (props) => <EChartWrapper echarts={echarts} {...props} /> };
});
```

或者用 ECharts 的按需引入（echarts/lib/echarts + 只 import 用到的 chart type），把体积再砍一半。

moment.js 替换。70KB gzipped 且不可 tree-shake（moment 的架构问题）。只有 2 个页面用它——换成 dayjs（2KB，API 兼容 moment），或原生 Intl.DateTimeFormat。如果团队短期改不完，至少用 Webpack 的 IgnorePlugin 去掉 moment 的 locale 文件（moment 默认打包全部 100+ 种语言的 locale），能省 ~50KB。

**预期收益：** 首屏 bundle 从 520KB 降到 ~200KB 以下。路由懒加载让首屏只包含首屏页面的代码。

**风险：**

- React.lazy + Suspense 要处理 loading 态——不加 fallback 会让页面闪烁。用骨架屏或和当前页面布局一致的 loading
- 拆得太细（每个组件都 lazy）会产生过多小 chunk，HTTP/2 下还好，HTTP/1.1 下连接数成为瓶颈。以页面为单位拆，不要以组件为单位拆
- moment.js → dayjs 的 API 不完全兼容。moment().format() 基本一致，但 moment().add(1, 'month').endOf('month') 这种链式调用在 dayjs 上写法不同。先在 2 个用 moment 的页面里做替换，跑一遍回归测试

### 第三步（本月可做）：静态资源上 CDN + 缓存策略

**做什么：**

CDN 前置。如果公司有内部 CDN 或云厂商 CDN，把 /static/ 目录指向 CDN 源。这是基础设施变更，不是改代码，但收益是全局的——每个静态资源的延迟从源站延迟降到 CDN 边缘节点延迟。如果源站在苏州、用户在深圳，一个 500KB 的 bundle 从 800ms 降到 50ms。

内容哈希 + 强缓存。确保 Webpack 输出带 [contenthash]——main.a1b2c3d4.js——然后配 Cache-Control: max-age=31536000, immutable。内容不变的文件永远不重新请求。

HTML 用协商缓存。index.html 不要强缓存（Cache-Control: no-cache 或 max-age=0），因为每次发版 HTML 里的 script 引用会变。HTML 走 ETag / Last-Modified 协商缓存。

**预期收益：** 资源加载延迟降低 50-90%，二次访问秒开。

**风险：**

- 如果 HTML 被错误缓存（强缓存），发版后用户看到旧 HTML 引用新 JS（已经被清掉了）→ 白屏。index.html 的缓存策略必须单独配置，不要和 JS/CSS 一样
- CDN 预热——如果 CDN 回源时源站带宽不够，首次 CDN 拉取会很慢。发版后做一次 CDN 预热（或让 CI 在部署后自动触发预热）

### 第四步（下个月可做）：Redux 状态持久化 + 请求缓存 + 预请求

**做什么：**

减少不必要的初始请求。第一步已经把请求拆分到各页面了，但用户反复切换页面时仍然每次重新请求。对"不经常变"的数据（用户信息、菜单树、权限列表），RTK Query 的 keepUnusedDataFor 设置为 5-10 分钟，加上 Redux Persist 存 IndexedDB，下次刷新页面直接用缓存，不发网络请求。

关键请求预加载。用户 hover 菜单项时就开始发那个页面的数据请求，而不是等点击后才发：

```typescript
// 菜单组件
<Menu.Item
  onMouseEnter={() => dispatch(fetchUserList.prefetch())}
  onClick={() => navigate('/users')}
>
  用户管理
</Menu.Item>
```

**预期收益：** 页面切换感知延迟降到接近零。

**风险：**

- prefetch 的请求可能在用户没有真正进入页面时就被废弃——产生无效服务器负载。只对高频页面做预请求，低频页面不用
- Redux Persist 存储的数据有版本兼容问题——Redux state 结构变了，IndexedDB 里存的是旧 schema。需要做版本化 + migration，否则可能解析失败。建议只持久化"用户设置、菜单"这种变化极慢的数据，不做全量持久化

### 优先级总结

| 顺序 | 做什么 | 改代码量 | 首屏收益 | 风险 | 时机 |
|------|--------|----------|----------|------|------|
| 1 | API 精简 + 并行化 | < 100 行 | 减 2-5s | 极低 | 本周 |
| 2 | 路由懒加载 + ECharts/moment 拆包 | 中等 | 减 200-300KB | 低 | 本月 |
| 3 | CDN + 缓存策略 | 几乎不改代码 | 延迟降 50-90% | 中（缓存配置） | 本月 |
| 4 | 请求缓存 + 预加载 | 中等 | 切页秒开 | 低 | 下月 |

我明知道 CDN 收益巨大但放在第三步，原因是——CDN 是基础设施变更，不走你一个人的代码 review，需要拉运维、拉网络组、可能还要走采购审批。你不应该等 CDN 到位了才开始做优化。前两步改代码的事你完全可控，本周就能出效果。先用数字证明优化的 ROI，再拿这个数据去推动第三步的跨团队协作——"我们已经靠代码优化首屏从 8 秒降到 3 秒，如果上 CDN 还能再降 1 秒"比"我猜 CDN 很重要"有说服力得多。

### 额外建议：CI 护栏

还有一个隐性问题——建一条 Webpack Bundle Analyzer 的基线，放进 CI。

现在你看到的是 1.8MB，三个月后可能变成 2.5MB——没人注意到因为"慢是慢慢变慢的"。在 CI 里跑 webpack-bundle-analyzer 输出 JSON stats，设一个硬上限——主 bundle > 300KB gzipped 时 CI 报 warning，> 400KB 时报 error 阻止合并。

这不是优化，是防止退化。没有护栏的优化方案，半年后还是会回到现在这个状态。

**评分：5.0 / 5**

**面试官点评：** 不是零散的优化点清单，而是有优先级、有停止条件、有风险的渐进式方案。最出色的判断是"CDN 收益大但放第三步"——因为 CDN 是跨团队协作，先用自己能控制的代码优化拿到数据，再推动基础设施变革。结尾自动提了 CI 护栏（bundle analyzer 硬上限）——"不是优化，是防止退化"，这是架构师的运维思维。

---

## 📊 综合评估

| 轮次 | 类型 | 题目 | 得分 |
|------|------|------|------|
| 1 | 自我介绍 | 2 分钟自我介绍 | 4.0 / 5 |
| 2 | 项目深挖 | GenerativeUI 增量更新 vs 完整替换 | 4.5 / 5 |
| 3 | 项目追问 | 旧 UI 副作用清理与竞态窗口 | 5.0 / 5 |
| 4 | 基础题 | usePrevious（跳过） | — |
| 5 | 场景设计 | 首屏性能优化方案 | 5.0 / 5 |

### 🎯 总分：18.5 / 20（跳过 1 题）— 评级：**优秀**

---

## ✅ 三个最大亮点

1. **第 5 轮场景设计展现了全面的工程成熟度** — 有优先级、有停止条件、有风险的渐进式方案。最出色的判断是"CDN 收益大但放第三步"。结尾自动提了 CI 护栏。

2. **第 3 轮 React 副作用清理展现了框架底层理解** — ref 先行注册 + 双重 useEffect 兜底，以及"当前 6 种白名单组件不需要远程资源，所以这个问题实际没出现"的诚实区分。useTransition 是主动预判。

3. **"诚实区分"模式继续** — 第 2 轮明确说"三个理由里有两个是取舍不是真理"，第 3 轮说"当前组件不需要远程资源所以这个问题没出现"。

---

## ⚠️ 两个最需改进的点

1. **自我介绍缺少业务价值数字** — "支撑了整个质检部门的日常运作"不如"支撑了 200+ 质检员日均 5000 次操作"有说服力。

2. **基础题跳过** — usePrevious 是一道送分题，实现只要 3 行代码。跳过意味着放弃了在简单题上展示"干净代码 + 边界思考"的机会。真实面试里基础题是送分项，建议每场必答。

---

## 🎯 针对性复习建议

1. **给自我介绍加 2 个量化数字** — "Woodpecker 支撑了 N 个质检员的日常运作"、"workout-script 帮质检员每天节省 M 分钟"

2. **基础题每场必答** — 简单题是展示代码质量和边界思考的免费机会

3. **性能优化的量化估算可以作为"肌肉记忆"** — 第 5 轮的估算是亮点，这种数字推导在面试中很有说服力

---

> 📁 本记录为模式 B 混合面试的完整问答内容，含评分和面试官点评。
>
> 相关文件：
> - [面试问答记录-模式A-四场完整版.md](面试问答记录-模式A-四场完整版.md) — 模式 A 四场问答记录
> - [面试信息.md](面试信息.md) — 简历与项目信息
> - [面试模拟提示词.md](面试模拟提示词.md) — 面试模拟使用方法
