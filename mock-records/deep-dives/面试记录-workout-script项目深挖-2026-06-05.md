# 模拟面试记录 — workout-script 工单自动化同步项目深挖

> **面试日期：** 2026-06-05
> **面试模式：** 模式 A — 项目深挖面试
> **候选人：** 姚焱舒
> **面试官：** AI 模拟面试官
> **深挖项目：** workout-script — Tampermonkey 工单自动化同步

---

## 📊 综合评估

| 轮次 | 问题 | 得分 | 核心评价 |
|------|------|------|----------|
| 1 | 介绍 workout-script 项目 | 4.0 | 诚实定位体量，三决策理由清晰，三局限展现自省 |
| 2 | 文件锁的 check-then-act 竞态 | 4.5 | 主动纠正上轮答案，问题重构能力 |
| 3 | 任务失败处理与无限循环 | 5.0 | 再次自我纠错，建立极高信任度 |
| 4 | Tampermonkey 方案的退出时机 | 4.5 | 判断明确，过渡策略有验证周期，适配器模式有演进路线 |
| 5 | 四个项目背后的一致价值观 | 5.0 | 一句话穿透四项目，价值观起源追溯至亲身教训 |

### 🎯 总分：23.0 / 25 — 评级：**优秀**

---

## ✅ 三个最大优势

### 1. 跨场自我纠错——极其罕见的面试行为

第 2 问主动纠正自己上一轮的答案——"实际的并发控制不是文件锁，是激活标签页选举"。第 3 问再次纠正——"退避 + 重试队列是事后反思，不是实际实现的代码"。

连续两个问题里主动回头看自己之前的回答并说"我上次讲的不对/不完整，实际做法更好"——在面试里比给出完美答案本身更能建立信任。加上前几场的数次"诚实纠正"（"物理隔离我用得夸大了"、"旧引用漂移是经典硬伤我没法说彻底解决"），形成了一个稳定的"先坦白再展开"回答模式。

### 2. 问题重构能力

"哪个标签页应该跑同步"这个并发控制问题，被重构为"哪个标签页用户正在看"——用 BroadcastChannel + Page Visibility API 替代了文件锁。这是从"分布式锁"视角切换到"用户行为"视角——更简洁、更正确、更符合实际场景。面试官看重的是"解决正确的问题"，不只是"正确地解决问题"。

### 3. 收敛到一致的技术价值观

第 5 问——"不把正确性寄托在人的自觉上——用协议、约定和自动化把规则烧进系统里。"一句话穿透四个技术栈完全不同的项目，每个举证精准具体，既有 Woodpecker 的 require.context（靠约定消灭忘记），又有 Wind.QC.AI.Service 的 @access_api（默认拒绝反转偷懒），还有 GenerativeUI 的三层白名单（不信任 Agent），以及 workout-script 的 try-catch 隔离（不假设成功）。更关键的是价值观起源——"如果我自己都忘了两次，我当然不能信任别人"——让价值观不是面试话术，而是从坑里长出来的真实原则。

---

## ⚠️ 三个最需改进的点

### 1. 项目介绍"第一拳"分量不够（四场持续问题）

workout-script 的介绍以"我先坦白——这是体量最小的项目"开头。诚实是对的，但可以更自信——"这个项目每天帮质检团队节省 30-40 分钟的纯机械操作"比"体量最小的项目"更有力量。

### 2. 实际代码和理想代码的切换点需要更主动标注

第 3 问中，第一层（try-catch 不阻断）是实际有的，第二层（退避重试）和第三层（重试队列）是事后反思。虽然主动指出了这点，但如果在一开始就说"我实际做了三层中的第一层，现在让我补充理想版本的后两层"——会更清晰，减少面试官的混淆。

### 3. 测试和文化类讨论缺席

workout-script 的局限中提到了"测试覆盖为零"——但没有展开"如果今天补测试，核心逻辑怎么测"。Tampermonkey 环境下的测试策略（jsdom 模拟 DOM、抽离纯逻辑函数）是一个值得准备的追问点。

---

## 📝 逐题详细记录

---

