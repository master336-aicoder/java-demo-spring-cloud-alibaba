package com.example.alibaba.consumer.service;

import com.example.alibaba.common.dto.OrderDto;
import com.example.alibaba.consumer.client.ProviderClient;
import com.alibaba.csp.sentinel.annotation.SentinelResource;
import com.alibaba.csp.sentinel.slots.block.BlockException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

/**
 * 消费方业务服务 —— 演示 Sentinel 在 Feign 调用链路上的降级。
 */
@Service
public class OrderInvokeService {

    private static final Logger log = LoggerFactory.getLogger(OrderInvokeService.class);

    private final ProviderClient providerClient;

    public OrderInvokeService(ProviderClient providerClient) {
        this.providerClient = providerClient;
    }

    /**
     * 普通调用 —— 验证服务发现 + 负载均衡。
     */
    public OrderDto invoke(String orderId, String userId, double amount) {
        log.info("[Consumer] 调用 provider 创建订单 orderId={}", orderId);
        return providerClient.create(orderId, userId, amount);
    }

    /**
     * ★ 受 Sentinel 保护的调用。
     *
     * <p>这个资源名与 provider 侧的规则是<b>不同的资源</b> ——
     * Sentinel 按<b>调用方的资源名</b>做限流。</p>
     *
     * <p><b>★ 一个重要概念：</b></p>
     * <ul>
     *   <li>provider 侧的 {@code orderCreate} 规则 —— 限制"进入 provider 的请求"</li>
     *   <li>consumer 侧的 {@code consumerInvoke} 规则 —— 限制"consumer 发出的调用"</li>
     * </ul>
     * <p>两个规则是<b>独立</b>的，可以分别配置。分布式系统中通常两侧都配，
     * 形成"双保险"。</p>
     */
    @SentinelResource(value = "consumerInvoke", blockHandler = "invokeBlocked", fallback = "invokeFallback")
    public OrderDto invokeProtected(String orderId, String userId, double amount) {
        log.info("[Consumer] 受保护地调用 provider orderId={}", orderId);
        return providerClient.createProtected(orderId, userId, amount);
    }

    /**
     * ★ 降级方法 —— 限流时调用。
     */
    public OrderDto invokeBlocked(String orderId, String userId, double amount, BlockException ex) {
        log.warn("[Consumer-限流] consumerInvoke 被限流 orderId={}, 异常={}",
                orderId, ex.getClass().getSimpleName());
        return new OrderDto(orderId, userId, 0.0,
                "CONSUMER_BLOCKED: " + ex.getClass().getSimpleName());
    }

    /**
     * ★ 降级方法 —— 业务异常时调用（含 Feign fallback 已处理的情况）。
     */
    public OrderDto invokeFallback(String orderId, String userId, double amount, Throwable t) {
        log.warn("[Consumer-降级] consumerInvoke 降级 orderId={}, 异常={}",
                orderId, t.getClass().getSimpleName());
        return new OrderDto(orderId, userId, 0.0,
                "CONSUMER_FALLBACK: " + t.getClass().getSimpleName());
    }
}
