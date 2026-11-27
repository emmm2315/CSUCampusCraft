package org.csucampuscraft.storefront.review;

import java.util.List;

public record ReviewSummary(long count, String averageRating, List<ProductReviewView> reviews) {
    public static ReviewSummary empty() {
        return new ReviewSummary(0, "—", List.of());
    }
}
