package org.csucampuscraft.admin.dashboard;

import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Select;

@Mapper
public interface DashboardMapper {
    @Select("""
            SELECT (SELECT COUNT(*) FROM product WHERE status='ON_SALE') AS on_sale_product_count,
                   (SELECT COUNT(*) FROM product WHERE status='DRAFT') AS draft_product_count,
                   (SELECT COUNT(*) FROM sales_order WHERE status='PAID') AS paid_order_count,
                   (SELECT COUNT(*) FROM store_user WHERE role='CUSTOMER' AND status='ENABLED') AS enabled_customer_count,
                   (SELECT COUNT(*) FROM store_user WHERE role='CUSTOMER' AND status='DISABLED') AS disabled_customer_count
            """)
    DashboardSummary selectSummary();

    @Select("""
            SELECT (SELECT COUNT(*) FROM product WHERE status='ON_SALE' AND stock > 0 AND stock <= 5) AS low_stock_on_sale_count,
                   (SELECT COUNT(*) FROM product WHERE status='ON_SALE' AND stock = 0) AS sold_out_on_sale_count,
                   (SELECT COUNT(*) FROM sales_order WHERE status='SHIPPED') AS shipped_order_count,
                   (SELECT COUNT(*) FROM sales_order WHERE status='COMPLETED') AS completed_order_count,
                   (SELECT COUNT(*) FROM product_review WHERE status='VISIBLE') AS visible_review_count,
                   (SELECT COUNT(*) FROM product_review WHERE status='VISIBLE' AND admin_reply IS NULL) AS pending_reply_review_count
            """)
    DashboardOperationalStats selectOperationalStats();

    @Select("""
            SELECT (SELECT COUNT(*) FROM product WHERE status='ON_SALE' AND stock > 0 AND stock <= 5) AS low_stock_on_sale_count,
                   (SELECT COUNT(*) FROM product WHERE status='ON_SALE' AND stock = 0) AS sold_out_on_sale_count,
                   (SELECT COUNT(*) FROM sales_order WHERE status='SHIPPED') AS shipped_order_count,
                   (SELECT COUNT(*) FROM sales_order WHERE status='COMPLETED') AS completed_order_count,
                   0 AS visible_review_count,
                   0 AS pending_reply_review_count
            """)
    DashboardOperationalStats selectOperationalStatsWithoutReviews();
}
