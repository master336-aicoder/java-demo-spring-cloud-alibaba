package com.example.alibaba.consumer.client;

import com.example.alibaba.common.dto.OrderDto;
import org.springframework.cloud.openfeign.FeignClient;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;

/**
 * ★ Feign 客户端 —— 通过服务名调用 provider。
 *
 * <p><b>★ 关键：{@code name} 必须与 provider 注册到 Nacos 的服务名一致。</b></p>
 * <p>这里<b>不写 url</b> —— 这是"服务发现"模式的标志：
 * Feign 不知道 provider 在哪，它把服务名交给 {@code LoadBalancer}，
 * LoadBalancer 向 Nacos 查询实例列表并选一个。</p>
 *
 * <p>如果写了 {@code url}，就退化成"硬编码地址直连"，服务发现完全不会生效。</p>
 *
 * <p><b>★ 关于 Sentinel 整合：</b></p>
 * <p>Spring Cloud Alibaba 的 sentinel starter 会自动为 Feign 接口生成
 * {@code SentinelFeign} 包装，资源名默认是
 * {@code GET http://{服务名}/{路径}} 这样的 URL 格式。</p>
 * <p>要自定义资源名与降级逻辑，需要实现
 * {@code com.alibaba.cloud.sentinel.custom.SentinelFeign}。</p>
 */
@FeignClient(
        // ★ 服务名 = Nacos 中注册的服务名
        name = "alibaba-provider",
        // ★ 不写 url → 走服务发现
        fallbackFactory = ProviderClientFallbackFactory.class)
public interface ProviderClient {

    /**
     * 普通下单。
     */
    @PostMapping("/provider/orders")
    OrderDto create(@RequestParam("orderId") String orderId,
                    @RequestParam("userId") String userId,
                    @RequestParam("amount") double amount);

    /**
     * 受 Sentinel 流控保护的下单 —— 用于观察 Feign 调用被限流时的降级。
     */
    @PostMapping("/provider/orders/protected")
    OrderDto createProtected(@RequestParam("orderId") String orderId,
                             @RequestParam("userId") String userId,
                             @RequestParam("amount") double amount);

    /**
     * 故意失败的接口 —— 验证 fallback。
     */
    @PostMapping("/provider/orders/fail")
    OrderDto alwaysFail(@RequestParam("orderId") String orderId);

    /**
     * ★ 必定返回 500 的接口 —— 专门用于验证 <b>Feign 侧的 fallback</b>。
     *
     * <p>provider 上其他失败路径都被 Sentinel 的 fallback 兜住并返回 HTTP 200，
     * Feign 收到 200 不会触发自己的 fallback。
     * 只有下游返回真正的错误状态码，Feign 的 ErrorDecoder 才会抛
     * {@code FeignException}，进而进入 {@code FallbackFactory}。</p>
     */
    @PostMapping("/provider/orders/error")
    OrderDto error(@RequestParam("orderId") String orderId);
}
