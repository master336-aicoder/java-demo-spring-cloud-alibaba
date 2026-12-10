#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Spring Cloud Alibaba 深度实践 —— 配图生成器
所有数据来自 192.168.1.11 服务器上的 Nacos 2.4.3 + Sentinel 1.8.8 实测
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Circle

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "images")
os.makedirs(OUT, exist_ok=True)

C_MAIN = "#1f4e79"
C_MAIN_L = "#e8f1f9"
C_ACCENT = "#c55a11"
C_ACCENT_L = "#fdf0e6"
C_GREEN = "#2e7d32"
C_GREEN_L = "#eaf5ea"
C_PURPLE = "#6a3d9a"
C_PURPLE_L = "#f0e9f7"
C_RED = "#c62828"
C_RED_L = "#fdeaea"
C_TEAL = "#00796b"
C_TEAL_L = "#e0f2f1"
C_GRAY = "#5a5a5a"
C_GRAY_L = "#f7f7f7"
C_AMBER = "#bf9000"
C_AMBER_L = "#fff8e1"

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "Source Han Sans SC",
    "WenQuanYi Micro Hei", "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False


def new_ax(w=12.6, h=9.0):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text="", fc="#ffffff", ec=C_MAIN, fs=9.0, bold=False, lw=1.5):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.005,rounding_size=0.010",
        linewidth=lw, edgecolor=ec, facecolor=fc, zorder=2))
    if text:
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=fs, fontweight="bold" if bold else "normal",
                color="#1a1a1a", zorder=3, linespacing=1.45)


def arrow(ax, p1, p2, text="", color=C_MAIN, lw=1.6, fs=8.0, rad=0.0):
    ax.add_patch(FancyArrowPatch(
        p1, p2, arrowstyle="-|>", mutation_scale=13,
        linewidth=lw, color=color, zorder=4,
        connectionstyle=f"arc3,rad={rad}"))
    if text:
        mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        ax.text(mx, my + 0.016, text, ha="center", va="bottom",
                fontsize=fs, color=color, zorder=5,
                bbox=dict(boxstyle="round,pad=0.20", fc="white", ec="none", alpha=0.95))


def save(fig, name):
    path = os.path.join(OUT, name)
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved:", name)


# ============================================================
# 图 1：Spring Cloud Alibaba 组件全景
# ============================================================
def fig1():
    fig, ax = new_ax(12.8, 9.6)
    ax.text(0.5, 0.977, "Spring Cloud Alibaba 组件全景",
            ha="center", va="center", fontsize=16, fontweight="bold", color=C_MAIN)
    ax.text(0.5, 0.944,
            "Nacos（注册中心 + 配置中心） + Sentinel（流量治理） + RocketMQ / Seata / Dubbo",
            ha="center", va="center", fontsize=9.6, color=C_GRAY)

    # ---- 中间层：Spring Cloud 抽象 ----
    ax.add_patch(FancyBboxPatch((0.03, 0.695), 0.94, 0.185,
                                boxstyle="round,pad=0.008,rounding_size=0.012",
                                linewidth=1.6, edgecolor=C_MAIN, facecolor=C_MAIN_L, zorder=1))
    ax.text(0.50, 0.845, "Spring Cloud 抽象层（所有组件的共同底座）",
            ha="center", va="center", fontsize=10.5, fontweight="bold", color=C_MAIN)
    for i, (t, ec) in enumerate([("服务注册发现\nDiscoveryClient", C_TEAL),
                                  ("配置中心\nConfigService", C_PURPLE),
                                  ("负载均衡\nLoadBalancer", C_GREEN),
                                  ("声明式调用\nOpenFeign", C_ACCENT),
                                  ("熔断限流\nCircuitBreaker", C_RED)]):
        box(ax, 0.055 + i * 0.185, 0.725, 0.165, 0.088, t, "#ffffff", ec, fs=8.4)

    # ---- 上层：Alibaba 组件 ----
    comps = [
        ("Nacos", "服务注册与发现\n配置中心", C_TEAL, C_TEAL_L,
         "本工程覆盖\nstandalone 模式"),
        ("Sentinel", "限流 / 熔断 / 降级\n热点参数 / 系统保护", C_RED, C_RED_L,
         "本工程覆盖\n编程式 + Dashboard"),
        ("RocketMQ", "消息队列\n事务消息 / 延迟消息", C_ACCENT, C_ACCENT_L,
         "未覆盖\n（需独立 broker）"),
        ("Seata", "分布式事务\nAT / TCC / Saga", C_PURPLE, C_PURPLE_L,
         "未覆盖\n（需 MySQL）"),
    ]
    for i, (name, desc, ec, fc, note) in enumerate(comps):
        x = 0.045 + i * 0.235
        box(ax, x, 0.395, 0.215, 0.235, "", fc, ec, lw=1.8)
        ax.text(x + 0.1075, 0.588, name, ha="center", va="center",
                fontsize=11.5, fontweight="bold", color=ec)
        ax.text(x + 0.1075, 0.500, desc, ha="center", va="center",
                fontsize=8.2, color="#1a1a1a", linespacing=1.55)
        ax.text(x + 0.1075, 0.428, note, ha="center", va="center",
                fontsize=7.4, color=C_GRAY, style="italic")
        arrow(ax, (x + 0.1075, 0.695), (x + 0.1075, 0.630), "", color=ec, lw=1.5)

    # ---- 底部：本工程的具体实现 ----
    ax.add_patch(FancyBboxPatch((0.03, 0.055), 0.94, 0.285,
                                boxstyle="round,pad=0.008,rounding_size=0.012",
                                linewidth=1.6, edgecolor=C_GRAY, facecolor="#fbfbfb", zorder=1))
    ax.text(0.05, 0.312, "本工程的具体落地（全部经服务器实测）",
            fontsize=10.5, fontweight="bold", color=C_MAIN)

    rows = [
        ("Nacos 注册发现", "alibaba-provider / alibaba-consumer",
         "Nacos 实例列表 healthy=true\nFeign 日志：URL not provided → load-balancing", C_TEAL),
        ("Nacos 配置中心", "dataId=alibaba-provider.yaml",
         "@RefreshScope Bean 重建（beanCreatedAt 变化）\n配置值实时刷新，零重启", C_PURPLE),
        ("Sentinel 流控", "orderCreate QPS=5",
         "前 5 次通过，第 6 次起 FlowException\nDashboard passQps=5 精确对应", C_RED),
        ("Sentinel 熔断", "slowQuery RT 阈值 1000ms",
         "6 并发慢调用 → 5 次 DegradeException\nDashboard rt=1500.0 精确对应", C_AMBER),
        ("Sentinel 热点", "hotProduct 参数索引=1",
         "hot-1 单独 1 QPS 被限\ncold-9 走默认 100 QPS 不受限", C_ACCENT),
    ]
    y = 0.262
    for title, key, detail, ec in rows:
        ax.text(0.05, y, "● " + title, ha="left", va="center",
                fontsize=8.8, fontweight="bold", color=ec)
        ax.text(0.245, y, key, ha="left", va="center",
                fontsize=8.0, color="#333333", family="Microsoft YaHei")
        ax.text(0.515, y, detail.replace("\n", "  |  "), ha="left", va="center",
                fontsize=7.9, color="#1a1a1a")
        y -= 0.048

    save(fig, "01-alibaba-landscape.png")


