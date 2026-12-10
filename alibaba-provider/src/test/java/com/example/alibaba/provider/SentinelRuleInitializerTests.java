package com.example.alibaba.provider;

import com.alibaba.csp.sentinel.slots.block.RuleConstant;
import com.alibaba.csp.sentinel.slots.block.degrade.DegradeRule;
import com.alibaba.csp.sentinel.slots.block.degrade.DegradeRuleManager;
import com.alibaba.csp.sentinel.slots.block.flow.FlowRule;
import com.alibaba.csp.sentinel.slots.block.flow.FlowRuleManager;
import com.alibaba.csp.sentinel.slots.block.flow.param.ParamFlowRule;
import com.alibaba.csp.sentinel.slots.block.flow.param.ParamFlowRuleManager;
import com.example.alibaba.provider.config.SentinelRuleInitializer;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * Sentinel 规则配置的单元测试。
 *
 * <p><b>★ 核心测试点：</b>把本文踩过的几个坑固化成回归测试：</p>
 * <ol>
 *   <li>RT 熔断的 {@code count} 是【RT 阈值(毫秒)】，不是比例</li>
 *   <li>RT 熔断的统计窗口必须【大于单次请求耗时】</li>
 *   <li>热点参数的全局默认阈值必须【足够宽松】，否则非热点值也被限流</li>
 * </ol>
 */
class SentinelRuleInitializerTests {

    private SentinelRuleInitializer initializer;

    @BeforeEach
    void setUp() {
        initializer = new SentinelRuleInitializer();
        initializer.afterPropertiesSet();
    }

    @Test
    @DisplayName("流控规则：orderCreate 应该是 QPS=5")
    void orderCreate应该是Qps5() {
        List<FlowRule> rules = FlowRuleManager.getRules();
        assertThat(rules).isNotEmpty();

        FlowRule orderCreate = rules.stream()
                .filter(r -> SentinelRuleInitializer.RESOURCE_ORDER_CREATE.equals(r.getResource()))
                .findFirst()
                .orElseThrow(() -> new AssertionError("未找到 orderCreate 流控规则"));

        assertThat(orderCreate.getGrade()).isEqualTo(RuleConstant.FLOW_GRADE_QPS);
        assertThat(orderCreate.getCount()).isEqualTo(5.0);
        assertThat(orderCreate.getControlBehavior()).isEqualTo(RuleConstant.CONTROL_BEHAVIOR_DEFAULT);
    }

    @Test
    @DisplayName("★ RT 熔断：count 是 RT 阈值(毫秒)，比例要靠 slowRatioThreshold")
    void rt熔断的count是Rt阈值而非比例() {
        DegradeRule rule = DegradeRuleManager.getRules().stream()
                .filter(r -> SentinelRuleInitializer.RESOURCE_SLOW_QUERY.equals(r.getResource()))
                .findFirst()
                .orElseThrow(() -> new AssertionError("未找到 slowQuery 熔断规则"));

        // ★ count 必须是"超过多少毫秒算慢调用"，不是比例
        assertThat(rule.getGrade()).isEqualTo(RuleConstant.DEGRADE_GRADE_RT);
        assertThat(rule.getCount()).isEqualTo(1000.0);

        // ★ 比例必须单独设在 slowRatioThreshold 上
        assertThat(rule.getSlowRatioThreshold()).isEqualTo(0.5);
    }

    @Test
    @DisplayName("★ RT 熔断：统计窗口必须大于单次请求耗时，否则永不熔断")
    void rt熔断的统计窗口必须够大() {
        DegradeRule rule = DegradeRuleManager.getRules().stream()
                .filter(r -> SentinelRuleInitializer.RESOURCE_SLOW_QUERY.equals(r.getResource()))
                .findFirst()
                .orElseThrow(() -> new AssertionError("未找到 slowQuery 熔断规则"));

        // 慢调用阈值 1000ms，统计窗口至少要是它的数倍，
        // 否则 SlowRequestLeapArray(1, statIntervalMs) 只有一个桶，
        // 慢请求分散在不同桶里 → 永远攒不够 minRequestAmount
        assertThat((long) rule.getStatIntervalMs())
                .as("统计窗口应远大于 RT 阈值")
                .isGreaterThan((long) rule.getCount());
        assertThat(rule.getMinRequestAmount()).isEqualTo(3);
        assertThat(rule.getTimeWindow()).isEqualTo(5);
    }

    @Test
    @DisplayName("★ 热点参数：全局默认阈值要宽松，热点值单独限流")
    void 热点参数的全局阈值应宽松() {
        List<ParamFlowRule> rules = ParamFlowRuleManager.getRules();
        assertThat(rules).isNotEmpty();

        ParamFlowRule rule = rules.stream()
                .filter(r -> SentinelRuleInitializer.RESOURCE_HOT_PRODUCT.equals(r.getResource()))
                .findFirst()
                .orElseThrow(() -> new AssertionError("未找到 hotProduct 热点参数规则"));

        // ★ 全局默认阈值必须宽松，否则所有参数值都会被限流
        assertThat(rule.getCount())
                .as("非热点值走这个阈值，应远大于热点值的阈值")
                .isGreaterThan(1.0);

        // ★ 热点值列表必须包含 hot-1，且它的阈值是 1 QPS
        assertThat(rule.getParamFlowItemList()).isNotEmpty();
        assertThat(rule.getParamFlowItemList())
                .anySatisfy(item -> {
                    assertThat(item.getObject()).isEqualTo("hot-1");
                    assertThat(item.getCount()).isEqualTo(1);
                });
    }
}
