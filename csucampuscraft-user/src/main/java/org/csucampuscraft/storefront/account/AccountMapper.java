package org.csucampuscraft.storefront.account;

import java.time.LocalDateTime;
import java.util.List;
import org.apache.ibatis.annotations.Delete;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Options;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;
import org.apache.ibatis.annotations.Update;
import org.csucampuscraft.storefront.auth.StoreUser;

@Mapper
public interface AccountMapper {
    @Select("""
            SELECT id, username, display_name AS displayName, email, phone,
                   created_at AS createdAt, updated_at AS updatedAt
              FROM store_user
             WHERE id = #{userId} AND role = 'CUSTOMER'
            """)
    AccountProfile selectProfile(@Param("userId") long userId);

    @Select("""
            SELECT id, username, password_hash AS passwordHash,
                   display_name AS displayName, role, status, updated_at AS updatedAt
              FROM store_user
             WHERE id = #{userId} FOR UPDATE
            """)
    StoreUser selectUserWithHashForUpdate(@Param("userId") long userId);

    @Select("""
            SELECT id, username, display_name AS displayName, role, status, updated_at AS updatedAt
              FROM store_user
             WHERE id = #{userId}
            """)
    StoreUser selectUserIdentity(@Param("userId") long userId);

    @Update("""
            UPDATE store_user
               SET display_name = #{displayName},
                   email = #{email},
                   phone = #{phone},
                   updated_at = GREATEST(CURRENT_TIMESTAMP(6), updated_at + INTERVAL 1 MICROSECOND)
             WHERE id = #{userId} AND role = 'CUSTOMER' AND status = 'ENABLED'
                   AND updated_at = #{expectedUpdatedAt}
            """)
    int updateProfile(@Param("userId") long userId,
                      @Param("displayName") String displayName,
                      @Param("email") String email,
                      @Param("phone") String phone,
                      @Param("expectedUpdatedAt") LocalDateTime expectedUpdatedAt);

    @Update("""
            UPDATE store_user
               SET password_hash = #{passwordHash},
                   updated_at = GREATEST(CURRENT_TIMESTAMP(6), updated_at + INTERVAL 1 MICROSECOND)
             WHERE id = #{userId} AND role = 'CUSTOMER' AND status = 'ENABLED'
                   AND updated_at = #{expectedUpdatedAt}
            """)
    int updatePassword(@Param("userId") long userId,
                       @Param("passwordHash") String passwordHash,
                       @Param("expectedUpdatedAt") LocalDateTime expectedUpdatedAt);

    @Select("SELECT COUNT(*) FROM sales_order WHERE user_id = #{userId}")
    long countOrders(@Param("userId") long userId);

    @Select("""
            SELECT id, user_id AS userId, label, receiver_name AS receiverName,
                   receiver_phone AS receiverPhone, receiver_address AS receiverAddress,
                   is_default AS defaultAddress, created_at AS createdAt
              FROM user_address
             WHERE user_id = #{userId}
             ORDER BY is_default DESC, id DESC
            """)
    List<UserAddress> selectAddresses(@Param("userId") long userId);

    @Select("""
            SELECT id, user_id AS userId, label, receiver_name AS receiverName,
                   receiver_phone AS receiverPhone, receiver_address AS receiverAddress,
                   is_default AS defaultAddress, created_at AS createdAt
              FROM user_address
             WHERE id = #{id} AND user_id = #{userId}
            """)
    UserAddress selectAddressById(@Param("id") long id, @Param("userId") long userId);

    @Select("SELECT COUNT(*) FROM user_address WHERE user_id = #{userId}")
    long countAddresses(@Param("userId") long userId);

    @Update("UPDATE user_address SET is_default = 0 WHERE user_id = #{userId} AND is_default = 1")
    int clearDefaultAddresses(@Param("userId") long userId);

    @Insert("""
            INSERT INTO user_address (user_id, label, receiver_name, receiver_phone, receiver_address, is_default)
            VALUES (#{userId}, #{label}, #{receiverName}, #{receiverPhone}, #{receiverAddress}, #{defaultAddress})
            """)
    @Options(useGeneratedKeys = true, keyProperty = "id")
    int insertAddress(UserAddress address);

    @Update("UPDATE user_address SET is_default = 1 WHERE id = #{id} AND user_id = #{userId}")
    int markDefaultAddress(@Param("id") long id, @Param("userId") long userId);

    @Delete("DELETE FROM user_address WHERE id = #{id} AND user_id = #{userId}")
    int deleteAddress(@Param("id") long id, @Param("userId") long userId);
}
