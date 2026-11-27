package org.csucampuscraft.storefront.favorite;

import java.util.List;
import org.apache.ibatis.annotations.Delete;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;
import org.csucampuscraft.storefront.catalog.Product;

@Mapper
public interface FavoriteMapper {
    @Select("""
            SELECT f.id, f.product_id AS productId, f.created_at AS createdAt,
                   p.sku, p.name, p.summary, p.cover_image AS coverImage,
                   p.price, p.stock, p.status
              FROM product_favorite f
              JOIN product p ON p.id = f.product_id
             WHERE f.user_id = #{userId}
             ORDER BY f.created_at DESC, f.id DESC
            """)
    List<FavoriteItem> selectByUser(@Param("userId") long userId);

    @Select("SELECT COUNT(*) FROM product_favorite WHERE user_id = #{userId}")
    long countByUser(@Param("userId") long userId);

    @Select("SELECT COUNT(*) FROM product_favorite WHERE product_id = #{productId}")
    long countByProduct(@Param("productId") long productId);

    @Select("SELECT COUNT(*) FROM product_favorite WHERE user_id = #{userId} AND product_id = #{productId}")
    long exists(@Param("userId") long userId, @Param("productId") long productId);

    @Select("SELECT id, sku, name, status, stock FROM product WHERE id = #{productId}")
    Product selectProduct(@Param("productId") long productId);

    @Insert("INSERT INTO product_favorite (user_id, product_id) VALUES (#{userId}, #{productId})")
    int insertFavorite(@Param("userId") long userId, @Param("productId") long productId);

    @Delete("DELETE FROM product_favorite WHERE user_id = #{userId} AND product_id = #{productId}")
    int deleteFavorite(@Param("userId") long userId, @Param("productId") long productId);
}
