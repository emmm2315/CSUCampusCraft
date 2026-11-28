package org.csucampuscraft.storefront.review;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import org.csucampuscraft.storefront.auth.CustomerWriteGuard;
import org.csucampuscraft.storefront.auth.SessionIdentity;
import org.csucampuscraft.storefront.foundation.validation.InputChecks;
import org.csucampuscraft.storefront.foundation.web.BusinessException;
import org.csucampuscraft.storefront.order.SalesOrder;
import org.csucampuscraft.storefront.order.SalesOrderItem;
import org.csucampuscraft.storefront.payment.OrderActionMapper;
import org.springframework.dao.ConcurrencyFailureException;
import org.springframework.dao.DataAccessException;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Isolation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.MultiValueMap;

@Service
public class ReviewService {
    private final CustomerWriteGuard customers;
    private final OrderActionMapper orderActions;
    private final ReviewMapper reviews;

    public ReviewService(CustomerWriteGuard customers, OrderActionMapper orderActions, ReviewMapper reviews) {
        this.customers = customers;
        this.orderActions = orderActions;
        this.reviews = reviews;
    }

    @Transactional(readOnly = true)
    public ReviewSummary forProductSafe(long productId) {
        try {
            List<ProductReviewView> list = reviews.selectVisibleByProduct(productId);
            if (list.isEmpty()) return ReviewSummary.empty();
            double sum = 0;
            for (ProductReviewView item : list) {
                sum += item.getRating() == null ? 5 : item.getRating();
            }
            String avg = String.format(Locale.ROOT, "%.1f", sum / list.size());
            return new ReviewSummary(list.size(), avg, list);
        } catch (DataAccessException ignored) {
            return ReviewSummary.empty();
        }
    }

    @Transactional(readOnly = true)
    public Map<Long, ProductReviewView> mapByOrderItemSafe(long orderId, long userId) {
        try {
            Map<Long, ProductReviewView> map = new LinkedHashMap<>();
            for (ProductReviewView r : reviews.selectByOrderAndUser(orderId, userId)) {
                map.put(r.getOrderItemId(), r);
            }
            return map;
        } catch (DataAccessException ignored) {
            return Map.of();
        }
    }

    @Transactional(isolation = Isolation.READ_COMMITTED)
    public void submit(SessionIdentity actor, String orderNo, long orderItemId,
                       MultiValueMap<String, String> parameters) {
        try {
            long userId = customers.lock(actor).getId();
            if (orderNo == null || !orderNo.matches("[A-Za-z0-9_-]{1,40}")) {
                throw new BusinessException(HttpStatus.NOT_FOUND, "ORDER_NOT_FOUND", "未找到该订单。");
            }
            SalesOrder order = orderActions.selectOwnForUpdate(userId, orderNo);
            if (order == null) {
                throw new BusinessException(HttpStatus.NOT_FOUND, "ORDER_NOT_FOUND", "未找到该订单。");
            }
            if (!"COMPLETED".equals(order.getStatus())) {
                throw new BusinessException(HttpStatus.CONFLICT, "REVIEW_ORDER_NOT_COMPLETED",
                        "仅已确认收货（已完成）的订单明细可以发表评价。");
            }
            SalesOrderItem item = reviews.selectOwnedOrderItem(order.getId(), orderItemId);
            if (item == null) {
                throw new BusinessException(HttpStatus.NOT_FOUND, "ORDER_ITEM_NOT_FOUND", "未找到该订单商品明细。");
            }
            if (reviews.countByOrderItem(orderItemId) > 0) {
                throw new BusinessException(HttpStatus.CONFLICT, "REVIEW_ALREADY_EXISTS",
                        "该订单商品已发表过评价，无需重复提交。");
            }
            int rating = InputChecks.integer("rating", parameters.getFirst("rating"), 1, 5);
            String content = InputChecks.requiredText("content", parameters.getFirst("content"), 500);
            ProductReviewView created = new ProductReviewView();
            created.setOrderId(order.getId());
            created.setOrderItemId(orderItemId);
            created.setUserId(userId);
            created.setProductId(item.getProductId());
            created.setRating(rating);
            created.setContent(content);
            if (reviews.insertReview(created) != 1 || created.getId() == null) {
                throw new BusinessException(HttpStatus.CONFLICT, "REVIEW_WRITE_CONFLICT", "评价保存失败，请重试。");
            }
        } catch (DataIntegrityViolationException | ConcurrencyFailureException conflict) {
            throw new BusinessException(HttpStatus.CONFLICT, "REVIEW_WRITE_CONFLICT",
                    "该商品评价已存在或状态发生变化，请刷新订单详情查看。");
        }
    }
}
