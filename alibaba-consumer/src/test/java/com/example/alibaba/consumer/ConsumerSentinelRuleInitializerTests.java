package com.example.alibaba.consumer;

import com.alibaba.csp.sentinel.slots.block.RuleConstant;
import com.alibaba.csp.sentinel.slots.block.flow.FlowRule;
import com.alibaba.csp.sentinel.slots.block.flow.FlowRuleManager;
import com.example.alibaba.consumer.config.ConsumerSentinelRuleInitializer;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * 消费方侧 Sentinel 规则的单元测试。
 *
 * <p><b>★ 核心测试点：</b>验证"消费侧规则"与"提供侧规则"是<b>两个独立的资源</b>，
 * 各自独立计数、独立配置。</p>
 */
class ConsumerSentinelRuleInitializerTests {

    @BeforeEach
    void setUp() {
        new ConsumerSentinelRuleInitializer().afterPropertiesSet();
    }

    @Test
    @DisplayName("消费侧规则：consumerInvoke 应该是 QPS=8")
    void consumerInvoke应该是Qps8() {
        List<FlowRule> rules = FlowRuleManager.getRules();
        assertThat(rules).isNotEmpty();

        FlowRule rule = rules.stream()
                .filter(r -> ConsumerSentinelRuleInitializer.RESOURCE_CONSUMER_INVOKE.equals(r.getResource()))
                .findFirst()
                .orElseThrow(() -> new AssertionError("未找到 consumerInvoke 流控规则"));

        assertThat(rule.getGrade()).isEqualTo(RuleConstant.FLOW_GRADE_QPS);
        assertThat(rule.getCount()).isEqualTo(8.0);
    }

    @Test
    @DisplayName("★ 消费侧与提供侧的资源名互不干扰")
    void 消费侧与提供侧资源名互不干扰() {
        // ★ 注意：FlowRuleManager 是【JVM 内的静态单例】，
        //   provider 与 consumer 是两个独立进程，各自有一份规则容器。
        //   所以这里不能断言"容器里同时存在两个资源"—— 那是跨进程的，不可能。
        //
        //   真正要验证的是：两侧用【不同的资源名】，因此在 Sentinel 看来
        //   是两个独立资源、独立计数、独立生效。
        assertThat(ConsumerSentinelRuleInitializer.RESOURCE_CONSUMER_INVOKE)
                .as("消费侧资源名必须与提供侧的 orderCreate 不同")
                .isNotEqualTo("orderCreate");

        // 消费侧容器里只应有自己这一条规则
        List<FlowRule> rules = FlowRuleManager.getRules();
        assertThat(rules)
                .as("消费侧进程内只应加载消费侧的规则")
                .hasSize(1);
        assertThat(rules.get(0).getResource())
                .isEqualTo(ConsumerSentinelRuleInitializer.RESOURCE_CONSUMER_INVOKE);
    }
}
