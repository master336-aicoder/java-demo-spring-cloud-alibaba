package com.example.alibaba.provider;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.cloud.client.discovery.EnableDiscoveryClient;

/**
 * 服务提供方（provider）。
 *
 * <p>演示 Spring Cloud Alibaba 的两大能力：</p>
 * <ul>
 *   <li><b>Nacos 服务注册与发现</b> —— {@code @EnableDiscoveryClient}</li>
 *   <li><b>Nacos 配置中心</b> —— 配置从 Nacos 拉取，支持动态刷新</li>
 *   <li><b>Sentinel 流控熔断</b> —— {@code @SentinelResource}</li>
 * </ul>
 */
@SpringBootApplication
// ★ @EnableDiscoveryClient 在 Spring Cloud 2021+ 已可省略（自动装配），
//   这里显式保留是为了让意图更清晰。
@EnableDiscoveryClient
public class AlibabaProviderApplication {

    public static void main(String[] args) {
        SpringApplication.run(AlibabaProviderApplication.class, args);
    }
}