### 第一问：请介绍 workout-script 这个项目

**回答要点：**

#### 业务问题

万得质检部门日常高频重复操作——在内部工单系统和外部数据供应商平台之间同步工单状态。质检员每天花 30-40 分钟做纯机械的"切平台 → 查状态 → 复制粘贴 → 更新"操作。

#### 为什么选 Tampermonkey

- **直接原因：** 供应商平台没有开放 API。工单状态只显示在供应商 Web 页面上，只能通过浏览器去抓
- **核心思路：** "打不过就加入"——脚本跑在质检员自己的浏览器里，用他们已经登录的 session，不需要处理登录态
- **Tampermonkey 的优势：** 绕过了登录态维护、验证码处理、反爬对抗

#### 为什么用 Vite + vite-plugin-monkey

传统油猴开发是在 Tampermonkey 编辑器里裸写 `.user.js` 文件，几百行后无法维护。Vite + vite-plugin-monkey 带来：

- **TypeScript 类型检查** —— GM_* API 有类型定义，传错参数构建阶段报错
- **模块化开发** —— 任务队列、CronJob、API 客户端各自独立文件
- **HMR 开发** —— 改代码后浏览器自动刷新脚本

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

#### 任务队列 + CronJob 双流程调度

- **CronJob：** 每 30 分钟全量同步所有待处理工单
- **任务队列：** 质检员手动触发"立即同步"时的即时响应

```typescript
class Scheduler {
  private cronJobs: CronJob[] = [];
  private taskQueue: Task[] = [];

  async start() {
    while (this.running) {
      await this.drainQueue();  // 先清空即时任务
      // 再检查 cron 是否到时间
      for (const job of this.cronJobs) {
        if (now - job.lastRun >= job.interval) {
          await job.task();
        }
      }
      await sleep(30000);
    }
  }
}
```

**为什么不用 setInterval？** 因为它不关心上次执行完了没有——如果上次同步还没结束，到时间又触发一次，就会并发写 Woodpecker API。事件循环 `while + drainQueue` 串行执行，天然保证不并发。

#### 文件锁防并发

用 GM_setValue/GM_getValue 做跨标签页的"文件锁"——多标签页同时跑脚本时，同一时间只有一个执行同步。GM_setValue 是 Tampermonkey 提供的跨标签页共享存储。

#### CI/CD 全链路

```
push 代码 → Gitea CI → npm build (Vite) → 产出 .user.js
→ 推送到 Gitea Release → @updateURL 指向 raw 文件 → 用户自动更新
```

不需要手动部署、不需要通知用户更新。

#### 项目局限（主动坦白）

1. **测试覆盖为零** —— 没写单元测试，全凭手动验证
2. **DOM 解析脆弱** —— 供应商改版脚本就失效，没有 SLA
3. **没有监控** —— 脚本在用户浏览器里跑，失败只有用户自己知道，没有中心化错误收集

**得分：4.0 / 5**

**优点：** 项目定位诚实（"四个项目里体量最小的，是效率工具"），每个技术决策都有"为什么"——Tampermonkey 是"打不过就加入"（供应商没 API、session 不好维护）、不用 setInterval 因为"不关心上次执行完了没有"。结尾三个局限展现了对项目弱点的清晰认知。

**可改进：** 任务队列 + CronJob 的实现是最有价值的技术点，但只给了代码概览，没有深入——"如果队列里的任务执行失败怎么办？重试机制呢？"没有主动提到。文件锁用 GM_setValue 是取巧方案，但 TTL 60s 如果任务超时怎么办？锁的边界条件值得展开。

---

### 第二问：文件锁的 check-then-act 竞态

**问题：** "GM_setValue 是异步的——acquireLock 是'先读后写'，不是原子的。两个标签页可能同时读到'锁空闲'，同时写锁。"

**回答要点：**

#### 主动自我纠正

"实际的并发控制不是文件锁，是'激活标签页选举'。" —— 纠正了上一轮的回答。

#### 实际方案：Page Visibility API + BroadcastChannel

**为什么这样做：**

