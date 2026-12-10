#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""图 3：Nacos 配置中心动态刷新（重排版）"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "images")
os.makedirs(OUT, exist_ok=True)

C_MAIN = "#1f4e79"; C_MAIN_L = "#e8f1f9"
C_ACCENT = "#c55a11"; C_ACCENT_L = "#fdf0e6"
C_GREEN = "#2e7d32"; C_GREEN_L = "#eaf5ea"
C_PURPLE = "#6a3d9a"; C_PURPLE_L = "#f0e9f7"
C_RED = "#c62828"; C_RED_L = "#fdeaea"
C_TEAL = "#00796b"; C_TEAL_L = "#e0f2f1"
C_GRAY = "#5a5a5a"
C_AMBER = "#bf9000"; C_AMBER_L = "#fff8e1"

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

fig, ax = plt.subplots(figsize=(13.0, 9.6))
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")

ax.text(0.5, 0.977, "Nacos 配置中心：动态刷新全链路",
        ha="center", va="center", fontsize=16, fontweight="bold", color=C_MAIN)

# ==================== 顶部：7 步时间轴 ====================
steps = [
    ("T0", "应用启动", "从 Nacos 拉取配置\nspring.config.import", C_MAIN),
    ("T1", "建立监听", "NacosContextRefresher\nListening config: dataId=...", C_TEAL),
    ("T2", "配置变更", "控制台 / API 修改\nNacos 持久化变更", C_ACCENT),
    ("T3", "长轮询感知", "客户端长轮询发现\nmd5 变化 → 拉取新内容", C_PURPLE),
    ("T4", "刷新 Environment", "Refresh keys changed:\n[demo.greeting, demo.order-prefix]", C_AMBER),
    ("T5", "Bean 重建", "@RefreshScope Bean\n销毁并重新注入 @Value", C_GREEN),
    ("T6", "业务生效", "接口返回新值\n零重启", C_RED),
]
n = len(steps)
w = 0.128
gap = (0.94 - n * w) / (n - 1)
for i, (tag, title, detail, ec) in enumerate(steps):
    x = 0.03 + i * (w + gap)
    # 阶段框
    ax.add_patch(FancyBboxPatch((x, 0.700), w, 0.185,
                                 boxstyle="round,pad=0.006,rounding_size=0.010",
                                 linewidth=1.6, edgecolor=ec, facecolor="#ffffff", zorder=2))
    ax.text(x + w / 2, 0.855, tag, ha="center", va="center",
            fontsize=9.8, fontweight="bold", color=ec, zorder=3)
    ax.text(x + w / 2, 0.808, title, ha="center", va="center",
            fontsize=8.6, fontweight="bold", color="#1a1a1a", zorder=3)
    ax.text(x + w / 2, 0.740, detail, ha="center", va="center",
            fontsize=6.9, color="#444444", linespacing=1.5, zorder=3)
    if i < n - 1:
        ax.add_patch(FancyArrowPatch((x + w + 0.004, 0.7925), (x + w + gap - 0.004, 0.7925),
                                     arrowstyle="-|>", mutation_scale=11,
                                     linewidth=1.4, color=C_GRAY, zorder=4))

# ==================== 左：刷新前后对比 ====================
ax.add_patch(FancyBboxPatch((0.03, 0.345), 0.44, 0.300,
                             boxstyle="round,pad=0.008,rounding_size=0.012",
                             linewidth=1.6, edgecolor=C_GREEN, facecolor="#ffffff", zorder=1))
ax.text(0.05, 0.612, "实测证据：刷新前后对比",
        fontsize=10.2, fontweight="bold", color=C_GREEN)
ax.text(0.05, 0.572, "【刷新前】",
        ha="left", va="top", fontsize=8.6, fontweight="bold", color=C_GRAY)
ax.text(0.25, 0.572, "【刷新后】",
        ha="left", va="top", fontsize=8.6, fontweight="bold", color=C_GREEN)

ax.text(0.05, 0.542,
        "greeting      = 默认问候\n"
        "orderPrefix   = ORD-DEFAULT\n"
        "timeoutMs     = 3000\n"
        "beanCreatedAt = 1796867715400",
        ha="left", va="top", fontsize=7.9, color="#1a1a1a", linespacing=1.62)

