package org.csucampuscraft.storefront.review;

import java.util.List;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Options;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;
import org.csucampuscraft.storefront.order.SalesOrderItem;

@Mapper
public interface ReviewMapper {
    @Select("""
            SELECT r.id, r.order_id AS orderId, r.order_item_id AS orderItemId,
                   r.user_id AS userId, r.product_id AS productId,
                   u.display_name AS authorName, r.rating, r.content, r.status,
                   r.admin_reply AS adminReply, r.replied_at AS repliedAt, r.created_at AS createdAt
              FROM product_review r
              JOIN store_user u ON u.id = r.user_id
             WHERE r.product_id = #{productId} AND r.status = 'VISIBLE'
             ORDER BY r.created_at DESC, r.id DESC
            """)
    List<ProductReviewView> selectVisibleByProduct(@Param("productId") long productId);

    @Select("""
            SELECT r.id, r.order_id AS orderId, r.order_item_id AS orderItemId,
                   r.user_id AS userId, r.product_id AS productId,
                   u.display_name AS authorName, r.rating, r.content, r.status,
                   r.admin_reply AS adminReply, r.replied_at AS repliedAt, r.created_at AS createdAt
              FROM product_review r
              JOIN store_user u ON u.id = r.user_id
             WHERE r.order_id = #{orderId} AND r.user_id = #{userId}
             ORDER BY r.id ASC
            """)
    List<ProductReviewView> selectByOrderAndUser(@Param("orderId") long orderId, @Param("userId") long userId);

    @Select("SELECT COUNT(*) FROM product_review WHERE order_item_id = #{orderItemId}")
    long countByOrderItem(@Param("orderItemId") long orderItemId);

    @Select("""
            SELECT id, order_id AS orderId, product_id AS productId,
                   sku_snapshot AS skuSnapshot, product_name_snapshot AS productNameSnapshot,
                   cover_image_snapshot AS coverImageSnapshot,
                   unit_price AS unitPrice, quantity, line_amount AS lineAmount
              FROM sales_order_item
             WHERE id = #{itemId} AND order_id = #{orderId}
            """)
    SalesOrderItem selectOwnedOrderItem(@Param("orderId") long orderId, @Param("itemId") long itemId);

    @Insert("""
            INSERT INTO product_review (order_id, order_item_id, user_id, product_id, rating, content, status)
            VALUES (#{orderId}, #{orderItemId}, #{userId}, #{productId}, #{rating}, #{content}, 'VISIBLE')
            """)
    @Options(useGeneratedKeys = true, keyProperty = "id")
    int insertReview(ProductReviewView review);
}