# ============================================================
# 图 2：Nacos 注册发现与服务调用链路
# ============================================================
def fig2():
    fig, ax = new_ax(12.8, 9.4)
    ax.text(0.5, 0.977, "Nacos 服务注册与发现：完整链路",
            ha="center", va="center", fontsize=16, fontweight="bold", color=C_MAIN)

    # ---- 三个角色 ----
    box(ax, 0.05, 0.745, 0.24, 0.160, "", C_MAIN_L, C_MAIN, lw=1.8)
    ax.text(0.17, 0.868, "alibaba-consumer", ha="center", va="center",
            fontsize=10.5, fontweight="bold", color=C_MAIN)
    ax.text(0.17, 0.788, "端口 19302\n@FeignClient(name=\"alibaba-provider\")",
            ha="center", va="center", fontsize=8.2, color="#1a1a1a", linespacing=1.55)

    box(ax, 0.38, 0.745, 0.24, 0.160, "", C_TEAL_L, C_TEAL, lw=1.8)
    ax.text(0.50, 0.868, "Nacos Server", ha="center", va="center",
            fontsize=10.5, fontweight="bold", color=C_TEAL)
    ax.text(0.50, 0.788, "端口 8848 (HTTP) + 9848 (gRPC)\nnamespace=public, group=DEFAULT_GROUP",
            ha="center", va="center", fontsize=8.2, color="#1a1a1a", linespacing=1.55)

    box(ax, 0.71, 0.745, 0.24, 0.160, "", C_GREEN_L, C_GREEN, lw=1.8)
    ax.text(0.83, 0.868, "alibaba-provider", ha="center", va="center",
            fontsize=10.5, fontweight="bold", color=C_GREEN)
    ax.text(0.83, 0.788, "端口 19301\n@SentinelResource 资源 orderCreate",
            ha="center", va="center", fontsize=8.2, color="#1a1a1a", linespacing=1.55)

    # 注册 / 订阅箭头
    arrow(ax, (0.29, 0.860), (0.375, 0.860), "① 注册实例", color=C_TEAL, lw=1.8)
    arrow(ax, (0.625, 0.860), (0.705, 0.860), "② 提供实例列表", color=C_TEAL, lw=1.8)
    arrow(ax, (0.29, 0.752), (0.705, 0.752), "", color=C_TEAL, lw=1.5, rad=0.22)
    ax.text(0.50, 0.706, "③ 订阅变更（长轮询推送变更）",
            ha="center", va="center", fontsize=8.4, color=C_TEAL, zorder=5,
            bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="none", alpha=0.96))

    # 调用链路
    ax.text(0.50, 0.665, "④ 实际调用：Feign → LoadBalancer → 选实例 → HTTP",
            ha="center", va="center", fontsize=10, fontweight="bold", color=C_ACCENT)
    arrow(ax, (0.17, 0.697), (0.83, 0.697), "", color=C_ACCENT, lw=2.0)

    # ---- 左侧：注册内容 ----
    ax.add_patch(FancyBboxPatch((0.03, 0.315), 0.46, 0.295,
                                boxstyle="round,pad=0.008,rounding_size=0.012",
                                linewidth=1.6, edgecolor=C_TEAL, facecolor="#ffffff", zorder=1))
    ax.text(0.05, 0.582, "① 注册的实例信息（Nacos 实例列表实测）",
            fontsize=10, fontweight="bold", color=C_TEAL)
    ax.text(0.05, 0.532,
            "服务名: DEFAULT_GROUP@@alibaba-provider\n"
            "实例:   192.168.1.11:19301\n"
            "weight=1.0  healthy=true  enabled=true\n"
            "ephemeral=true（临时实例，心跳 5s / 超时 15s）\n"
            "metadata: preserved.register.source=SPRING_CLOUD",
            ha="left", va="top", fontsize=8.3, color="#1a1a1a", linespacing=1.6,
            family="Microsoft YaHei")

    # ---- 右侧：调用证据 ----
    ax.add_patch(FancyBboxPatch((0.51, 0.315), 0.46, 0.295,
                                boxstyle="round,pad=0.008,rounding_size=0.012",
                                linewidth=1.6, edgecolor=C_ACCENT, facecolor="#ffffff", zorder=1))
    ax.text(0.53, 0.582, "④ 服务发现的直接证据（consumer 日志）",
            fontsize=10, fontweight="bold", color=C_ACCENT)
    ax.text(0.53, 0.532,
            "For 'alibaba-provider' URL not provided.\n"
            "  Will try picking an instance via load-balancing.\n"
            "\n"
            "Feign 降级日志里的目标地址：\n"
            "  [500] during [POST] to\n"
            "  [http://alibaba-provider/provider/orders/error]\n"
            "\n"
            "★ 地址是【服务名】不是 IP —— 证明走的是服务发现",
            ha="left", va="top", fontsize=8.3, color="#1a1a1a", linespacing=1.55,
            family="Microsoft YaHei")

    # ---- 底部：坑 ----
    ax.add_patch(FancyBboxPatch((0.03, 0.030), 0.94, 0.270,
                                boxstyle="round,pad=0.008,rounding_size=0.012",
                                linewidth=1.8, edgecolor=C_RED, facecolor=C_RED_L, zorder=1))
    ax.text(0.05, 0.272, "★ 实测踩到的坑：Nacos 2.x 的注册走 gRPC，不是 HTTP",
            fontsize=10.2, fontweight="bold", color=C_RED)
    ax.text(0.05, 0.232,
            "★ 现象：HTTP 8848 完全正常，但应用启动报\n"
            "    NacosException: Client not connected, current status:STARTING\n"
            "    at NamingGrpcClientProxy.doRegisterServiceForEphemeral\n"
            "\n"
            "★ 根因：Nacos 2.x 的服务注册改用 gRPC（端口 9848 = 8848 + 1000），\n"
            "  客户端在 STARTING 状态就发起注册 → 失败 → 整个应用启动失败。\n"
            "★ 排查要点：只用 HTTP 接口（如 /v1/ns/instance/list）测试【通】不代表能用，\n"
            "  必须确认 gRPC 端口 9848 也可达。",
            ha="left", va="top", fontsize=8.1, color="#1a1a1a", linespacing=1.55)

    save(fig, "02-nacos-discovery.png")


