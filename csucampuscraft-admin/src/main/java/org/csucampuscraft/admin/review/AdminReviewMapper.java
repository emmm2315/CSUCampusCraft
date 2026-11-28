package org.csucampuscraft.admin.review;

import java.util.List;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;
import org.apache.ibatis.annotations.Update;

@Mapper
public interface AdminReviewMapper {
    String FROM = """
             FROM product_review r
             JOIN sales_order o ON o.id = r.order_id
             JOIN product p ON p.id = r.product_id
             JOIN store_user u ON u.id = r.user_id
            """;
    String WHERE = """
            <bind name="likePattern" value="query.getLikePattern()"/>
            WHERE 1=1
            <if test="query.status.name() != 'ALL'">AND r.status = #{query.status}</if>
            <if test="query.unreplied">AND r.admin_reply IS NULL</if>
            <if test="likePattern != null">
                AND (r.content LIKE #{likePattern} ESCAPE '!'
                     OR p.name LIKE #{likePattern} ESCAPE '!'
                     OR u.username LIKE #{likePattern} ESCAPE '!')
            </if>
            """;

    @Select("<script>SELECT COUNT(*) " + FROM + WHERE + "</script>")
    long countReviews(@Param("query") AdminReviewQuery query);

    @Select("<script>SELECT r.id, r.order_id AS orderId, o.order_no AS orderNo, "
            + "r.product_id AS productId, p.sku AS productSku, p.name AS productName, "
            + "r.user_id AS userId, u.username, u.display_name AS displayName, "
            + "r.rating, r.content, r.status, r.admin_reply AS adminReply, "
            + "r.replied_at AS repliedAt, r.created_at AS createdAt "
            + FROM + WHERE
            + " ORDER BY r.created_at DESC, r.id DESC LIMIT #{query.size} OFFSET #{offset}</script>")
    List<AdminReviewItem> selectReviews(@Param("query") AdminReviewQuery query, @Param("offset") long offset);

    @Select("SELECT id, status, admin_reply AS adminReply, created_at AS createdAt FROM product_review WHERE id = #{id} FOR UPDATE")
    AdminReviewItem selectForUpdate(@Param("id") long id);

    @Update("UPDATE product_review SET status = #{status} WHERE id = #{id}")
    int updateStatus(@Param("id") long id, @Param("status") String status);

    @Update("""
            UPDATE product_review
               SET admin_reply = #{reply},
                   replied_at = GREATEST(CURRENT_TIMESTAMP(6), created_at)
             WHERE id = #{id}
            """)
    int updateReply(@Param("id") long id, @Param("reply") String reply);

    @Update("UPDATE product_review SET admin_reply = NULL, replied_at = NULL WHERE id = #{id}")
    int clearReply(@Param("id") long id);
}
