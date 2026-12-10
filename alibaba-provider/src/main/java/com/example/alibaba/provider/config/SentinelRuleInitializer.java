package com.example.alibaba.provider.config;

import com.alibaba.csp.sentinel.slots.block.RuleConstant;
import com.alibaba.csp.sentinel.slots.block.degrade.DegradeRule;
import com.alibaba.csp.sentinel.slots.block.degrade.DegradeRuleManager;
import com.alibaba.csp.sentinel.slots.block.flow.FlowRule;
import com.alibaba.csp.sentinel.slots.block.flow.FlowRuleManager;
import com.alibaba.csp.sentinel.slots.block.flow.param.ParamFlowItem;
import com.alibaba.csp.sentinel.slots.block.flow.param.ParamFlowRule;
import com.alibaba.csp.sentinel.slots.block.flow.param.ParamFlowRuleManager;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.InitializingBean;
import org.springframework.stereotype.Component;

import java.util.List;

/**
 * ★ Sentinel 规则的编程式配置。
 *
 * <p><b>为什么用编程式而不是配置文件？</b></p>
 * <p>Sentinel 的规则有<b>三种</b>数据源形态：</p>
 * <ol>
 *   <li><b>代码硬编码</b>（本类）—— 规则随应用启动加载，最简单，但改规则要重启</li>
 *   <li><b>JSON 文件</b>（Sentinel Dashboard 推送到本地文件）—— 需要文件路径</li>
 *   <li><b>Nacos 等配置中心</b> —— 推荐，规则可动态推送，多实例共享</li>
 * </ol>
 * <p>本工程用<b>编程式</b>是为了让规则<b>在日志中可见</b>，
 * 便于验证"规则到底生效没有"。生产环境应该用 Nacos 数据源。</p>
 *
 * <p><b>★ 规则 ID 的一致性是 Sentinel 的核心约定：</b></p>
 * <p>{@code @SentinelResource(value = "orderCreate")} 里的 "orderCreate"
 * 就是资源的唯一标识，流控/熔断规则都靠它关联。
 * <b>两边字符串对不上，规则就完全不生效，而且没有任何报错。</b></p>
 *
 * <p><b>★★ Sentinel 1.8.8 的 API 形态（实测踩坑记录）：</b></p>
 * <p>规则类<b>只有无参和单参构造器</b>，其余参数必须用<b>链式 setter</b>：</p>
 * <pre>
 *   ✗ new FlowRule("res", RuleConstant.FLOW_GRADE_QPS, 5, 10, ...)  // 编译不过
 *   ✓ new FlowRule("res")
 *         .setGrade(RuleConstant.FLOW_GRADE_QPS)
 *         .setCount(5)
 *         .setControlBehavior(RuleConstant.CONTROL_BEHAVIOR_DEFAULT)
 * </pre>
 * <p>这是 Sentinel 1.8.x 的重构（为了支持链式配置）导致的，
 * 网上大量基于 1.6.x 的示例代码在 1.8.x 上编译不过。</p>
 */
@Component
public class SentinelRuleInitializer implements InitializingBean {

    private static final Logger log = LoggerFactory.getLogger(SentinelRuleInitializer.class);

    /**
     * 资源名 —— 必须与 {@code @SentinelResource(value = ...)} 完全一致。
     */
    public static final String RESOURCE_ORDER_CREATE = "orderCreate";
    public static final String RESOURCE_ALWAYS_FAIL = "alwaysFail";
    public static final String RESOURCE_SLOW_QUERY = "slowQuery";
    public static final String RESOURCE_HOT_PRODUCT = "hotProduct";

    @Override
    public void afterPropertiesSet() {
        initFlowRules();
        initDegradeRules();
        initParamFlowRules();
    }