# ============================================================
# 图 3：Nacos 配置中心动态刷新
# ============================================================
def fig3():
    fig, ax = new_ax(12.8, 9.4)
    ax.text(0.5, 0.977, "Nacos 配置中心：动态刷新全链路",
            ha="center", va="center", fontsize=16, fontweight="bold", color=C_MAIN)

    # ---- 时序 ----
    steps = [
        ("T0", "应用启动", "从 Nacos 拉取配置\n(spring.config.import)", C_MAIN),
        ("T1", "建立监听", "NacosContextRefresher\nListening config: dataId=...", C_TEAL),
        ("T2", "配置变更", "控制台/API 修改配置\nNacos 持久化并记录变更", C_ACCENT),
        ("T3", "长轮询感知", "客户端长轮询发现\nmd5 变化 → 拉取新内容", C_PURPLE),
        ("T4", "刷新 Environment", "Refresh keys changed:\n[demo.greeting, demo.order-prefix, ...]", C_AMBER),
        ("T5", "Bean 重建", "@RefreshScope Bean 销毁重建\n重新注入 @Value", C_GREEN),
        ("T6", "业务生效", "接口返回新值\n零重启", C_RED),
    ]
    n = len(steps)
    for i, (tag, title, detail, ec) in enumerate(steps):
        x = 0.035 + i * 0.135
        box(ax, x, 0.700, 0.115, 0.145, "", "#ffffff", ec, lw=1.6)
        ax.text(x + 0.0575, 0.815, tag, ha="center", va="center",
                fontsize=9.5, fontweight="bold", color=ec)
        ax.text(x + 0.0575, 0.775, title, ha="center", va="center",
                fontsize=8.4, fontweight="bold", color="#1a1a1a")
        ax.text(x + 0.0575, 0.718, detail, ha="center", va="center",
                fontsize=6.9, color="#444444", linespacing=1.45)
        if i < n - 1:
            arrow(ax, (x + 0.117, 0.7725), (x + 0.133, 0.7725), "", color=C_GRAY, lw=1.4)

    # ---- 实测证据 ----
    ax.add_patch(FancyBboxPatch((0.03, 0.375), 0.46, 0.275,
                                boxstyle="round,pad=0.008,rounding_size=0.012",
                                linewidth=1.6, edgecolor=C_GREEN, facecolor="#ffffff", zorder=1))
    ax.text(0.05, 0.622, "实测证据：刷新前后对比",
            fontsize=10.2, fontweight="bold", color=C_GREEN)
    ax.text(0.05, 0.575,
            "【刷新前】\n"
            "  greeting    = 默认问候\n"
            "  orderPrefix = ORD-DEFAULT\n"
            "  timeoutMs   = 3000\n"
            "  beanCreatedAt = 1796867715400\n"
            "\n"
            "【刷新后】\n"
            "  greeting    = 你好，Nacos 动态刷新！\n"
            "  orderPrefix = NACOS-DYNAMIC-\n"
            "  timeoutMs   = 8888\n"
            "  beanCreatedAt = 1796867802806   ← 变了！Bean 被重建",
            ha="left", va="top", fontsize=8.2, color="#1a1a1a", linespacing=1.6,
            family="Microsoft YaHei")

    ax.add_patch(FancyBboxPatch((0.51, 0.375), 0.46, 0.275,
                                boxstyle="round,pad=0.008,rounding_size=0.012",
                                linewidth=1.6, edgecolor=C_PURPLE, facecolor="#ffffff", zorder=1))
    ax.text(0.53, 0.622, "实测证据：日志链路 + 业务影响",
            fontsize=10.2, fontweight="bold", color=C_PURPLE)
    ax.text(0.53, 0.575,
            "【provider 日志】\n"
            "  NacosContextRefresher - Receive Nacos config change:\n"
            "      dataId=alibaba-provider.yaml, group=DEFAULT_GROUP\n"
            "  RefreshEventListener - Refresh keys changed:\n"
            "      [demo.timeout-ms, demo.greeting, demo.order-prefix]\n"
            "\n"
            "【业务影响】订单号前缀随之改变\n"
            "  刷新前: ORD-DEFAULTu9-1796867772172\n"
            "  刷新后: NACOS-DYNAMIC-u9-1796867802842",
            ha="left", va="top", fontsize=8.0, color="#1a1a1a", linespacing=1.6,
            family="Microsoft YaHei")

    # ---- 底部坑 ----
    ax.add_patch(FancyBboxPatch((0.03, 0.055), 0.94, 0.275,
                                boxstyle="round,pad=0.008,rounding_size=0.012",
                                linewidth=1.8, edgecolor=C_RED, facecolor=C_RED_L, zorder=1))
    ax.text(0.05, 0.302, "★ 两个把应用直接卡在启动阶段的问题（Spring Boot 3.x）",
            fontsize=10.2, fontweight="bold", color=C_RED)

    box(ax, 0.05, 0.115, 0.42, 0.165, "", "#ffffff", C_RED, lw=1.5)
    ax.text(0.26, 0.255, "坑 1：spring.config.import 路径写错层级", ha="center", va="center",
            fontsize=9.0, fontweight="bold", color=C_RED)
    ax.text(0.068, 0.225,
            "[X] spring.cloud.config.import   （错误）\n"
            "[OK] spring.config.import         （正确）\n"
            "\n"
            "写错的报错：\n"
            "  No spring.config.import property has been defined",
            ha="left", va="top", fontsize=7.8, color="#1a1a1a", linespacing=1.5,
            family="Microsoft YaHei")

    box(ax, 0.525, 0.115, 0.42, 0.165, "", "#ffffff", C_RED, lw=1.5)
    ax.text(0.735, 0.255, "坑 2：占位符用了早期不可用的属性", ha="center", va="center",
            fontsize=9.0, fontweight="bold", color=C_RED)
    ax.text(0.543, 0.225,
            "[X] optional:nacos:${spring.application.name}.${file-extension}\n"
            "[OK] optional:nacos:${spring.application.name}.yaml\n"
            "\n"
            "写错的报错：\n"
            "  IllegalArgumentException: illegal URI:\n"
            "    http://.../alibaba-provider.${file-extension}",
            ha="left", va="top", fontsize=7.8, color="#1a1a1a", linespacing=1.5,
            family="Microsoft YaHei")

    save(fig, "03-nacos-config-refresh.png")


