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

---

# 关于作者

> 源码猿（master336）—— 一个把「踩过的坑」写成「别人脚下的路」的技术作者。

## 一句话介绍

**源码猿（master336）**，现就职于**某公司**，担任**高级技术架构师 / 产品售前专家**（腾讯云开发者社区认证）。长期深耕 Java 后端与分布式架构，近年将主要精力投向 **AI Agent、大模型私有化部署与工程化落地**，坚持用「能跑通、可复现、讲原理」的标准写每一篇文章。

## 身份与平台

| 平台 | 主页 | 身份 / 荣誉 |
| --- | --- | --- |
| CSDN 博客 | [master336.blog.csdn.net](https://master336.blog.csdn.net) | 人工智能领域**新星创作者**，原力等级 **298**，累计获赞 **461** 次、评论 **86** 条 |
| 腾讯云开发者社区 | [cloud.tencent.com/developer/user/1558800](https://cloud.tencent.com/developer/user/1558800) | 认证作者 · 某公司｜高级技术架构师、产品售前专家 |

## 技术视野

作者的写作版图横跨「从底层到应用、从传统工程到 AI 原生」的完整链路：

- **后端与架构**：Java、Spring / SpringBoot / SpringCloud、微服务架构、Maven
- **数据与存储**：MySQL、Redis、PostgreSQL、Greenplum、GaussDB、ETL 与大数据处理
- **运维与基础设施**：Linux、Nginx、操作系统、网络协议（TCP/UDP、HTTP/HTTPS、OSI 七层模型）、RabbitMQ
- **前端与客户端**：JavaScript、CSS、Vue.js、HTML、Android、微信小程序
- **AI 与智能化**：机器学习、NLP、图像处理、数据分析、AIGC
- **AI 工程化（近期主线）**：AI Agent 架构与多智能体协同、Ollama / ComfyUI 私有大模型部署、MCP 协议、Skill 资产化、大模型评测与上下文召回

## 写作风格

不同于「Hello World 式」的速食教程，作者的文章有三个鲜明特点：

1. **讲透原理** —— 不满足于告诉你「怎么做」，更在意解释「为什么这么做」；
2. **给出可落地的工程** —— 完整目录结构、核心代码、硬件选型、避坑清单，拿来就能改；
3. **有数据、有出处** —— 明确区分哪些是实测、哪些是预测、哪些不可横向比较，拒绝拍脑袋结论。

近期在腾讯云开发者社区连续产出《用 CodeArts 把一个自托管云相册真正做完》《Ollama 私有大模型部署与生态配置完全指南》《从零构建 AI Agent：一份写给工程师的深度开发指南》《一次讲透 HTTP 与 HTTPS》等长文，几乎保持日更节奏。

## 联系方式

- CSDN：[https://master336.blog.csdn.net](https://master336.blog.csdn.net)
- 腾讯云开发者社区：[https://cloud.tencent.com/developer/user/1558800](https://cloud.tencent.com/developer/user/1558800)

---

## ☕ 支持作者

看到这里，说明你已经陪我读到了文章的最后。

如果这些文字曾经帮你**少踩一个坑、少熬一个夜、少走一次弯路**，那它就是有价值的。写作这件事，靠的不只是兴趣，还有一台够用的机器、几个付费的实验环境、以及愿意花在查证与实测上的时间。

**你的每一份支持，都会变成下一篇文章里的一个真实实验、一次更深入的拆解。**

> 不用有压力 —— 一杯咖啡的钱，就足够让我开心很久。
> 当然，一个点赞、一条评论、一次转发，同样是最好的鼓励。

### 打赏渠道

<div align="center">

| 微信支付 | 支付宝 |
| :---: | :---: |
| ![微信支付二维码](images/wx.png) | ![支付宝二维码](images/zfb.jpg) |
| *推荐使用微信支付* | *支持信用卡 / 花呗付款* |

</div>

### 不打烊的支持方式

如果不方便打赏，下面这些同样珍贵：

- 👍 **点赞** —— 让更多人看到这篇内容
- ⭐ **收藏** —— 下次要用时能第一时间找到
- 💬 **评论** —— 你的问题常常是下一篇选题的起点
- 🔗 **转发** —— 把有用的东西分享给需要的朋友

感谢每一位读到这里的人。我们下篇文章见。

---

*Made with ❤️ by 源码猿（master336）*
