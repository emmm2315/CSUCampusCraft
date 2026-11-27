package org.csucampuscraft.admin.dashboard;

public record DashboardOperationalStats(long lowStockOnSaleCount, long soldOutOnSaleCount,
                                        long shippedOrderCount, long completedOrderCount,
                                        long visibleReviewCount, long pendingReplyReviewCount) {
    public static DashboardOperationalStats empty() {
        return new DashboardOperationalStats(0, 0, 0, 0, 0, 0);
    }
}
