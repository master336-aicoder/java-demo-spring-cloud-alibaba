package com.example.alibaba.provider.service;

import com.example.alibaba.common.dto.OrderDto;
import com.alibaba.csp.sentinel.annotation.SentinelResource;
import com.alibaba.csp.sentinel.slots.block.BlockException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

import java.util.concurrent.atomic.AtomicLong;

/**
 * 业务服务 —— Sentinel 限流/熔断的演示载体。
 *
 * <p><b>★ 关键点：Sentinel 1.8.x 的 {@code @SentinelResource} 注解里
 * {@code fallback} 与 {@code blockHandler} 都是<b>方法名字符串</b>，
 * 不是 Class 引用。</b></p>
 *
 * <p>这是 1.8.x 与更早版本（1.6.x 时代用 Class）的重要差异，
 * 也是很多人升级后编译不过的原因。</p>
 */
@Service
public class OrderService {

    private static final Logger log = LoggerFactory.getLogger(OrderService.class);

    private final AtomicLong counter = new AtomicLong(0);

    /**
     * 普通接口 —— 用于验证服务注册与 Feign 调用。
     */
    public OrderDto create(String orderId, String userId, double amount) {
        long n = counter.incrementAndGet();
        log.info("[Provider] 创建订单 orderId={}, userId={}, 第 {} 次调用", orderId, userId, n);
        return OrderDto.created(orderId, userId, amount);
    }

    /**
     * ★ 受流控保护的接口。
     *
     * <p>{@code @SentinelResource(value = "orderCreate", blockHandler = "orderCreateBlocked")}</p>
     * <ul>
     *   <li>{@code value} —— 资源名，规则按这个名字匹配</li>
     *   <li>{@code blockHandler} —— <b>被限流时</b>调用的方法名（同名或不同名均可，
     *       通过 {@code BlockException} 参数或 {@code String} 参数接收原始参数）</li>
     *   <li>{@code fallback} —— <b>业务异常时</b>调用的方法名</li>
     * </ul>
     */
    @SentinelResource(value = "orderCreate", blockHandler = "orderCreateBlocked", fallback = "orderCreateFallback")
    public OrderDto createProtected(String orderId, String userId, double amount) {
        long n = counter.incrementAndGet();
        log.info("[Provider] 受保护地创建订单 orderId={}, 第 {} 次调用", orderId, n);
        return OrderDto.created(orderId, userId, amount);
    }

    /**
     * ★ 故意抛异常 —— 用于验证 {@code fallback}（业务异常降级）。
     *
     * <p>注意：fallback 方法的签名要能容纳原方法的参数 + Throwable。</p>
     */
    @SentinelResource(value = "alwaysFail", fallback = "alwaysFailFallback")
    public OrderDto alwaysFail(String orderId) {
        log.warn("[Provider] 故意抛出异常 orderId={}", orderId);
        throw new IllegalStateException("模拟业务异常: " + orderId);
    }

    /**
     * ★ 慢接口 —— 用于验证 Sentinel 的<b>慢调用比例</b>熔断（DegradeRule）。
     */
    @SentinelResource(value = "slowQuery", fallback = "slowQueryFallback")
    public OrderDto slowQuery(String orderId, long sleepMs) {
        log.info("[Provider] 慢查询模拟 sleep={}ms orderId={}", sleepMs, orderId);
        try {
            Thread.sleep(sleepMs);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("被中断", e);
        }
        return OrderDto.created(orderId, "slow-user", 1.0);
    }

    /**
     * ★ 热点参数接口 —— 用于验证 Sentinel 的<b>参数热点限流</b>。
     *
     * <p>热点限流的规则里会对某个参数（如 userId）单独设阈值，
     * 出现"热 key"时只限制这个 key，不影响其他 key。</p>
     */
    @SentinelResource(value = "hotProduct", blockHandler = "hotProductBlocked")
    public OrderDto hotProduct(String userId, String productId) {
        log.info("[Provider] 热点参数调用 userId={}, productId={}", userId, productId);
        return new OrderDto("HOT-" + productId, userId, 99.0, "HOT");
    }

    // ==================== 降级方法 ====================

    /**
     * ★ blockHandler —— 被限流（BlockException）时调用。
     *
     * <p><b>签名规则</b>：原方法参数 + 最后一个 {@link BlockException} 参数。
     * BlockException 的子类决定了触发原因：
     * {@code FlowException}（限流）、{@code DegradeException}（熔断）、
     * {@code AuthorityException}（授权）。</p>
     */
    public OrderDto orderCreateBlocked(String orderId, String userId, double amount, BlockException ex) {
        log.warn("[Provider-限流] 触发 blockHandler orderId={}, 异常类型={}, 规则={}",
                orderId, ex.getClass().getSimpleName(),
                ex.getRule() == null ? "null" : ex.getRule().getClass().getSimpleName());
        return new OrderDto(orderId, userId, 0.0, "BLOCKED_BY_SENTINEL");
    }

    /**
     * ★ fallback —— 业务异常时调用。
     */
    public OrderDto orderCreateFallback(String orderId, String userId, double amount, Throwable t) {
        log.warn("[Provider-降级] 触发 fallback orderId={}, 异常={}", orderId, t.getMessage());
        return new OrderDto(orderId, userId, 0.0, "FALLBACK: " + t.getClass().getSimpleName());
    }

    /**
     * alwaysFail 的 fallback。
     */
    public OrderDto alwaysFailFallback(String orderId, Throwable t) {
        log.warn("[Provider-降级] alwaysFail 降级 orderId={}, 异常={}", orderId, t.getMessage());
        return new OrderDto(orderId, "fallback-user", 0.0, "FALLBACK: " + t.getClass().getSimpleName());
    }

    /**
     * slowQuery 的 fallback —— 慢调用触发熔断时走这里。
     */
    public OrderDto slowQueryFallback(String orderId, long sleepMs, Throwable t) {
        log.warn("[Provider-降级] slowQuery 降级 orderId={}, sleepMs={}, 异常={}",
                orderId, sleepMs, t.getMessage());
        return new OrderDto(orderId, "slow-user", 0.0, "DEGRADED: " + t.getClass().getSimpleName());
    }

    /**
     * hotProduct 的 blockHandler。
     */
    public OrderDto hotProductBlocked(String userId, String productId, BlockException ex) {
        log.warn("[Provider-限流] 热点参数被限流 userId={}, productId={}", userId, productId);
        return new OrderDto("HOT-" + productId, userId, 0.0, "HOT_BLOCKED");
    }

    /**
     * 当前调用计数（用于验证请求确实到达了 provider）。
     */
    public long counter() {
        return counter.get();
    }
}