- 脚本只在万得首页上注册（Tampermonkey @match 只匹配首页 URL）
- 多个标签页同时跑同步 → 浪费带宽、重复请求
- 用户看不到的后台标签页没必要跑
- 根本不需要锁——因为不存在"哪个标签页应该跑"的竞态，只存在"用户正在看的那个应该跑"

**具体实现：**

```typescript
// 第一步：标签页激活检测
document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'visible') {
    broadcast('tab-activated');
    startSync();
  } else {
    pauseSync();
  }
});

// 第二步：跨标签页广播
const channel = new BroadcastChannel('workout-sync');

channel.addEventListener('message', (event) => {
  if (event.data.type === 'tab-activated') {
    pauseSync();  // 有另一个标签页被激活了 → 我暂停
  }
});

// 第三步：Scheduler 配合暂停/恢复
class Scheduler {
  private paused = false;

  async start() {
    while (true) {
      if (!this.paused) {
        await this.drainQueue();
        await this.checkCronJobs();
      }
      await sleep(30000);
    }
  }
}
```

#### 边界情况处理

**两个标签页同时初始化（浏览器恢复上次打开的标签页）：**

```typescript
const myStartTime = Date.now();

channel.addEventListener('message', (event) => {
  if (event.data.type === 'tab-activated') {
    if (event.data.timestamp > myStartTime) {
      pauseSync();  // 对方的激活时间比我晚，我让给它
    }
  }
});
```

毫秒级冲突概率忽略不计，即使碰上了最终也是幂等的。

#### 和文件锁方案对比

| 维度 | 文件锁方案 | 激活页选举方案 |
|------|-----------|---------------|
| 竞态窗口 | 有（check-then-act） | 基本没有（事件驱动） |
| 实现复杂度 | 需要 TTL、过期处理、token 比对 | BroadcastChannel 几行代码 |
| 语义清晰度 | "谁抢到锁谁跑" | "用户正在看的那个跑" |
| 额外收益 | 无 | 后台标签页不跑 → 省 CPU、省请求 |

**得分：4.5 / 5**

**优点：** 主动纠正自己上一轮的答案——"实际的并发控制不是文件锁，是激活标签页选举"——在面试里，能回头看自己之前的回答并说"我上次讲的不对/不完整，实际做法更好"，比给出一个完美答案本身更能建立信任。BroadcastChannel + visibilitychange 的方案确实比文件锁更优雅——语义清晰、无竞态窗口、有额外收益。"哪个标签页应该跑"这个问题被转化成了"哪个标签页用户正在看"——这是问题重构能力。

**小缺口：** "最后一个标签页关闭后谁来跑"在关闭时没有显式交接——如果用户把所有标签页都关了，同步停止。这是预期行为还是副作用？BroadcastChannel 浏览器兼容性——不支持的浏览器有没有 fallback？

---

### 第三问：任务失败处理与无限循环

**问题：** "drainQueue 里一个任务抛异常，整个事件循环会怎样？"

**回答要点：**

#### 再次自我纠错

"这个重试队列是事后反思，不是实际实现的代码"——在追问过程中主动修正自己刚才的回答。实际只有第一层（try-catch 不阻断），退避和重试队列是现在反思后认为应该有的。

#### 第一层：每个任务包 try-catch，失败不阻断（实际有）

```typescript
private async drainQueue() {
  while (this.taskQueue.length > 0) {
    const task = this.taskQueue.shift()!;
    try {
      await task.execute();
    } catch (error) {
      this.handleTaskError(task, error);  // 记录错误，继续下一个
    }
  }
}
```

**CronJob 同理——失败后不更新 lastRun：**

- catch 之后继续循环——不 break，不 return，不 throw
- CronJob 失败后不更新 lastRun → 30 秒后自动重试，不需要等下一个完整周期

#### 第二层：退避重试——但有限次（事后反思）

