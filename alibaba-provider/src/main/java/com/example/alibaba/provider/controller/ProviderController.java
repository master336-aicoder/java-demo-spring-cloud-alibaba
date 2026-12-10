package com.example.alibaba.provider.controller;

import com.example.alibaba.common.dto.OrderDto;
import com.example.alibaba.provider.config.DynamicConfigService;
import com.example.alibaba.provider.service.OrderService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Provider 的 HTTP 接口 —— 把各项能力暴露成可验证的 API。
 */
@RestController
@RequestMapping("/provider")
public class ProviderController {

    private static final Logger log = LoggerFactory.getLogger(ProviderController.class);

    private final OrderService orderService;
    private final DynamicConfigService dynamicConfig;

    public ProviderController(OrderService orderService, DynamicConfigService dynamicConfig) {
        this.orderService = orderService;
        this.dynamicConfig = dynamicConfig;
    }

    /**
     * 普通下单 —— 验证服务注册 + Feign 调用链路。
     */
    @PostMapping("/orders")
    public OrderDto create(@RequestParam(value = "orderId", defaultValue = "ORD-1") String orderId,
                           @RequestParam(value = "userId", defaultValue = "user-1") String userId,
                           @RequestParam(value = "amount", defaultValue = "100.0") double amount) {
        return orderService.create(orderId, userId, amount);
    }

    /**
     * 受 Sentinel 流控保护的下单 —— 用于观察限流与降级。
     */
    @PostMapping("/orders/protected")
    public OrderDto createProtected(
            @RequestParam(value = "orderId", defaultValue = "ORD-PROTECTED") String orderId,
            @RequestParam(value = "userId", defaultValue = "user-1") String userId,
            @RequestParam(value = "amount", defaultValue = "100.0") double amount) {
        return orderService.createProtected(orderId, userId, amount);
    }

    /**
     * 故意抛异常 —— 验证 fallback。
     */
    @PostMapping("/orders/fail")
    public OrderDto alwaysFail(@RequestParam(value = "orderId", defaultValue = "ORD-FAIL") String orderId) {
        return orderService.alwaysFail(orderId);
    }

    /**
     * 慢接口 —— 验证 RT 熔断。
     */
    @PostMapping("/orders/slow")
    public OrderDto slowQuery(@RequestParam(value = "orderId", defaultValue = "ORD-SLOW") String orderId,
                              @RequestParam(value = "sleepMs", defaultValue = "2000") long sleepMs) {
        return orderService.slowQuery(orderId, sleepMs);
    }

    /**
     * 热点参数接口 —— 验证参数热点限流。
     */
    @PostMapping("/orders/hot")
    public OrderDto hotProduct(@RequestParam(value = "userId", defaultValue = "user-1") String userId,
                               @RequestParam(value = "productId", defaultValue = "hot-1") String productId) {
        return orderService.hotProduct(userId, productId);
    }

    /**
     * ★ 必定返回 500 的接口 —— 专门用于验证 <b>Feign 的 fallback</b>。
     *
     * <p>为什么需要它：</p>
     * <p>provider 上的其他失败路径（如 {@code alwaysFail}）都被 Sentinel 的
     * {@code fallback} 兜住了，返回的是 <b>HTTP 200</b>，
     * Feign 收到 200 就不会触发自己的 fallback。</p>
     * <p>要验证 Feign 侧的降级，必须让下游返回<b>真正的错误状态码</b>，
     * Feign 的默认 ErrorDecoder 才会抛 {@code FeignException}，
     * 从而进入 {@code FallbackFactory}。</p>
     */
    @PostMapping("/orders/error")
    public ResponseEntity<OrderDto> error(@RequestParam(value = "orderId", defaultValue = "ORD-ERR") String orderId) {
        log.warn("[Provider] 故意返回 500，orderId={}", orderId);
        return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                .body(new OrderDto(orderId, "error-user", 0.0, "SERVER_ERROR"));
    }

    /**
     * ★ 读取 Nacos 配置中心的当前值。
     *
     * <p>这个接口的返回值会随 Nacos 上的配置变更而变化 —— 这就是动态刷新的直接证据。</p>
     */
    @GetMapping("/config")
    public Map<String, Object> config() {
        return dynamicConfig.current();
    }

    /**
     * 用 Nacos 配置里的前缀生成订单号 —— 更直观的业务影响。
     */
    @GetMapping("/config/order-id")
    public Map<String, Object> configOrderId(@RequestParam(value = "userId", defaultValue = "u1") String userId) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("orderId", dynamicConfig.buildOrderId(userId));
        result.put("greeting", dynamicConfig.greeting());
        return result;
    }

    /**
     * 服务自身信息 —— 用于验证 Nacos 注册。
     */
    @GetMapping("/info")
    public Map<String, Object> info() {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("service", "alibaba-provider");
        result.put("port", System.getProperty("server.port"));
        result.put("counter", orderService.counter());
        return result;
    }
}
