# 面试问答记录 — 模式 A 项目深挖（四场完整版）

> **候选人：** 姚焱舒
> **面试模式：** 模式 A — 项目深挖面试
> **日期：** 2026-06-02 ~ 2026-06-05

---

# 第一场：GenerativeUI — Dynamic UI MCP Server

---

## 第一问：请介绍 GenerativeUI 这个项目——它解决什么问题？你是怎么设计的？

**面试官：** 我从你的简历中选了 GenerativeUI — Dynamic UI MCP Server 这个项目。请介绍一下它解决什么问题，你是怎么设计的。给你 2-3 分钟。

**候选人：** 好的，我来介绍 GenerativeUI 这个项目。

核心问题：AI Agent 只能"说"，但不能"展示"。

现阶段不管是 Claude 还是 ChatGPT，它们的工具调用能力本质上只能返回文字或者结构化 JSON。但在很多实际场景里，用户需要的是一个可交互的界面——比如让 Agent 帮你查数据库，返回一个带筛选、排序、分页的表格；或者让它帮你配置一个服务，直接返回一个带校验的表单让你填。

传统方案有个断层：Agent 返回文字描述，用户再自己跑到页面上操作。Agent 其实有能力生成 UI，但没有一个安全的渲染载体。

GenerativeUI 做的就是这件事——让 Agent 从"返回文字"升级为"返回可交互界面"。

设计上，我遵循"协议优先"的思路。

先定义通信协议，再实现功能。整个系统有三类消息：

host_ready：Runtime 加载完告诉 Agent "我准备好了，我支持哪些能力、容器尺寸多大"
tool_result：Agent 调用 MCP 工具返回 UI Schema，描述组件类型、数据、布局
ui_action：用户在渲染的 UI 上操作——点按钮、提交表单——把交互事件回传给 Agent，形成闭环
Agent 可以再次调用工具响应 ui_action，这样就变成了一个"交互→反馈→再交互"的循环，不只是单向输出。

Runtime 这边，核心是用 useReducer 实现了一个状态机。

四个生命周期状态：idle → waiting → rendering → error。状态转换逻辑全部集中在 reducer 纯函数里——给定 state + action，返回 new state，不依赖任何 DOM。这意味着状态转换逻辑 100% 可单元测试，不需要渲染组件就能验证所有的转换路径是否正确。

安全方面做了三层隔离。

因为 Agent 返回的 UI 是动态内容，安全性是首要考虑——不能让恶意 Agent 或被劫持的 Agent 执行任意 JS 或窃取宿主数据。

第一层 postMessage origin 白名单：Runtime 跑在 iframe sandbox 里，收到消息先校验来源
第二层字段白名单：消息体只允许预定义字段，多余的直接剔除，防属性注入
第三层组件白名单：只允许渲染 6 种预定义组件，不在白名单的降级为纯文本
另外还有 4 层异常兜底——超时、坏 Schema、非法来源、组件崩溃——每一层出问题都不影响其他层，Runtime 能优雅降级而不是白屏。

整个项目 2200+ 行代码、41 个单元测试，从协议设计到实现到测试走了一个完整流程。它让我对 MCP 协议的理解从"工具调用"扩展到了"UI 交付"这个维度。

---

## 第二问：postMessage 消息乱序与竞态怎么处理？

**面试官：** 你选了 iframe sandbox 作为 Runtime 的隔离方案。iframe 的通信全靠 postMessage，这天然是异步的。那如果 Agent 连续返回多个 tool_result，或者用户在 UI 上快速连点触发了多个 ui_action——你怎么处理消息乱序和竞态问题？

**候选人：** 这个问题问得很好，确实是 iframe + postMessage 架构里最容易踩的坑。我从四个层面来处理。

第一层：消息 ID + 序列号，保证可追溯。

每条消息带两个标识：

messageId：UUID，全局唯一，用于去重和 ACK 确认
seq：单调递增序列号，由发送方维护
当 Runtime 收到 tool_result 时，先检查 seq 是否大于上次已处理的最大序列号。如果收到一个比当前还小的 seq——说明是旧消息延迟到达了——直接丢弃，不会渲染过期的 UI。

同样，Agent 端收到 ui_action 也做同样的检查。这样无论传输层怎么乱序，应用层都能保证按逻辑顺序处理。

第二层：epoch 版本号 + 乐观锁，防止"旧结果覆盖新 UI"。

seq 只能解决同源消息的排序，但有一种更微妙的情况——用户快速操作触发了多次 ui_action，每个都导致 Agent 调工具、返回新的 tool_result。如果第一次调工具特别慢，第二次调工具特别快，第二次的 UI 已经渲染出来了，第一次的结果才姗姗来迟——seq 确实比当前大，但它逻辑上是"过时"的。

我的处理是：每个 ui_action 带一个 epoch 标记。当 Runtime 发出 ui_action 时，递增当前 epoch。当 tool_result 回来时，携带的 epoch 必须等于当前 Runtime 的 epoch，否则丢弃。

举个例子：

用户点按钮 → ui_action(epoch=1) → Agent 调工具（慢）
用户又点按钮 → ui_action(epoch=2) → Agent 调工具（快） → tool_result(epoch=2) → 渲染 ✓
... tool_result(epoch=1) 延迟到达 → epoch 不匹配 → 丢弃 ✓

这本质上是乐观锁——Runtime 只认"最新一次交互"的响应，旧交互的结果当作过期数据丢掉。

第三层：状态机约束，从源头减少竞态窗口。

状态机本身就是一道防线。当前状态决定了能接收什么消息：

idle 状态下不接收 tool_result——根本还没发出请求，哪来的响应
rendering 状态下收到新的 tool_result → 先过渡到 waiting 再重新渲染，而不是并发渲染两套 UI
ui_action 只在 rendering 状态下有效——用户不可能在一个还没渲染出来的 UI 上操作
这样很多理论上可能的竞态，在实际状态转换路径里根本走不到。

第四层：用户侧的防抖 + UI 锁定。

对于快速连点的问题，在 Runtime 的 UI 层面还有一层防护：

发出 ui_action 后立即给触发元素加 disabled + loading 态，物理上阻止二次点击
收到下一个 tool_result 渲染完成后才解除
如果 ui_action 发出后 30 秒没响应（超时），解除锁定并回到 idle
总结一下：seq 解决传输乱序，epoch 解决逻辑过期，状态机解决非法转换，UI 锁解决重复触发。四层各自覆盖不同维度的竞态，合在一起保证了消息不乱、UI 不闪、状态不错。

---

## 第三问：组件白名单的扩展边界

**面试官：** 你说组件白名单只允许 6 种预定义组件。那这个白名单是怎么确定的？如果将来一个 Agent 想展示"柱状图"或"地图"，你不在白名单里——你要么拒绝它，要么改代码加组件。这个扩展模型会不会限制 Agent 的能力上限？你有没有考虑过让 Agent 自己注册组件？

**候选人：** 这个问题切中要害了，我得诚实说——6 种组件白名单确实是当前设计最大的硬边界，选这个方案是工程上的有意取舍。

先说我怎么确定这 6 种的。

不是拍脑袋定的。我分析了两类来源：

一是 MCP 社区里已有的工具调用案例——我看了当时比较活跃的几个 MCP Server（比如 Filesystem、GitHub、Slack），总结它们"返回数据"的形态：结构化列表、键值对、单条摘要、时间序列。这些分别对应 Table、Card/Form、Input、Chart 的渲染模式。

二是 Woodpecker 里 70+ 模块的 UI 形态——我复盘了质检系统的页面，发现绝大部分业务界面无非是表格、表单、卡片、图表、按钮这几种原子组件。6 种组件组合起来能覆盖 80% 以上的管理后台场景。

所以这 6 种不是随机选的，是从实际业务和数据形态反推出来的最小完备集。

但你说得对，这个白名单确实限制了 Agent 的能力上限。

如果 Agent 想展示柱状图，Chart 组件能 cover。但如果它想展示地图、甘特图、代码 diff、3D 模型——白名单没有，那就只能降级为纯文本，Agent 的表达能力被截断了。

这就是安全性和灵活性之间的经典权衡：白名单越严格，越安全，但 Agent 的能力天花板越低。

你提到的"让 Agent 自己注册组件"，我认真想过。实际上这正是我前面提到的"组件市场"改进方向。

核心挑战不是技术上的——动态加载一个 React 组件不难——而是信任问题：

Agent 注册的组件本质上是一段可执行代码。如果 Agent 被 prompt injection 攻击、或者它连接的 LLM 产生了恶意输出，它"注册"的组件可能就是一个挖矿脚本或者数据窃取器。白名单方案之所以安全，就是因为 Agent 只能选、不能造。

让 Agent 自己注册组件，意味着信任边界要从"我们信任 6 个预定义组件"扩展到"我们信任 Agent 生成的任意代码"——这个信任跃迁非常大。

我的思路是引入一个"组件签名 + 沙箱执行"的中间方案：

组件签名验证：不是让 Agent 现场生成 JS 代码，而是让它从组件市场中引用一个已签名的组件包——类似 npm 的 package signing。组件市场里的组件经过人工审核 + 自动化安全扫描（静态分析：有没有 eval、fetch 到外部域名、DOM 操作），签名后的 hash 存在市场服务端。

Agent 在 Schema 里指定 component: "market://charts/heatmap@1.2.0"，Runtime 去市场下载、验签、缓存，然后在 iframe sandbox 里渲染。这样 Agent 还是"选"而不是"造"，但选择空间从 6 个扩展到市场的 N 个。

分级信任：不同类型组件给不同 sandbox 权限。纯展示型组件（图表、地图）可以宽松一些；交互型组件（表单、按钮）多加限制。通过 iframe 的 sandbox 属性做细粒度控制——比如地图组件允许 allow-scripts，但禁止 allow-popups 和 allow-forms。

所以回到你的问题——白名单确实限制了能力上限，我认可这点。但这不是终局设计，而是一个安全的起点。路线大概是：

硬编码 6 组件（现在）→ 组件市场 + 静态签名验证（下一步）→ 分级权限沙箱 → 最终可能走向一个"Agent 驱动的组件注册协议"

每一步都在安全边界内扩张能力，而不是一下子打开闸门。

---

## 第四问：测试分层与最难测的场景

**面试官：** 你说状态机纯函数 100% 可测试。但 GenerativeUI 的核心是 Agent 与 Runtime 之间的异步消息交互——postMessage、MCP 调用、超时重试、iframe 生命周期——这些都是有副作用的。41 个测试里，你怎么设计测试分层？纯函数逻辑测试和集成测试各占多少比重？你测试了哪些"最难测"的场景？

**候选人：** 这个问题问到根上了。让我诚实地说——41 个测试里，纯函数测试占了大多数，集成测试覆盖得不够。但我可以解释为什么这么分层，以及最难测的场景我是怎么处理的。

测试金字塔的实际分布：

大概是这样拆的：

| 层级 | 数量 | 占比 | 测什么 |
|------|------|------|--------|
| 纯函数单元测试 | ~25 个 | ~60% | 状态机 reducer、Schema 校验、字段白名单过滤、消息序列化/反序列化 |
| 组件单元测试 | ~10 个 | ~25% | 6 种组件在合法/非法 Schema 下的渲染行为、Error Boundary |
| 集成测试 | ~6 个 | ~15% | postMessage 通信循环、超时处理、iframe 加载生命周期 |

集成测试确实少了——这是时间约束下的取舍，不是设计上认为不重要。

纯函数为什么能占 60%？核心是把"副作用"和"纯逻辑"剥离开。

状态机 reducer 是整个 Runtime 的心脏，它本身就是一个纯函数：

```typescript
function runtimeReducer(state: RuntimeState, action: RuntimeAction): RuntimeState {
  // 给定 state + action → 返回 new state
  // 不读 DOM、不发请求、不碰 postMessage
}
```

这让我可以写出最密集的测试——不需要 mock 任何东西。比如：

```
初始状态 idle + RECEIVE_SCHEMA → 预期进入 waiting
waiting 状态 + RENDER_SUCCESS → 预期进入 rendering
waiting 状态 + TIMEOUT → 预期进入 error
error 状态 + RESET → 预期回到 idle
error 状态 + RECEIVE_SCHEMA → 应该被拒绝（非法转换）
rendering 状态 + 重复的 RENDER_SUCCESS → 应该被拒绝（幂等保护）
```

这类测试占了 15 个左右，跑完只要几十毫秒。状态机里每一个合法的和不合法转换路径都有对应 case，覆盖率 100%。

Schema 校验和字段白名单也是纯函数。

Schema 进来 → 校验器跑一遍 → 输出 `{ valid: true, schema }` 或 `{ valid: false, errors }`。这也是纯数据变换。

我测了大约 10 个场景：合法的最简 Schema、缺少必填字段（type 丢失）、字段类型错误（props.width 传了 string 而不是 number）、白名单外的额外字段是否正确剔除、组件 type 不在白名单里的是否标记为降级、嵌套 children 的递归校验。这些本质上都是 `assert(validate(input)).toEqual(expected)`，和状态机一样零依赖。

最难测的部分是异步消息循环——我用了"时间 controllable 的模拟环境"。

postMessage → Agent MCP 调用 → tool_result 回传 → 渲染，这个链路天然是异步的、跨边界的。最难的点在于：

超时场景：怎样在测试里不真的等 30 秒？

我用 Vitest 的 `vi.useFakeTimers()` 控制时间。测试代码大概是这样：

```typescript
test('30秒无响应应进入error', async () => {
  render(<Runtime />);

  // 发送 tool_result 触发 waiting 状态
  simulatePostMessage({ type: 'tool_result', schema: mockSchema });
  expect(screen.getByTestId('status')).toHaveTextContent('waiting');

  // 快进 31 秒
  vi.advanceTimersByTime(31000);

  // 应该进入 error 状态
  expect(screen.getByTestId('status')).toHaveTextContent('error');
  expect(screen.getByText('加载超时，请重试')).toBeInTheDocument();
});
```

不用真的等，毫秒级跑完。

竞态测试：就是前面说过的 epoch 不匹配场景。

我模拟了两个 tool_result 先后到达但 epoch 不一致的情况：

```typescript
test('过期的tool_result应被忽略', async () => {
  // 触发两次 ui_action，epoch 递增
  simulateUserAction('click', { buttonId: 'submit' }); // epoch=1
  simulateUserAction('click', { buttonId: 'submit' }); // epoch=2

  // 先收到 epoch=2 的响应 → 渲染
  const lateResult = createToolResult({ epoch: 1, content: '旧数据' });
  const freshResult = createToolResult({ epoch: 2, content: '新数据' });

  simulatePostMessage(freshResult);
  expect(screen.getByText('新数据')).toBeInTheDocument();

  // epoch=1 的延迟到达 → 忽略
  simulatePostMessage(lateResult);
  expect(screen.getByText('新数据')).toBeInTheDocument(); // 没被覆盖
  expect(screen.queryByText('旧数据')).not.toBeInTheDocument();
});
```

iframe 生命周期是最难覆盖的盲区。

