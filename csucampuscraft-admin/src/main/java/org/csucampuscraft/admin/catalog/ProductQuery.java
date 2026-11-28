package org.csucampuscraft.admin.catalog;

import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.Objects;
import org.csucampuscraft.admin.foundation.validation.InputChecks;

public record ProductQuery(Long categoryId, String q, ProductStatus status, StockAlert stockAlert, long page, int size) {
    public ProductQuery {
        Objects.requireNonNull(q);
        Objects.requireNonNull(status);
        stockAlert = stockAlert == null ? StockAlert.ALL : stockAlert;
        if (page < 1 || size < 1 || size > 50) throw new IllegalArgumentException("Noncanonical product query");
    }

    public ProductQuery(Long categoryId, String q, ProductStatus status, long page, int size) {
        this(categoryId, q, status, StockAlert.ALL, page, size);
    }

    public static ProductQuery bind(String categoryId, String q, String status, String page, String size) {
        return bind(categoryId, q, status, null, page, size);
    }

    public static ProductQuery bind(String categoryId, String q, String status, String stockAlert,
                                    String page, String size) {
        Long category = categoryId == null || categoryId.isBlank() ? null
                : InputChecks.longInteger("categoryId", categoryId, Long.MIN_VALUE, Long.MAX_VALUE);
        String keyword = InputChecks.text("q", q, 0, 120);
        ProductStatus state = status == null || status.isBlank() ? ProductStatus.ALL
                : InputChecks.enumeration("status", status, ProductStatus.class);
        StockAlert alert = stockAlert == null || stockAlert.isBlank() ? StockAlert.ALL
                : InputChecks.enumeration("stockAlert", stockAlert, StockAlert.class);
        long requestedPage = page == null ? 1 : InputChecks.longInteger("page", page, Long.MIN_VALUE, Long.MAX_VALUE);
        int requestedSize = size == null ? 10 : InputChecks.integer("size", size, 1, 50);
        return new ProductQuery(category, keyword, state, alert, Math.max(1, requestedPage), requestedSize);
    }

    public Long getCategoryId() { return categoryId; }
    public String getQ() { return q; }
    public ProductStatus getStatus() { return status; }
    public StockAlert getStockAlert() { return stockAlert; }
    public long getPage() { return page; }
    public int getSize() { return size; }
    public String getLikePattern() {
        return q.isEmpty() ? null : "%" + q.replace("!", "!!").replace("%", "!%").replace("_", "!_") + "%";
    }
    public String path(long targetPage) {
        return "/products?" + (categoryId == null ? "" : "categoryId=" + categoryId + "&")
                + "q=" + URLEncoder.encode(q, StandardCharsets.UTF_8)
                + "&status=" + status.name()
                + (stockAlert == StockAlert.ALL ? "" : "&stockAlert=" + stockAlert.name())
                + "&page=" + targetPage + "&size=" + size;
    }
}
