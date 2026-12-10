#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""图 4：Sentinel 流量治理（重排版）"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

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

fig, ax = plt.subplots(figsize=(13.0, 10.2))
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")

ax.text(0.5, 0.980, "Sentinel 流量治理：三种能力与实测数据",
        ha="center", va="center", fontsize=16, fontweight="bold", color=C_MAIN)

# ==================== 三栏 ====================
TOP = 0.905
BOT = 0.455
H = TOP - BOT
W = 0.30
xs = [0.03, 0.35, 0.67]

# ---------- ① 流控 ----------
x = xs[0]
ax.add_patch(FancyBboxPatch((x, BOT), W, H,
                             boxstyle="round,pad=0.008,rounding_size=0.012",
                             linewidth=1.8, edgecolor=C_RED, facecolor=C_RED_L, zorder=1))
ax.text(x + W / 2, 0.878, "① 流控 FlowRule", ha="center", va="center",
        fontsize=11, fontweight="bold", color=C_RED)
ax.text(x + W / 2, 0.838, "保护资源不被压垮", ha="center", va="center",
        fontsize=8.6, color="#1a1a1a")
ax.text(x + W / 2, 0.806, "QPS 阈值 = 5", ha="center", va="center",
        fontsize=9.2, fontweight="bold", color=C_RED)

base_y = 0.665
bar_w = 0.017
step = 0.0225
for i, h in enumerate([1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0]):
    col = C_GREEN if h else C_RED
    ax.add_patch(Rectangle((x + 0.018 + i * step, base_y), bar_w, 0.105 * h,
                           linewidth=0, facecolor=col, zorder=3))
ax.plot([x + 0.010, x + W - 0.010], [base_y + 0.105, base_y + 0.105],
        color=C_GRAY, lw=1.0, zorder=4)
for i in range(12):
    ax.text(x + 0.0265 + i * step, base_y - 0.012, str(i + 1), ha="center", va="top",
            fontsize=6.2, color=C_GRAY, rotation=90)
ax.text(x + W / 2, base_y - 0.078,
        "前 5 次 CREATED，第 6 次起 BLOCKED_BY_SENTINEL",
        ha="center", va="top", fontsize=7.8, color="#1a1a1a")
ax.text(x + W / 2, base_y - 0.115,
        "Dashboard: passQps=5  blockQps=3  successQps=5",
        ha="center", va="top", fontsize=7.7, color=C_GREEN, fontweight="bold")

# ---------- ② 熔断 ----------
x = xs[1]
ax.add_patch(FancyBboxPatch((x, BOT), W, H,
                             boxstyle="round,pad=0.008,rounding_size=0.012",
                             linewidth=1.8, edgecolor=C_AMBER, facecolor=C_AMBER_L, zorder=1))
ax.text(x + W / 2, 0.878, "② 熔断降级 DegradeRule", ha="center", va="center",
        fontsize=11, fontweight="bold", color=C_AMBER)
ax.text(x + W / 2, 0.842, "下游异常时快速失败", ha="center", va="center",
        fontsize=8.6, color="#1a1a1a")
ax.text(x + W / 2, 0.808,
        "RT 阈值 1000ms\n慢调用比例 ≥ 50%\n最小请求数 3\n统计窗口 10s\n熔断时长 5s",
        ha="center", va="top", fontsize=8.3, color="#1a1a1a", linespacing=1.8)
ax.text(x + W / 2, 0.610,
        "6 并发慢调用 → 5 次 DEGRADED: DegradeException",
        ha="center", va="center", fontsize=7.8, color="#1a1a1a")
ax.text(x + W / 2, 0.545,
        "Dashboard: passQps=6  successQps=0  rt=1500.0",
        ha="center", va="center", fontsize=7.7, color=C_AMBER, fontweight="bold")

# ---------- ③ 热点参数 ----------
x = xs[2]
ax.add_patch(FancyBboxPatch((x, BOT), W, H,
                             boxstyle="round,pad=0.008,rounding_size=0.012",
                             linewidth=1.8, edgecolor=C_PURPLE, facecolor=C_PURPLE_L, zorder=1))
ax.text(x + W / 2, 0.878, "③ 热点参数 ParamFlowRule", ha="center", va="center",
        fontsize=11, fontweight="bold", color=C_PURPLE)
