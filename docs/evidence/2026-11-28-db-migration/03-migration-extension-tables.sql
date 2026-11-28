-- CSUCampusCraft 已有七表库升级脚本（MySQL 8.4 / InnoDB）。
-- 停止两端写入并备份后，使用 utf8mb4 客户端连接原开发库，在该库执行本脚本。
-- 全新演示库仍直接导入 02-schema-with-demo.sql；只需十表空结构时使用 01-schema.sql。
-- 三张新表初始为空，原有七表及其业务数据保持原状。
-- 已存在的同名表会跳过创建；复跑前如有手工建表，应先用 SHOW CREATE TABLE 对照 01-schema.sql。

-- 顾客收货地址簿
CREATE TABLE IF NOT EXISTS user_address (
    id BIGINT NOT NULL AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    label VARCHAR(20) NOT NULL DEFAULT '校园常用',
    receiver_name VARCHAR(50) NOT NULL,
    receiver_phone VARCHAR(30) NOT NULL,
    receiver_address VARCHAR(255) NOT NULL,
    is_default TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    updated_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    CONSTRAINT fk_address_user FOREIGN KEY (user_id) REFERENCES store_user (id)
        ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT ck_address_label CHECK (CHAR_LENGTH(TRIM(label)) > 0),
    CONSTRAINT ck_address_receiver CHECK (
        CHAR_LENGTH(TRIM(receiver_name)) > 0 AND
        CHAR_LENGTH(TRIM(receiver_phone)) > 0 AND
        CHAR_LENGTH(TRIM(receiver_address)) > 0
    ),
    CONSTRAINT ck_address_default CHECK (is_default IN (0, 1)),
    KEY idx_address_user_default (user_id, is_default, id)
) ENGINE=InnoDB DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_as_ci;

-- 商品收藏（心愿单）
CREATE TABLE IF NOT EXISTS product_favorite (
    id BIGINT NOT NULL AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    product_id BIGINT NOT NULL,
    created_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uk_favorite_user_product (user_id, product_id),
    CONSTRAINT fk_favorite_user FOREIGN KEY (user_id) REFERENCES store_user (id)
        ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_favorite_product FOREIGN KEY (product_id) REFERENCES product (id)
        ON DELETE RESTRICT ON UPDATE RESTRICT,
    KEY idx_favorite_user_created (user_id, created_at, id),
    KEY idx_favorite_product (product_id)
) ENGINE=InnoDB DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_as_ci;

-- 成交商品评价及管理员回复
CREATE TABLE IF NOT EXISTS product_review (
    id BIGINT NOT NULL AUTO_INCREMENT,
    order_id BIGINT NOT NULL,
    order_item_id BIGINT NOT NULL,
    user_id BIGINT NOT NULL,
    product_id BIGINT NOT NULL,
    rating TINYINT NOT NULL,
    content VARCHAR(500) NOT NULL,
    status VARCHAR(16) COLLATE utf8mb4_0900_bin NOT NULL DEFAULT 'VISIBLE',
    admin_reply VARCHAR(300) NULL,
    replied_at TIMESTAMP(6) NULL,
    created_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    updated_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uk_review_order_item (order_item_id),
    CONSTRAINT fk_review_order FOREIGN KEY (order_id) REFERENCES sales_order (id)
        ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_review_order_item FOREIGN KEY (order_item_id) REFERENCES sales_order_item (id)
        ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_review_user FOREIGN KEY (user_id) REFERENCES store_user (id)
        ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_review_product FOREIGN KEY (product_id) REFERENCES product (id)
        ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT ck_review_rating CHECK (rating BETWEEN 1 AND 5),
    CONSTRAINT ck_review_content CHECK (CHAR_LENGTH(TRIM(content)) > 0),
    CONSTRAINT ck_review_status CHECK (status IN ('VISIBLE', 'HIDDEN')),
    CONSTRAINT ck_review_reply CHECK (
        (admin_reply IS NULL AND replied_at IS NULL)
        OR (admin_reply IS NOT NULL AND CHAR_LENGTH(TRIM(admin_reply)) > 0 AND replied_at IS NOT NULL)
    ),
    KEY idx_review_product_status (product_id, status, created_at, id),
    KEY idx_review_status_created (status, created_at, id),
    KEY idx_review_user_created (user_id, created_at, id)
) ENGINE=InnoDB DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_as_ci;