# ============================================================
# 图 4：Sentinel 流量治理体系
# ============================================================
def fig4():
    fig, ax = new_ax(12.8, 9.8)
    ax.text(0.5, 0.977, "Sentinel 流量治理：三种能力与实测数据",
            ha="center", va="center", fontsize=16, fontweight="bold", color=C_MAIN)

    # ==================== 流控 ====================
    ax.add_patch(FancyBboxPatch((0.03, 0.585), 0.30, 0.335,
                                boxstyle="round,pad=0.008,rounding_size=0.012",
                                linewidth=1.8, edgecolor=C_RED, facecolor=C_RED_L, zorder=1))
    ax.text(0.18, 0.885, "① 流控 FlowRule", ha="center", va="center",
            fontsize=11, fontweight="bold", color=C_RED)
    ax.text(0.18, 0.840, "保护资源不被压垮", ha="center", va="center",
            fontsize=8.6, color="#1a1a1a")
    # 柱状图
    base_y = 0.660
    for i, h in enumerate([1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0]):
        col = C_GREEN if h else C_RED
        ax.add_patch(Rectangle((0.055 + i * 0.0225, base_y), 0.017, 0.13 * h,
                               linewidth=0, facecolor=col, zorder=3))
    ax.plot([0.045, 0.325], [base_y + 0.13, base_y + 0.13], color=C_GRAY, lw=1.0, zorder=4)
    ax.text(0.185, base_y + 0.145, "QPS 阈值 = 5", ha="center", va="bottom",
            fontsize=8.4, fontweight="bold", color=C_RED)
    for i in range(12):
        ax.text(0.0635 + i * 0.0225, base_y - 0.022, str(i + 1), ha="center", va="top",
                fontsize=6.2, color=C_GRAY, rotation=90)
    ax.text(0.185, base_y - 0.075,
            "前 5 次 CREATED，第 6 次起 BLOCKED_BY_SENTINEL\n"
            "Dashboard 指标：passQps=5  blockQps=3  successQps=5",
            ha="center", va="top", fontsize=7.9, color="#1a1a1a", linespacing=1.55)

    # ==================== 熔断 ====================
    ax.add_patch(FancyBboxPatch((0.35, 0.585), 0.30, 0.335,
                                boxstyle="round,pad=0.008,rounding_size=0.012",
                                linewidth=1.8, edgecolor=C_AMBER, facecolor=C_AMBER_L, zorder=1))
    ax.text(0.50, 0.885, "② 熔断降级 DegradeRule", ha="center", va="center",
            fontsize=11, fontweight="bold", color=C_AMBER)
    ax.text(0.50, 0.840, "下游异常时快速失败", ha="center", va="center",
            fontsize=8.6, color="#1a1a1a")
    ax.text(0.50, 0.790,
            "RT 阈值 1000ms\n慢调用比例 ≥ 50%\n最小请求数 3\n统计窗口 10s\n熔断时长 5s",
            ha="center", va="top", fontsize=8.2, color="#1a1a1a", linespacing=1.6)
    ax.text(0.50, 0.640,
            "6 并发慢调用 → 5 次\nDEGRADED: DegradeException\nDashboard: rt=1500.0",
            ha="center", va="top", fontsize=7.9, color="#1a1a1a", linespacing=1.55)

    # ==================== 热点参数 ====================
    ax.add_patch(FancyBboxPatch((0.67, 0.585), 0.30, 0.335,
                                boxstyle="round,pad=0.008,rounding_size=0.012",
                                linewidth=1.8, edgecolor=C_PURPLE, facecolor=C_PURPLE_L, zorder=1))
    ax.text(0.82, 0.885, "③ 热点参数 ParamFlowRule", ha="center", va="center",
            fontsize=11, fontweight="bold", color=C_PURPLE)
    ax.text(0.82, 0.840, "只限特定参数值（热 key）", ha="center", va="center",
            fontsize=8.6, color="#1a1a1a")
    ax.text(0.82, 0.790,
            "资源 hotProduct\n参数索引 = 1 (productId)\n"
            "默认阈值 100 QPS\n热点值 hot-1 单独 1 QPS",
            ha="center", va="top", fontsize=8.2, color="#1a1a1a", linespacing=1.6)
    # 对比条
    ax.text(0.72, 0.640, "hot-1:  第1次 HOT，其余 HOT_BLOCKED",
            ha="left", va="top", fontsize=7.9, color=C_RED)
    ax.text(0.72, 0.612, "cold-9: 4 次全部 HOT（走默认阈值）",
            ha="left", va="top", fontsize=7.9, color=C_GREEN)

    # ==================== 异常处理路径 ====================
    ax.add_patch(FancyBboxPatch((0.03, 0.245), 0.94, 0.295,
                                boxstyle="round,pad=0.008,rounding_size=0.012",
                                linewidth=1.6, edgecolor=C_MAIN, facecolor=C_MAIN_L, zorder=1))
    ax.text(0.05, 0.512, "@SentinelResource 的三条异常处理路径（实测区分）",
            fontsize=10.5, fontweight="bold", color=C_MAIN)

    paths = [
        ("blockHandler", "限流/熔断/授权拦截", "BlockException",
         "FlowException / DegradeException / AuthorityException", C_RED,
         "第 6 次 QPS 限流 → status=BLOCKED_BY_SENTINEL"),
        ("fallback", "业务异常", "Throwable",
         "任何业务异常（IllegalStateException 等）", C_ACCENT,
         "alwaysFail → status=FALLBACK: IllegalStateException"),
        ("Feign fallbackFactory", "下游调用失败", "FeignException",
         "Feign 侧的统一降级入口", C_PURPLE,
         "下游 500 → status=FEIGN_FALLBACK: InternalServerError"),
    ]
    for i, (name, when, exc, detail, ec, evidence) in enumerate(paths):
        y = 0.415 - i * 0.082
        box(ax, 0.05, y, 0.155, 0.062, "", "#ffffff", ec, lw=1.5)
        ax.text(0.1275, y + 0.031, name, ha="center", va="center",
                fontsize=8.6, fontweight="bold", color=ec)
        ax.text(0.215, y + 0.031, "触发条件：" + when, ha="left", va="center",
                fontsize=8.0, color="#1a1a1a")
        ax.text(0.215, y + 0.008, "参数类型：" + exc, ha="left", va="center",
                fontsize=7.6, color=C_GRAY, family="Microsoft YaHei")
        ax.text(0.505, y + 0.031, detail, ha="left", va="center",
                fontsize=7.9, color="#1a1a1a")
        ax.text(0.505, y + 0.006, evidence, ha="left", va="center",
                fontsize=7.7, color=ec, family="Microsoft YaHei")

    # ==================== 底部坑 ====================
    ax.add_patch(FancyBboxPatch((0.03, 0.045), 0.94, 0.165,
                                boxstyle="round,pad=0.008,rounding_size=0.012",
                                linewidth=1.8, edgecolor=C_RED, facecolor=C_RED_L, zorder=1))
    ax.text(0.05, 0.182, "★ Sentinel 1.8.8 的两个高频坑",
            fontsize=10.2, fontweight="bold", color=C_RED)
    ax.text(0.05, 0.140,
            "坑 1：RT 熔断的 count 是【RT 阈值(毫秒)】不是比例！  "
            "源码：maxAllowedRt = Math.round(rule.getCount())，比例要用 slowRatioThreshold。\n"
            "坑 2：RT 熔断的统计窗口必须 > 单次请求耗时！  "
            "SlowRequestLeapArray 只有 1 个桶，窗口太小则慢请求分散在不同桶，永远攒不够 minRequestAmount。",
            ha="left", va="top", fontsize=8.1, color="#1a1a1a", linespacing=1.65)

    save(fig, "04-sentinel-governance.png")