iframe 的 onLoad、卸载、sandbox 属性行为在不同浏览器里有差异，而且 JSDOM（Vitest 默认环境）对 iframe 的支持不完整。这个问题我诚实说——iframe 相关的测试我没写成自动化，靠手动验证。

如果重来，我会引入 Playwright 做几个关键的端到端测试：iframe 实际加载、sandbox 属性生效验证、跨 origin 消息被阻止。这些是 JSDOM 模拟不了的。

总结一下我的测试分层思路：

副作用在外围，纯逻辑在核心。把最多、最密集的测试放在核心纯函数上（状态机、校验器），用 fake timers 应对异步场景，把真正需要真实浏览器环境的留给 E2E。

41 个测试覆盖了核心逻辑路径，但 iframe 生命周期和全链路 Agent 交互这两块确实是缺口——不是设计缺陷，是优先级和时间约束下的权衡。

---

## 第五问：重新设计的 3 个最重要改变

**面试官：** 如果让你重新设计 GenerativeUI，你会做哪 3 个最重要的改变？不要谦虚——这是你独立开发的项目，但每个项目都有 hindsight。挑你最想改的，并解释"改了会带来什么收益"。

**候选人：** 好，三个最重要的改变。每个都有明确的收益。

改变一：从"完整 Schema 后渲染"改为"流式 UI 生成"

当前设计：Agent 调用工具 → 完整 Schema 返回 → Runtime 解析校验 → 一次性渲染。用户盯着空白等。

改什么：Agent 通过 SSE 逐段推送 Schema 片段，Runtime 渐进式渲染——类似浏览器解析 HTML 的方式。已就绪的组件立即渲染，不必等整个 Schema 全部到达。

具体怎么做：Schema 不再是一大坨 JSON，而是一个带 chunk 标记的流。Agent 先推布局骨架（"这是一个两栏布局"），再推左侧 Table 的数据，再推右侧 Chart 的配置。Runtime 收到骨架就开始布局，后续数据到达时做局部更新而不是整体替换。

收益：

最大的收益是感知性能的质变——用户看到 UI 在"生长"而不是"闪现"。这对复杂仪表盘场景尤其关键：一个包含 3 个图表、2 个表格、1 个表单的页面，完整 Schema 几十 KB，等 Agent 生成完再传过来，用户可能等 5-10 秒。流式方案 1 秒内就能看到骨架，3 秒内看到主要内容。

第二是更自然的错误处理——某个区块渲染失败（比如 Chart 的数据格式不对）时，只有那个区块报错，其他区块正常工作，而不是整个页面白屏。这是从"全部或全不"到"部分成功"的容错升级。

第三是和 AI 生成模式更匹配——LLM 本身就是逐 token 输出的，要求它先生成完整 JSON 再发送是反其道而行。流式方案让 Runtime 的消费模式和 LLM 的产出模式对齐，减少首字节到达时间（TTFB）。

有一个工程挑战需要解决：流式 Schema 需要支持"回退"——Agent 推到一半发现前面一个组件的数据搞错了，需要发一个 chunk:revert 消息让 Runtime 重新渲染那个区块。这是静态 Schema 不需要考虑的复杂度，但我认为值得。

改变二：组件市场 + 信任模型

当前设计：6 种组件硬编码，Agent 只能选不能造。安全但天花板太低。

改什么：建立组件注册协议和签名验证机制。第三方可以开发组件包提交到组件市场，经过审核和签名后，Agent 可以在 Schema 里声明引用。Runtime 动态拉取、验签、在沙箱里渲染。

收益：

第一是能力上限从 6 变成 N。地图、甘特图、代码 diff、Markdown 渲染器、甚至简单的游戏组件——只要能通过安全审核，都能成为 Agent 的表达工具。这让 GenerativeUI 从"一个有意思的 demo"变成"一个有实际生产力的平台"。

第二是社区驱动增长。如果组件市场够好用，前端开发者会自发贡献组件来覆盖更多场景。这种网络效应是硬编码 6 组件永远做不到的。

第三是推动安全模型从"perimeter security"到"zero trust"。当前靠白名单把危险挡在外面。组件市场方案要求我设计一套更精细的信任模型——组件作者身份验证、组件行为声明（"我只读 DOM，不写"）、静态分析自动化（自动检测 eval、fetch 调用）、运行时 sandbox 权限分级。这套东西本身就是一个有价值的安全架构资产，不止服务 GenerativeUI 一个项目。

当然，这个改动最大——它涉及的不只是代码，还有审核流程、签名基础设施、开发者文档。但它也是这个项目从"个人项目"到"可开源协作的产品"最关键的一步。

改变三：解耦 Runtime 和传输层

当前设计：Runtime 和 iframe + postMessage 紧耦合。协议虽好，但只能跑在浏览器里，只能跑在 iframe 里。

改什么：把 Runtime 抽象成一个可移植的核心库，传输层变成可插拔的适配器。当前的三类消息协议（host_ready / tool_result / ui_action）保持不变，但具体"怎么收发消息"从 Runtime 内核剥离。

```typescript
// 传输层接口
interface Transport {
  onMessage(handler: (msg: Message) => void): void;
  send(msg: Message): void;
}

// iframe postMessage 是一个实现
class PostMessageTransport implements Transport { ... }

// WebSocket 是另一个实现
class WebSocketTransport implements Transport { ... }

// 甚至可以做内存传输——测试时直接注入，跳过网络层
class MemoryTransport implements Transport { ... }
```

收益：

第一是部署场景瞬间扩大。同样的 Runtime 核心可以跑在：iframe sandbox（当前场景，浏览器内隔离）、Web Worker（CPU 密集的 UI 渲染，不阻塞主线程）、Node.js 服务端（SSR——服务端预渲染 UI，返回静态 HTML 给不支持 JS 的环境）、React Native / 小程序 WebView（移动端场景）、VS Code 扩展的 webview（IDE 场景——让 AI Coding Assistant 直接在编辑器里渲染可交互界面）。

第二是测试成本大幅降低。MemoryTransport 让整个消息循环在测试里变成同步的、可断言的——不需要 mock window.postMessage，不需要 vi.useFakeTimers，直接往 transport 里塞消息、读消息就行。之前说的 iframe 生命周期测试盲区，在这个架构下可以直接覆盖。

第三是协议本身的价值被放大。当传输层不再是约束，host_ready / tool_result / ui_action 这三类消息的定义就从一个"iframe 通信约定"升级成了一个"通用 UI 交付协议"。其他人可以在不同场景下实现同样的协议——这和 MCP 本身的设计哲学一致：协议定义规范，传输层各自实现。

这三个改变的优先级：改 1（流式渲染）是最先该做的，因为它直接提升用户体验，且改动范围可控。改 3（解耦传输层）是架构重构，应该在改 2（组件市场）之前做，因为组件市场引入的外部代码加载天然需要更灵活的沙箱环境。改 2 是终局，也是野心最大的一步。

---

# 第二场：Wind.QC.AI.Service — 万得 AI 质检中台

---

## 第一问：请介绍 Wind.QC.AI.Service 这个项目

**面试官：** 请介绍一下 Wind.QC.AI.Service 这个项目——它在万得质检体系里扮演什么角色？你负责了哪些部分？给你 2-3 分钟。

**候选人：** 好，我来介绍这个项目。

它在万得质检体系里的角色——一句话说，就是"中台"。

Woodpecker 是前端管理系统，70 多个模块的质检业务都在上面跑。但质检不是只有前端——还有大量的后端逻辑：SQL 版权校验要调外部数据源、Python 算法比对要提交到执行引擎、培训考核要对接人力资源系统。

Woodpecker 最初是直接跟各个后端服务点对点调用的，结果就是前端成了"蜘蛛网"——每个模块自己对接自己的后端，鉴权逻辑散落在十几个地方，API 密钥管理更是混乱——有的硬编码在前端，有的存 localStorage，有的直接明文传。

Wind.QC.AI.Service 的定位就是把这个"蜘蛛网"收敛成一个统一的中台网关。所有外部调用、工具集成、MCP Server 管理全部走中台，前端只跟中台对话。这样前端变成"薄客户端"，复杂逻辑和安全管理集中在中台这一层。

我负责了三个核心模块。

第一个是 API Key 安全体系——从零设计。

这是整个中台的安全基础。因为中台要把原来散落的 API 调用统一管起来，第一个要解决的就是"谁有权限调用什么"。

我设计了一套完整的 Key 生命周期管理：

格式上，Key 设计为 sk-qc.{KeyID}.{Secret} 三段式——前缀方便日志脱敏，KeyID 公开用于数据库索引，Secret 只在创建时返回一次。

安全上，做了纵深防御。Secret 用 AES-256-GCM 加密落库，加密密钥存在环境变量里，与数据库物理隔离——这样即使数据库被拖库，没有环境变量的 KEK 也解不开。GCM 选了而不是 CBC，因为 GCM 是认证加密，内建防篡改的 GMAC 标签，而且 AAD 绑定 KeyID 防止密文被挪到另一个 Key 上复用。

验证的时候，数据库存的不是 Secret 原文，甚至不是加密后的 Secret，而是 HMAC-SHA256(Secret, pepper) 的哈希。验证流程是：取用户传的 Secret → HMAC 计算 → 和数据库哈希比对 → 用 hmac.compare_digest 做常量时间比较。

为什么多这一步 HMAC 而不是直接解密密文比较？因为我希望即使加密密钥泄露，攻击者拿到解密后的 Secret，他也需要同时拿到 pepper 盐才能构造出能通过验证的哈希。pepper 存在另一个独立的环境变量里，和 KEK 隔离。

compare_digest 这层是防时序攻击——Python 的 == 逐字节比较、遇到不同立即返回，攻击者可以通过测量响应时间逐位猜测正确哈希。compare_digest 是 O(n) 常量时间，不给攻击者任何时间侧信道信息。

第二个是声明式权限管控系统。

有了 Key 之后，下一个问题是"这个 Key 能调哪些接口"。

我设计的方式是装饰器声明 + 启动时自动注册。业务开发者只需要在路由上加一个装饰器：

```python
@router.get("/api/v1/quality/check")
@access_api("qc:check:read")
async def get_quality_check(...):
    ...
```

应用启动时，自动扫描所有路由，构建 PermissionRegistry——一个路由到权限码的映射表。中间件拦截每个请求时，查 Registry 拿到所需权限，再查当前用户的 Key/Token 的权限列表，做匹配。

支持 AND/OR 逻辑组合——`@access_api("qc:admin", "qc:check:read", op="OR")` 表示两个权限满足一个就行，不写 op 默认 AND。

设计上有个刻意为之的点：不在装饰器中声明 = 默认拒绝。这是防御性编程——新接口如果不加装饰器，任何人都调不了。比"忘记加权限检查导致裸奔"安全得多。

性能方面，权限校验是高频热点——每个请求都要查。我用了 Redis 双缓存：HIT 缓存存正常结果（TTL 5 分钟），MISS 缓存存"这个用户不存在"的空标记（TTL 1 分钟）。这样不管恶意请求查多少不存在的用户，都不会穿透到数据库。

第三个是 MCP Server 的动态加载和热重载模块。

质检场景里有很多"工具"需要频繁更新——比如新增一个 Python 脚本校验规则、修改一个 SQL 稽核逻辑。传统做法是改代码 → 走发布流程 → 重启服务，但质检中台不能随便停。

我参与开发了 McpServerManager，让这些工具以 MCP Server 插件形式存在，支持不重启服务做热重载。流程是：

管理员在 UI 上提交新代码 → 存到数据库 → 触发热重载 → 从数据库下载代码到临时目录 → 清除旧模块的 Python 模块缓存 → importlib.import_module 加载新模块 → 注册工具列表。

有两个关键设计：

一是回滚机制——如果新模块加载失败（语法错误或者导入异常），catch 住异常，保留旧版本继续服务，只给管理员返回错误信息。不会出现"热更失败导致服务挂了"的情况。

二是旧连接保护——正在执行中的工具调用不受影响。旧模块实例延迟回收——等当前调用完成后才被 GC，不会强制中断正在跑的任务。

三个模块之间的关系是这样的：

API Key 安全体系是基础——先解决"谁是谁"的问题。声明式权限管控建立在它上面——解决"谁能干什么"的问题。MCP Server 管理是最上层——解决"工具怎么动态扩展"的问题。三层从下往上，每层依赖下一层提供的安全基础。

整个项目让我从一个纯前端视角跳到了全栈视角——以前我只关心"数据怎么展示"，做这个项目后开始关心"数据怎么到达""安全怎么保障""服务怎么运维"。这对我后来的技术方向影响很大。

---

## 第二问：KEK/pepper "隔离"的真实威胁模型

**面试官：** 你提到 AES-256-GCM 加密密钥（KEK）和 HMAC pepper 存在不同环境变量里，做"物理隔离"。但我做过安全审计，说一句实在话——两个环境变量都跑在同一台服务器上，如果攻击者拿到服务器 shell 权限，两个环境变量都能读到。这个"隔离"到底防的是什么威胁模型？如果我要你把这个安全等级再提高一级，你会怎么做？

**候选人：** 这个问题问得锋利，我先不躲——你说得对，两个环境变量在同一台服务器上，面对 shell 级别的攻击者，这不叫隔离。我先澄清当前设计真正防的威胁模型，然后说怎么升级。

当前设计实际防什么

"物理隔离"这个词我用得夸大了。更准确的说法是层间隔离——它防的是这三类攻击：

第一，数据库泄露（最核心的威胁模型）。

这是我设计时真正瞄准的场景。攻击者通过 SQL 注入、备份文件泄露、或者误配置的数据库快照拿到了数据库的全部内容，他面对的是：

AES-256-GCM 密文（Secret 的加密形式）——没有 KEK，暴力破解 AES-256 在计算上不可行
HMAC-SHA256(Secret, pepper) 哈希——没有 pepper，无法构造合法请求
这两个值对他都没用。KEK 和 pepper 不在数据库里，数据库泄露拿不到。

这一层大概覆盖了 80% 的现实安全事件——大多数数据泄露是数据库层的，不是 shell 级别的。

第二，应用层信息泄露（部分防御）。

比如一个错误页面配置不当，把 os.environ 打到了日志里；或者某个调试端点把环境变量返回给了前端。虽然两个变量都在 env 里，但如果只泄露了其中一个——比如 KEK 在错误日志里出现了，但 pepper 没出现——攻击者拿到了 KEK 只能解密得到 Secret 原文，但没有 pepper 无法构造出能通过验证的 HMAC。反过来，只拿到 pepper 没有 KEK 也一样。

这一层不是"隔离"提供的保护，而是"分离"提供的保护——需要同时拿到两个秘密才能完成攻击链。本质上提高了单点泄露的利用门槛。

第三，内部人员分级权限。

DBA 有数据库权限但没服务器权限——他看到的是密文和哈希，做不了事。运维有服务器权限能看到 env，但没数据库权限——拿到了 KEK 和 pepper 也没有密文可解。只有两个权限同时拿到，攻击链才完整。

