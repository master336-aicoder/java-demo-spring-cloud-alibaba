package com.example.alibaba.consumer.controller;

import com.example.alibaba.common.dto.OrderDto;
import com.example.alibaba.consumer.client.ProviderClient;
import com.example.alibaba.consumer.client.ProviderClientFallbackFactory;
import com.example.alibaba.consumer.service.OrderInvokeService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Consumer 的 HTTP 接口。
 */
@RestController
@RequestMapping("/consumer")
public class ConsumerController {

    private final OrderInvokeService invokeService;
    private final ProviderClientFallbackFactory fallbackFactory;
    private final ProviderClient providerClient;

    public ConsumerController(OrderInvokeService invokeService,
                              ProviderClientFallbackFactory fallbackFactory,
                              ProviderClient providerClient) {
        this.invokeService = invokeService;
        this.fallbackFactory = fallbackFactory;
        this.providerClient = providerClient;
    }

    /**
     * 普通调用 —— 验证服务发现链路。
     */
    @PostMapping("/orders")
    public OrderDto create(@RequestParam(value = "orderId", defaultValue = "ORD-C-1") String orderId,
                           @RequestParam(value = "userId", defaultValue = "user-1") String userId,
                           @RequestParam(value = "amount", defaultValue = "100.0") double amount) {
        return invokeService.invoke(orderId, userId, amount);
    }

    /**
     * 受 Sentinel 保护的调用。
     */
    @PostMapping("/orders/protected")
    public OrderDto createProtected(@RequestParam(value = "orderId", defaultValue = "ORD-C-PROT") String orderId,
                                    @RequestParam(value = "userId", defaultValue = "user-1") String userId,
                                    @RequestParam(value = "amount", defaultValue = "100.0") double amount) {
        return invokeService.invokeProtected(orderId, userId, amount);
    }

    /**
     * ★ 调用下游必定返回 500 的接口 —— 验证 Feign 的 fallbackFactory。
     */
    @PostMapping("/orders/error")
    public OrderDto callError(@RequestParam(value = "orderId", defaultValue = "ORD-C-ERR") String orderId) {
        return providerClient.error(orderId);
    }

    /**
     * 消费方自身信息 —— 用于验证注册。
     */
    @GetMapping("/info")
    public Map<String, Object> info() {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("service", "alibaba-consumer");
        result.put("port", System.getProperty("server.port"));
        result.put("feignFallbackCount", fallbackFactory.fallbackCount());
        return result;
    }
}
