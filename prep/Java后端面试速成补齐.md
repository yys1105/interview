# Java 后端面试速成补齐

目标：补到 AI 应用全栈面试能应对 Java/Spring 常见追问。定位不是 Java 专家，而是“理解主流后端体系，能和 Java 团队协作，也能把 Python/FastAPI 经验类比过去”。

## 1. 面试定位话术

如果被问 Java 深度：

> 我的主力后端实践是 Python FastAPI，Java 不是我最主要的生产语言。但我理解 Spring Boot、IOC/AOP、线程池、JVM、MySQL、Redis 这些后端通用概念。很多设计思想和 FastAPI 服务是相通的，比如依赖注入、分层、鉴权、缓存、异步任务和日志监控。如果岗位要求 Java，我可以在已有工程经验基础上快速补齐项目内技术栈。

## 2. Spring Boot

### 2.1 是什么

Spring Boot 是基于 Spring 生态的快速应用开发框架，通过自动配置、starter 依赖和内嵌容器简化 Java Web 服务开发。

### 2.2 和 FastAPI 类比

```text
FastAPI router        -> Spring Controller
Pydantic schema       -> DTO / Validation
Depends               -> Spring DI / Bean
middleware            -> Filter / Interceptor / AOP
service layer         -> Service
repository layer      -> Mapper / Repository
```

### 2.3 常见分层

```text
Controller：接收 HTTP 请求，参数校验，返回响应
Service：业务逻辑，事务，权限判断
Repository/Mapper：数据库访问
DTO/VO：请求响应对象
Config：配置类
ExceptionHandler：统一异常处理
```

## 3. IOC 和 AOP

### 3.1 IOC

IOC 是控制反转，对象创建和依赖管理交给 Spring 容器。业务代码不自己 new 依赖，而是通过注入拿到 Bean。

价值：

- 降低耦合。
- 便于替换实现。
- 便于测试。
- 统一生命周期管理。

### 3.2 AOP

AOP 是面向切面编程，把日志、鉴权、事务、监控这类横切逻辑从业务代码里抽出来。

可挂项目：

Wind.QC.AI.Service 的 `@access_api` 装饰器和 Java AOP 思想类似，都是把权限声明和校验从业务逻辑里抽离出来。

## 4. JVM

### 4.1 内存区域

- 堆：对象实例，GC 主要管理区域。
- 栈：线程私有，方法调用栈和局部变量。
- 方法区/元空间：类元数据。
- 程序计数器：线程当前执行位置。
- 本地方法栈：native 方法。

### 4.2 GC

GC 负责回收不再被引用的对象。常见判断方法是可达性分析，从 GC Roots 出发找可达对象，不可达对象可回收。

### 4.3 常见问题

#### Q：内存泄漏怎么排查？

看监控确认堆是否持续上涨；dump heap；用 MAT/VisualVM 分析大对象和引用链；检查缓存、静态集合、线程池、ThreadLocal、监听器是否未释放。

#### Q：频繁 Full GC 怎么办？

先看是内存不足、对象晋升过快、老年代占满还是元空间问题；再分析对象分配和生命周期；可能需要优化代码、缓存、批处理大小、JVM 参数或扩容。

## 5. 线程池

### 5.1 核心参数

- corePoolSize：核心线程数。
- maximumPoolSize：最大线程数。
- keepAliveTime：非核心线程空闲存活时间。
- workQueue：任务队列。
- threadFactory：线程创建。
- rejectedExecutionHandler：拒绝策略。

### 5.2 执行流程

```text
任务提交
  -> 核心线程未满：创建核心线程
  -> 核心线程满：进入队列
  -> 队列满：创建非核心线程
  -> 最大线程满：拒绝策略
```

### 5.3 拒绝策略

- AbortPolicy：抛异常。
- CallerRunsPolicy：调用者线程执行，形成反压。
- DiscardPolicy：直接丢弃。
- DiscardOldestPolicy：丢弃队列最老任务。

线上通常不建议静默丢弃，要记录日志、告警、限流或进入补偿队列。

## 6. 集合

### 6.1 HashMap

