package org.csucampuscraft.admin.review;

import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.Objects;
import org.csucampuscraft.admin.foundation.validation.InputChecks;

public record AdminReviewQuery(String q, ReviewStatus status, boolean unreplied, long page, int size) {
    public AdminReviewQuery {
        Objects.requireNonNull(q);
        Objects.requireNonNull(status);
        if (page < 1 || size < 1 || size > 50) throw new IllegalArgumentException("Invalid review query");
    }

    public static AdminReviewQuery bind(String q, String status, String unreplied, String page, String size) {
        String keyword = InputChecks.text("q", q, 0, 80);
        ReviewStatus state = status == null || status.isBlank() ? ReviewStatus.ALL
                : InputChecks.enumeration("status", status, ReviewStatus.class);
        boolean onlyUnreplied = "true".equalsIgnoreCase(unreplied) || "on".equalsIgnoreCase(unreplied);
        long requestedPage = page == null ? 1 : InputChecks.longInteger("page", page, Long.MIN_VALUE, Long.MAX_VALUE);
        int requestedSize = size == null ? 10 : InputChecks.integer("size", size, 1, 50);
        return new AdminReviewQuery(keyword, state, onlyUnreplied, Math.max(1, requestedPage), requestedSize);
    }

    public String getQ() { return q; }
    public ReviewStatus getStatus() { return status; }
    public boolean isUnreplied() { return unreplied; }
    public long getPage() { return page; }
    public int getSize() { return size; }
    public String getLikePattern() {
        return q.isEmpty() ? null : "%" + q.replace("!", "!!").replace("%", "!%").replace("_", "!_") + "%";
    }
    public String path(long targetPage) {
        return "/reviews?q=" + URLEncoder.encode(q, StandardCharsets.UTF_8)
                + "&status=" + status.name()
                + (unreplied ? "&unreplied=true" : "")
                + "&page=" + targetPage + "&size=" + size;
    }
}