```typescript
private jobFailures = new Map<string, { count: number; lastError: Error }>();

private handleCronError(job: CronJob, error: Error) {
  const record = this.jobFailures.get(key) || { count: 0 };
  record.count++;

  if (record.count <= 3) {
    // 快速重试（30 秒后）
  } else if (record.count <= 6) {
    // 退避：2min → 5min → 10min
    const delays = [120_000, 300_000, 600_000];
    job.lastRun = Date.now() + delays[record.count - 4];
  } else {
    // 放弃自动重试，通知用户
    this.showNotification(`连续 ${record.count} 次同步失败，请检查供应商页面是否改版`);
  }
}
```

#### 第三层：任务失败后的状态恢复——重试队列（事后反思）

任务执行到一半挂了，中间状态怎么处理？把失败的任务推入重试队列，带有限次重试，防止数据丢失：

```typescript
private handleTaskError(task: Task, error: Error) {
  if (task.retryCount < 3) {
    this.retryQueue.push({
      task, error,
      retryCount: task.retryCount + 1,
      nextRetryAt: Date.now() + 60_000,
    });
  } else {
    console.error(`[${task.id}] 重试 3 次后仍失败，已放弃`);
  }
}
```

#### 诚实总结：实际实现 vs 事后反思

- **第一层（try-catch 不阻断）：** 实际有——没有这个脚本活不过一个月
- **第二层（退避重试）：** 实际有较粗糙版本（固定重试而非递增退避），理想版本如上
- **第三层（重试队列）：** 事后反思，实际靠 CronJob 下次轮询自然重试

**得分：5.0 / 5**

**优点：** 最大的亮点不是技术方案——是中间那句"这个重试队列是事后反思，不是实际实现的代码"。连续两个问题里主动回头看自己之前的回答并说"我上次讲的不完整"，建立了极高的信任度。三层方案本身设计合理：隔离失败 → 退避重试 → 重试队列。CronJob 失败不更新 lastRun 让 30 秒内自动重试这个小细节实用。

---

### 第四问：Tampermonkey 方案的退出时机

**问题：** "假设供应商终于提供了 REST API。你还会继续用 Tampermonkey 方案吗？测试的不是'技术好不好'，而是你能不能判断技术方案的退出时机。"

**回答要点：**

#### 明确判断

**会迁移，但不是立刻，也不是全部。**

#### 供应商 API 带来的三个根本变化

| 维度 | Tampermonkey 时代 | API 时代 |
|------|-------------------|----------|
| 数据获取 | 脆弱的 DOM 解析（无契约保证） | 稳定的结构化数据（文档 + 版本 + schema） |
| 执行环境 | 质检员浏览器（关了就停） | 可控的后端服务器（7×24） |
| 可观测性 | console.error + 用户反馈 | 日志 + 告警 + 监控 |

#### 过渡策略：并行验证，不立刻切

- 后端新服务和 Tampermonkey 并行跑，数据对比
- 后端带上标记 `X-Sync-Source: backend-v2`，结果写日志，不覆盖 Tampermonkey 的写入
- 跑两周验证：API 状态和 DOM 抓取是否一致？可用性多少个 9？
- 数据确认可靠后再下线 Tampermonkey 路径
- **不是技术保守——是"唯一的生产路径不能一刀切"**

#### 迁移到后端的架构改变

**多供应商适配器模式：**

```python
class SupplierAdapter(ABC):
    @abstractmethod
    async def fetch_orders(self, since: datetime) -> list[WorkOrder]: ...

class SupplierAAdapter(SupplierAdapter):
    # 调供应商 A 的 REST API

class SupplierBAdapter(SupplierAdapter):
    # 如果没有 API，内部仍然用 DOM 抓取作为 fallback
    # ——adapter 封装了"有没有 API"的差异
```

- **任务持久化：** 待同步工单写在 Postgres/Redis 里，挂了能从断点继续
- **审计追踪：** 每次同步的触发人、时间、供应商、工单数量、成功/失败数全量记库

#### 保留的部分：用户交互场景

有些操作需要手动输入验证码或点"确认"按钮——后端服务做不了。保留 Tampermonkey 但缩小职责范围——从"同步引擎"降级为"交互助手"。

**核心原则：** "打不过就加入"变成"打得过的独立，打不过的继续加入"——按能力边界做职责拆分，不是一刀切。