    /**
     * ★ 流控规则（QPS / 并发线程数）。
     *
     * <p>关键参数：</p>
     * <ul>
     *   <li>{@code grade} —— 限流类型：
     *       {@code RuleConstant.FLOW_GRADE_THREAD}（并发线程数）或
     *       {@code RuleConstant.FLOW_GRADE_QPS}（QPS）</li>
     *   <li>{@code count} —— 阈值。QPS 模式下就是每秒允许的请求数</li>
     *   <li>{@code strategy} —— 关联策略：直接 / 关联 / 链路</li>
     *   <li>{@code controlBehavior} —— 默认 / 冷启动 / 匀速排队 / 冷启动+匀速</li>
     * </ul>
     */
    private void initFlowRules() {
        FlowRule orderCreate = new FlowRule(RESOURCE_ORDER_CREATE)
                .setGrade(RuleConstant.FLOW_GRADE_QPS)
                .setCount(5)
                .setStrategy(RuleConstant.STRATEGY_DIRECT)
                .setControlBehavior(RuleConstant.CONTROL_BEHAVIOR_DEFAULT);

        FlowRule hotProduct = new FlowRule(RESOURCE_HOT_PRODUCT)
                .setGrade(RuleConstant.FLOW_GRADE_THREAD)
                .setCount(2)
                .setStrategy(RuleConstant.STRATEGY_DIRECT)
                .setControlBehavior(RuleConstant.CONTROL_BEHAVIOR_DEFAULT);

        List<FlowRule> rules = List.of(orderCreate, hotProduct);
        FlowRuleManager.loadRules(rules);

        log.info("[Sentinel] 流控规则已加载（{} 条）:", rules.size());
        log.info("  资源={}, 限流类型=QPS, 阈值={} 次/秒, 策略=直接",
                orderCreate.getResource(), orderCreate.getCount());
        log.info("  资源={}, 限流类型=并发线程数, 阈值={} 个",
                hotProduct.getResource(), hotProduct.getCount());
    }

    /**
     * ★ 熔断降级规则。
     *
     * <p>三种熔断策略（{@code grade}）：</p>
     * <ul>
     *   <li>{@code DEGRADE_GRADE_EXCEPTION_RATIO} —— 异常比例</li>
     *   <li>{@code DEGRADE_GRADE_EXCEPTION_COUNT} —— 异常数</li>
     *   <li>{@code DEGRADE_GRADE_RT} —— 慢调用比例（RT）</li>
     * </ul>
     *
     * <p>参数含义：</p>
     * <ul>
     *   <li>{@code count} —— 阈值（比例模式下是 0~1 的小数）</li>
     *   <li>{@code timeWindow} —— 熔断持续时长（秒）</li>
     *   <li>{@code minRequestAmount} —— 统计的最小请求数，低于它不熔断</li>
     *   <li>{@code slowRatioThreshold} —— 慢调用阈值（RT 模式下用）</li>
     *   <li>{@code statIntervalMs} —— 统计间隔（毫秒）</li>
     * </ul>
     */
    private void initDegradeRules() {
        // ★★ RT 熔断的两个参数极易搞反（实测踩坑）：
        //
        //   源码（ResponseTimeCircuitBreaker 构造器）：
        //     this.maxAllowedRt      = Math.round(rule.getCount());        ← count 是【RT 阈值(毫秒)】
        //     this.maxSlowRequestRatio = rule.getSlowRatioThreshold();    ← 这才是【慢调用比例】
        //
        //   也就是说：
        //     count            = 超过多少毫秒算"慢调用"（不是比例！）
        //     slowRatioThreshold = 慢调用占比达到多少才熔断（0~1）
        //
        //   我最初写成 .setCount(0.5) → RT 阈值=0 毫秒（全都算慢），
        //   而 slowRatioThreshold 保持默认 1.0（100%）→ 永远触发不了熔断。
        //
        //   正确配置：RT 阈值 1000ms，慢调用比例 50%
        DegradeRule slowQuery = new DegradeRule(RESOURCE_SLOW_QUERY)
                .setGrade(RuleConstant.DEGRADE_GRADE_RT)
                .setCount(1000)              // ★ RT 阈值：超过 1000ms 算慢调用
                .setSlowRatioThreshold(0.5)  // ★ 慢调用比例达到 50% 触发熔断
                .setTimeWindow(5)            // 熔断持续 5 秒
                .setMinRequestAmount(3)      // 统计窗口内至少 3 个请求才判定
                // ★★ 统计窗口必须【大于单次请求耗时】！
                //   SlowRequestLeapArray(1, statIntervalMs) 只有 1 个桶，
                //   若 statIntervalMs(1s) < 请求耗时(2s)，每个慢请求完成时
                //   都落在不同的桶里 → 慢调用数永远攒不到 minRequestAmount → 永不熔断。
                //   这是我实测中 RT 熔断不触发的真正原因。
                .setStatIntervalMs(10000);   // 统计窗口 10 秒

        List<DegradeRule> rules = List.of(slowQuery);
        DegradeRuleManager.loadRules(rules);

        log.info("[Sentinel] 熔断规则已加载（{} 条）:", rules.size());
        log.info("  资源={}, 策略=RT慢调用比例, RT阈值={}ms, 慢调用比例阈值={}, 熔断时长={}s, 最小请求数={}, 统计间隔={}ms",
                slowQuery.getResource(), slowQuery.getCount(), slowQuery.getSlowRatioThreshold(),
                slowQuery.getTimeWindow(), slowQuery.getMinRequestAmount(), slowQuery.getStatIntervalMs());
    }