但你说得完全正确——如果攻击者拿到了 shell，上面这些都没用。

`cat /proc/self/environ` 或 `env` 一下，KEK 和 pepper 同时暴露。然后翻一下数据库连接配置，拿到数据库。整个安全体系从根上崩溃。这就是"纵深防御"里的那个"深"——必须承认，环境变量方案没有解决 shell 攻击这个威胁级别。

如果要提高一级，我会这么做

核心思路是：密钥不应该以明文形式存在于服务器上，无论存在哪里——环境变量、文件、数据库都不行。密钥只在密钥管理服务里、或者在受信进程中。

方案：KMS + 本地密钥代理（Key Broker）

第一部分：KEK 放到 KMS，不在服务器上存储。

用云厂商的 KMS 服务（AWS KMS、Azure Key Vault），或者自建的 HashiCorp Vault。具体流程：

创建一个 KMS Customer Master Key（CMK），KEK 永远不离开 KMS
应用需要解密 Secret 时，把密文（其中包括加密后的数据密钥）发给 KMS
KMS 解密后返回明文，应用使用完毕立即从内存中清除
KMS 记录每次解密操作——谁、什么时候、解密了什么 KeyID

这样一来，即使攻击者拿到 shell，他拿不到 KEK——KEK 不在服务器上。他能看到的是：

```
环境变量: KMS_ENDPOINT, KMS_KEY_ARN
数据库: AES-256-GCM 密文, HMAC 哈希
```

他能做的事：通过 shell 调用 KMS 解密——这一步能做，因为应用的身份凭证（比如 IAM Role）也在服务器上。但是——KMS 会留下审计日志，记录每次解密调用。

这就是从"完全阻止"变成了"阻止 + 检测"——攻击面没有消除，但可观测性有了，响应窗口打开了。

第二部分：pepper 从环境变量迁移到本地密钥代理（Key Broker sidecar）。

pepper 的问题更棘手——它不是加密密钥，而是一个每次 HMAC 计算都要用的值，调用频次远高于 KEK。如果把 pepper 也放到远程 KMS，每次权限校验都要跨网络调 KMS，P99 延迟不可接受。

我的想法是跑一个极简的本地密钥代理进程：

```
应用进程                        Key Broker 进程 (Rust/Tokio)
     │                                │
     ├── unix socket ──►  "hmac this" │
     │                    with       │ pepper 只在
     │                    secret     │ 这个进程的内存里
     │                 ◄── result    │
```

几个关键设计：

Broker 绑定到本地 Unix socket，不监听网络端口。只有同一台机器上的进程能访问。攻击者需要 shell 权限才能连上来。

Broker 只暴露两个操作：compute_hmac 和 verify_hmac。从不暴露 pepper 本身。应用只知道"给我一个输入，告诉我对不对"，不知道 pepper 值。

Broker 本身极简。应用层的 FastAPI 有几十个路由、一堆依赖包，攻击面大。Broker 几百行代码、零外部依赖、编译成静态二进制。攻击面比 Python 应用小几个数量级。

为什么不用 KMS 处理 pepper？性能。权限校验是每个请求的热点路径。本机 Unix socket 延迟在微秒级，跨网络调 KMS 延迟在毫秒级——差了 1000 倍。热点路径不经过网络是刻意为之。

合在一起的架构：

```
请求到达
  → 中间件提取 API Key (sk-qc.{KeyID}.{Secret})
  → 查 PermissionRegistry → 需要 "qc:check:read"
  → 调 Key Broker: verify_hmac(Secret, stored_hash)
      → Broker 在内存中用 pepper 计算 HMAC → compare_digest 比对
  → 通过 → 执行业务逻辑

（低频操作）需要解密 Secret 原文时（比如 Key 轮换）:
  → 调 KMS 解密 KEK 加密的数据密钥
  → 用数据密钥解 AES-256-GCM
  → 用完立即从内存清除
```

攻击者拿到 shell 后能做什么？

| 攻击 | 能吗 | 说明 |
|------|------|------|
| 调 Key Broker 验证任意 Secret | ✅ 能 | Unix socket 允许，但 pepper 拿不到 |
| 拿到 pepper 原文 | ❌ 不能 | pepper 只在 Broker 进程内存中 |
| 通过 KMS 解密拿到 KEK | 部分 | 能调 KMS，但有审计日志 |
| 暴力猜 Secret 通过 HMAC | ❌ 不可行 | Secret 是 32 字节随机，搜索空间太大 |
| 修改 Broker 二进制插入后门 | ❌ 不行 | 需要重启，会被监控告警 |

攻击者的最佳路径变成了：拿到 shell → 通过应用的身份调 KMS 解密 → 这会触发审计告警 → 你能在几分钟内发现并吊销凭证。这比"拿到 shell → 读到 env → 全泄露"的窗口期长得多，也多了检测能力。

如果再往上走：HSM

最极端的一级是硬件安全模块（HSM）。KEK 和 pepper 都存在防篡改的硬件里，物理上不可导出。即使 root 权限也无法读取。但这涉及硬件采购、运维复杂度、成本——对于一个内部质检中台来说过度设计了。如果真的需要这个等级（比如金融服务合规），那应该去云厂商买托管 HSM 服务而不是自建。

坦白

你问的这个问题，恰恰是我做这个项目时的一个认知升级时刻。最初设计时我觉得"环境变量分离就是隔离"，后来做内部安全评审时被问到了同样的质疑，才意识到真正需要回答的不是"两个变量分开放"，而是"密钥为什么在服务器上"。

从那次之后，我理解了一个原则：安全分级不是搞更多障眼法，而是诚实地回答三个问题——我的系统在防谁？防线被突破后会发生什么？我怎么知道它被突破了？升级 KMS + Key Broker 的方案就是在回答这三个问题。

---

## 第三问：importlib 热重载的旧引用漂移

**面试官：** 你说 McpServerManager 支持不重启服务热重载工具。但你提到了 importlib 动态加载——Python 的模块重新加载有一个经典问题：旧模块引用不会自动更新。比如 ToolA 已经在内存里，它的引用被中间件、连接池、日志模块……多处持有。你 importlib.reload 动作做了，但那些旧引用还指向旧代码。你是怎么保证所有调用方在重载后都切到新模块的？还是说——这个问题你压根没解决？

**候选人：** 这个问题问到核心痛点了。我先坦白——旧引用漂移是 Python 热重载的经典硬伤，importlib.reload 只更新了 sys.modules 里的模块对象，已经导入的函数/类引用完全不受影响。这个问题我没法说彻底解决了，但我做了三层设计来管理它。

问题的本质

```python
# 重载前
from mcp_servers.sql_checker import run_check
# run_check 指向旧函数对象的内存地址 0x7f...

importlib.reload(sys.modules['mcp_servers.sql_checker'])
# sys.modules 里的模块对象更新了
# 但 run_check 这个变量还指向 0x7f... 的旧函数对象

# 此时调用 run_check() → 跑的仍是旧代码
```

Python 的 importlib.reload 不改写已有引用，它只替换模块的 `__dict__`。这是 Python 内存模型的根本限制，不是加几行代码能绕开的。

我的设计——用一层间接引用把"旧引用漂移"管控住

架构上，所有工具调用不直接持有函数引用，而是通过 ToolRegistry 做一层路由：

```
中间件                 ToolRegistry              模块
  │                       │                       │
  │  "execute            │                       │
  │   sql_checker         │                       │
  │   .run_check"  ──────►│                       │
  │                       │  tool_map["sql_checker.run_check"]
  │                       │  → lookup by name    │
  │                       │                       │
  │                       │  ────────────────────►│
  │                       │     实际执行           │
```

ToolRegistry 是一个按名称查找的字典，不存函数引用，存的是调用路径：

```python
# ToolRegistry 内部
{
    "sql_checker.run_check": {
        "module": "mcp_servers.sql_checker",
        "function": "run_check",
    },
    "sql_checker.validate_sql": {
        "module": "mcp_servers.sql_checker",
        "function": "validate_sql",
    },
}
```

每次调用时动态 resolve，不缓存函数对象：

```python
async def execute_tool(self, tool_name: str, params: dict):
    entry = self.tool_map[tool_name]

    # 每次都从 sys.modules 重新取，不从缓存拿
    module = sys.modules[entry["module"]]
    func = getattr(module, entry["function"])

    return await func(**params)
```

这样可以保证——只要 sys.modules 里的模块对象被 importlib.reload 更新了，下一次 getattr 拿到的就是新函数。旧引用漂移只在"当前正在执行"的那个调用帧里存在，调用结束后旧引用随帧销毁。

但这里有个取舍——每次调用都 getattr，性能有开销。实际上我做了折中：不是每调一次就 getattr，而是用一个版本号做惰性刷新：

```python
class ToolRegistry:
    def __init__(self):
        self._cache: dict[str, tuple[int, Callable]] = {}
        self._version: dict[str, int] = {}    # 每个模块的版本号

    async def execute_tool(self, tool_name: str, params: dict):
        entry = self.tool_map[tool_name]
        module_name = entry["module"]
        version = self._version.get(module_name, 0)

        # 检查缓存：版本不匹配 → 重新 getattr
        cached = self._cache.get(tool_name)
        if cached and cached[0] == version:
            func = cached[1]
        else:
            module = sys.modules[module_name]
            func = getattr(module, entry["function"])
            self._cache[tool_name] = (version, func)

        return await func(**params)

# 热重载时：
# 1. importlib.reload(module)
# 2. self._version["sql_checker"] += 1   → 触发生效
# 3. 所有后续调用通过 cache miss 拿到新函数
```

热重载后第一次调用多一次 getattr，后续调用走缓存，性能接近直接引用。版本号递增保证不会有"重载了但还是跑旧代码"的静默失败。

但是——正在执行中的旧调用不受影响，这是刻意保留的行为

如果一个 run_check 正在跑（SQL 校检脚本可能要跑 30 秒），重载不会中断它：

```
# 调用 A：开始执行 run_check（旧版本），跑了 10 秒
# ↓ 此时热重载
# 调用 A 继续用旧代码跑完 → 正常返回结果
# 调用 B：新请求进来 → ToolRegistry 返回新版本函数 → 跑新代码
```

旧模块实例不会被立即 GC，它被正在执行的协程栈引用着。等协程结束、引用计数归零，Python GC 自然会回收。这是一致性选择——已完成编排的调用不受重载影响。总比杀进程好。

什么情况下这个方案会出问题？我诚实说

全局单例持有旧引用。如果 MCP Server 模块里有一个模块级别的全局连接池：

```python
# sql_checker.py
_connection_pool = SomePool()   # 模块级全局

def run_check(sql):
    return _connection_pool.execute(sql)
```

importlib.reload 后，_connection_pool 被重新创建，但旧的那个还在内存里——连接没关、文件描述符没释放。

我的处理方式是：在模块规范里约定，所有需要生命周期的资源必须通过 setup() / teardown() 函数暴露：

```python
# sql_checker.py

pool = None    # 允许模块级单例，但要用约定的接口管理

def setup():
    global pool
    pool = SomePool()

def teardown():
    global pool
    if pool:
        pool.close()
    pool = None

def run_check(sql):
    return pool.execute(sql)
```

热重载流程变成：

```
1. old_module = sys.modules["sql_checker"]     # 保存旧模块引用
2. old_module.teardown()                       # 关闭旧连接
3. new_module = importlib.reload(old_module)   # 重载
4. new_module.setup()                          # 初始化新连接
5. self._version["sql_checker"] += 1           # 触发缓存刷新
```

teardown() 保证了旧资源被显式释放，不依赖 GC。

但这是约定，不是强制。如果开发者不遵守，写了裸的模块级全局变量，热重载就会漏资源。这个方案的局限就在这——它依赖开发者遵守约定。

如果重新设计，我会怎么做

Python 的动态性决定了模块级热重载不可能完美——函数引用是 Python 对象，没法像 C 指针一样统一重定向。有两个更强的方案：

方案一：进程级隔离。每个 MCP Server 跑在独立的子进程里，通过 stdio/Unix socket 通信。热重载 = 杀旧进程 + 启新进程。彻底干净，没有任何引用漂移。代价是 IPC 开销和进程管理复杂度。MCP 协议本身定义的就是 stdio 传输——子进程方案实际上就是对 MCP 标准传输的原生实现。

方案二：容器级隔离。每个 MCP Server 跑在独立容器里 + K8s rolling update。

两种方案都比 importlib 热重载更彻底，因为它们直接消灭了"共享内存中的旧引用"这个问题。我当初选 importlib 主要是为了亚秒级延迟和低运维成本——内部质检中台不需要 K8s 级别的重装备。

总结

你的判断完全正确——importlib.reload 不自动更新已有引用。我做的不是"解决这个问题"，而是"通过 ToolRegistry 间接路由 + 版本号缓存刷新，把旧引用漂移的影响控制在可管理范围内，同时依赖模块约定来释放旧资源。"

这是一个有意识的权衡：用一层间接和一点约定，换取不重启服务的亚秒级热更能力。但如果场景对"干净切换"有更高要求——进程级隔离是更好的答案。

---

## 第四问：缓存一致性与权限变更延迟

**面试官：** 你提到 Redis 双缓存——HIT 缓存存正常结果，MISS 缓存存空标记防穿透。让我挑一个问题：如果用户的权限刚好在 5 分钟 TTL 内被管理员修改了——比如吊销了某个 Key 的 qc:admin 权限——但 HIT 缓存还没过期，他用旧权限调了一次接口，成功了。这本质上是一个缓存一致性问题：安全系统的缓存延迟 = 权限生效延迟。你接受这个延迟吗？如果接受，理由是什么？如果不接受，你怎么解决？

**候选人：** 这个问题切到了缓存系统最根本的矛盾——性能和安全永远在互相拉扯。

我的回答分三层：接受到什么程度、不接受的是什么、以及怎么把延迟压缩到接近零。

我接受 5 分钟缓存延迟——对权限查询，但不对 Key 吊销

先澄清一个关键区分。Redis 双缓存其实管了两件事，这两件事的安全敏感度完全不同：

一是 Key 验证的 HMAC 哈希缓存。这个不能接受延迟。Key 被吊销后，下一次请求必须立即拒绝，不能等 5 分钟。所以我专门处理了这一点——吊销操作同步清除缓存：

```python
async def revoke_key(key_id: str, redis: Redis):
    await db.execute("UPDATE api_keys SET revoked=TRUE WHERE key_id=$1", key_id)
    await redis.delete(f"key:hash:{key_id}")   # 立即失效
    await redis.delete(f"key:miss:{key_id}")
```

这条路径没有任何延迟窗口——吊销 = 即时生效。

二是权限列表缓存（perm:user:{key_id}）。5 分钟 TTL 在这里。你问的就是这个——管理员修改了 Key 的权限范围，缓存里还是旧的权限列表。

对这个场景，我确实接受了 5 分钟的最大延迟。理由不是"无所谓"，而是基于两个工程判断：

为什么接受

第一，权限修改的频率和风险剖面。

