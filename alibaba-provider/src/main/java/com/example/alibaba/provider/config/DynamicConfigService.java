package com.example.alibaba.provider.config;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.cloud.context.config.annotation.RefreshScope;
import org.springframework.stereotype.Component;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.concurrent.atomic.AtomicLong;

/**
 * ★ Nacos 配置中心 —— 动态刷新演示。
 *
 * <p><b>核心机制：</b></p>
 * <ol>
 *   <li>应用启动时从 Nacos 拉取配置（dataId + group）</li>
 *   <li>Nacos 上配置变更时，客户端通过长轮询感知到变化</li>
 *   <li>变更被推送到 Spring 的 {@code Environment}，触发 {@code RefreshEvent}</li>
 *   <li>被 {@code @RefreshScope} 标注的 Bean 被销毁重建，拿到新值</li>
 * </ol>
 *
 * <p><b>★ 关键点：只有 {@code @RefreshScope} 的 Bean 才会被刷新。</b></p>
 * <p>没有这个注解的 Bean，即使它注入了 {@code @Value}，
 * 也只在<b>启动时</b>取一次值，之后 Nacos 上改了它也不会变。</p>
 * <p>这是一个非常常见的坑：</p>
 * <pre>
 *   ✗ 改了 Nacos 配置，接口返回的还是旧值
 *   ✓ 检查：① 有没有 @RefreshScope  ② 配置有没有推到 Nacos  ③ group/dataId 对不对
 * </pre>
 */
@Component
// ★★★ 关键：@RefreshScope 让这个 Bean 在配置变更时被销毁重建
@RefreshScope
public class DynamicConfigService {

    private static final Logger log = LoggerFactory.getLogger(DynamicConfigService.class);

    /**
     * 从 Nacos 拉取的配置项。
     *
     * <p>注意：{@code @Value} 的默认值兜底 —— 万一 Nacos 上没有这个配置，
     * 应用依然能启动（这是很好的实践）。</p>
     */
    @Value("${demo.greeting:默认问候}")
    private String greeting;

    @Value("${demo.order-prefix:ORD-DEFAULT}")
    private String orderPrefix;

    @Value("${demo.timeout-ms:3000}")
    private int timeoutMs;

    /**
     * Bean 创建时的时间戳 —— 用来证明 Bean 确实被重建过。
     */
    private final long createdAt = System.currentTimeMillis();

    private final AtomicLong readCount = new AtomicLong(0);

    /**
     * 读取当前配置 —— 返回值会随 Nacos 配置变更而变化。
     */
    public Map<String, Object> current() {
        readCount.incrementAndGet();
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("greeting", greeting);
        result.put("orderPrefix", orderPrefix);
        result.put("timeoutMs", timeoutMs);
        // ★ beanInstanceId：每次 @RefreshScope 重建都会变
        result.put("beanCreatedAt", createdAt);
        result.put("readCount", readCount.get());
        return result;
    }

    /**
     * 用当前配置生成一个订单号前缀 —— 用于观察配置变化对业务的影响。
     */
    public String buildOrderId(String userId) {
        return orderPrefix + userId + "-" + System.currentTimeMillis();
    }

    public String greeting() {
        return greeting;
    }

    public int timeoutMs() {
        return timeoutMs;
    }
}
