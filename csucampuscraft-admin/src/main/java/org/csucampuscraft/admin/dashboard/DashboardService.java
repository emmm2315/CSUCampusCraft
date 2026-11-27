package org.csucampuscraft.admin.dashboard;

import org.springframework.dao.DataAccessException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class DashboardService {
    private final DashboardMapper dashboard;
    public DashboardService(DashboardMapper dashboard) { this.dashboard = dashboard; }

    @Transactional(readOnly = true)
    public DashboardSummary summary() {
        DashboardSummary result = dashboard.selectSummary();
        if (result == null) throw new IllegalStateException("Dashboard statistics unavailable");
        return result;
    }

    @Transactional(readOnly = true)
    public DashboardOperationalStats operationalStatsSafe() {
        try {
            DashboardOperationalStats stats = dashboard.selectOperationalStats();
            return stats == null ? DashboardOperationalStats.empty() : stats;
        } catch (DataAccessException missingReviewTable) {
            try {
                DashboardOperationalStats fallback = dashboard.selectOperationalStatsWithoutReviews();
                return fallback == null ? DashboardOperationalStats.empty() : fallback;
            } catch (DataAccessException ignored) {
                return DashboardOperationalStats.empty();
            }
        }
    }
}