在质检中台的运营数据里，权限修改是低频操作——每周可能几次。而"攻击者利用权限修改后 5 分钟窗口做坏事"需要同时满足：

管理员刚改了权限（已经是在收紧，不是放宽）
被修改的 Key 持有者恰好在这 5 分钟内发起请求
请求的操作恰好是刚被收回的权限

这三个条件同时发生的概率极低。而且最坏结果是什么？一个用户多用了几分钟他曾经有、刚被收回的权限——这不是数据泄露，这是权限变更的生效延迟。和"Key 泄露后 5 分钟内攻击者无限调用"是不同量级的威胁。

第二，更根本的是——缓存的职责是加速，不是做安全决策。

安全决策的源头是数据库。缓存只是"我记得上次查的结果"。如果要实现零延迟的权限变更，意味着每次请求都要查数据库——那缓存的价值在哪？你可以说"不要缓存权限"，但代价是每个请求多一次数据库查询，在 200 QPS 下数据库负载明显增加。

这是一个成本/收益权衡，不是技术不能做到。

但我也不完全接受——有一个改进方案

如果你要求权限变更近乎实时生效，而且不想每次请求都查数据库，方案是：推送失效，而不是拉取刷新。

```
管理员修改权限
  → 写数据库
  → 发 Redis Pub/Sub 消息: {"type": "perm_changed", "key_id": "xxx"}
  → 所有中台实例收到消息
  → 删除本地相关的 perm 缓存
  → 下次请求 → 缓存 miss → 查数据库拿到最新权限
```

实现：

```python
# 权限修改接口
async def update_key_permissions(key_id: str, new_perms: list[str], redis: Redis):
    await db.execute("UPDATE api_keys SET permissions=$1 WHERE key_id=$2", new_perms, key_id)

    # 清除这个 Key 的所有缓存
    await redis.delete(f"perm:user:{key_id}")

    # 广播：所有实例也要清除
    await redis.publish("perm:invalidation", json.dumps({
        "key_id": key_id,
        "timestamp": time.time()
    }))

# 每个中台实例启动时订阅
async def on_perm_invalidation():
    pubsub = redis.pubsub()
    await pubsub.subscribe("perm:invalidation")
    async for message in pubsub.listen():
        data = json.loads(message["data"])
        local_cache.delete(f"perm:user:{data['key_id']}")
```

延迟从"最多 5 分钟"降到"Redis Pub/Sub 传播延迟 + 下一次请求的时间"——通常不超过几百毫秒。

为什么没用 Pub/Sub 缓存失效模式？因为当时部署是单实例——只有一个 Uvicorn 进程，redis.delete 已经能做到即时失效，不需要跨实例广播。5 分钟 TTL 处理的是"压根没调过 delete"的情况，而不是"删了但别的实例没收到"。

如果部署是多实例（K8s 多副本），这就是必须引入 Pub/Sub 的场景。

如果还嫌不够——缓存版本号方案

Pub/Sub 理论上可能会丢消息（Redis Pub/Sub 不保证交付）。如果需要对每个权限查询做"强一致性"保证，可以用版本号：

```python
# 数据库里加一个字段
ALTER TABLE api_keys ADD COLUMN perm_version INTEGER DEFAULT 0;

# 修改权限时递增版本号
UPDATE api_keys SET permissions=$1, perm_version=perm_version+1 WHERE key_id=$2;

# 缓存里存的是 (权限列表, 版本号)
@dataclass
class CachedPermission:
    permissions: list[str]
    version: int

# 验证时
cached = redis.get(f"perm:user:{key_id}")
if cached and cached.version == db_version:  # 版本一致 → 缓存有效
    return cached.permissions
else:
    # 版本不一致 → 缓存失效，查库
    fresh = await db.fetch_one("SELECT permissions, perm_version FROM api_keys WHERE key_id=$1", key_id)
    redis.setex(f"perm:user:{key_id}", 300, CachedPermission(fresh.permissions, fresh.version))
```

这比 Pub/Sub 更可靠——版本号在数据库里是事实来源，不存在"消息丢了导致缓存一直不更新"。代价是每次权限查询要多查一次数据库的 perm_version 字段（轻量查询，不走全表扫描）。这是可靠性和性能之间再往安全方向挪一步。

总结

回到你的问题——"接受这个延迟吗"：

对 Key 吊销：完全不接受，吊销操作必须同步清缓存，即时生效
对权限列表修改：接受 5 分钟最大延迟，基于低频操作 + 低风险剖面的工程判断
如果需要提升：Pub/Sub 推送失效可以把延迟压到秒级以下，缓存版本号可以做到近似强一致性

但不存在零延迟的缓存系统——如果要求绝对即时，就不要缓存，直接查库。这是取舍，不是缺陷。

---

## 第五问：中台单点风险与架构反思

**面试官：** Wind.QC.AI.Service 这个中台，你做了安全、权限、MCP Server 管理三块。但中台有一个经典的反模式——"中台变成单点瓶颈"。所有外部调用都走中台，中台挂了，Woodpecker 的 70+ 模块全部不可用。你当时有没有考虑过这个问题？如果有，你做了什么来降低这个风险？如果现在让你重新审视这个中台架构，你会承认"中台化是当时的正确选择"还是认为"去中台化（比如前端直连网关 + 独立鉴权 SDK）更好"？

**候选人：** 这个问题让我做一个诚实的架构反思。我不回避——单点风险确实是中台化的代价，我当时意识到了，做了一些事，但没做完。

我当时考虑过这个问题吗？考虑过

最初接手时，Woodpecker 的问题是"蜘蛛网"——70+ 模块各自对接不同的后端服务，鉴权散落各处，API Key 管理混乱，日志碎片化。这个状态下的可用性是什么？不是一个点挂了影响全部——而是每个模块都可能随时挂，因为各自的后端依赖不稳定。

中台化首先解决的是"可管理性崩溃"。当时的状态是"乱得不可维护"，比"单点风险"更紧急。

但我确实在设计中台时考虑了可用性问题，做了三层防护：

我当时做了什么

第一层：无状态设计 + 水平扩展。

中台本身不在内存中持有业务状态。会话信息（JWT、API Key 上下文）在 Redis 里，权限缓存也在 Redis 里。这意味着中台实例是无状态的——可以横向扩展：

```
         Nginx/负载均衡
          /    |    \
     实例1   实例2   实例3   ← 都是无状态，共享同一个 Redis
          \    |    /
           Redis 集群
```

一个实例挂了，负载均衡踢掉它，请求分流到其他实例。不是单点——是单点集群化。

但这里我也诚实说——生产环境实际只跑了一个实例。代码架构支持水平扩展，但部门运维资源有限，没有上多副本 + 健康检查 + 自动切换的完整方案。这是我做了设计但没推完落地的一个部分。

第二层：Redis 作为缓冲，不是强依赖。

中台对 Redis 的依赖是有降级路径的：

Redis 不可用 → 跳过缓存，直接查数据库
性能会下降（每个请求多一次 DB 查询），但功能不中断
代价是 P99 延迟从 50ms 涨到 200ms，但可用

降级逻辑在代码里：

```python
async def get_permissions(key_id: str, redis: Redis) -> list[str]:
    try:
        cached = await redis.get(f"perm:user:{key_id}")
        if cached:
            return json.loads(cached)
    except RedisError:
        pass  # Redis 挂了 → 降级查库

    # 降级路径
    row = await db.fetch_one(
        "SELECT permissions FROM api_keys WHERE key_id=$1", key_id
    )
    return row["permissions"]
```

每个 Redis 调用都包在 try-except 里，失败 = 降级。所有关键路径都有 fallback。

第三层：MCP Server 工具逐工具独立，互不交叉感染。

每个 MCP Server 是独立的 importlib 模块，A 模块挂了不影响 B 模块。工具调用加了全局超时（30 秒），单个工具的卡死不会拖死整个请求处理线程。异常被 try-catch 包裹，一个工具抛异常 → 返回错误给前端，不影响中台的其他部分。

但我没做的事也诚实说

数据库单点我没解决。如果 Postgres 挂了，整个中台确实不可用，Woodpecker 的 70+ 模块也全部不可用——因为所有数据、所有权限验证都在这个数据库里。这是真正的单点。

当时考虑过 Postgres 主从 + 自动 failover，但质检部门没有 DBA，运维能力覆盖不到这一步。这是条件约束下的遗留风险。

全链路压测没做。中台在 200 QPS 下没问题（P99 200ms），但如果 Woodpecker 的 70+ 模块同时有突发流量——比如全公司集中培训考核时上千人同时操作——中台能不能扛住？我说"200 QPS 没问题"是基于日常负载，不是压测数据。

重新审视：中台化 vs 去中台化

这不是非黑即白的问题。让我拆开看——中台化到底带来了什么，又失去了什么。

中台化解决的真实问题：

| 中台化之前 | 中台化之后 |
|-----------|-----------|
| 鉴权逻辑散落在 10+ 个模块 | 统一在中间件层，一次校验 |
| API Key 管理混乱（硬编码、localStorage） | 统一生命周期管理 |
| 每个模块自己对接外部服务 | 统一 httpx 异步客户端 + 连接池 |
| 日志碎片化、无全链路追踪 | 统一 request_id + 结构化日志 |
| 加一个安全策略要改 10+ 个地方 | 只改中间件 |

中台化付出的代价：

| 代价 | 严重程度 |
|------|----------|
| 单点故障风险 | 中（数据库是真实单点） |
| 额外网络跳转 | 低（内网延迟 <5ms） |
| 中台团队成为瓶颈 | 低（质检团队小，4 个前端 2 个后端） |
| 中台 API 变更影响所有调用方 | 中 |

如果现在重新选，我会怎么做？不会完全去中台化。

去中台化意味着每个前端模块各自处理鉴权和工具调用——回到蜘蛛网。历史已经证明那个状态不可维护。

但也不是"中台全收"。我会做一个更精细的职责拆分：

```
                    ┌─────────────┐
                    │  API Gateway │  ← 统一鉴权 SDK（轻量、无状态）
                    └──────┬──────┘
                           │
          ┌────────────────┼────────────────┐
          ▼                ▼                ▼
   ┌──────────┐    ┌──────────┐    ┌──────────┐
   │ Auth     │    │ MCP      │    │ 各业务   │
   │ Service  │    │ Gateway  │    │ Service  │
   │(独立部署)│    │(独立部署)│    │(独立部署)│
   └──────────┘    └──────────┘    └──────────┘
```

鉴权下沉到 API Gateway 层。不是把鉴权逻辑还给前端，而是把它抽成一个独立的、无状态的 Gateway 组件——可以是对接 Nginx + Lua 脚本，也可以是轻量 FastAPI 单文件部署。它的唯一职责就是：解析 Key → 验证 HMAC → 注入权限上下文到请求头 → 转发。不做业务，不连数据库（只连 Redis），挂了也是"一个小东西挂了"而不是"中台挂了"。部署多副本成本极低。

MCP Server 管理独立部署。工具调用和热重载是一个独立服务，不和中台其他功能耦合。它挂了 → 质检工具不可用，但 Woodpecker 的基础功能（任务列表、数据填报、培训考核）不受影响。

这不是"去中台化"，而是"中台解耦"——把原来的单体中台拆成职责单一的独立服务。

总结

你的问题让我做一个判断——中台化是不是正确选择？

是。在当时条件下，把蜘蛛网收拢成一个统一的中台，是解决"可管理性崩溃"的正确第一步。安全一致性、权限统一管控、日志全链路——这些问题在散落架构下根本无法解决。

但"收拢"只是第一步。第二步应该是"拆分"——把收拢进来的东西按职责和可用性要求拆成独立服务。我做了第一步，第二步只开了个头（代码支持水平扩展，但没推完多副本部署），这算是当时时间和运维条件限制下的遗留债。

如果有人问我"中台化好不好"——我的回答是：作为从混乱到有序的第一步，好。作为终局架构，不好。中台化解决的是"管起来"的问题，不是"高可用"的问题。这是两种不同的架构目标，很少有人能一步到位两者兼得。

---

# 第三场：Woodpecker（啄木鸟）质检管理系统

---

## 第一问：请介绍 Woodpecker 这个项目

**面试官：** 请介绍一下 Woodpecker 这个项目——它是什么、给谁用、你做了哪些关键的架构决策？给你 2-3 分钟。

**候选人：** Woodpecker（啄木鸟）是万得内部的质检管理系统。万得的核心业务是金融数据——股票行情、财报、新闻——这些数据在分发给客户之前必须经过质量校验。比如一条股票公告的 SQL 抽取脚本有没有版权问题？一篇 AI 生成的财经摘要有没有事实错误？投诉追回来的数据纠错有没有被处理？

Woodpecker 就是管这些事情的系统——覆盖 SQL 版权校验、Python 算法比对、投诉追踪、权限管理、培训考核等 70 多个业务模块。我 2022 年初接手时它是一个空仓库，到 2025 年我离开时是 636 个提交、223 个 PR。整个质检部门日常工作的入口就是它。

用户分两类：质检员——日常在系统里处理校验任务、提交稽核结果；管理员——配置规则、管权限、看报表。

我做了哪些关键架构决策

说三个我认为最有判断价值的。

决策一：约定优于配置——模块自动注册，不是手动装配

当时的情况：项目启动不到半年，业务模块从 10 个涨到 30 个，还在快速增长。每接一个新模块，开发者在三个地方改代码——路由配置文件加一条、Store 配置文件加一条、菜单配置文件加一条。不同人同时开发不同模块时，这些共享配置文件频繁产生 merge conflict，每周要花半小时解冲突。

我的决策：用 Webpack 的 require.context 在构建时自动扫描约定目录，取代手动注册。

```javascript
// store/index.ts — 不再需要手动 import 85 个 slice
const req = require.context('../modules', true, /slice\.ts$/);
const reducers = {};
req.keys().forEach((key) => {
  const module = req(key);
  const slice = module.default || module;
  if (slice.name) {
    reducers[slice.name] = slice.reducer;
  }
});
```

路由层面同理——用 require.context 扫描页面组件目录，自动拼接路由表。

核心原则：新增一个模块不应该修改任何已有文件。开发者在约定路径下创建 slice.ts + index.tsx 两个文件，Store、路由、菜单全部自动注册。

为什么选 require.context 而不是当时就有的 import.meta.glob？因为 2022 年初的项目跑在 Webpack 5 上（公司统一的构建基础设施）。Vite 的 import.meta.glob 当时刚推出，生态不成熟，而且团队对 Webpack 的配置和 loader 已经有经验积累。如果今天重建，我会毫不犹豫用 Vite 的 `import.meta.glob({ eager: true })`——功能等价，冷启动快 10 倍。

效果：模块接入时间从 2 小时降到 15 分钟，共享配置文件的 merge conflict 直接归零。团队 4 个前端可以并行开发不同模块而互不干扰。

决策二：选 RTK Query 而不是 React Query

当时的情况：状态管理选了 Redux Toolkit（因为项目复杂、需要可预测的状态变更和中间件），但数据请求方案还没定。手写 axios + action + reducer 的样板代码太多——每个模块至少要写 loading/error/data 三种状态管理。

