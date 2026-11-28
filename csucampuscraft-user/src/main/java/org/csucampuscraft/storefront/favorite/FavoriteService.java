package org.csucampuscraft.storefront.favorite;

import java.util.List;
import org.csucampuscraft.storefront.auth.CustomerWriteGuard;
import org.csucampuscraft.storefront.auth.SessionIdentity;
import org.csucampuscraft.storefront.catalog.Product;
import org.csucampuscraft.storefront.foundation.web.BusinessException;
import org.springframework.dao.ConcurrencyFailureException;
import org.springframework.dao.DataAccessException;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Isolation;
import org.springframework.transaction.annotation.Transactional;

@Service
public class FavoriteService {
    private static final int MAX_FAVORITES = 100;
    private final CustomerWriteGuard customers;
    private final FavoriteMapper favorites;

    public FavoriteService(CustomerWriteGuard customers, FavoriteMapper favorites) {
        this.customers = customers;
        this.favorites = favorites;
    }

    @Transactional(readOnly = true)
    public List<FavoriteItem> list(long userId) {
        return favorites.selectByUser(userId);
    }

    @Transactional(readOnly = true)
    public long countForUserSafe(long userId) {
        try {
            return favorites.countByUser(userId);
        } catch (DataAccessException ignored) {
            return 0;
        }
    }

    @Transactional(readOnly = true)
    public long countForProductSafe(long productId) {
        try {
            return favorites.countByProduct(productId);
        } catch (DataAccessException ignored) {
            return 0;
        }
    }

    @Transactional(readOnly = true)
    public boolean isFavoritedSafe(Long userId, long productId) {
        if (userId == null || userId < 1) return false;
        try {
            return favorites.exists(userId, productId) > 0;
        } catch (DataAccessException ignored) {
            return false;
        }
    }

    /** Toggles favorite status; returns true if newly added, false if removed. */
    @Transactional(isolation = Isolation.READ_COMMITTED)
    public boolean toggle(SessionIdentity actor, long productId) {
        try {
            long userId = customers.lock(actor).getId();
            if (favorites.exists(userId, productId) > 0) {
                favorites.deleteFavorite(userId, productId);
                return false;
            }
            Product product = favorites.selectProduct(productId);
            if (product == null || !"ON_SALE".equals(product.getStatus())) {
                throw new BusinessException(HttpStatus.NOT_FOUND, "PRODUCT_NOT_AVAILABLE",
                        "该商品不存在或已下架，无法加入心愿单。");
            }
            if (favorites.countByUser(userId) >= MAX_FAVORITES) {
                throw new BusinessException(HttpStatus.CONFLICT, "FAVORITE_LIMIT_EXCEEDED",
                        "心愿单最多收藏 100 件商品，请先清理部分商品。");
            }
            favorites.insertFavorite(userId, productId);
            return true;
        } catch (DataIntegrityViolationException | ConcurrencyFailureException conflict) {
            throw new BusinessException(HttpStatus.CONFLICT, "FAVORITE_CONFLICT",
                    "心愿单状态已更新，请刷新页面查看。");
        }
    }

    @Transactional(isolation = Isolation.READ_COMMITTED)
    public void remove(SessionIdentity actor, long productId) {
        long userId = customers.lock(actor).getId();
        favorites.deleteFavorite(userId, productId);
    }
}
