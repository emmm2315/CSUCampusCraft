package org.csucampuscraft.admin.review;

import java.util.List;

public record AdminReviewPage(AdminReviewQuery query, List<AdminReviewItem> items,
                              long total, long totalPages,
                              long previousPage, long nextPage,
                              boolean hasPrevious, boolean hasNext) {
}