我的决策：选 RTK Query，它在 Redux Toolkit 生态里自带 createApi，不需要额外引入一个数据请求库。

选的核心理由三个：

缓存管理：70+ 模块的数据请求多，手写去重逻辑——"同一个 endpoint 不要同时发两个请求"——工作量巨大。RTK Query 内置了 endpoint 级别的请求去重。

自动失效：tag 系统可以在 mutation 后自动 invalidate 相关的 query 缓存。比如质检员"提交一个任务"后，任务列表自动刷新——不需要手动 dispatch 多个 action 做联动。

减少样板代码：一个 createApi 调用替代了手写 actions + reducers + selectors + hooks，对于 85 个 API slice 来说省了大概 60% 的代码量。

不是没有代价。RTK Query 的灵活性比手写低——复杂的请求串联（A 的结果决定 B 的参数）需要额外处理。但 Woodpecker 的核心场景是 CRUD 为主的质检管理，收益远大于成本。

如果今天被问到"为什么不用 React Query / TanStack Query"，我的回答是：2022 年初 React Query 的 v3 刚出，缓存策略和 DevTools 还不如现在成熟，而且和已有的 Redux Toolkit 是两套状态体系。RTK Query 和 Redux 共用一个 store、共用一套 DevTools——认知负荷和调试成本低很多。这个选择有时效性——如果今天做，TanStack Query v5 + Zustand 会是一个值得评估的组合。

决策三：多层 API 拦截器链——洋葱模型

当时的情况：所有请求共享一些横切关注点——认证、菜单解析、开发环境监控——但不想让业务代码感知这些逻辑。

我的决策：基于 axios 拦截器做了一个洋葱模型的多层拦截链。

第一层——认证拦截，解决的是并发 401 雪崩问题。场景：用户 token 过期，页面有 10 个并发请求同时返回 401。如果每个请求都独立触发"跳转到登录页"，用户看到 10 个覆盖的弹窗。

我的做法是加了一个"刷新锁"——第一个 401 触发 refresh token 流程，并加锁。后续并发请求收到的 401 不弹登录，而是排队等待。refresh 成功后，锁释放，排队请求用新 token 重试。只有一个 401 弹登录，只有一次刷新流程。

第二层——菜单解析，解决的是前后端数据结构不一致。后端返回的用户菜单是扁平的权限码列表，前端路由需要树形结构。拦截器在响应阶段自动把扁平数据解析成树，注入 Redux store。业务代码完全不感知"菜单原来是扁平的"这件事。

第三层——开发监控拦截器，解决的是"接口请求不可见"的问题。开发/测试环境下，拦截器把每个请求的 URL、参数、耗时、响应状态码写入 IndexedDB，提供一个查询和导出面板。排查问题时不用再让开发者"打开 Network 面板自己看"。通过环境变量控制——生产构建时 `process.env.NODE_ENV === 'production'` 直接跳过，代码被 tree shaking 掉，不增加生产包体积。

补充两个小但关键的决策

KeepAlive 标签页——用 display 控制而不是条件渲染。质检员使用时典型场景——在一个标签页填表单，切到另一个标签页查数据，再切回来继续填。如果标签页切换时组件被销毁重建，表单填写的内容和列表滚动位置全部丢失。解决方案是标签页组件始终挂载在 DOM 上，通过 CSS display: none/block 控制显隐。代价是内存——打开的标签越多 DOM 节点越多，所以设了最大 10 个标签页的上限。

权限驱动路由——菜单不硬编码。每个路由配置声明 permission 字段（如 qc:task:read），路由守卫在进入前做权限校验。菜单结构完全由后端返回的权限列表动态计算——如果用户没有某个模块的权限，对应的菜单项根本就不渲染。这比"菜单写死在前端 + 点击时弹无权限提示"的用户体验好得多。

---

## 第二问：约定优于配置的边界

**面试官：** 你用 require.context 自动扫描——新模块只要在约定目录下放 slice.ts 和 index.tsx 就自动注册。但约定优于配置有一个经典问题：当约定的行为不是开发者想要的，就变成了障碍。比如 70+ 个模块里，有 3 个模块需要特殊的加载顺序（A 模块的 Store 必须在 B 模块之前初始化），或者有一个模块需要按需加载而不是启动时就加载——你的自动注册机制怎么处理这种"不遵守约定"的特殊情况？

**候选人：** 这个问题问得准，直接打到"约定优于配置"最脆弱的部位。

我先说实话——加载顺序问题在 Woodpecker 里没遇到，不需要解决；按需加载有一个 escape hatch，但不优雅。我分开讲。

加载顺序——Redux 的模型决定了它基本不需要

先说为什么 70+ 模块没出现"A 必须在 B 之前初始化"的问题。

Redux 的 reducer 组合模型是：所有 slice reducer 通过 combineReducers 合并成一个 root reducer，每个 reducer 只管理自己的 state 切片，互不引用。Store 初始化时，redux 调一次所有 reducer 拿到初始 state——这个过程不存在"谁先谁后"的依赖，因为每个 reducer 的初始值是自己闭包里的 initialState，不来自另一个 reducer。

```javascript
// A 模块
const sliceA = createSlice({
  name: 'moduleA',
  initialState: { data: [] },  // 自给自足
  reducers: { ... }
});

// B 模块
const sliceB = createSlice({
  name: 'moduleB',
  initialState: { filter: '' },  // 不依赖 moduleA
  reducers: { ... }
});

// combineReducers 不关心顺序
const rootReducer = combineReducers({
  [sliceA.name]: sliceA.reducer,
  [sliceB.name]: sliceB.reducer,
});
```

如果真的有跨模块状态依赖——比如 B 模块需要读 A 模块的某个值来决定自己的初始化——这在 Redux 里正确的做法是用 selector 在运行时读，不是靠加载顺序：

```javascript
// 正确的做法：B 的组件里
const dataFromA = useSelector(state => state.moduleA.data);
// 而不是：靠 A 先初始化，B 才能启动
```

Selector 是惰性的、运行时的，天然解耦了加载顺序。如果你发现自己需要"A 先于 B 初始化"，通常意味着你的 reducer 设计有问题——initialState 依赖了外部动态值，这本身就是反模式。

所以坦白说，这一个"特殊情况"在 Woodpecker 的实际运行中没有出现过。不是我的自动注册机制解决了它，而是 Redux 的模型让它不需要被解决。

按需加载——有一个 escape hatch，但不优雅

这个是真实存在的需求。比如"系统管理"模块（权限配置、审计日志）只有管理员用，普通质检员永远打不开。每次启动都把它的 Store 和组件加载进 bundle，是浪费。

require.context 的问题在于它是构建时静态扫描——所有匹配到的模块在构建时就确定好了，打包进了 bundle。它不是运行时动态加载，做不到"按需"。

我做的 escape hatch 是在路由层面，不是 Store 层面。

路由配置里，大多数模块是 require.context 自动扫描的，但提供了一个手动的"例外清单"：

```typescript
// routes/exceptional.ts —— 手动管理的特殊模块

const exceptionalRoutes: RouteConfig[] = [
  {
    path: '/admin/audit',
    // 这个模块不走自动扫描，用 React.lazy 按需加载
    component: lazy(() => import('../modules/admin/audit/index')),
    permission: 'admin:audit:read',
  },
  {
    path: '/admin/config',
    component: lazy(() => import('../modules/admin/config/index')),
    permission: 'admin:config:write',
  },
];
```

路由表最终是自动扫描结果 + 例外清单的合并：

```typescript
const autoRoutes = buildAutoRoutes();     // require.context 扫描
const manualRoutes = exceptionalRoutes;    // 手动例外
const allRoutes = [...autoRoutes, ...manualRoutes];
```

但 Store 层面我确实没做按需加载。require.context 把 85 个 slice 全部注册了，admin 模块的 slice 即使从不访问，也在 Redux store 里挂了一个初始状态。这是扫描机制的固有限制——要么全扫，要么不扫。

如果现在重新设计，Vite 的 import.meta.glob 可以做得更细粒度。路由用 `eager: false` 做按需模块加载，Store 可以拆成两个 createApi 实例——高频模块的 baseApi（始终加载）和低频模块的 adminApi（手动注册）。不再是一把梭的自动扫描。

坦白——"约定优于配置"真正的坑不在加载顺序，在另一个地方

要说这个自动注册机制最大的实际痛点，是"约定改了怎么办"。

比如初期约定 slice 文件叫 slice.ts，放在模块目录的根层级。后来发现有些模块特别大，想把 slice 拆成 sliceA.ts 和 sliceB.ts 两个文件——这时候自动扫描的正则 `/slice\.ts$/` 会同时匹配两个，导致重复注册。解决方式是改扫描规则——但改规则可能影响已有模块。

再比如初期约定路由的 permission 字段写在页面组件的静态属性上。后来想统一到路由配置文件里——又得改扫描逻辑。

约定一旦定下来就有惯性，改约定的成本比改配置文件的成本高。手动配置你改 10 个文件就能上线；自动约定你改的是"所有文件的行为假设"，影响面大得多。

我在项目里做的补救是版本化约定：在模块根目录放一个 `__manifest.json`，声明这个模块用的是哪个版本的约定：

```json
{
  "convention": "v2",
  "slices": ["slice.ts"],
  "lazy": false
}
```

自动扫描时先读 manifest，version 不对的用旧版扫描逻辑兼容，给迁移留窗口。但诚实说——这个 manifest 机制是后期补的，早期 40+ 模块没有，早期的约定版本靠的是"大家都知道"而不是明确的版本标记。

---

## 第三问：KeepAlive 标签页内存评估

**面试官：** 你用 display: none/block 控制标签页显隐——组件始终挂载在 DOM 上。但你设了 10 个标签页上限。如果质检员开了 10 个标签页，每个标签页里有一个 ECharts 图表实例、一个 500 行的数据表格、一堆事件监听——让我们保守估算每个标签页占 20MB 内存，10 个就是 200MB。再加上 Redux Store 85 个 slice 的状态——你怎么评估这个方案在低配机器上的表现？你有没有测过实际内存占用？如果让你重新设计，你还会选 display 方案吗？

**候选人：** 这个问题我必须诚实回答——我没测过精确的内存数据。我说"20MB 一个标签页"是估算，不是实测。让我把能说清楚的说清楚，说不清楚的也认。

我实际做了什么——有，但不够

我做过一次定性观察，不是定量压测。在 16GB 内存的 MacBook Pro 上，开了 10 个标签页——包括最重的几个模块：数据校验（ECharts 图表 + 500 行表格）、投诉追踪（长列表）、权限管理（复杂表单）——Chrome DevTools Memory 面板看 JS heap size 大概在 180-250MB 区间波动。

然后在一台 8GB 内存的 Windows 办公本上做了主观测试——开满 10 个标签页，操作流畅度没明显下降，Chrome 任务管理器显示这个 tab 的内存占整个浏览器进程的六七成。

但我没做过的事情也列清楚：

没逐模块测量 JS heap 中 Redux state、ECharts 实例、DOM 节点的各自占比
没写内存泄漏的自动化检测——没在测试里跑"开标签 → 关标签 → 开标签"10 次循环然后断言内存是否回到基线
没在 4GB 内存的低配机器上测过
没测过"开了 10 个标签页放置 2 小时不操作"后的内存变化

所以当面试官精确追问"ECharts 实例数量 × 内存、事件监听器数量 × 内存"时——我说不出真实数字，只有估算。这是这个决策在数据支撑上的短板。

但我相信这个方案在 Woodpecker 场景下是正确的——让我说为什么

第一，实际使用模式让"10 个全开"极少发生。

质检员的日常操作模式不是浏览器开几十个标签页。他们通常在工作流里同时用 3-5 个标签页——任务列表、任务详情、数据对比、投诉记录。10 个上限是"保险丝"，不是"日常值"。从产品角度，质检员不太可能同时打开权限管理、培训考核、系统配置这些低频模块——这些是管理员用的，管理员和质检员的重叠标签页集合不同。

第二，销毁重建的用户体验代价比内存代价更大。

如果我换成条件渲染——切标签页就销毁组件、切回来重新挂载——每次切换意味着：

ECharts 实例销毁 → 重新 new Chart() → 重新请求数据 → 重新渲染
500 行表格的滚动位置、排序状态、筛选条件全部丢失
表单填写到一半的内容消失

质检员的工作流程是"在两个标签页之间来回切"而不是"线性从一个走到另一个"。销毁重建会让每一次切换都有加载延迟和状态丢失。这对使用频率极高的内部工具来说，用户体验的损失比内存的代价更大。

第三，8GB 内存是下限，不是大多数。

内部质检部门的办公电脑最低配是 8GB。200MB 是一个浏览器 tab 的内存，在 8GB 机器上，Chrome 本身占 1-2GB，加上其他办公软件，200MB 的 tab 在可接受范围内——它会触发一些 GC 压力，但不会把机器压垮。

但你说得对——我没在 4GB 机器上测过。如果真有质检员用 4GB 机器，体验会明显下降。我应该知道这个"下限"在哪，但我当时没测。

但我最大的担忧不是 200MB 总量，是内存泄漏

这才是 display: none 方案真正危险的地方。组件不销毁 → 事件监听不释放 → ECharts 实例持续占用 → 如果模块开发者没有在"标签页关闭"时清理，内存只涨不跌。

我在标签页管理器里做了标签关闭时的 Redux 状态清理：

```javascript
// 关闭标签页时，清理该模块的 Redux state
function closeTab(tabId: string) {
  const moduleName = getModuleNameByPath(tabId);
  // 重置该模块 slice 的 state 到初始值
  store.dispatch(resetModule(moduleName));
  // 从标签页 Map 中移除
  tabMap.delete(tabId);
}
```

但这只清理了 Redux 状态。ECharts 实例的 dispose()、自定义事件监听的 removeEventListener、定时器的 clearInterval——这些我没有统一的清理机制，依赖开发者在组件里自行处理。

坦白说，这是"约定"而非"强制"——和前面热重载的 setup()/teardown() 一样的问题。

如果让我重来，标签页关闭时我会让 Runtime 自动调一个生命周期钩子——每个组件可以注册一个 onTabClose 回调来释放自己的资源，不注册就没有，但至少给了统一的出口。

如果重新设计，我还选 display 方案吗

核心场景没变的前提下——会。质检员频繁在两个标签页间来回切的需求是真实的，销毁重建带来的体验损失比内存代价更直接、更频繁、更影响效率。

但我会做三件加强的事：

第一，用内存预算替代固定数量上限。10 个标签页上限太粗了。有的标签页 5MB（纯表单），有的 40MB（ECharts 仪表盘）。更好的做法是设内存预算——比如 JS heap 超过 300MB 时，从最早打开的低优先级标签页开始回收。用 `performance.memory.usedJSHeapSize` 做近似监测（虽然 API 精度有限，但趋势够用）。

第二，闭标签时统一清理，不做信任约定。每个标签页组件必须实现一个清理接口，标签页管理器在关闭时强制调用。如果组件没注册清理回调，至少在控制台 warn——让问题可见：

