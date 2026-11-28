package org.csucampuscraft.admin.review;

import java.time.LocalDateTime;
import java.time.ZoneId;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;

public final class AdminReviewItem {
    private static final ZoneId SHANGHAI = ZoneId.of("Asia/Shanghai");
    private static final DateTimeFormatter FORMATTER = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss");

    private Long id;
    private Long orderId;
    private String orderNo;
    private Long productId;
    private String productSku;
    private String productName;
    private Long userId;
    private String username;
    private String displayName;
    private Integer rating;
    private String content;
    private String status;
    private String adminReply;
    private LocalDateTime repliedAt;
    private LocalDateTime createdAt;

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }
    public Long getOrderId() { return orderId; }
    public void setOrderId(Long orderId) { this.orderId = orderId; }
    public String getOrderNo() { return orderNo; }
    public void setOrderNo(String orderNo) { this.orderNo = orderNo; }
    public Long getProductId() { return productId; }
    public void setProductId(Long productId) { this.productId = productId; }
    public String getProductSku() { return productSku; }
    public void setProductSku(String productSku) { this.productSku = productSku; }
    public String getProductName() { return productName; }
    public void setProductName(String productName) { this.productName = productName; }
    public Long getUserId() { return userId; }
    public void setUserId(Long userId) { this.userId = userId; }
    public String getUsername() { return username; }
    public void setUsername(String username) { this.username = username; }
    public String getDisplayName() { return displayName; }
    public void setDisplayName(String displayName) { this.displayName = displayName; }
    public Integer getRating() { return rating; }
    public void setRating(Integer rating) { this.rating = rating; }
    public String getContent() { return content; }
    public void setContent(String content) { this.content = content; }
    public String getStatus() { return status; }
    public void setStatus(String status) { this.status = status; }
    public String getAdminReply() { return adminReply; }
    public void setAdminReply(String adminReply) { this.adminReply = adminReply; }
    public LocalDateTime getRepliedAt() { return repliedAt; }
    public void setRepliedAt(LocalDateTime repliedAt) { this.repliedAt = repliedAt; }
    public LocalDateTime getCreatedAt() { return createdAt; }
    public void setCreatedAt(LocalDateTime createdAt) { this.createdAt = createdAt; }

    public String getStarsDisplay() {
        int r = rating == null ? 5 : Math.max(1, Math.min(5, rating));
        return "★".repeat(r) + "☆".repeat(5 - r);
    }

    public String getStatusLabel() {
        return "HIDDEN".equals(status) ? "已隐藏" : "公开展示";
    }

    public String getCreatedAtDisplay() {
        return createdAt == null ? "—"
                : createdAt.atOffset(ZoneOffset.UTC).atZoneSameInstant(SHANGHAI).format(FORMATTER);
    }

    public String getRepliedAtDisplay() {
        return repliedAt == null ? "—"
                : repliedAt.atOffset(ZoneOffset.UTC).atZoneSameInstant(SHANGHAI).format(FORMATTER);
    }
}