ax.text(0.25, 0.542,
        "greeting      = 你好，Nacos 动态刷新！\n"
        "orderPrefix   = NACOS-DYNAMIC-\n"
        "timeoutMs     = 8888\n"
        "beanCreatedAt = 1796867802806",
        ha="left", va="top", fontsize=7.9, color="#1a1a1a", linespacing=1.62)

ax.text(0.25, 0.432, "↑ 变了！Bean 被重建",
        ha="left", va="top", fontsize=7.9, fontweight="bold", color=C_GREEN)

# ==================== 右：日志链路 + 业务影响 ====================
ax.add_patch(FancyBboxPatch((0.50, 0.345), 0.47, 0.300,
                             boxstyle="round,pad=0.008,rounding_size=0.012",
                             linewidth=1.6, edgecolor=C_PURPLE, facecolor="#ffffff", zorder=1))
ax.text(0.52, 0.612, "实测证据：日志链路 + 业务影响",
        fontsize=10.2, fontweight="bold", color=C_PURPLE)
ax.text(0.52, 0.570,
        "【provider 日志】\n"
        "  NacosContextRefresher - Receive Nacos config change:\n"
        "      dataId=alibaba-provider.yaml, group=DEFAULT_GROUP\n"
        "  RefreshEventListener - Refresh keys changed:\n"
        "      [demo.timeout-ms, demo.greeting, demo.order-prefix]\n"
        "\n"
        "【业务影响】订单号前缀随之改变\n"
        "  刷新前: ORD-DEFAULTu9-1796867772172\n"
        "  刷新后: NACOS-DYNAMIC-u9-1796867802842",
        ha="left", va="top", fontsize=8.1, color="#1a1a1a", linespacing=1.55)

# ==================== 底部：两个坑 ====================
ax.add_patch(FancyBboxPatch((0.03, 0.025), 0.94, 0.285,
                             boxstyle="round,pad=0.008,rounding_size=0.012",
                             linewidth=1.8, edgecolor=C_RED, facecolor=C_RED_L, zorder=1))
ax.text(0.05, 0.280, "★ 两个把应用直接卡在启动阶段的问题（Spring Boot 3.x）",
        fontsize=10.4, fontweight="bold", color=C_RED)

ax.add_patch(FancyBboxPatch((0.05, 0.042), 0.42, 0.220,
                             boxstyle="round,pad=0.006,rounding_size=0.010",
                             linewidth=1.5, edgecolor=C_RED, facecolor="#ffffff", zorder=2))
ax.text(0.26, 0.235, "坑 1：spring.config.import 路径写错层级",
        ha="center", va="center", fontsize=9.2, fontweight="bold", color=C_RED, zorder=3)
ax.text(0.068, 0.200,
        "[X]  spring.cloud.config.import   (错误)\n"
        "[OK] spring.config.import         (正确)\n"
        "\n"
        "写错时的报错：\n"
        "  No spring.config.import property has been defined\n"
        "  Add a spring.config.import=nacos: property to your configuration.",
        ha="left", va="top", fontsize=7.7, color="#1a1a1a", linespacing=1.55, zorder=3)

ax.add_patch(FancyBboxPatch((0.525, 0.042), 0.42, 0.220,
                             boxstyle="round,pad=0.006,rounding_size=0.010",
                             linewidth=1.5, edgecolor=C_RED, facecolor="#ffffff", zorder=2))
ax.text(0.735, 0.235, "坑 2：占位符用了早期不可用的属性",
        ha="center", va="center", fontsize=9.2, fontweight="bold", color=C_RED, zorder=3)
ax.text(0.543, 0.200,
        "[X]  optional:nacos:${spring.application.name}.${file-extension}\n"
        "[OK] optional:nacos:${spring.application.name}.yaml\n"
        "\n"
        "写错时的报错：\n"
        "  IllegalArgumentException: illegal URI:\n"
        "  http://.../alibaba-provider.${file-extension}\n"
        "  ★ 只有 spring.application.name 这类【早期就绪】属性才能做占位符",
        ha="left", va="top", fontsize=7.7, color="#1a1a1a", linespacing=1.55, zorder=3)

path = os.path.join(OUT, "03-nacos-config-refresh.png")
fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
plt.close(fig)
print("saved: 03-nacos-config-refresh.png")