```typescript
interface KeepAliveComponent {
  onTabClose?: () => void;   // 可选但推荐
}

// 关闭时
if (component.onTabClose) {
  component.onTabClose();    // 清理 ECharts、事件、定时器
} else {
  console.warn(`[KeepAlive] ${tabId} 未注册清理回调，可能存在内存泄漏`);
}
```

第三，针对最重的模块做量化内存基线。不是所有模块都压测，但挑出最重的 3-5 个（ECharts 图表、大数据表格），用 Puppeteer 做内存快照，写入 CI——至少知道"改了依赖版本后内存从 40MB 涨到 80MB"这种回归。

一个你可能会追问但我提前回答的问题

"为什么不直接用 react-activation 这种第三方 KeepAlive 库？"

我看过它的实现。它的原理和我的一样——也是 display 控制显隐。额外做的是自动缓存滚动位置和表单状态。但 Woodpecker 需要对标签页关闭做更细粒度的 Redux 状态清理——react-activation 不感知 Redux。而且依赖一个只在社区维护的库做核心交互体验，出问题排查链长。所以选了自研。

但诚实说——如果 react-activation 当时社区更活跃、维护更稳定，我应该用它的。自研 KeepAlive 的维护成本比预期的要高——特别是 Redux 状态清理那部分，和新模块的磨合占了不少时间。

---

## 第四问：拦截器刷新锁防无限循环

**面试官：** 你提到的认证拦截有个"刷新锁"——第一个 401 触发 refresh，后续并发的 401 排队等待，refresh 成功后排队请求用新 token 重试。让我问一个实现细节：并发请求排队等 refresh 的时候，它们是阻塞的（占用请求槽位、消耗浏览器连接数）还是在等待队列里还没发出去的？另外——如果 refresh 本身的请求也返回 401（比如 refresh token 也过期了），你怎么防止"无限重试循环"？

**候选人：** 用两点：`_isRetry` 标记位 + refresh 失败时清空队列并全部拒绝。

排队请求的本质——"已发、已失败、暂缓重试"。

它们已经消耗过一轮连接了。前一个请求发出去 → 服务器返回 401 → 拦截器捕获 → 不立即 reject，而是等待 refresh 完成 → 用新 token 重试（发起新一轮 HTTP 请求）。不是阻塞在"发送之前"，而是阻塞在"首次失败之后、重试之前"。每个请求占用了一个"等待槽位"，但没有占用和服务器的连接——因为首次请求已经返回了，连接释放了。重试时是新一轮连接。

第一道防线——_isRetry 标记位阻断。

重试的请求如果再次 401，不会再进入 refresh 逻辑——因为它带着 `_isRetry = true`，会被拦截器的第一个 if 条件直接跳过，进入 throw error，返回给调用方。

这意味着：
原始请求 → 401 → refresh → 重试 → 401 → 直接失败，不会再次触发 refresh
不会出现 A 触发 refresh → 失败 → B 又触发 refresh → 又失败 的级联

第二道防线——refresh 失败时清理队列，不重试。

```python
# 伪代码逻辑
refreshLock = null

async function refreshToken():
    try:
        response = await axios.post('/auth/refresh', { refreshToken })
        return response.data.accessToken
    catch error:
        # refresh 也失败了 → refresh token 过期
        refreshLock = null
        clearAllTokens()
        router.push('/login')
        throw error  # 所有 await refreshLock 的请求收到异常
```

在拦截器里，await refreshLock 如果抛异常，不会执行后面的重试代码——newToken 拿不到，axios(originalRequest) 不会被调用。所有排队的请求全部以失败告终，不会发出哪怕一次多余的网络请求。

那如果有人在登录页状态还没清理干净时手动触发了一个请求？

三方兜底：

clearAllTokens() 清掉了内存和 localStorage 里的 token
下一个请求不带 token → 服务器返回 401 或直接拒绝无 token 请求
拦截器里 !originalRequest._isRetry 为 true，但没有 token 可以 refresh → refreshLock 为 null → 发起 refresh → 没有 refreshToken → 再次失败 → 已在登录页，用户无感知

不会循环。每一轮都有退出条件。

总结两个问题的核心逻辑：

排队请求是"已发、已失败、暂缓重试"——它们已经消耗过一轮连接了，重试时是新一轮连接。refresh 本身失败时，标记位阻止重试请求再次触发 refresh，refresh 的异常让所有排队请求直接失败而不是继续重试。

这个方案没有无限循环的路径——每条错误路径都通向终止：要么 _isRetry 阻挡，要么没有 refreshToken 可用。

---

## 第五问：回到 2022 的 3 个不同决策

**面试官：** Woodpecker 从 0 到 1 走了三年，636 个提交。如果让你回到 2022 年初——站在那个空仓库前面——你会做哪 3 个不同的决策？这次不限技术维度——技术、团队协作、项目管理、甚至拒绝做某个功能，都可以说。

**候选人：** 好，让我做一个诚实的三年复盘。这三个决策都不只是技术层面的——如果有机会重来，我会在三个不同的维度上做不同的选择。

决策一：在第一个模块完成后就停下来，把"模块开发规范"定死——而不是等 30 个模块后才补约定机制

当时发生了什么。

2022 年初项目启动，第一个模块是"SQL 版权校验"——因为业务最急。我带一个同事两周搞完了。然后第二个模块"投诉追踪"、第三个"算法比对"……节奏很快，PM 满意。

问题在于——前 10 个模块的代码模式各不相同。有的 slice 用 createSlice，有的用 createAsyncThunk 手写；有的路由配置在一个文件里，有的散在组件里；有的加在菜单配置里，有的忘了加——忘了加的模块要靠手动输 URL 才能访问。

到第 30 个模块时，我已经明显感觉到维护成本在指数增长。这时候我才停下来，花了两周设计自动注册机制、统一目录约定、权限驱动路由——然后把已有的 30 个模块逐个迁移到新约定。

如果重来。

第一个模块——SQL 版权校验——完成后，我不会立刻接下一个需求。我会花一周时间写两样东西：

一是模块开发规范文档——不是 README 里几行说明，而是一个有例子的、有反例的规范。目录结构长什么样、slice 怎么命名、路由怎么声明、权限怎么配。每一个规则都附带"不遵守会怎样"的说明。

二是脚手架脚本——`npm run create-module qc:complaint`，自动在约定目录下创建 slice.ts + index.tsx + `__manifest.json` 三个文件，内容是带注释的模板，含权限声明、基础路由配置、最简单的表格页面。开发者跑一行命令就能开始写业务代码，不需要理解整个约定体系。

差异在哪。

实际上我在项目中期（第 30 个模块左右）做了这部分工作——但晚了。晚了意味着：

前 30 个模块和后面的模式不一致，要花额外精力维护兼容性
团队已经养成了各自为政的习惯，推规范时要花精力说服
新人入职看到的是"两种写法"，困惑

如果第一周就定死——后续 600 多个提交会省掉大量"统一写法"的沟通成本和迁移成本，merge conflict 也会更早归零。这不是技术远见问题——是"先跑起来再说"和"跑之前铺好路"的选择。当时的我选了前者，但如果重来，面对 3 年的项目周期，我应该选后者。

决策二：对 PM 说 3 次"不"——而不是接了 70+ 个模块后发现 15 个是低使用率的

当时发生了什么。

70+ 模块听起来是一个很大的数字，但如果你让我诚实分类：

核心高频模块（日均使用 50+ 人次）：大概 35 个——任务管理、数据校验、投诉处理、权限配置
中频模块（日均使用 5-20 人次）：大概 20 个——报表导出、培训课程、规则配置
低频模块（周均使用不到 5 次）：大概 15 个——某些特定数据源的版权对比、某些特定算法的参数配置、某些只有一个人用的管理面板

最后那 15 个，开发时间加起来大约占总工作量的 15-20%，但使用率不到 1%。有些模块上线后一个月只有 3 次点击。

我当时的心态是"这是内部系统，PM 提了需求我就做"——没有做需求优先级谈判，没有推动 PM 去思考"这个需求能不能用已有模块的通用能力解决而不是做一个新模块"。

如果重来。

我会对三类需求说"不"：

第一类——使用频率极低但开发成本不低的需求。比如有一个"自定义对比规则编辑器"，PM 想做拖拽式的规则编排界面——一个月开发量，三个用户用。我应该提议"先用表单配置替代，收集 3 个月使用数据，如果用量证明需要可视化编排再做"。用数据做决策，不是凭 PM 一句话。

第二类——和已有模块功能重叠的需求。比如"投诉追踪"和"反馈管理"，本质上都是工单流转——应该抽成一个通用工单引擎配不同的业务模板，而不是做两个独立模块。这个是架构判断，我应该更早喊停。

第三类——为了"完整性"而做的需求。比如系统管理模块里的一些配置页面——PM 觉得"一个成熟系统应该有"，但实际没人改配置。这类"完整性需求"耗时不低，收益近乎零。

差异在哪。

三个"不"字大概能省掉 15-20% 的开发量——对应 2-3 个月的工时。这些省出来的时间可以用来做真正提升质量的事情——写测试、优化性能、完善文档。而且说"不"也是在前端和 PM 之间建立一种"我们不只是执行者"的工作关系——后来的 GenerativeUI 项目我能独立做，部分原因就是学会了对不合理的 scope 说不。

决策三：从第一周就引入 E2E 冒烟测试——而不是三年后只有单元测试

当时发生了什么。

Woodpecker 的测试策略是：Jest 单元测试 + @testing-library 组件测试。但这两种测试覆盖不了"用户登录 → 打开任务列表 → 筛选 → 点进详情 → 提交表单"这种完整的业务流程。

结果是什么？每次发版前要靠人工回归：发版前一天下午，我自己或者一个同事，花 1-2 小时把最核心的 5 条业务流程手动走一遍。如果发现 bug，紧急修，再走一遍。周五下午发版是最紧张的——谁也不想带着 bug 过周末，但手动回归没法快。

636 个提交、223 个 PR 的项目，没有一条自动化的端到端测试，这是不正常的。

如果重来。

第一周就搭好 Playwright + 一条冒烟测试：

```typescript
test('核心流程：登录 → 任务列表 → 任务详情', async ({ page }) => {
  await page.goto('/login');
  await page.fill('[data-testid="username"]', 'test-user');
  await page.fill('[data-testid="password"]', 'test-pass');
  await page.click('[data-testid="login-btn"]');

  await expect(page).toHaveURL('/tasks');
  await page.click('[data-testid="task-row-1"]');
  await expect(page).toHaveURL(/\/tasks\/\d+/);
  await expect(page.locator('[data-testid="task-detail"]')).toBeVisible();
});
```

一条冒烟测试跑完只要 20 秒。从第一条开始，每加一个核心模块就加一条 E2E 覆盖它的关键路径。一年后大概有 30-40 条核心路径测试，10 分钟内跑完——发版前不用人工回归，CI 跑完绿灯就敢发。

配套一件事：所有交互元素加 data-testid。这不是随便加——是在模块模板里就约定好的：按钮用 `data-testid="btn-{action}"`，输入框用 `data-testid="input-{field}"`，表格行用 `data-testid="row-{id}"`。E2E 测试里不依赖 CSS class 和文本内容——用稳定的 testid 定位。这样重构样式、改文案不会炸 E2E。

差异在哪。

最大的差异不是技术上的——是信心。有自动化回归的发版是"跑完了，绿了，发"，没自动化回归的发版是"我好像没发现 bug，发吧"。这两个心态完全不同。而且 E2E 测试是和 PM 沟通需求的最强工具——PM 问"这个功能稳不稳"，你说"这里有 12 条通过的自动化测试"，比"我手动走过一遍了"有说服力得多。

总结

三个决策，三个维度：

决策一（工程规范）——先铺路再跑，而不是先跑再修路。规范不是"项目稳定了再补"，而是"项目初期最高杠杆的投资"。

决策二（需求管理）——对低价值需求说不。70+ 模块里的 15 个低频模块，开发时间是沉没成本——省下来的时间花在测试、性能、文档上，ROI 远高于做那几个没人用的页面。

决策三（质量体系）——自动化回归从第一天开始。三年后我回头看，最大的后悔不是某个技术选型，而是我接受了"手动回归"作为常态。

如果只能重做一个——我选决策三。因为前面两个可以在过程中补救（规范我确实补了，需求也慢慢学会了谈判），但测试文化不从一开始建立，后面永远有"更紧急的事"排在它前面。

---

# 第四场：workout-script — 工单自动化同步

---

## 第一问：请介绍 workout-script 这个项目

**面试官：** 请介绍一下 workout-script 这个项目——它解决什么业务问题？整体架构是怎样的？你做了哪些技术决策？给你 2-3 分钟。

**候选人：** 我先坦白——workout-script 是我四个项目里体量最小的一个，它不是一个大型系统，而是一个效率工具。但它在设计上有几个我比较满意的工程决策。

它解决什么业务问题

万得质检部门日常工作中有一个高频重复操作：在内部工单系统和外部数据供应商平台之间同步工单状态。

具体场景是这样的——质检员在 Woodpecker 里提交了一个"数据纠错"工单，这个工单需要同步到外部数据供应商的系统（比如某个财经数据源的反馈平台）去追踪处理。供应商处理后，状态变更了（比如"已修复"），但供应商平台不会主动通知我们——需要质检员手动登录供应商平台查看状态，再回到 Woodpecker 更新工单。

每天几十个工单、分布在多个供应商平台，每个质检员每天要花 30-40 分钟做这种纯机械的"切平台→查状态→复制粘贴→更新"操作。

workout-script 做的事情：用 Tampermonkey 脚本跑在浏览器里，自动执行这套同步流程——定时从供应商页面抓取工单状态，自动回写到 Woodpecker 的 API。

为什么选 Tampermonkey 而不是后端服务

这是第一个关键决策，也是最有判断价值的一个。

直接原因很无奈——供应商平台没有开放 API。工单状态只显示在供应商的 Web 页面上，只能通过浏览器去抓。如果写后端服务，我需要做登录态维护、验证码处理、反爬对抗——对于一个小工具来说太重了。

Tampermonkey 的思路是：脚本跑在质检员自己的浏览器里，用他们已经登录的 session，不需要处理登录态。质检员只要正常使用浏览器，脚本在后台定时跑。