# ============================================================
# 图 5：资源名模型与 Sentinel 规则匹配
# ============================================================
def fig5():
    fig, ax = new_ax(12.8, 9.4)
    ax.text(0.5, 0.977, "Sentinel 资源名模型：规则为什么“不生效”",
            ha="center", va="center", fontsize=16, fontweight="bold", color=C_MAIN)

    # ---- 三类资源 ----
    ax.add_patch(FancyBboxPatch((0.03, 0.575), 0.94, 0.335,
                                boxstyle="round,pad=0.008,rounding_size=0.012",
                                linewidth=1.6, edgecolor=C_MAIN, facecolor=C_MAIN_L, zorder=1))
    ax.text(0.05, 0.882, "三类资源名（Dashboard 实测可见）",
            fontsize=10.5, fontweight="bold", color=C_MAIN)

    items = [
        ("① @SentinelResource 自定义名", "orderCreate\nslowQuery\nhotProduct\nconsumerInvoke",
         "由代码显式指定，最可控\n规则要与之字面一致", C_TEAL, C_TEAL_L),
        ("② URL 资源名（Web 拦截器生成）", "/provider/orders/protected\n/provider/orders/hot\n/provider/orders/slow",
         "Sentinel Web 拦截器按 URL 自动生成\n所有 HTTP 入口自动受保护", C_ACCENT, C_ACCENT_L),
        ("③ Feign 资源名（自动生成）", "POST http://alibaba-provider/\n    provider/orders/protected",
         "feign.circuitbreaker.enabled=true 时\n由 SentinelFeign 生成，形态类似 URL", C_PURPLE, C_PURPLE_L),
    ]
    for i, (title, names, desc, ec, fc) in enumerate(items):
        x = 0.05 + i * 0.305
        box(ax, x, 0.605, 0.285, 0.245, "", fc, ec, lw=1.6)
        ax.text(x + 0.1425, 0.822, title, ha="center", va="center",
                fontsize=8.8, fontweight="bold", color=ec)
        ax.text(x + 0.0175, 0.782, names, ha="left", va="top",
                fontsize=7.7, color="#1a1a1a", linespacing=1.5, family="Microsoft YaHei")
        ax.text(x + 0.0175, 0.678, desc, ha="left", va="top",
                fontsize=7.5, color=C_GRAY, linespacing=1.5)

    # ---- 规则匹配 ----
    ax.add_patch(FancyBboxPatch((0.03, 0.315), 0.46, 0.225,
                                boxstyle="round,pad=0.008,rounding_size=0.012",
                                linewidth=1.6, edgecolor=C_GREEN, facecolor=C_GREEN_L, zorder=1))
    ax.text(0.05, 0.512, "规则如何匹配资源", fontsize=10, fontweight="bold", color=C_GREEN)
    ax.text(0.05, 0.465,
            "FlowRuleManager.loadRules(rules) 按 resource 字符串【精确匹配】。\n"
            "@SentinelResource(value = \"orderCreate\") 与\n"
            "FlowRule(resource = \"orderCreate\") 必须一字不差。\n"
            "★ 字符串对不上 → 规则完全不生效，且【没有任何报错】。",
            ha="left", va="top", fontsize=8.2, color="#1a1a1a", linespacing=1.6)

    # ---- 两侧独立 ----
    ax.add_patch(FancyBboxPatch((0.51, 0.315), 0.46, 0.225,
                                boxstyle="round,pad=0.008,rounding_size=0.012",
                                linewidth=1.6, edgecolor=C_RED, facecolor=C_RED_L, zorder=1))
    ax.text(0.53, 0.512, "★ 消费侧与提供侧的规则是独立的", fontsize=10, fontweight="bold", color=C_RED)
    ax.text(0.53, 0.465,
            "provider 侧 orderCreate（QPS=5）限制【进入 provider 的请求】；\n"
            "consumer 侧 consumerInvoke（QPS=8）限制【consumer 发出的调用】。\n"
            "两者是不同资源名，各自独立计数。\n"
            "★ FlowRuleManager 是 JVM 内静态单例，跨进程不共享。",
            ha="left", va="top", fontsize=8.2, color="#1a1a1a", linespacing=1.6)

    # ---- 底部：Dashboard 指标 ----
    ax.add_patch(FancyBboxPatch((0.03, 0.045), 0.94, 0.235,
                                boxstyle="round,pad=0.008,rounding_size=0.012",
                                linewidth=1.6, edgecolor=C_GRAY, facecolor="#fbfbfb", zorder=1))
    ax.text(0.05, 0.252, "Dashboard 实时指标（queryTopResourceMetric.json 实测输出）",
            fontsize=10.2, fontweight="bold", color=C_MAIN)
    ax.text(0.05, 0.212,
            "资源=orderCreate            passQps=5   blockQps=3   successQps=5   exceptionQps=0\n"
            "资源=hotProduct             passQps=1   blockQps=3   successQps=1\n"
            "资源=slowQuery              passQps=6   successQps=0  rt=1500.0\n"
            "资源=/provider/orders/protected  passQps=8   （URL 资源，独立统计）",
            ha="left", va="top", fontsize=8.2, color="#1a1a1a", linespacing=1.7,
            family="Microsoft YaHei")
    ax.text(0.05, 0.072,
            "★ passQps 与配置的阈值一一对应（5 / 1 / 8），"
            "这是「规则确实生效」最直接的旁证 —— 不需要看业务日志。",
            ha="left", va="top", fontsize=8.4, color=C_GREEN, fontweight="bold")

    save(fig, "05-sentinel-resource-model.png")