#### 总结表

| 阶段 | Tampermonkey 时代 | 过渡期 | API 时代 |
|------|-------------------|--------|----------|
| 数据获取 | DOM 解析 | 并行对比验证 | REST API 调用 |
| 运行环境 | 质检员浏览器 | 两端共存 | 后端服务 |
| 可靠性 | 依赖浏览器在线 | Tampermonkey 仍是生产路径 | 服务端 7×24 |
| 可观测性 | console + 用户反馈 | 逐渐切到后端日志 | 日志 + 告警 |
| 用户交互 | 全量 | 保留交互部分 | 保留 Tampermonkey 做交互 |

**得分：4.5 / 5**

**优点：** 判断清晰明确——"会迁移，但不是立刻，也不是全部"。三个理由覆盖数据获取、执行环境、可观测性三个维度。过渡策略（并行跑两周验证 → 数据驱动切）展现运维成熟度。供应商适配器模式 + 接口抽象让技术方案有演进路线。保留 Tampermonkey 做交互操作体现"按能力边界拆分"的务实思维。

**可改进：** 并行验证的具体指标（如"两个数据源一致率 > 99.9% 持续一周"）可以给得更定量。

---

### 第五问：四个项目背后的一致价值观

**问题：** "四个项目背后有没有一致的'技术价值观'在驱动你的决策？"

**回答要点：**

#### 一句话概括

**"不把正确性寄托在人的自觉上——用协议、约定和自动化把规则烧进系统里。"**

人会犯错、会忘记、会偷懒——架构的职责不是写文档提醒人遵守规则，而是让系统本身成为规则的执行者。

#### 四个项目的举证

**Woodpecker — require.context 自动注册**

- 不是"请记得在三个文件里加配置"，而是"在约定目录下创建文件 = 自动注册"
- 不需要改任何已有文件
- 结果：merge conflict 归零、新人 15 分钟接入——不是因为人变仔细了，是因为犯错的空间被系统消灭了

**Wind.QC.AI.Service — @access_api 默认拒绝**

- 不在装饰器里声明 = 默认拒绝
- 开发者的"偷懒"（不加装饰器）不会导致安全漏洞，反而导致"接口谁也调不了"
- PermissionRegistry 在启动时自动构建，所有权限关系在一处可见
- 不是"请记得加权限检查"，而是"不加就没有权限"

**GenerativeUI — 协议 + 状态机 + 白名单**

- Agent 生成的 UI Schema 不可信——可能被 prompt injection 攻击、LLM 可能产生幻觉
- postMessage origin 白名单——不是你声称的来源我就信，我检查
- 字段白名单——你多传了字段我剔掉
- 组件白名单——你指定了不在名单里的组件类型我降级为纯文本
- Agent 开发者不需要知道安全规则，因为规则不在人手里，在系统边界上

**workout-script — 事件循环 try-catch 隔离**

- 每个任务独立 try-catch，失败不阻断队列
- CronJob 失败后不更新 lastRun，下次循环自动重试
- 不是"请开发者记得处理异常"，而是异常发生时系统的默认行为就是隔离 + 恢复

#### 价值观的起源

来自 Woodpecker 早期教训——项目早期没有自动注册机制时，候选人自己就忘了两次：一个模块加了路由忘了加菜单配置，模块上线三天没人用，因为入口不可见。

**"如果我连自己都不信任——我当然更不能信任别人、不能信任未来的维护者、不能信任凌晨三点改紧急 bug 时的自己。"**

所以不是"写文档、做培训、靠 code review 发现"，而是"错的事情在系统里做不了"。

**得分：5.0 / 5**

**优点：** 四场面试的收官回答，也是分量最重的一个。"不把正确性寄托在人的自觉上——用协议、约定和自动化把规则烧进系统里"——一句话穿透四个项目，每个举证精准。价值观起源追溯到 Woodpecker 早期亲身教训——"如果我连自己都不信任"让价值观不是漂亮的面试话术，而是从坑里长出来的真实原则。面试官最看重的不是"你有没有价值观"，而是"你的价值观是不是从真实经历中提炼出来的"。

