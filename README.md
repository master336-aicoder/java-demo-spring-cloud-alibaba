# java-demo-spring-cloud-alibaba

> **Spring Cloud Alibaba —— Nacos 注册发现 · 配置中心 · Sentinel 流控熔断专题**
>
> 可运行示例工程 + 深度技术博客。所有结论均基于 **Spring Cloud Alibaba 2023.0.3.2 + Nacos 2.4.3 + Sentinel 1.8.8** 在麒麟 V10 服务器上的实测。

## 这个工程解决什么问题

Nacos 和 Sentinel 的"能跑起来"与"用对"之间隔着一批坑：Boot 3.x 移除 bootstrap
后的配置接入姿势、`@RefreshScope` 的刷新边界、Sentinel 1.8.x 的规则 API 形态、
RT 熔断的参数语义、Feign fallback 的生效开关……这些坑的共性是
**配错时没有任何报错**。

本工程用**可运行的代码 + 服务器实测输出**回答五个核心问题：

| 问题 | 答案（实测） |
|---|---|
| Boot 3.x 怎么接 Nacos 配置？ | `spring.config.import`（顶层），扩展名直接写死，不能用 `${file-extension}` |
| 改了 Nacos 配置为什么不生效？ | Bean 必须标 `@RefreshScope`，否则只在启动时取一次值 |
| Sentinel 规则为什么写了不生效？ | 资源名两边必须完全一致；1.8.x 规则类只能链式 setter |
| RT 熔断为什么不触发？ | `count` 是 RT 毫秒阈值（非比例）；`statIntervalMs` 必须大于单次请求耗时 |
| Feign fallback 为什么不执行？ | 必须 `spring.cloud.openfeign.circuitbreaker.enabled=true` |

## 版本矩阵（实测确认）

| 组件 | 版本 |
|---|---|
| Spring Boot | 3.2.12 |
| Spring Cloud | 2023.0.6 |
| Spring Cloud Alibaba | 2023.0.3.2 |
| nacos-client | 2.4.2 |
| sentinel-core | 1.8.8 |
| Nacos Server | 2.4.3（standalone） |
| Sentinel Dashboard | 1.8.8 |

两个 BOM 必须一起 import：`spring-cloud-dependencies` + `spring-cloud-alibaba-dependencies`。

## 快速开始

### 前置条件

- JDK 21+、Maven 3.9+
- Nacos Server 2.x（**8848 与 9848 两个端口都要可达**，2.x 注册走 gRPC）
- Sentinel Dashboard 1.8.8（8718，可选——不看监控可以去掉 eager 配置）

### 1. 在 Nacos 上创建配置

dataId = `alibaba-provider.yaml`，group = `DEFAULT_GROUP`：

```yaml
demo:
  greeting: 你好，Nacos 动态刷新！
  order-prefix: NACOS-DYNAMIC-
  timeout-ms: 8888
```

### 2. 构建与启动

```bash
mvn -DskipTests package

java -jar alibaba-provider/target/alibaba-provider.jar &
java -jar alibaba-consumer/target/alibaba-consumer.jar &
```

provider: `19301` · consumer: `19302`

### 3. 验证清单（对应 docs/evidence.txt 的 13 个场景）

```bash
# Nacos 注册
curl "http://127.0.0.1:8848/nacos/v1/ns/service/list?pageNo=1&pageSize=10"
# → {"count":2,"doms":["alibaba-provider","alibaba-consumer"]}

# Feign 服务发现调用
curl -X POST "http://127.0.0.1:19302/consumer/orders?orderId=ORD-1&userId=u1&amount=99.9"

# 动态刷新：改 Nacos 上的 demo.order-prefix 后
curl "http://127.0.0.1:19301/provider/config"

# QPS 限流（阈值 5，第 6 次起 BLOCKED_BY_SENTINEL）
for i in $(seq 1 12); do
  curl -X POST "http://127.0.0.1:19301/provider/orders/protected?orderId=F-$i&userId=u1&amount=1"
done

# 热点参数（hot-1 单独 1 QPS，第 2 次起 HOT_BLOCKED）
curl -X POST "http://127.0.0.1:19301/provider/orders/hot?userId=u1&productId=hot-1"

# Feign fallback（provider 返回真 500 → consumer 进入 FallbackFactory）
curl -X POST "http://127.0.0.1:19302/consumer/invoke-error?orderId=FB-1"
```

## 模块结构

```
├── alibaba-common/                 共享 DTO 与常量（服务名/dataId 常量集中在 Names）
├── alibaba-provider/               服务提供方（19301）
│   ├── ProviderController          各项能力的可验证 API
│   ├── OrderService                @SentinelResource 演示载体（限流/降级/熔断/热点）
│   ├── SentinelRuleInitializer     流控/熔断/热点规则的编程式配置
│   └── DynamicConfigService        @RefreshScope 动态刷新演示
├── alibaba-consumer/               服务消费方（19302）
│   ├── ProviderClient              @FeignClient（不写 url → 服务发现）
│   ├── ProviderClientFallbackFactory
│   ├── OrderInvokeService          消费侧独立限流资源
│   └── ConsumerSentinelRuleInitializer
├── docs/                           深度博客 + 实测证据（evidence.txt、双端日志）
├── images/                         6 张配图
└── scripts/                        配图生成脚本
```

## 实测结果摘要

| 验证项 | 结果 |
|---|---|
| Nacos 注册 | 两个服务 `healthy=True`，ephemeral 临时实例 |
| Feign 服务发现 | 日志 `URL not provided. Will try picking an instance via load-balancing` |
| 配置动态刷新 | `@RefreshScope` Bean 重建，业务字段实时变化 |
| QPS 限流 | 阈值 5，第 6 次起 `FlowException`；Dashboard `passQps=5 blockQps=3` |
| RT 熔断 | 6 个 1500ms 慢调用后熔断建立，Dashboard `rt=1500.0` |
| 热点参数 | `hot-1` 第 2 次起受限，`cold-9` 全部通过 |
| Feign fallback | 下游真 500 → `FEIGN_FALLBACK: InternalServerError`，根因完整记录 |
| 消费侧限流 | `consumerInvoke` QPS=8，与 provider 侧规则独立生效（双保险） |

## 相关文章

- 深度博客：[docs/spring-cloud-alibaba-principles.md](docs/spring-cloud-alibaba-principles.md)
- 系列前篇：Spring Boot 启动原理 · Gateway · OpenFeign · Stream · Stream Kafka Binder