```javascript
// 核心思路——不是去调用一个不存在的 API
// 而是：用户已登录 → 脚本用当前页面的 cookie → fetch 工单列表
// 然后回写到 Woodpecker 的 API（这个我们有）

async function syncWorkOrders() {
  // 从供应商页面抓取（已登录 session）
  const orders = await fetchSupplierOrders();  // 走当前页面的 cookie

  // 回写到 Woodpecker API
  for (const order of orders) {
    await fetch(`https://woodpecker.internal/api/work-orders/${order.id}`, {
      method: 'PATCH',
      headers: { 'Authorization': `Bearer ${getToken()}` },
      body: JSON.stringify({ status: order.status, note: order.note }),
    });
  }
}
```

这是"打不过就加入"的思路——既然绕不开浏览器，就把浏览器变成运行环境。

但 Tampermonkey 的传统开发体验很痛苦——原生油猴是裸写 JS，没有模块化、没有 TypeScript、没有热更新、调试靠 console.log。

为什么用 Vite + vite-plugin-monkey

传统的油猴开发就是在 Tampermonkey 编辑器里裸写一个 .user.js 文件。几百行之后就没法维护了。

我用 Vite + vite-plugin-monkey 把油猴开发变成了现代前端工程的体验：

TypeScript 类型检查——Tampermonkey 的 GM_* API 有类型定义，传错参数构建阶段就报错
模块化开发——任务队列、CronJob、API 客户端各自是独立文件，不挤在一个 2000 行的 .user.js 里
HMR 开发——改代码后浏览器自动刷新脚本，不需要手动复制粘贴到 Tampermonkey 编辑器
构建产出标准的 .user.js——Vite 打包成一个自包含的脚本文件，带 Tampermonkey 要求的 `// ==UserScript==` 元数据头

```typescript
// vite.config.ts
import { defineConfig } from 'vite';
import monkey from 'vite-plugin-monkey';

export default defineConfig({
  plugins: [
    monkey({
      entry: 'src/main.ts',
      userscript: {
        name: 'Workout - 工单同步',
        namespace: 'wind/qc',
        match: ['*://supplier-platform.com/*', '*://woodpecker.internal/*'],
        grant: ['GM_getValue', 'GM_setValue', 'GM_xmlhttpRequest'],
      },
    }),
  ],
});
```

这个技术栈选择让脚本从"一次性小工具"变成了"可维护的小项目"——能写测试、能做 CI、能自动化发布。

任务队列 + CronJob 双流程调度

脚本需要做两件事，节奏不同：

CronJob 定时轮询。每 30 分钟跑一次——扫描供应商平台的所有待处理工单，抓取最新状态，回写 Woodpecker。

任务队列即时响应。质检员在 Woodpecker 里手动标记"立即同步"时，不发轮询，而是马上触发一次针对这个工单的同步。

```typescript
// 双流程调度

class Scheduler {
  private cronJobs: CronJob[] = [];
  private taskQueue: Task[] = [];
  private running = false;

  // CronJob：定时全量同步
  addCronJob(interval: number, task: () => Promise<void>) {
    this.cronJobs.push({ interval, task, lastRun: 0 });
  }

  // 任务队列：用户手动触发的即时同步
  async enqueueTask(task: Task) {
    this.taskQueue.push(task);
    await this.drainQueue();  // 立即触发，不等待定时
  }

  // 事件循环：消费队列 + 检查 cron
  async start() {
    this.running = true;
    while (this.running) {
      // 先清空即时任务队列
      await this.drainQueue();

      // 再检查 cron 是否到时间
      const now = Date.now();
      for (const job of this.cronJobs) {
        if (now - job.lastRun >= job.interval) {
          await job.task();
          job.lastRun = now;
        }
      }

      // 30 秒检查一次
      await sleep(30000);
    }
  }

  private async drainQueue() {
    while (this.taskQueue.length > 0) {
      const task = this.taskQueue.shift()!;
      await task.execute();
    }
  }
}
```

为什么不用 setInterval 做定时？因为要保证同一时间只有一个同步任务在跑。setInterval 不关心上次执行完了没有——如果上次同步还没结束（比如供应商平台特别慢），到时间又触发一次，就会并发写 Woodpecker API，可能产生数据的交错更新。

事件循环 `while (running) + drainQueue` 串行执行，天然保证不并发——一次只跑一个任务。

文件锁防并发 + 增量部署

文件锁防并发——这个问题来自"多个标签页都打开了供应商平台"的场景。质检员可能同时开了 3 个标签页，每个标签页的 Tampermonkey 脚本都在跑。如果两个标签页同时触发同步，就会对同一个工单发两次 PATCH 请求——第二次可能覆盖掉中间的状态变更。

解决方案是用 Tampermonkey 的 GM_setValue / GM_getValue 做跨标签页的"文件锁"：

```javascript
async function acquireLock(lockName: string, ttl: number): Promise<boolean> {
  const now = Date.now();
  const existing = await GM.getValue(lockName, 0);

  if (existing && now - existing < ttl) {
    return false;  // 锁还在有效期，获取失败
  }

  await GM.setValue(lockName, now);
  return true;
}

// 同步前
if (!await acquireLock('sync_lock', 60000)) {
  console.log('另一个标签页正在同步，跳过');
  return;
}

// 同步完成后释放
await GM.setValue('sync_lock', 0);
```

GM_setValue 是 Tampermonkey 提供的跨标签页共享存储——所有标签页的同一个脚本共享同一份数据。用它实现文件锁是取巧，但在这个场景下够用。

增量部署——这个和用户体验相关。Tampermonkey 脚本的更新靠的是 @updateURL 指向一个 .user.js 文件。每次更新改全量文件，质检员浏览器里的 Tampermonkey 定期检查更新 → 下载全量 → 安装。

但如果有 80 个质检员同时拉更新，CI 构建服务器瞬间被 80 个请求打。我做了两层优化：

一是构建产出拆成"核心脚本"和"供应商适配器"，只有改动的部分才触发更新版本号——没改动的供应商适配器版本号不变，Tampermonkey 不下载。

二是 @updateURL 指向 Gitea 的 raw 文件，Gitea 本身有 CDN 和缓存——直接流量不落在构建服务器上。

CI/CD 全链路

```
开发者 push 代码
  → Gitea CI 触发
  → npm install + npm build (Vite + vite-plugin-monkey)
  → 产出 workout-script.user.js
  → 推送到 Gitea Release
  → @updateURL 指向 Release 的 raw 文件
  → 所有用户的 Tampermonkey 自动检测更新 → 安装
```

不需要手动部署、不需要通知用户更新——代码合入主干后，质检员下次打开浏览器，Tampermonkey 自动拉新版本。

坦白——这个项目的局限

一是测试覆盖为零。没写单元测试，更没写集成测试。全部靠手动在浏览器里跑几遍验证。对于一个"跑在浏览器里、跨标签页并发、和外部供应商页面耦合"的工具，自动化测试确实不容易做——DOM 抓取的依赖是外部页面的 HTML 结构，供应商改一下 CSS class 测试就炸了。但至少核心逻辑——任务队列、CronJob 调度、文件锁——这些是纯逻辑，应该测的。

二是脆弱性。脚本依赖供应商页面的 DOM 结构。供应商改版→ 脚本失效。虽然文件锁和版本管理机制是好的，但"页面解析"这个环节本质上是脆弱的——没有任何 SLA，只能靠定时跑着发现挂了就修。这是 Tampermonkey 方案的先天缺陷，也是我前面说"打不过就加入"的代价。

三是没有监控。脚本在质检员浏览器里跑，如果失败了——比如供应商页面改了结构、API 调不通——只有质检员自己看到报错。没有一个中心化的错误收集。如果我当时多走一步，可以加一个简单的 Sentry 或自己搭的日志上报——把异常 send 到内部日志服务，我能主动发现问题，而不是等质检员来反馈。

---

## 第二问：文件锁的 check-then-act 竞态

**面试官：** 你用 GM_setValue/GM_getValue 做跨标签页文件锁——取 Lock + 写时间戳，TTL 60 秒。但 GM_setValue 是异步的——你写锁之前，另一个标签页可能也读到了"锁空闲"，两个标签页同时跑到 `await GM.setValue(lockName, now)`——这就是经典的 check-then-act 竞态。上面的实现里，`acquireLock` 是"先读后写"，不是原子的。在你的实际场景里，"偶尔两个标签页同时同步"是可接受的吗？还是你有一个我没看到的机制在防止这个？

**候选人：** 实际的并发控制不是文件锁，是"激活标签页选举"。

这个脚本的运行环境有一个关键约束——脚本只在万得首页上注册（Tampermonkey 的 @match 只匹配首页 URL）。质检员可能同时打开多个万得首页标签页，但只有当前用户正在看的那个标签页应该执行同步逻辑，其他标签页暂停。

这样做的原因很直接：

多个标签页同时跑同步 → 浪费带宽、重复请求
用户看不到的后台标签页没必要跑
避免了所有"谁拿到锁"的竞态问题——因为根本不需要锁

具体实现：Page Visibility API + BroadcastChannel

第一步：标签页激活检测。用 document.visibilitychange 事件监听当前标签页是否被激活：

```javascript
// 当前标签页是否在运行同步逻辑
let isRunning = false;

document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'visible') {
    // 当前标签页被激活 → 广播"我上线了"，开始运行
    broadcast('tab-activated');
    startSync();
  } else {
    // 当前标签页被切到后台 → 暂停同步
    pauseSync();
  }
});
```

第二步：跨标签页广播。用 BroadcastChannel API——专门用于同源标签页之间的消息通信，比 GM_setValue 轮询更实时、语义更清晰：

```javascript
const channel = new BroadcastChannel('workout-sync');

// 监听其他标签页的消息
channel.addEventListener('message', (event) => {
  if (event.data.type === 'tab-activated') {
    // 有另一个标签页被激活了 → 我暂停
    pauseSync();
  }
});

// 广播自己激活了
function broadcast(type: string) {
  channel.postMessage({ type, timestamp: Date.now() });
}
```

第三步：Scheduler 配合暂停/恢复。事件循环里加一个"是否允许运行"的检查：

```javascript
class Scheduler {
  private paused = false;

  pause() {
    this.paused = true;
    // 如果有正在跑的同步任务，等它完成（不中断）
  }

  resume() {
    this.paused = false;
  }

  async start() {
    while (true) {
      if (!this.paused) {
        await this.drainQueue();
        await this.checkCronJobs();
      }
      await sleep(30000);  // 暂停时也在等，但不做任何事
    }
  }
}
```

完整的工作流

```
用户打开万得首页（Tab A）
  → visibilityState = "visible"
  → Tab A 开始跑 Scheduler，每 30 分钟同步一次

用户又打开一个万得首页（Tab B）
  → visibilityState = "visible"（新建标签页在前台）
  → Tab B 广播 "tab-activated"
  → Tab A 收到消息 → pause()
  → Tab B 开始跑 Scheduler

用户切回 Tab A
  → Tab A visibilityState → "visible"
  → Tab A 广播 "tab-activated"
  → Tab B 收到消息 → pause()
  → Tab A resume()

用户关闭 Tab A
  → Tab A 的 beforeunload 或 pagehide 触发
  → 不广播，因为没有另一个激活的标签页了
  → 下一个被激活的 Tab B 会自己成为新的 runner
```

关于"最后一个标签页关闭，谁来跑"这个问题：每个标签页在暂停状态下仍然监听 visibilitychange。当用户关掉运行中的标签页、切回暂停的标签页时——没有"上一个 runner 下线"的广播，但暂停的标签页检测到自己变成 visible 了，直接 resume。不需要显式的"交接"。

和文件锁方案的对比

我之前回答里的文件锁方案有两个问题：一是 check-then-act 竞态漏洞，二是把问题复杂化了。实际的"激活标签页选举"方案更简洁：

| 维度 | 文件锁方案 | 激活页选举方案 |
|------|-----------|---------------|
| 竞态窗口 | 有（check-then-act） | 基本没有（visibilitychange 事件驱动） |
| 实现复杂度 | 需要 TTL、过期处理、token 比对 | BroadcastChannel 几行代码 |
| 语义清晰度 | "谁抢到锁谁跑" | "用户正在看的那个跑" |
| 额外收益 | 无 | 后台标签页不跑 → 省 CPU、省请求 |

唯一的边界情况：两个标签页同时初始化（比如浏览器恢复上次打开的标签页），都检测到自己 visible，都广播 tab-activated，都认为自己应该跑。处理方式是——收到 tab-activated 消息时检查时间戳，如果自己的启动时间更晚就 pause：

```javascript
const myStartTime = Date.now();

channel.addEventListener('message', (event) => {
  if (event.data.type === 'tab-activated') {
    // 如果对方的激活时间比我晚，我让给它
    if (event.data.timestamp > myStartTime) {
      pauseSync();
    }
  }
});
```

这个处理不完美——两个标签页的启动时间完全相同（毫秒级）在理论上是可能的——但在实际中概率忽略不计。即使碰上了，两倍 API 调用的浪费也可接受，因为最终还是幂等的。

---

## 第三问：任务失败处理与无限循环

**面试官：** 回到你的 Scheduler 实现。你说事件循环串行执行保证不并发——但串行执行有一个更棘手的问题：失败阻断。你的 drainQueue 如果一个任务在执行中抛了异常——比如供应商平台突然改版、DOM 解析全炸、或者 Woodpecker API 临时挂了——这个异常会怎样？drainQueue 是继续处理下一个任务，还是整个事件循环停在那里？如果是后者，意味着一个任务失败，后续所有任务包括 CronJob 都停止——直到下次浏览器刷新。你是怎么处理的？

**候选人：** 好问题。让我直接说——如果不处理，一个任务抛异常，整个事件循环就死了。这是一个必须处理的场景。

我的处理是三层：隔离失败、退避重试、兜底恢复。

第一层：每个任务包 try-catch，失败不阻断

这是最关键的一行代码。drainQueue 里不是裸调 task.execute()，而是包了 try-catch：

```javascript
private async drainQueue() {
  while (this.taskQueue.length > 0) {
    const task = this.taskQueue.shift()!;

    try {
      await task.execute();
    } catch (error) {
      // 核心：失败不阻断，记录错误，继续下一个
      this.handleTaskError(task, error);
    }
  }
}
```

CronJob 同理：

```javascript
async start() {
  while (true) {
    if (!this.paused) {
      // 先清空即时任务队列——单个失败不影响其他
      await this.drainQueue();

      // CronJob —— 每个独立 try-catch
      const now = Date.now();
      for (const job of this.cronJobs) {
        if (now - job.lastRun >= job.interval) {
          try {
            await job.task();
            job.lastRun = now;
          } catch (error) {
            this.handleCronError(job, error);
            // 关键：不更新 lastRun
            // 下次循环会重试（不会死等 30 分钟）
          }
        }
      }
    }
    await sleep(30000);
  }
}
```

两个关键决策在这里：

一是 catch 之后继续循环——不 break，不 return，不 throw。队列里后续任务正常执行，不受前一个失败的影响。

二是 CronJob 失败后不更新 lastRun。这意味着下次事件循环检查时（30 秒后），这个 job 的时间条件已经满足，会立即重试——不需要等下一个完整周期。如果问题只是短暂的（比如网络抖动），30 秒内就自动恢复了。

第二层：退避重试——但有限次

上面 CronJob 失败后 30 秒重试有个隐患：如果供应商平台真的改版了、DOM 解析永久失败，30 秒一次的重试会无限循环——虽然不阻断，但浪费请求。

所以加了退避和上限：