HashMap 基于数组 + 链表/红黑树。通过 hash 定位桶，冲突时链表，链表过长且容量满足条件时转红黑树。

### 6.2 ConcurrentHashMap

线程安全的 HashMap。JDK 8 使用 CAS + synchronized 控制桶级别并发，降低锁粒度。

### 6.3 ArrayList vs LinkedList

ArrayList 基于数组，随机访问快，插入删除中间元素需要移动。LinkedList 基于链表，随机访问慢，已定位节点后插入删除快。实际业务多数用 ArrayList。

## 7. MySQL

### 7.1 索引

索引是帮助数据库快速定位数据的数据结构。InnoDB 常用 B+Tree。索引提升读性能，但增加写入成本和存储成本。

### 7.2 联合索引

遵循最左前缀原则。例如 `(a,b,c)` 可以支持 `a`、`a,b`、`a,b,c`，但通常不能直接支持单独 `b`。

### 7.3 事务 ACID

- Atomicity 原子性。
- Consistency 一致性。
- Isolation 隔离性。
- Durability 持久性。

### 7.4 隔离级别

- Read Uncommitted：可能脏读。
- Read Committed：解决脏读。
- Repeatable Read：解决不可重复读，MySQL 默认。
- Serializable：最高隔离，性能最低。

### 7.5 慢 SQL 排查

看慢日志和 explain，关注 type、key、rows、Extra。常见优化：加合适索引、避免函数包裹索引列、避免 `select *`、优化分页、拆分大查询。

## 8. Redis

### 8.1 数据结构

- String：缓存、计数器、分布式锁。
- Hash：对象属性。
- List：队列。
- Set：去重集合。
- ZSet：排行榜、延时队列。

### 8.2 分布式锁

基础命令是 `SET key value NX EX seconds`。释放时要校验 value，避免删掉别人的锁。生产上可以用 Redisson。

### 8.3 缓存问题

和 Python 文档一致：穿透、击穿、雪崩、一致性。

## 9. Spring 事务

### 9.1 `@Transactional`

用于声明事务边界。通常加在 Service 层 public 方法上。

### 9.2 常见失效

- 同类内部方法调用，绕过代理。
- 方法不是 public。
- 异常被 catch 没抛出。
- 默认只回滚 RuntimeException。
- 数据源或事务管理器配置不对。

## 10. Java 和 AI 应用结合

### 10.1 Java 后端在 AI 应用里做什么

- 用户、权限、组织架构。
- 文档管理。
- 任务队列。
- Agent 工具服务。
- 审计日志。
- 计费和限流。
- 和 Python 模型服务交互。

### 10.2 Java + Python 混合架构

```text
前端 React
  -> Java Spring Boot 业务平台
  -> Python FastAPI AI 服务
  -> 向量库 / Redis / MySQL
  -> LLM Provider
```

回答重点：Java 适合承载稳定业务和企业基础设施，Python 适合 AI 工具链和模型生态。两者通过 HTTP/gRPC/消息队列协作。

## 11. 高频问答

### Q：你不是 Java 出身，为什么能做后端？

后端核心不只是语言，而是接口设计、鉴权、缓存、数据一致性、异步任务、日志监控和服务边界。我在 FastAPI 项目里做过这些能力。Java 生态我会按团队规范补齐，但工程思想是相通的。

### Q：Spring AOP 和 Python 装饰器像吗？

思想上像，都是把横切逻辑从业务代码中抽离。区别是 Spring AOP 基于代理和容器，能统一作用于 Bean 方法；Python 装饰器更轻量，直接包装函数。

### Q：线程池参数怎么设置？

先看任务类型。CPU 密集型接近 CPU 核数；I/O 密集型可以更高，但要结合下游承载能力。不能只看本机线程数，还要看数据库、Redis、外部 API 的限流和超时。上线后根据队列长度、拒绝数、响应时间持续调整。

## 12. 复习优先级

1. Spring Boot 分层、IOC、AOP、事务。
2. JVM 内存、GC、排查。
3. 线程池。
4. MySQL 索引、事务、慢查询。
5. Redis 缓存和分布式锁。
6. Java 集合。