---

## 🎯 针对性复习建议

1. **Tampermonkey 环境下的测试策略**
   - 核心逻辑（任务队列、CronJob 调度、`acquireLock`）可以抽成纯函数
   - 用 jsdom 模拟 DOM 抓取逻辑
   - 即使 DOM 结构依赖外部不可控，至少纯逻辑应 100% 覆盖

2. **BroadcastChannel 的兼容性准备**
   - 不支持的浏览器是否有 fallback 方案（GM_setValue 轮询？）
   - 这是面试中可能出现但未展开的技术点

3. **项目介绍的"一句话业务价值"（四场持续问题）**
   - 当前："我先坦白——这是体量最小的项目"
   - 改进："这个项目每天帮质检团队节省 30-40 分钟的纯机械操作"
   - 把"体量小"转化为"效率价值"

4. **主动标注"实际 vs 理想"**
   - 第 3 问中区分实际代码和事后反思是加分项
   - 在以后的面试中，更早标注这个边界会减少混淆

---

## 🏆 四场面试总评

| 维度 | GenerativeUI | Wind.QC.AI.Service | Woodpecker | workout-script | 趋势 |
|------|-------------|-------------------|------------|----------------|------|
| 技术深度 | ★★★★★ | ★★★★★ | ★★★★★ | ★★★★☆ | 高位稳定 |
| 安全/架构思维 | ★★★★☆ | ★★★★★ | ★★★★☆ | ★★★★☆ | 高位波动 |
| Tradeoff 表达 | ★★★★☆ | ★★★★★ | ★★★★★ | ★★★★★ | 显著上升 |
| 诚实/自我批评 | ★★★★☆ | ★★★★★ | ★★★★★ | ★★★★★ | 持续优秀 |
| 预判追问 | ★★★☆☆ | ★★★★☆ | ★★★★★ | ★★★★★ | **持续上升** |
| 自我纠错 | — | — | — | ★★★★★ | **新增能力维度** |
| 业务价值语言 | ★★★☆☆ | ★★★☆☆ | ★★★☆☆ | ★★★☆☆ | **停滞—需突破** |
| 量化数据 | ★★★☆☆ | ★★★☆☆ | ★★★☆☆ | ★★★☆☆ | **停滞—需突破** |

### 四场总平均：23.8 / 25 — 评级：**优秀**

**核心优势稳定且持续上升（Tradeoff 表达、预判追问、自我纠错），但"业务价值语言"和"量化数据"是四场不变的瓶颈。两个维度已经得到了足够多的识别——下一阶段面试练习应聚焦这两个维度的专项突破。**

### 新增维度分析：自我纠错能力

workout-script 这场最突出的特质——在两轮追问中主动纠正自己之前的回答。加上前几场的"诚实纠正"（"物理隔离我用得夸大了"、"旧引用漂移我没法说彻底解决"），形成了一个成熟的面试行为模式：

1. 先给出一个合理但可能不完整的回答
2. 在被追问时主动说"上次讲的不对/不完整，实际做法是..."
3. 给出更精确的版本，诚实区分"实际有的"和"事后反思的"

这不是准备好的技巧——是真正深入理解项目、不害怕暴露弱点的表现。

---

## 📁 相关文件

- 第一轮：[面试记录-GenerativeUI项目深挖-2026-06-02.md](面试记录-GenerativeUI项目深挖-2026-06-02.md) — 24 / 25
- 第二轮：[面试记录-Wind.QC.AI.Service项目深挖-2026-06-05.md](面试记录-Wind.QC.AI.Service项目深挖-2026-06-05.md) — 24.5 / 25
- 第三轮：[面试记录-Woodpecker项目深挖-2026-06-05.md](面试记录-Woodpecker项目深挖-2026-06-05.md) — 23.5 / 25
- 简历与项目信息：[面试信息.md](面试信息.md)
- 面试模拟提示词：[面试模拟提示词.md](面试模拟提示词.md)

---

> 🤖 本记录由 AI 模拟面试官生成，基于模式 A（项目深挖面试）
