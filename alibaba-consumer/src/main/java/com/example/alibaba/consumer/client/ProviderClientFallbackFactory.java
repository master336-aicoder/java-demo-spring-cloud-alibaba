package com.example.alibaba.consumer.client;

import com.example.alibaba.common.dto.OrderDto;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.cloud.openfeign.FallbackFactory;
import org.springframework.stereotype.Component;

import java.util.concurrent.atomic.AtomicLong;

/**
 * ★ Feign 的降级工厂。
 *
 * <p><b>为什么用 FallbackFactory 而不是 fallback？</b></p>
 * <ul>
 *   <li>{@code fallback} —— 只能拿到一个 {@code Throwable}，
 *       拿不到原始请求参数，无法根据参数做差异化降级</li>
 *   <li>{@code fallbackFactory} —— 能拿到原始方法参数 + Throwable，
 *       可以把参数回显给调用方，便于排查</li>
 * </ul>
 *
 * <p><b>★ 触发降级的条件：</b></p>
 * <ol>
 *   <li>Sentinel 限流（熔断器打开）→ 抛 {@code FeignCircuitBreakerException}</li>
 *   <li>下游调用抛异常 → 抛原始异常</li>
 * </ol>
 * <p><b>注意</b>：默认的 Feign fallback 只在"熔断器打开"时触发，
 * 单纯的网络异常也会触发，但<b>业务异常（4xx/5xx 抛出的 FeignException）
 * 是否触发取决于 {@code ErrorDecoder} 的行为</b>。</p>
 */
@Component
public class ProviderClientFallbackFactory implements FallbackFactory<ProviderClient> {

    private static final Logger log = LoggerFactory.getLogger(ProviderClientFallbackFactory.class);

    private final AtomicLong fallbackCount = new AtomicLong(0);

    @Override
    public ProviderClient create(Throwable cause) {
        log.warn("[Consumer-降级] 创建 fallback 实例，根因={}", cause.getClass().getSimpleName());

        return new ProviderClient() {

            @Override
            public OrderDto create(String orderId, String userId, double amount) {
                return handle("create", orderId, userId, amount, cause);
            }

            @Override
            public OrderDto createProtected(String orderId, String userId, double amount) {
                return handle("createProtected", orderId, userId, amount, cause);
            }

            @Override
            public OrderDto alwaysFail(String orderId) {
                return handle("alwaysFail", orderId, "unknown", 0, cause);
            }

            @Override
            public OrderDto error(String orderId) {
                return handle("error", orderId, "unknown", 0, cause);
            }

            private OrderDto handle(String method, String orderId, String userId,
                                    double amount, Throwable root) {
                long n = fallbackCount.incrementAndGet();
                log.warn("[Consumer-降级] 方法={}, orderId={}, 第 {} 次降级, 根因={}: {}",
                        method, orderId, n, root.getClass().getSimpleName(), root.getMessage());
                return new OrderDto(orderId, userId, 0.0,
                        "FEIGN_FALLBACK: " + root.getClass().getSimpleName());
            }
        };
    }

    /**
     * 降级总次数 —— 用于统计验证。
     */
    public long fallbackCount() {
        return fallbackCount.get();
    }
}
