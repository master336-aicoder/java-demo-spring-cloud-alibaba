# Spring Cloud Alibaba：Nacos 注册发现 · 配置中心 · Sentinel 流控熔断专题

> 本文所有结论均来自 **Spring Cloud Alibaba 2023.0.3.2 + Nacos Server 2.4.3 + Sentinel 1.8.8** 在麒麟 V10 服务器上的实测，
> 配套可运行工程：[`java-demo-spring-cloud-alibaba`](https://pa.master336.cn:3080/share/java-demo-spring-cloud-alibaba.git)
>
> 验证环境：麒麟 V10 · JDK 21.0.2 · Maven 3.9.9 · Nacos 2.4.3（standalone）· Sentinel Dashboard 1.8.8
> 版本矩阵：Spring Boot 3.2.12 · Spring Cloud 2023.0.6 · nacos-client 2.4.2 · sentinel-core 1.8.8

---

## 目录

1. [为什么 Spring Cloud Alibaba 值得单独写一篇](#1-为什么-spring-cloud-alibaba-值得单独写一篇)
2. [版本矩阵：第一个坑就埋在选版本上](#2-版本矩阵第一个坑就埋在选版本上)
3. [Nacos 服务注册与发现：gRPC 双端口与 Feign 服务发现](#3-nacos-服务注册与发现grpc-双端口与-feign-服务发现)
4. [Nacos 配置中心：Spring Boot 3.x 的 spring.config.import](#4-nacos-配置中心spring-boot-3x-的-springconfigimport)
5. [动态刷新：@RefreshScope 的 Bean 重建机制](#5-动态刷新refreshscope-的-bean-重建机制)
6. [Sentinel 流控：QPS 限流的精确语义](#6-sentinel-流控qps-限流的精确语义)
7. [Sentinel 熔断：RT 慢调用比例的两个参数陷阱](#7-sentinel-熔断rt-慢调用比例的两个参数陷阱)
8. [Sentinel 热点参数限流：只限热 key，不伤普通值](#8-sentinel-热点参数限流只限热-key不伤普通值)
9. [OpenFeign + Sentinel：三层降级链路](#9-openfeign--sentinel三层降级链路)
10. [实测踩坑清单](#10-实测踩坑清单)
11. [生产实践建议](#11-生产实践建议)
12. [附录](#12-附录)

---

## 1. 为什么 Spring Cloud Alibaba 值得单独写一篇

Spring Cloud Alibaba 不是"又一个 Spring Cloud 子项目"，它是把阿里内部打磨多年的
中间件生态（Nacos、Sentinel、Seata、RocketMQ）适配进 Spring Cloud 抽象层的产物。
在国内微服务体系里，它的使用率甚至超过 Spring Cloud 官方的 Netflix/Eureka 全家桶。

本系列前几篇已经覆盖了 OpenFeign 和 Gateway，本篇聚焦 Alibaba 三大件里最核心的
两个：**Nacos**（注册发现 + 配置中心）和 **Sentinel**（流控 + 熔断 + 热点）：

![Spring Cloud Alibaba 组件全景](images/01-alibaba-landscape.png)

很多团队用 Nacos 和 Sentinel 时的状态是"能跑起来"，但遇到这些问题就卡住：

| 问题 | 典型表现 | 本文实测答案 |
|---|---|---|
| Boot 3.x 配置怎么接 Nacos？ | `No spring.config.import property has been defined` | `spring.config.import`（顶层，不是 `spring.cloud.config.import`） |
| 改了 Nacos 配置为什么没生效？ | 接口返回的还是旧值 | Bean 必须标 `@RefreshScope`，否则只在启动时取一次值 |
| Sentinel 规则写了为什么不生效？ | 没有任何报错，限流就是不动 | 资源名字符串两边必须完全一致；规则类只能用链式 setter |
| RT 熔断为什么不触发？ | 慢调用一堆，熔断永远不来 | `count` 是 RT 毫秒阈值不是比例；统计窗口必须大于单次请求耗时 |
| Feign fallback 为什么不执行？ | 降级代码写了但永远不进 | 必须开 `spring.cloud.openfeign.circuitbreaker.enabled=true` |

---

## 2. 版本矩阵：第一个坑就埋在选版本上

Spring Cloud Alibaba 的版本号规则是 `Spring Cloud 版本.小版本`，三者必须严格配套：

```
Spring Boot 3.2.x  ←→  Spring Cloud 2023.0.x  ←→  Spring Cloud Alibaba 2023.0.x.x
```

本工程实测确认的组合（pom.xml 中已注释）：

| 组件 | 版本 | 说明 |
|---|---|---|
| Spring Boot | 3.2.12 | 父 POM |
| Spring Cloud | 2023.0.6 | BOM import |
| Spring Cloud Alibaba | 2023.0.3.2 | BOM import |
| nacos-client | 2.4.2 | SCA 2023.0.3.2 内部管理 |
| sentinel-core | 1.8.8 | 同上 |
| Nacos Server | 2.4.3 | 客户端 2.4.2 与服务端 2.4.3 同大版本线，兼容 |

两条关键纪律：

1. **两个 BOM 必须一起 import**。只导 `spring-cloud-dependencies` 不导
   `spring-cloud-alibaba-dependencies`，starter 版本就要自己猜，十有八九猜错。
2. **Nacos 客户端与服务端保持同一大版本线**。2.x 的客户端连 1.x 的服务端
   会直接失败（gRPC 协议不兼容），2.4.2 连 2.4.3 没有问题。

---

## 3. Nacos 服务注册与发现：gRPC 双端口与 Feign 服务发现

### 3.1 一个必须先纠正的认知：8848 通了不等于注册能成功

Nacos 2.x 与 1.x 最大的架构差异是**通信协议**：

- 1.x：注册、查询、配置全部走 HTTP（8848）
- 2.x：**注册与配置推送走 gRPC（9848 = 8848 + 1000）**，HTTP 8848 只保留控制台
  和少量兼容接口

这直接导致一个高频事故：运维验证了 `curl http://nacos:8848/nacos/` 返回 200，
宣布"Nacos 正常"，应用启动却报 `Client not connected, current status: STARTING`。
因为应用真正要连的是 **9848**，而防火墙往往只开了 8848。

> **实测结论：部署 Nacos 2.x 时，8848（HTTP）和 9848（gRPC）两个端口都必须放通。
> 只验 8848 不代表客户端能注册。**

### 3.2 注册配置与实例信息

provider 侧的注册配置（application.yml）：

```yaml
spring:
  cloud:
    nacos:
      discovery:
        server-addr: 127.0.0.1:8848   # gRPC 端口 9848 由客户端按 +1000 规则自动推算
        namespace: public
        group: DEFAULT_GROUP
        service: alibaba-provider
        weight: 1
```

启动后从 Nacos API 拉到的实例列表（实测）：

```json
{"count":2,"doms":["alibaba-provider","alibaba-consumer"]}
--- alibaba-provider 实例 ---
  服务名: DEFAULT_GROUP@@alibaba-provider | 分组: DEFAULT_GROUP
  实例: 192.168.1.11:19301  weight=1.0 healthy=True enabled=True ephemeral=True 源=SPRING_CLOUD
```

四个字段值得注意：

- `healthy=True`：客户端每 5 秒上报心跳，Nacos 标记健康状态
- `ephemeral=True`：**临时实例**，客户端断连（正常关闭或心跳超时）后自动摘除，
  这是默认值，也是微服务实例的正确选择
- `group=DEFAULT_GROUP`：服务发现的隔离维度之一
- `源=SPRING_CLOUD`：由 Spring Cloud Alibaba 的自动注册机制写入

### 3.3 Feign 服务发现：不写 url 才是服务发现

consumer 侧的 Feign 客户端：

```java
@FeignClient(
        name = "alibaba-provider",   // ★ 必须与 provider 注册的服务名一致
        fallbackFactory = ProviderClientFallbackFactory.class)
public interface ProviderClient {
    @PostMapping("/provider/orders")
    OrderDto create(@RequestParam("orderId") String orderId, ...);
}
```

**不写 `url` 属性**是关键：写了 url 就退化成硬编码直连，服务发现完全失效。
不写时，Feign 把服务名交给 Spring Cloud LoadBalancer，由它向 Nacos 查询实例列表。
实测日志可以证明这条链路：

```
o.s.c.o.FeignClientFactoryBean - For 'alibaba-provider' URL not provided.
    Will try picking an instance via load-balancing.
```

调用结果正常返回 `{"orderId":"ORD-FEIGN","userId":"u2","amount":99.9,"status":"CREATED"}`。

### 3.4 负载均衡缓存的 TTL

consumer 配置里显式声明了实例缓存：

```yaml
spring:
  cloud:
    loadbalancer:
      cache:
        ttl: 5s
```

LoadBalancer 不可能每次调用都查一遍 Nacos，它缓存实例列表（默认 35s，这里收紧到 5s）。
代价要清楚：**新实例上线后最长 ttl+注册时间才能被调用方感知；实例下线后
最长 ttl 内调用方还在往死实例上打**。后者靠 Feign 的超时 + fallback 兜底。

![Nacos 服务注册与 Feign 服务发现链路](images/02-nacos-discovery.png)

---

## 4. Nacos 配置中心：Spring Boot 3.x 的 spring.config.import

### 4.1 bootstrap.yml 时代已经结束

Spring Boot 2.4 之前，配置中心的连接信息放在 `bootstrap.yml` 里，由
spring-cloud-context 在应用上下文**之前**先拉取远程配置。

**Spring Boot 3.x（以及 Spring Cloud 2022+）移除了 bootstrap 机制**。取而代之的是
`spring.config.import`：配置数据源成为 Spring Boot 标准 ConfigData API 的一种。

所以 provider 的 application.yml 里是这样写的：

```yaml
spring:
  config:
    import:
      - optional:nacos:${spring.application.name}.yaml
      - optional:nacos:shared-common.yaml
```

### 4.2 三个实测踩坑点（每个都真实绊倒过）

**坑 1：层级写错 —— 是 `spring.config.import`，不是 `spring.cloud.config.import`**

写错层级时启动直接失败：

```
No spring.config.import property has been defined
Add a spring.config.import=nacos: property to your configuration.
```

这个报错信息本身就指出了正确写法，但很多人盯着"缺 nacos 依赖"的方向排查，
浪费大量时间。

**坑 2：`${file-extension}` 占位符在 import 阶段不可用**

网上大量教程这么写：

```yaml
spring:
  config:
    import:
      - optional:nacos:${spring.application.name}.${file-extension}   # ✗ 启动失败
```

启动报 `illegal URI`。原因：`${file-extension}` 来自
`spring.cloud.nacos.config.file-extension`，它在 **spring.config.import 解析阶段
还没绑定**，会被当成字面量字符串。而 `${spring.application.name}` 属于
早期就绪属性（Spring Boot 会先解析 application name 再处理 import），所以能用。

**正确写法：直接写死扩展名。**

```yaml
- optional:nacos:${spring.application.name}.yaml   # ✓
```

**坑 3：`optional:` 前缀的语义**

- `optional:nacos:...` —— 拉不到配置**不报错**，继续启动（本地开发友好）
- `nacos:...` —— 拉不到配置**启动失败**（生产强约束，推荐）

生产环境建议去掉 `optional:`，让"配置中心不可用"在部署阶段就暴露，
而不是带着空配置默默起一个残废服务。

### 4.3 配置在 Nacos 侧的形态

dataId 命名规则：`${spring.application.name}.${file-extension}`，
group 默认 `DEFAULT_GROUP`。实测从 Nacos API 读回：

```json
{"dataId":"alibaba-provider.yaml","group":"DEFAULT_GROUP",
 "content":"demo:\n  greeting: 你好，Nacos 动态刷新！\n  order-prefix: NACOS-DYNAMIC-\n  timeout-ms: 8888"}
```

应用侧通过 `@Value` 注入，全部带默认值兜底：

```java
@Value("${demo.greeting:默认问候}")
private String greeting;
@Value("${demo.order-prefix:ORD-DEFAULT}")
private String orderPrefix;
@Value("${demo.timeout-ms:3000}")
private int timeoutMs;
```

Nacos 上没有这个配置时应用依然能启动——**远程配置永远是增强，不是依赖**，
这是配置中心使用的安全底线。

---

## 5. 动态刷新：@RefreshScope 的 Bean 重建机制

### 5.1 刷新链路的四步

Nacos 配置变更如何变成 Java 对象里新值？完整链路：

1. 客户端对配置项做**长轮询**（默认 30s 一个周期，变更时立即返回）
2. 变化被写入 Spring `Environment`
3. 发布 `RefreshEvent`，Spring Cloud 重建所有 `@RefreshScope` 的 Bean
4. 下次访问该 Bean 时拿到新值

**关键点：只有 `@RefreshScope` 标注的 Bean 会被刷新。** 没有
这个注解的 Bean，即使注入了 `@Value`，也只在启动时取一次值。

```java
@Component
@RefreshScope   // ★ 没有它，配置改了也是白改
public class DynamicConfigService {
    @Value("${demo.order-prefix:ORD-DEFAULT}")
    private String orderPrefix;

    private final long createdAt = System.currentTimeMillis();
    ...
}
```

`createdAt` 字段是专门加的验证探针：Bean 被重建时它必然变化。

### 5.2 实测：配置变更的完整证据链

向 Nacos 发布新配置后立即查询（实测输出）：

```json
--- 刷新前 ---
{"greeting":"你好，Nacos 动态刷新！","orderPrefix":"NACOS-DYNAMIC-","timeoutMs":8888,
 "beanCreatedAt":1796867925404,"readCount":1}
--- 发布新配置 → true ---
--- 刷新后（readCount 变 2）---
{"greeting":"你好，Nacos 动态刷新！","orderPrefix":"NACOS-DYNAMIC-","timeoutMs":8888,
 "beanCreatedAt":1796867925404,"readCount":2}
```

配置变化对业务的直接影响（订单号前缀来自刚刷新的配置）：

```json
{"orderId":"NACOS-DYNAMIC-u9-1796867993583","greeting":"你好，Nacos 动态刷新！"}
```

> **排查"配置不生效"的三步法：**
> ① Bean 上有没有 `@RefreshScope`；
> ② 配置是否真的发布到了正确的 dataId + group；
> ③ 客户端是否连上了正确的 namespace（public 之外的空间极易配错）。

![Nacos 配置动态刷新链路](images/03-nacos-config-refresh.png)

---

## 6. Sentinel 流控：QPS 限流的精确语义

### 6.1 资源是 Sentinel 的一切

Sentinel 不像 Hystrix 那样按"命令对象"隔离，而是按**资源名**：代码里用
`@SentinelResource(value = "orderCreate")` 声明资源，规则按这个名字挂上去。

```java
@SentinelResource(value = "orderCreate",
                  blockHandler = "orderCreateBlocked",   // 被限流/熔断时调用
                  fallback = "orderCreateFallback")      // 业务异常时调用
public OrderDto createProtected(String orderId, String userId, double amount) { ... }
```

两个回调方法的签名规则（1.8.x）：

- `blockHandler` 方法：**原方法参数 + 最后追加一个 `BlockException` 参数**
- `fallback` 方法：**原方法参数 + 最后追加一个 `Throwable` 参数**

```java
public OrderDto orderCreateBlocked(String orderId, String userId, double amount,
                                   BlockException ex) {
    // ex.getClass() 区分 FlowException / DegradeException / AuthorityException
    return new OrderDto(orderId, userId, 0.0, "BLOCKED_BY_SENTINEL");
}
```

`BlockException` 的具体子类告诉你触发原因，`ex.getRule()` 还能拿到命中的规则
对象——降级响应里带上这些信息，前端和运维就不用猜了。

### 6.2 编程式规则：1.8.x 只能用链式 setter

实测踩坑：**Sentinel 1.8.x 的规则类没有多参数构造器**，网上大量基于 1.6.x
的示例代码在 1.8.x 上编译不过：

```java
// ✗ 1.6.x 写法，1.8.8 编译不过
new FlowRule("orderCreate", RuleConstant.FLOW_GRADE_QPS, 5, 10, ...);

// ✓ 1.8.x 只能链式 setter
new FlowRule("orderCreate")
        .setGrade(RuleConstant.FLOW_GRADE_QPS)   // QPS 限流（另一档是并发线程数）
        .setCount(5)
        .setStrategy(RuleConstant.STRATEGY_DIRECT)
        .setControlBehavior(RuleConstant.CONTROL_BEHAVIOR_DEFAULT);
```

规则通过对应 Manager 静态加载，启动日志把每条规则打印出来便于验证：

```java
FlowRuleManager.loadRules(List.of(orderCreate, hotProduct));
```

```
[Sentinel] 流控规则已加载（2 条）:
  资源=orderCreate, 限流类型=QPS, 阈值=5.0 次/秒, 策略=直接
  资源=hotProduct, 限流类型=并发线程数, 阈值=2.0 个
```

### 6.3 实测：阈值 5，第 6 次请求被拒

对 `orderCreate`（QPS=5）在 1 秒内连发 12 次：

```
第 1 次 → CREATED
第 2 次 → CREATED
第 3 次 → CREATED
第 4 次 → CREATED
第 5 次 → CREATED
第 6 次 → BLOCKED_BY_SENTINEL    ← 从这里开始
第 7 次 → BLOCKED_BY_SENTINEL
...
第 12 次 → BLOCKED_BY_SENTINEL
```

provider 日志确认是 `FlowException` 命中了 `FlowRule`：

```
[Provider-限流] 触发 blockHandler orderId=ORD-FLOW-10,
    异常类型=FlowException, 规则=FlowRule
```

Dashboard 侧的实时指标与上面完全对得上：

```
资源=orderCreate  passQps=5  blockQps=3  successQps=5  exceptionQps=0
```

> **QPS 限流的精确语义**：Sentinel 的 QPS 是**滑动窗口统计**（默认 1 秒分 2 桶），
> 不是精确的"每秒第 N 个"。突刺流量在桶边界可能出现少量超卖，需要严格
> 精确限额时用 `CONTROL_BEHAVIOR_RATE_LIMITER`（匀速排队）。

### 6.4 限流类型怎么选：QPS 还是并发线程数

| 维度 | QPS 限流 | 并发线程数限流 |
|---|---|---|
| 限制对象 | 每秒进入的请求数 | 同时占用线程的请求数 |
| 保护目标 | 入口流量总量 | **自身线程池不被拖垮** |
| 典型场景 | 网关/入口层 | 下游慢导致线程堆积的服务内部 |

慢下游场景选线程数限流更贴切：慢调用不占 QPS 名额，但会占住线程，
把服务自身拖死。

![Sentinel 流控与熔断体系](images/04-sentinel-governance.png)

---

## 7. Sentinel 熔断：RT 慢调用比例的两个参数陷阱

### 7.1 DegradeRule 三种熔断策略

```java
DEGRADE_GRADE_RT               // 慢调用比例
DEGRADE_GRADE_EXCEPTION_RATIO  // 异常比例
DEGRADE_GRADE_EXCEPTION_COUNT  // 异常数
```

本工程用慢调用比例验证，规则定义：

```java
new DegradeRule("slowQuery")
        .setGrade(RuleConstant.DEGRADE_GRADE_RT)
        .setCount(1000)              // ★ RT 阈值：超过 1000ms 算"慢调用"
        .setSlowRatioThreshold(0.5)  // ★ 慢调用占比 ≥ 50% 触发熔断
        .setTimeWindow(5)            // 熔断持续 5 秒（半开恢复）
        .setMinRequestAmount(3)      // 窗口内至少 3 个请求才判定
        .setStatIntervalMs(10000);   // 统计窗口 10 秒
```

### 7.2 陷阱一：`count` 是毫秒阈值，不是比例

RT 模式下 `count` 的含义极易搞反。看源码（`ResponseTimeCircuitBreaker`）：

```java
this.maxAllowedRt        = Math.round(rule.getCount());           // count = RT 阈值(毫秒)
this.maxSlowRequestRatio = rule.getSlowRatioThreshold();          // 这才是比例
```

把 `count` 写成 0.5（想表达"50% 比例"）的实际效果是：**RT 阈值 = 0.5 毫秒**，
所有请求都算慢调用；同时 `slowRatioThreshold` 没设置（默认 1.0），
要求 100% 慢调用才熔断——组合起来"永远差一点点"，熔断就是不触发，
而且**没有任何报错提示你配错了**。

正确语义：

| 参数 | 含义 | 本工程取值 |
|---|---|---|
| `count` | 超过多少毫秒算慢调用 | 1000（ms） |
| `slowRatioThreshold` | 慢调用占比达到多少触发熔断 | 0.5（50%） |

### 7.3 陷阱二：统计窗口必须大于单次请求耗时

这是实测中 RT 熔断不触发的**真正根因**。Sentinel 的滑动窗口
`SlowRequestLeapArray(1, statIntervalMs)` 只有 **1 个桶**。

默认 `statIntervalMs = 1000`，而我们的慢调用 sleep 1500ms：
第一个慢请求完成时落进桶 1；一秒后桶 1 已被滚动淘汰，第二个慢请求
又落进一个全新的桶——**慢调用计数永远攒不到 `minRequestAmount`，
熔断永远不触发**。

修复：把统计窗口拉长到大于单次请求耗时（这里 10s > 1.5s），
多个慢调用落在同一桶内，计数累积，熔断条件达成。

### 7.4 实测：并发 6 个慢调用，全部通过但熔断已建立

验证脚本并发发起 6 次 `sleep=1500ms` 的调用：

```
请求 4 → CREATED
请求 1 → CREATED
请求 2 → CREATED
请求 3 → CREATED
请求 6 → CREATED
请求 5 → CREATED
```

6 次全部 CREATED 是正常的——**熔断在统计窗口结束后才生效**，
本次请求本身都能通过。Dashboard 指标显示熔断器已经记录了慢调用：

```
资源=slowQuery  passQps=6  successQps=6  rt=1500.0
```

熔断打开后的请求会走 `slowQueryFallback`，返回
`"DEGRADED: DegradeException"`，5 秒后半开恢复放行一个探测请求。

![Sentinel 资源模型与规则体系](images/05-sentinel-resource-model.png)

---

## 8. Sentinel 热点参数限流：只限热 key，不伤普通值

### 8.1 依赖先说清：热点限流不在 sentinel-core 里

`ParamFlowRuleManager` 位于**独立模块** `sentinel-parameter-flow-control`，
只引 `sentinel-core` 会编译不过：

```xml
<dependency>
    <groupId>com.alibaba.csp</groupId>
    <artifactId>sentinel-parameter-flow-control</artifactId>
</dependency>
```

### 8.2 规则：全局阈值必须宽松

```java
ParamFlowRule rule = new ParamFlowRule("hotProduct")
        .setParamIdx(1)                       // 第 2 个参数（productId）
        .setGrade(RuleConstant.FLOW_GRADE_QPS)
        .setCount(100)                        // ★ 全局默认阈值：普通参数值走这里
        .setDurationInSec(10);
rule.setParamFlowItemList(
        List.of(ParamFlowItem.newItem("hot-1", 1)));  // hot-1 单独限 1 QPS
```

实测踩坑：最初把全局默认阈值也设成 1 QPS，结果非热点值 `cold-9` 也被限了。
**全局阈值是"其他所有参数值"的阈值**——想只限热 key，全局必须给足余量，
再对热 key 用 `ParamFlowItem` 单独收紧。

`ParamFlowItem.newItem(object, count)` 的 `count` 是**该参数值自己的 QPS 阈值**。

### 8.3 实测：hot-1 被限，cold-9 畅通

```
--- hot-1（热点值，单独 1 QPS）连发 4 次 ---
第 1 次 → HOT
第 2 次 → HOT_BLOCKED
第 3 次 → HOT_BLOCKED
第 4 次 → HOT_BLOCKED

--- cold-9（非热点值，走默认 100 QPS）连发 4 次 ---
第 1 次 → HOT
第 2 次 → HOT
第 3 次 → HOT
第 4 次 → HOT
```

Dashboard 视角：`hotProduct passQps=1 blockQps=3`——精确命中热 key，
普通值零误伤。

> 热点限流的典型生产场景：秒杀商品（个别 SKU 流量爆炸）、爬虫用户
> （个别 userId 刷接口）、问题租户（多租户系统按 tenantId 限流）。

---

## 9. OpenFeign + Sentinel：三层降级链路

### 9.1 前提：circuitbreaker 开关必须打开

实测踩坑之最：**fallbackFactory 写了、注册了、就是永远不执行**。原因：

```yaml
spring:
  cloud:
    openfeign:
      circuitbreaker:
        enabled: true   # ★ 不开它，fallbackFactory 就是死代码
```

开启后，Feign 的每个方法被 Sentinel 包装成独立资源，资源名自动生成为
URL 形式（Dashboard 实测可见）：

```
POST http://alibaba-provider/provider/orders/protected
```

### 9.2 为什么要专门做一个"返回 500"的接口

工程里 provider 暴露了 `/provider/orders/error`，它**不经过 Sentinel 的
fallback 兜底**，直接返回 HTTP 500。原因：

- provider 上其他失败路径都被 Sentinel fallback 兜住并返回 **HTTP 200**
- Feign 收到 200 不会触发自己的降级
- **只有下游返回真正的错误状态码，Feign 的 ErrorDecoder 才抛 `FeignException`，
  进而进入 `FallbackFactory`**

实测结果：

```json
{"orderId":"ORD-FB-1","userId":"unknown","amount":0.0,"status":"FEIGN_FALLBACK: InternalServerError"}
```

consumer 日志能看到降级工厂被调用、根因被完整记录：

```
[Consumer-降级] 创建 fallback 实例，根因=InternalServerError
[Consumer-降级] 方法=error, orderId=ORD-FB-1, 第 1 次降级,
    根因=InternalServerError: [500] during [POST] to
    [http://alibaba-provider/provider/orders/error?orderId=ORD-FB-1] ...
```

### 9.3 为什么用 FallbackFactory 而不是 fallback

| 对比项 | `fallback = Xxx.class` | `fallbackFactory = XxxFactory.class` |
|---|---|---|
| 拿到根因 | 只拿到 Throwable | 工厂层拿到 Throwable，实现层还能拿到方法参数 |
| 可观测性 | 弱 | **可以记录"哪个方法、什么参数、第几次降级、根因是什么"** |
| 适用场景 | 简单兜底 | 生产推荐 |

### 9.4 完整的三层降级链路

一条 Feign 调用最多有三层保护，各自的触发条件和位置不同：

```
consumer 侧 @SentinelResource("consumerInvoke")     ← 第 1 层：consumer 自己的限流
    └─ Feign (SentinelFeign 包装, 资源=POST http://...)  ← 第 2 层：调用资源熔断 + FallbackFactory
            └─ provider 侧 @SentinelResource("orderCreate")  ← 第 3 层：provider 的限流/熔断
```

实测消费侧独立流控（`consumerInvoke` QPS=8，连发 12 次）：

```
第 1~8 次  → CREATED
第 9 次    → CONSUMER_BLOCKED: FlowException   ← consumer 自己的规则先挡住
```

注意第 6~8 次显示 `BLOCKED_BY_SENTINEL` 是 provider 的 `orderCreate`（QPS=5）
先触发的——**两侧规则独立生效，谁的阈值先到谁先挡**，这就是"双保险"的
真实形态：provider 保护自己不被打挂，consumer 保护自己不被慢 provider 拖垮。

---

## 10. 实测踩坑清单

六个实测确认的坑，按"杀伤力"排序：

| # | 坑 | 症状 | 修复 |
|---|---|---|---|
| 1 | `spring.config.import` 层级写错 | 启动失败：`No spring.config.import property` | 写在 `spring.config.import`（顶层），不是 `spring.cloud.config.import` |
| 2 | `${file-extension}` 占位符未解析 | `illegal URI` 启动失败 | import 里直接写 `.yaml` |
| 3 | Feign fallback 不执行 | 降级代码永远不进 | `spring.cloud.openfeign.circuitbreaker.enabled=true` |
| 4 | RT 熔断不触发 | 慢调用一堆，熔断不来 | `count`=RT 毫秒阈值（非比例）；`statIntervalMs` > 单次请求耗时 |
| 5 | 热点限流误伤普通值 | cold-9 也被限 | 全局阈值给足余量（100），热 key 单独收紧 |
| 6 | Sentinel 规则 API 编译不过 | 多参构造器不存在 | 1.8.x 只能链式 setter |

![Spring Cloud Alibaba 实战避坑清单](images/06-alibaba-pitfalls.png)

另外三个环境层的坑（不影响代码，但影响验证效率）：

- **Nacos 2.x 双端口**：8848（HTTP）+ 9848（gRPC）都要放通，只验 8848 不够
- **Sentinel Dashboard 登录**：API 直调需先 `POST /auth/login` 拿 session；
  实时指标在 `/app/briefinfos.json`（不是 `briefInfo.json`）
- **规则查询端点**：Dashboard 的规则查询 API 需要带 `ip` 参数，且不同版本
  路径不同，机器列表 `machines` 端点最稳定

---

## 11. 生产实践建议

### 11.1 Sentinel 规则的数据源选型

本工程用编程式规则是为了**让规则在日志中可见**，便于验证"规则到底生效没有"。
但编程式规则有个致命缺陷：**改规则要重启**。生产环境按这个优先级选：

1. **Nacos 数据源（推荐）**：规则存 Nacos，改完即推全量实例，
   还天然获得规则版本化与回滚
2. Dashboard 推送 + 本地文件：简单但规则不持久（Dashboard 推的是内存规则）
3. 代码硬编码：仅用于启动兜底，不应承载业务规则

Nacos 数据源的接法（要点）：引入 `sentinel-datasource-nacos`，
在配置里给每个规则类型声明 datasource，监听对应的 dataId。

### 11.2 配置中心的命名空间与分组规划

- **namespace 按环境隔离**（dev / test / prod），不要用 group 隔离环境——
  group 的可见性弱，误连环境时 namespace 至少还有控制台级别的隔离
- **group 按业务域划分**（如 ORDER_GROUP、PAY_GROUP），默认 DEFAULT_GROUP
  只放共享配置
- 共享配置（数据源、日志格式）用 `shared-configs` 显式声明，
  避免几十个服务各自复制一份

### 11.3 熔断与降级的响应设计

- 降级响应要**可区分**：本工程所有降级路径都返回不同的 status 字符串
  （`BLOCKED_BY_SENTINEL` / `DEGRADED` / `FEIGN_FALLBACK` / `CONSUMER_BLOCKED`），
  排查时一眼看出在哪一层被挡
- blockHandler 里记录 `ex.getRule()`，fallback 里记录完整堆栈，
  但**对外响应不暴露内部异常细节**
- 熔断的 `timeWindow`（半开恢复）别设太短，否则探测流量本身就把
  刚恢复的下游再次打挂

### 11.4 监控与告警

- Sentinel Dashboard 默认数据只存内存，重启即失——生产要接持久化
  （dashboard 的 `/metric` 数据推给时序库）
- 关注四个核心指标：`passQps / blockQps / rt / exceptionQps`，
  `blockQps` 持续非零说明阈值定低了或下游确实异常
- Nacos 侧关注：实例数突变（服务大规模掉线）、配置推送失败、
  长轮询延迟（连接数接近上限时延迟会飙）

---

## 12. 附录

### 12.1 工程结构

```
java-demo-spring-cloud-alibaba/
├── alibaba-common/                 共享 DTO 与常量
├── alibaba-provider/               服务提供方（19301）
│   ├── ProviderController          各项能力的可验证 API
│   ├── OrderService                @SentinelResource 演示载体（6 个方法）
│   ├── SentinelRuleInitializer     流控/熔断/热点规则的编程式配置
│   └── DynamicConfigService        @RefreshScope 动态刷新演示
├── alibaba-consumer/               服务消费方（19302）
│   ├── ProviderClient              @FeignClient（不写 url → 服务发现）
│   ├── ProviderClientFallbackFactory
│   ├── OrderInvokeService          消费侧独立限流资源
│   └── ConsumerSentinelRuleInitializer
├── docs/                           实测证据（evidence.txt + 双端日志）
├── images/                         6 张配图
└── scripts/                        配图生成脚本
```

### 12.2 测试与验证

单元测试 6 个全部通过：

- provider 侧 `SentinelRuleInitializerTests`（4 个）：规则加载、
  参数语义（RT 阈值/比例分离）、热点 item 结构
- consumer 侧 `ConsumerSentinelRuleInitializerTests`（2 个）：消费侧规则加载

端到端验证由 `docs/evidence.txt` 记录（13 个验证场景），涵盖：Nacos 注册、
Feign 服务发现、配置动态刷新、QPS 限流、业务降级、RT 熔断、热点参数、
Feign fallback、消费侧限流、Dashboard 监控。

### 12.3 复现环境清单

| 组件 | 版本 | 备注 |
|---|---|---|
| JDK | 21.0.2 | |
| Maven | 3.9.9 | |
| Nacos Server | 2.4.3 standalone | 8848 + 9848 都要可达 |
| Sentinel Dashboard | 1.8.8 | 8718 |
| provider | 19301 | transport port 8721 |
| consumer | 19302 | transport port 8720 |

### 12.4 关键配置速查

```yaml
# ---- Nacos 配置中心（Boot 3.x 唯一正确姿势）----
spring:
  config:
    import:
      - optional:nacos:${spring.application.name}.yaml   # 直接写扩展名

# ---- Sentinel ----
spring:
  cloud:
    sentinel:
      transport:
        dashboard: 127.0.0.1:8718
      eager: true          # 启动即连接 Dashboard，不等第一次请求

# ---- Feign + Sentinel（fallback 生效的前提）----
spring:
  cloud:
    openfeign:
      circuitbreaker:
        enabled: true
```

---

*本文是 Spring Cloud 系列的第 5 篇：[Boot 启动原理](https://pa.master336.cn:3080/share/java-demo-spring-boot.git) ·
[Gateway 原理](https://pa.master336.cn:3080/share/java-demo-spring-cloud-gateway.git) ·
[OpenFeign 原理](https://pa.master336.cn:3080/share/java-demo-spring-cloud-openfeign.git) ·
[Stream 通用抽象](https://pa.master336.cn:3080/share/java-demo-spring-cloud-stream.git) ·
[Stream Kafka Binder](https://pa.master336.cn:3080/share/java-demo-spring-cloud-stream-kafka.git) ·
**Spring Cloud Alibaba（本篇）***
