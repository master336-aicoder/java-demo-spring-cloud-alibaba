package com.example.alibaba.consumer.config;

import com.alibaba.csp.sentinel.slots.block.RuleConstant;
import com.alibaba.csp.sentinel.slots.block.flow.FlowRule;
import com.alibaba.csp.sentinel.slots.block.flow.FlowRuleManager;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.InitializingBean;
import org.springframework.stereotype.Component;

import java.util.List;

/**
 * ★ 消费方侧的 Sentinel 规则。
 *
 * <p><b>★ 一个重要概念：消费方与提供方的规则是【互相独立】的。</b></p>
 * <ul>
 *   <li>provider 侧的 {@code orderCreate} —— 限制「进入 provider 的请求」</li>
 *   <li>consumer 侧的 {@code consumerInvoke} —— 限制「consumer 发出的调用」</li>
 * </ul>
 * <p>两者是<b>不同的资源名</b>，各自独立计数、独立配置。
 * 分布式系统里通常两侧都配，形成"双保险"：
 * 消费侧限流保护自己不被拖垮，提供侧限流保护自己不被打垮。</p>
 */
@Component
public class ConsumerSentinelRuleInitializer implements InitializingBean {

    private static final Logger log = LoggerFactory.getLogger(ConsumerSentinelRuleInitializer.class);

    /**
     * 资源名 —— 与 {@code OrderInvokeService.invokeProtected} 上的
     * {@code @SentinelResource(value = "consumerInvoke")} 一致。
     */
    public static final String RESOURCE_CONSUMER_INVOKE = "consumerInvoke";

    @Override
    public void afterPropertiesSet() {
        FlowRule rule = new FlowRule(RESOURCE_CONSUMER_INVOKE)
                .setGrade(RuleConstant.FLOW_GRADE_QPS)
                .setCount(8)
                .setStrategy(RuleConstant.STRATEGY_DIRECT)
                .setControlBehavior(RuleConstant.CONTROL_BEHAVIOR_DEFAULT);

        FlowRuleManager.loadRules(List.of(rule));

        log.info("[Sentinel-Consumer] 消费侧流控规则已加载:");
        log.info("  资源={}, 限流类型=QPS, 阈值={} 次/秒", rule.getResource(), rule.getCount());
    }
}
