package com.example.alibaba.common;

/**
 * 工程内共享的常量。
 */
public final class Names {

    /**
     * provider 注册到 Nacos 的服务名。
     *
     * <p>★ 注意：这个名字必须与 Feign 客户端的 {@code @FeignClient(name = ...)} 一致，
     * 否则 LoadBalancer 找不到实例。</p>
     */
    public static final String PROVIDER_SERVICE = "alibaba-provider";

    /**
     * consumer 注册到 Nacos 的服务名。
     */
    public static final String CONSUMER_SERVICE = "alibaba-consumer";

    /**
     * Nacos 配置的 dataId。
     */
    public static final String CONFIG_DATA_ID = "alibaba-provider.yaml";

    /**
     * Nacos 配置的 group。
     */
    public static final String CONFIG_GROUP = "DEFAULT_GROUP";

    private Names() {
    }
}