ax.text(x + W / 2, 0.842, "只限特定参数值（热 key）", ha="center", va="center",
        fontsize=8.6, color="#1a1a1a")
ax.text(x + W / 2, 0.808,
        "资源 hotProduct\n参数索引 = 1 (productId)\n默认阈值 100 QPS\n热点值 hot-1 单独 1 QPS",
        ha="center", va="top", fontsize=8.3, color="#1a1a1a", linespacing=1.8)

# 对比两组条形
for gi, (label, vals, col) in enumerate([("hot-1", [1, 0, 0, 0], C_RED),
                                         ("cold-9", [1, 1, 1, 1], C_GREEN)]):
    bx = x + 0.035 + gi * 0.145
    ax.text(bx + 0.05, 0.640, label, ha="center", va="center",
            fontsize=8.4, fontweight="bold", color=col)
    for i, v in enumerate(vals):
        ax.add_patch(Rectangle((bx + i * 0.026, 0.545), 0.020, 0.062 * v,
                               linewidth=0, facecolor=col if v else "#e8e8e8", zorder=3))
    ax.text(bx + 0.05, 0.515, "被限流" if gi == 0 else "全部通过",
            ha="center", va="center", fontsize=7.4, color=col)

ax.text(x + W / 2, 0.478,
        "★ 非热点值走默认阈值 100 QPS，不受影响",
        ha="center", va="center", fontsize=7.8, color=C_GREEN, fontweight="bold")

# ==================== 异常处理路径 ====================
ax.add_patch(FancyBboxPatch((0.03, 0.198), 0.94, 0.222,
                             boxstyle="round,pad=0.008,rounding_size=0.012",
                             linewidth=1.6, edgecolor=C_MAIN, facecolor=C_MAIN_L, zorder=1))
ax.text(0.05, 0.392, "@SentinelResource 的三条异常处理路径（实测区分）",
        fontsize=10.5, fontweight="bold", color=C_MAIN)

paths = [
    ("blockHandler", "限流 / 熔断 / 授权拦截", "BlockException",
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
    y = 0.330 - i * 0.052
    ax.add_patch(FancyBboxPatch((0.05, y - 0.018), 0.155, 0.042,
                                 boxstyle="round,pad=0.005,rounding_size=0.008",
                                 linewidth=1.4, edgecolor=ec, facecolor="#ffffff", zorder=2))
    ax.text(0.1275, y + 0.003, name, ha="center", va="center",
            fontsize=8.4, fontweight="bold", color=ec, zorder=3)
    ax.text(0.215, y + 0.010, "触发条件：" + when, ha="left", va="center",
            fontsize=8.0, color="#1a1a1a", zorder=3)
    ax.text(0.215, y - 0.013, "参数类型：" + exc, ha="left", va="center",
            fontsize=7.6, color=C_GRAY, zorder=3)
    ax.text(0.505, y + 0.010, detail, ha="left", va="center",
            fontsize=7.9, color="#1a1a1a", zorder=3)
    ax.text(0.505, y - 0.013, evidence, ha="left", va="center",
            fontsize=7.7, color=ec, zorder=3)

# ==================== 底部两个坑 ====================
ax.add_patch(FancyBboxPatch((0.03, 0.030), 0.94, 0.150,
                             boxstyle="round,pad=0.008,rounding_size=0.012",
                             linewidth=1.8, edgecolor=C_RED, facecolor=C_RED_L, zorder=1))
ax.text(0.05, 0.152, "★ Sentinel 1.8.8 的两个高频坑",
        fontsize=10.2, fontweight="bold", color=C_RED)
ax.text(0.05, 0.108,
        "坑 1：RT 熔断的 count 是【RT 阈值(毫秒)】不是比例！   "
        "源码：maxAllowedRt = Math.round(rule.getCount())，比例要用 slowRatioThreshold。",
        ha="left", va="top", fontsize=8.1, color="#1a1a1a")
ax.text(0.05, 0.062,
        "坑 2：RT 熔断的统计窗口必须 > 单次请求耗时！   "
        "SlowRequestLeapArray 只有 1 个桶，窗口太小则慢请求分散在不同桶，永远攒不够 minRequestAmount。",
        ha="left", va="top", fontsize=8.1, color="#1a1a1a")

path = os.path.join(OUT, "04-sentinel-governance.png")
fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
plt.close(fig)
print("saved: 04-sentinel-governance.png")
