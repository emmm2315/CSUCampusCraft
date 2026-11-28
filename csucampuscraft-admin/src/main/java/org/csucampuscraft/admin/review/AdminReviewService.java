package org.csucampuscraft.admin.review;

import java.util.List;
import java.util.Map;
import org.csucampuscraft.admin.auth.AdminWriteGuard;
import org.csucampuscraft.admin.auth.SessionIdentity;
import org.csucampuscraft.admin.foundation.validation.InputChecks;
import org.csucampuscraft.admin.foundation.web.BusinessException;
import org.springframework.dao.ConcurrencyFailureException;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Isolation;
import org.springframework.transaction.annotation.Transactional;

@Service
public class AdminReviewService {
    private final AdminWriteGuard administrators;
    private final AdminReviewMapper reviews;

    public AdminReviewService(AdminWriteGuard administrators, AdminReviewMapper reviews) {
        this.administrators = administrators;
        this.reviews = reviews;
    }

    @Transactional(readOnly = true)
    public AdminReviewPage list(AdminReviewQuery query) {
        long total = reviews.countReviews(query);
        long pages = total == 0 ? 0 : 1 + (total - 1) / query.size();
        boolean inRange = query.page() <= pages;
        List<AdminReviewItem> rows = inRange
                ? reviews.selectReviews(query, Math.multiplyExact(query.page() - 1, (long) query.size()))
                : List.of();
        return new AdminReviewPage(query, rows, total, pages,
                inRange ? Math.max(1, query.page() - 1) : Math.max(1, pages),
                inRange && query.page() < pages ? query.page() + 1 : query.page(),
                query.page() > 1, inRange && query.page() < pages);
    }

    @Transactional(isolation = Isolation.READ_COMMITTED)
    public void changeStatus(SessionIdentity actor, long id, String rawStatus) {
        try {
            administrators.lock(actor);
            AdminReviewItem current = reviews.selectForUpdate(id);
            if (current == null) throw missing();
            if (rawStatus == null || (!"VISIBLE".equals(rawStatus.strip()) && !"HIDDEN".equals(rawStatus.strip()))) {
                throw new BusinessException(HttpStatus.BAD_REQUEST, "INVALID_REVIEW_STATUS",
                        "请选择有效的评价展示状态。", Map.of("targetStatus", "仅允许 VISIBLE 或 HIDDEN。"));
            }
            String target = rawStatus.strip();
            if (target.equals(current.getStatus())) return;
            if (reviews.updateStatus(id, target) != 1) throw writeConflict();
        } catch (DataIntegrityViolationException | ConcurrencyFailureException failed) {
            throw writeConflict();
        }
    }

    @Transactional(isolation = Isolation.READ_COMMITTED)
    public void reply(SessionIdentity actor, long id, String rawReply) {
        try {
            administrators.lock(actor);
            AdminReviewItem current = reviews.selectForUpdate(id);
            if (current == null) throw missing();
            String trimmed = InputChecks.text("adminReply", rawReply, 0, 300);
            if (trimmed.isEmpty()) {
                reviews.clearReply(id);
            } else {
                if (reviews.updateReply(id, trimmed) != 1) throw writeConflict();
            }
        } catch (DataIntegrityViolationException | ConcurrencyFailureException failed) {
            throw writeConflict();
        }
    }

    private static BusinessException missing() {
        return new BusinessException(HttpStatus.NOT_FOUND, "REVIEW_NOT_FOUND", "未找到该商品评价。");
    }

    private static BusinessException writeConflict() {
        return new BusinessException(HttpStatus.CONFLICT, "REVIEW_WRITE_CONFLICT", "评价治理更新发生冲突，请刷新后重试。");
    }
}