    /**
     * ★ 热点参数限流规则。
     *
     * <p>作用：对<b>特定的参数值</b>（热 key）单独设阈值。
     * 例如商品 ID "hot-1" 限 1 QPS，其他商品不限流。</p>
     *
     * <p><b>★ 两个实测踩坑点：</b></p>
     * <ol>
     *   <li>{@code ParamFlowRuleManager} 在
     *       {@code sentinel-parameter-flow-control} 这个<b>独立 jar</b> 里，
     *       <b>不在 sentinel-core 里</b> —— 只引 sentinel-core 会编译不过。</li>
     *   <li>{@code setParamFlowItemList} 要的是 {@code List<ParamFlowItem>}，
     *       不是 {@code List<String>}。
     *       用 {@code ParamFlowItem.newItem(object, count)} 构造。</li>
     * </ol>
     */
    private void initParamFlowRules() {
        ParamFlowRule rule = new ParamFlowRule(RESOURCE_HOT_PRODUCT)
                .setParamIdx(1)                                  // 第 2 个参数（productId）
                .setGrade(RuleConstant.FLOW_GRADE_QPS)
                // ★★ 全局默认阈值：只对【热点值】生效的限流，
                //   非热点值走这个阈值。所以必须设得足够宽松，
                //   否则所有参数值都会被限流（我最初设 1 QPS，结果 cold-9 也被限了）。
                .setCount(100)
                .setDurationInSec(10)                            // 统计窗口 10 秒
                .setControlBehavior(RuleConstant.CONTROL_BEHAVIOR_DEFAULT);

        // 只对 productId = "hot-1" 生效，单独限 1 QPS
        // ★ ParamFlowItem.newItem(object, count) 的 count 是【该参数值自己的 QPS 阈值】
        rule.setParamFlowItemList(
                List.of(ParamFlowItem.newItem("hot-1", 1)));

        ParamFlowRuleManager.loadRules(List.of(rule));

        log.info("[Sentinel] 热点参数规则已加载:");
        log.info("  资源={}, 参数索引={} (productId), 默认阈值={} QPS, 统计窗口={}s",
                rule.getResource(), rule.getParamIdx(), rule.getCount(), rule.getDurationInSec());
        rule.getParamFlowItemList().forEach(item ->
                log.info("    热点值={}, 该值单独阈值={} QPS",
                        item.getObject(), item.getCount()));
    }
}