```javascript
private jobFailures = new Map<string, { count: number; lastError: Error }>();

private handleCronError(job: CronJob, error: Error) {
  const key = job.name;
  const record = this.jobFailures.get(key) || { count: 0, lastError: error };
  record.count++;
  record.lastError = error;
  this.jobFailures.set(key, record);

  // 前 3 次：快速重试（30 秒后）
  // 第 4-6 次：退避（2 分钟、5 分钟、10 分钟）
  // 第 7 次以上：停止重试，通知用户
  if (record.count <= 3) {
    // 不更新 lastRun → 30 秒后自动重试
    console.warn(`[${key}] 第 ${record.count} 次失败，30s 后重试`, error.message);
  } else if (record.count <= 6) {
    // 退避：手动设置 lastRun 到未来，延长重试间隔
    const delays = [120_000, 300_000, 600_000];  // 2min, 5min, 10min
    job.lastRun = Date.now() + delays[record.count - 4];
    console.warn(`[${key}] 退避重试，下次: ${new Date(job.lastRun).toLocaleTimeString()}`);
  } else {
    // 放弃自动重试，通知用户
    this.showNotification(
      `[${key}] 连续 ${record.count} 次同步失败，已停止自动重试。` +
      `错误: ${error.message.slice(0, 100)}。请检查供应商页面是否改版。`
    );
    job.lastRun = Date.now();  // 标记为已处理，不再重试
  }
}
```

退避策略是递进的——前 3 次假设是临时故障（网络抖动、API 短暂不可用），给快速重试的机会。第 4 次开始假设可能是结构性问题（页面改版），退避到更长间隔避免无谓消耗。第 7 次之后认定是永久失败，停止重试并通知用户介入。

第三层——最关键的：失败后状态恢复，防止数据丢失

前面两层解决的是"不阻断"和"不无限重试"。但还有一个更隐蔽的问题：任务执行到一半挂了，中间状态怎么处理？

比如同步一个工单：

从供应商页面抓到状态 ✓
回写 Woodpecker API 时挂了 ✗

如果直接丢 error，这个工单的"未同步"信息就丢了。等自动恢复后，脚本不知道哪条工单没同步成功，因为任务对象的引用已经随 error 丢失了。

处理方式——把失败的任务推到一个重试队列，带有限次重试：

```javascript
// 失败的任务不丢弃，推入重试队列
private retryQueue: RetryTask[] = [];

private handleTaskError(task: Task, error: Error) {
  if (task.retryCount < 3) {
    // 可重试的错误（网络超时、API 临时不可用）
    // 推回队列末尾，下次循环重试
    this.retryQueue.push({
      task,
      error,
      retryCount: task.retryCount + 1,
      nextRetryAt: Date.now() + 60_000,  // 1 分钟后重试
    });
  } else {
    // 不可恢复的错误（比如工单 ID 无效）
    // 放弃，但记录到日志
    console.error(`[${task.id}] 重试 3 次后仍失败，已放弃`, {
      task: task.serialize(),
      lastError: error.message,
    });
  }
}

// 事件循环中同时消费主队列和重试队列
private async drainQueue() {
  // 先处理重试队列中到时间的任务
  const now = Date.now();
  const ready = this.retryQueue.filter(r => r.nextRetryAt <= now);
  for (const retry of ready) {
    this.taskQueue.push(retry.task);
  }

  // 再处理主队列
  while (this.taskQueue.length > 0) {
    const task = this.taskQueue.shift()!;
    try {
      await task.execute();
    } catch (error) {
      this.handleTaskError(task, error);
    }
  }
}
```

坦白——这个重试队列是事后反思，不是实际实现的代码

你第一次问我"异常怎么处理"时，我的面试准备手册里没有准备好这个答案。上面三段代码里，第一层（try-catch 不阻断）是实际有的——因为如果连这个都没有，脚本根本活不过一个月，供应商平台三天两头不稳定。

第二层（退避重试）和第三层（失败任务重试队列）是我现在反思后认为应该有的——实际实现里 CrobJob 失败后可能只是打了一个 console.error，退避逻辑比较粗糙，没有重试队列把失败任务显式管理起来。

如果让我诚实地按实际实现回答，应该是：

drainQueue 里每个任务包了 try-catch，失败不阻断后续任务。CronJob 同理——单个 job 失败后只记错误日志，等下一个周期自动重试。但退避策略比较简单（固定重试而不是递增退避），失败任务的状态没有显式的重试队列管理——靠的是 CronJob 下次轮询时自然重试。

如果你要追问我"那固定重试有什么问题"，答案是：没有退避意味着供应商平台故障期间，脚本会按固定间隔持续发无效请求——增加对方服务器压力，也浪费本地资源。递增退避是更好的工程实践。

---

## 第四问：Tampermonkey 方案的退出时机

**面试官：** 你开头说选 Tampermonkey 是"打不过就加入"——供应商没有 API，只能走浏览器。现在假设供应商终于提供了 REST API。你还会继续用 Tampermonkey 方案吗？还是你会把同步逻辑迁移到后端服务？这个问题测试的不是"技术好不好"，而是你能不能判断一个技术方案的退出时机——什么时候"打不过就加入"应该变成"打得过了就独立"。

**候选人：** 好问题。答案是——会迁移，但不是立刻，也不是全部。让我拆开说。

如果供应商给了 REST API，Tampermonkey 方案就失去了存在的理由

Tampermonkey 当初被选中的唯一原因就是"供应商没有 API，只能从浏览器页面抓取"。这个约束解除了，方案的基础就动摇了。

供应商 API 带来三个根本变化：

一是数据获取从"脆弱的 DOM 解析"变成"稳定的结构化数据"。DOM 解析最致命的不是技术实现，而是它没有任何契约保证——供应商改一个 CSS class 名、调一下 HTML 结构，脚本就炸。REST API 有文档、有版本、有 schema——即使供应商升级 API，通常有 deprecation notice 和迁移期，不是突然死亡。

二是执行环境从"质检员浏览器"变成"可控的后端服务器"。浏览器里跑定时任务的问题我不用赘述——标签页关了就停了、电脑休眠就停了、质检员请假三天他的浏览器不在线那三天就没同步。后端服务不存在这些问题。

三是可观测性从"console.error + 用户反馈"变成"日志 + 告警 + 监控"。我之前回答里说"没有中心化错误收集"——后端服务天然有日志系统，同步失败了运维能先于用户知道。

这三点加起来，结论很明确：API 有了，就应该迁到后端。

但我不会立刻切——先验证 API 的稳定性

供应商说"我们提供了 REST API"和"这个 API 稳定可用"是两回事。经历过太多"刚上线的 API 三天两头改"的情况。

我的做法是并行跑一段时间——不改 Tampermonkey，而是在后端加一条新的同步路径，两条路同时跑，但不重复写 Woodpecker。

具体来说：

后端新服务：
  → 调供应商 REST API 获取工单状态
  → 调 Woodpecker API 更新工单
  → 但带上标记: X-Sync-Source: backend-v2
  → 结果写日志，不覆盖 Tampermonkey 的写入（先观察）

Tampermonkey 原有路径：
  → 继续从 DOM 抓取
  → 继续回写 Woodpecker
  → 这是"生产路径"，质检员依赖它

跑两周，对比两个数据源的结果——API 返回的状态和 DOM 抓取的状态是不是一致的？API 的可用性是多少个 9？有没有随机掉数据的情况？等数据告诉我 API 确实可靠了，再把 Tampermonkey 路径下线。

这不是技术保守——是"唯一的生产路径不能一刀切"。质检员每天依赖这个同步，切出问题会影响几十个人的工作流。

迁移到后端时，架构上做什么改变

不是简单地把 Tampermonkey 脚本改写成 Python 脚本。后端服务有新的设计空间：

多供应商适配器模式。Tampermonkey 时代，每加一个供应商平台就要写一个新的 .user.js 脚本。后端服务可以抽象出统一的适配器接口：

```python
class SupplierAdapter(ABC):
    @abstractmethod
    async def fetch_orders(self, since: datetime) -> list[WorkOrder]: ...
    @abstractmethod
    async def get_order_detail(self, order_id: str) -> WorkOrder: ...

class SupplierAAdapter(SupplierAdapter):
    # 调供应商 A 的 REST API

class SupplierBAdapter(SupplierAdapter):
    # 调供应商 B 的 REST API
    # 如果 B 还没有 API，这个 adapter 内部仍然用 DOM 抓取作为 fallback
    # ——关键是调用方不关心，adapter 封装了"有没有 API"的差异
```

这样 Woodpecker 的工单同步服务不感知每个供应商的技术能力——它只依赖 SupplierAdapter 接口。一个供应商从"没有 API"升级到"有 API"，改的是一个 adapter 的实现，不是同步逻辑本身。

任务持久化。Tampermonkey 的 task queue 在内存里，浏览器一关就没了。后端服务可以把待同步的工单写在 Postgres 或 Redis 里——挂了重启能从断点继续，不会丢任务。这对可靠性是质的提升。

审计追踪。每次同步——谁触发的、什么时间、哪个供应商、哪些工单、成功几条失败几条——全量记在数据库里。这个审计日志对于质检管理本身就有业务价值（可以回答"这个工单最后同步成功是什么时候"），Tampermonkey 做不到。

但有一件事 Tampermonkey 能做、后端做不到——需要用户交互的场景

供应商 API 不一定覆盖所有场景。比如有些供应商的工单审核需要手动输入验证码，或者需要点一个"确认"按钮才能提交——这些是交互操作，后端服务做不了。

这种情况下，我会保留 Tampermonkey 脚本，但缩小它的职责范围——只做"需要用户交互"的那一小部分操作。批量查询、状态同步这些不需要交互的全移到后端。Tampermonkey 从"同步引擎"降级为"交互助手"。

这就是"打不过就加入"变成"打得过的独立，打不过的继续加入"——不是一刀切的迁移，而是按能力边界做职责拆分。

总结

| 阶段 | Tampermonkey 时代 | 过渡期 | API 时代 |
|------|-------------------|--------|----------|
| 数据获取 | DOM 解析 | 并行对比验证 | REST API 调用 |
| 运行环境 | 质检员浏览器 | 两端共存 | 后端服务 |
| 可靠性 | 依赖浏览器在线 | Tampermonkey 仍是生产路径 | 服务端 7×24 |
| 可观测性 | console + 用户反馈 | 逐渐切到后端日志 | 日志 + 告警 |
| 用户交互 | 全量 | 保留交互部分 | 保留 Tampermonkey 做交互 |

Tampermonkey 是一个好方案，但它的好是有前提的——"供应商没有 API"。前提变了，方案就该变。但"变"不是下个命令就切，是并行验证、渐进迁移、保留交互——每一步都有数据支撑，不是凭感觉做架构决策。

---

## 第五问：四个项目背后的一致价值观

**面试官：** 四个项目都问完了。GenerativeUI 是独立开发、Wind.QC.AI.Service 是后端安全、Woodpecker 是大型前端架构、workout-script 是小工具自动化。看起来范围很广，但四个项目背后有没有一条一致的"技术价值观"在驱动你的决策？如果有——用一句话概括它，然后用每个项目的一个具体决策来证明这个价值观是一致的。

**候选人：** 有。一句话概括：

"不把正确性寄托在人的自觉上——用协议、约定和自动化把规则烧进系统里。"

展开说就是：我始终默认"人会犯错、会忘记、会偷懒"，所以架构的职责不是写文档提醒人遵守规则，而是让系统本身成为规则的执行者。人不需要记住规则——违反规则的事在系统里根本做不了。

用四个项目各一个决策来证明这不是事后总结，而是一以贯之。

Woodpecker——require.context 自动注册，而不是"请记得在三个文件里加配置"。

70+ 模块，4 个前端并行开发。如果靠人记住"新模块要在路由文件、Store 文件、菜单文件三个地方注册"，一定会有人忘记——忘了路由，模块打不开；忘了 Store，数据不更新；忘了菜单，用户找不到入口。

我的做法是不给"忘记"的机会。在约定目录下创建文件 = 自动注册。不需要改任何已有文件。不是"请遵守规范"，而是"规范就是系统行为"。结果就是 merge conflict 归零、新人 15 分钟接入——不是因为人变仔细了，是因为犯错的空间被系统消灭了。

Wind.QC.AI.Service——@access_api 装饰器声明权限，而不是"在函数里记得调 check_permission"。

如果权限检查靠开发者在每个路由函数开头写一行 `check_permission(user, "qc:admin")`，一定会有两个问题：一是有人忘记写，接口裸奔；二是权限关系散落在几十个文件里，安全审计时根本看不清整体图景。

@access_api 装饰器的设计反转了这个关系——不在装饰器里声明 = 默认拒绝。开发者的"偷懒"（不加装饰器）不会导致安全漏洞，反而导致"接口谁也调不了"——这是安全的默认行为。PermissionRegistry 在启动时自动构建，所有权限关系在一处可见。不是"请记得加权限检查"，而是"不加就没有权限"。

GenerativeUI——协议 + 状态机 + 白名单，而不是"Agent 开发者请返回安全的 UI Schema"。

Agent 生成的 UI Schema 是不可信的——Agent 可能被 prompt injection 攻击，LLM 可能产生幻觉输出。如果安全靠 Agent 开发者"自觉返回合法 Schema"，那等于没有安全。

我的做法是三道防火墙：postMessage origin 白名单——不是你声称的来源我就信，我检查；字段白名单——你多传了字段我剔掉，不给你注入的机会；组件白名单——你指定了不在名单里的组件类型我降级为纯文本，不给你执行任意代码的能力。状态机进一步约束——非法状态转换根本走不到。Agent 开发者不需要知道安全规则，因为规则不在人手里，在系统边界上。

workout-script——事件循环 try-catch 隔离，而不是"假设每个任务都能成功"。

供应商平台随时可能改版、网络随时可能抖动、API 随时可能超时。如果假设"任务都会正常完成"，一个失败就能让整个事件循环停下来——所有后续同步阻塞，质检员完全不知情。

我的做法是每个任务独立 try-catch，失败不阻断队列。CronJob 失败后不更新 lastRun，下次循环自动重试。不是"请开发者记得处理异常"，而是异常发生时系统的默认行为就是隔离 + 恢复。开发者不需要在每个任务里写防御代码——Scheduler 替你做了。

为什么是这个价值观

追根溯源，这个价值观来自 Woodpecker 的教训。项目早期没有自动注册机制时，我自己就忘过两次——一个模块加了路由忘了加菜单配置，模块上线三天没人用，因为入口不可见。从那时起我就确定了一个原则：

如果我连自己都不信任——我当然更不能信任别人、不能信任未来的维护者、不能信任凌晨三点改紧急 bug 时的自己。

所以不是"写文档、做培训、靠 code review 发现"，而是"错的事情在系统里做不了"。

四个项目，不同语言、不同场景、不同技术栈，但每次面对同一个岔路口——左边是"靠人遵守规则"，右边是"让系统执行规则"——我选右边。

---

> 📁 本记录为四场模式 A 面试的完整问答内容，不含评分和总结。
>
> 相关文件：
> - [面试信息.md](面试信息.md) — 简历与项目信息
> - [面试模拟提示词.md](面试模拟提示词.md) — 面试模拟使用方法
