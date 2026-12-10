package com.example.alibaba.common.dto;

import java.io.Serializable;

/**
 * 订单 DTO —— provider 与 consumer 之间的共享契约。
 *
 * <p>本工程刻意让 consumer 模块<b>不依赖 provider 模块</b>，
 * 只依赖 alibaba-common —— 这样才能真实体现"服务间通过契约解耦"的意图，
 * 与 Spring Cloud Alibaba 的服务注册/发现机制配套。</p>
 */
public record OrderDto(
        String orderId,
        String userId,
        double amount,
        String status
) implements Serializable {

    public OrderDto {
        if (orderId == null || orderId.isBlank()) {
            throw new IllegalArgumentException("orderId 不能为空");
        }
    }

    /**
     * 构造一个已创建状态的订单。
     */
    public static OrderDto created(String orderId, String userId, double amount) {
        return new OrderDto(orderId, userId, amount, "CREATED");
    }
}
