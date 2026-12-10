package com.example.alibaba.consumer;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.cloud.client.discovery.EnableDiscoveryClient;
import org.springframework.cloud.openfeign.EnableFeignClients;

/**
 * 服务消费方（consumer）。
 *
 * <p>演示：</p>
 * <ul>
 *   <li>Nacos 服务发现 + Spring Cloud LoadBalancer 负载均衡</li>
 *   <li>OpenFeign 通过服务名调用 provider</li>
 *   <li>Sentinel 对 Feign 调用的熔断降级</li>
 * </ul>
 */
@SpringBootApplication
@EnableDiscoveryClient
// ★ 扫描 Feign 客户端接口
@EnableFeignClients(basePackages = "com.example.alibaba.consumer.client")
public class AlibabaConsumerApplication {

    public static void main(String[] args) {
        SpringApplication.run(AlibabaConsumerApplication.class, args);
    }
}