# ============================================================
# 图 6：踩坑速查
# ============================================================
def fig6():
    fig, ax = new_ax(12.8, 9.8)
    ax.text(0.5, 0.977, "Spring Cloud Alibaba 踩坑速查（全部实测）",
            ha="center", va="center", fontsize=16, fontweight="bold", color=C_MAIN)

    # ---- 左：Nacos ----
    ax.add_patch(FancyBboxPatch((0.025, 0.395), 0.475, 0.545,
                                boxstyle="round,pad=0.008,rounding_size=0.012",
                                linewidth=1.8, edgecolor=C_TEAL, facecolor=C_TEAL_L, zorder=1))
    ax.text(0.2625, 0.908, "Nacos 相关", ha="center", va="center",
            fontsize=11, fontweight="bold", color=C_TEAL)

    nacos_items = [
        ("1. spring.config.import 路径",
         "[X] spring.cloud.config.import\n[OK] spring.config.import",
         "写错 → No spring.config.import\nproperty has been defined"),
        ("2. 占位符只能用早期就绪的属性",
         "[X] ${spring.application.name}.${file-extension}\n[OK] ${spring.application.name}.yaml",
         "写错 → IllegalArgumentException:\nillegal URI"),
        ("3. 注册走 gRPC 不是 HTTP",
         "需确认 8848 与 9848 都可达",
         "只通 8848 → Client not connected,\ncurrent status:STARTING"),
        ("4. 服务名必须三方一致",
         "nacos.discovery.service\n= @FeignClient(name)\n= 目标服务名",
         "不一致 → Feign 找不到实例\n(No instances available)"),
    ]
    y = 0.860
    for title, fix, symptom in nacos_items:
        ax.text(0.045, y, "● " + title, ha="left", va="top",
                fontsize=8.8, fontweight="bold", color=C_TEAL)
        ax.text(0.055, y - 0.024, fix, ha="left", va="top",
                fontsize=7.4, color="#1a1a1a", linespacing=1.45, family="Microsoft YaHei")
        ax.text(0.055, y - 0.088, "症状: " + symptom.replace("\n", " "),
                ha="left", va="top", fontsize=7.3, color=C_RED)
        y -= 0.113

    # ---- 右：Sentinel ----
    ax.add_patch(FancyBboxPatch((0.50, 0.395), 0.475, 0.545,
                                boxstyle="round,pad=0.008,rounding_size=0.012",
                                linewidth=1.8, edgecolor=C_RED, facecolor=C_RED_L, zorder=1))
    ax.text(0.7375, 0.908, "Sentinel 相关", ha="center", va="center",
            fontsize=11, fontweight="bold", color=C_RED)

    sentinel_items = [
        ("1. RT 熔断 count 是毫秒不是比例",
         ".setCount(1000)\n.setSlowRatioThreshold(0.5)",
         "写错 → 熔断永不触发"),
        ("2. 统计窗口必须 > 请求耗时",
         ".setStatIntervalMs(10000)",
         "写错 → 慢请求分散在不同桶，\n永远攒不够 minRequestAmount"),
        ("3. 规则类只有无参/单参构造器",
         "new FlowRule(\"res\")\n  .setGrade(...).setCount(...)",
         "写错 → 编译不过\n(1.8.x 重构为链式 setter)"),
        ("4. 热点参数的全局阈值要宽松",
         ".setCount(100)  // 非热点值走它",
         "写错 → 所有参数值都被限流"),
        ("5. ParamFlowItem 在独立 jar",
         "sentinel-parameter-flow-control",
         "只引 sentinel-core → 编译不过"),
        ("6. Feign fallback 需开熔断器",
         "feign.circuitbreaker.enabled=true",
         "写错 → fallbackFactory 永不执行"),
    ]
    y = 0.860
    for title, fix, symptom in sentinel_items:
        ax.text(0.52, y, "● " + title, ha="left", va="top",
                fontsize=8.6, fontweight="bold", color=C_RED)
        ax.text(0.53, y - 0.022, fix, ha="left", va="top",
                fontsize=7.3, color="#1a1a1a", linespacing=1.4, family="Microsoft YaHei")
        ax.text(0.53, y - 0.070, "症状: " + symptom.replace("\n", " "),
                ha="left", va="top", fontsize=7.2, color=C_RED)
        y -= 0.079

    # ---- 底部 ----
    ax.add_patch(FancyBboxPatch((0.025, 0.045), 0.95, 0.315,
                                boxstyle="round,pad=0.008,rounding_size=0.012",
                                linewidth=1.6, edgecolor=C_GRAY, facecolor="#fbfbfb", zorder=1))
    ax.text(0.045, 0.332, "验证环境与核心结论",
            fontsize=10.5, fontweight="bold", color=C_MAIN)
    ax.text(0.045, 0.288,
            "环境：麒麟 V10 · JDK 21.0.2 · Maven 3.9.9 · Nacos 2.4.3（standalone，内嵌 derby）\n"
            "      Sentinel 1.8.8（Dashboard 1.8.8）· Spring Cloud Alibaba 2023.0.3.2\n"
            "      nacos-client 2.4.2 · sentinel-core 1.8.8 · Spring Cloud 2023.0.6 · Boot 3.2.12",
            ha="left", va="top", fontsize=8.4, color="#1a1a1a", linespacing=1.6)

    ax.text(0.045, 0.192,
            "核心结论：\n"
            "① Spring Boot 3.x 必须用 spring.config.import 拉 Nacos 配置，bootstrap.yml 机制已移除\n"
            "② Nacos 2.x 注册走 gRPC(9848)，只通 HTTP(8848) 不够 —— 这是启动失败的隐蔽根因\n"
            "③ Sentinel 的规则靠【资源名字符串】精确匹配，对不上就静默失效\n"
            "④ RT 熔断的两个参数（毫秒阈值 / 慢调用比例）必须分开设置，且统计窗口要够大",
            ha="left", va="top", fontsize=8.4, color="#1a1a1a", linespacing=1.65)

    save(fig, "06-alibaba-pitfalls.png")


if __name__ == "__main__":
    fig1()
    fig2()
    fig3()
    fig4()
    fig5()
    fig6()
    print("ALL DONE")
