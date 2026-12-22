BEGIN;


INSERT INTO store_user
    (id, username, password_hash, display_name, role, status, email, phone)
VALUES
    (1, 'alice', '$2a$10$waT5E94UChp6TlLehqRdN.sqZ/l8CubIaYlUEew4idnNam7.K4Cp.', '林同学', 'CUSTOMER', 'ENABLED', 'alice@example.test', NULL),
    (2, 'bob', '$2a$10$5aZBeO9kwfh87QRvBLmmUuz/3Ki8NPpMxFOFg.WwuQk6.eDG34Zji', '陈同学', 'CUSTOMER', 'ENABLED', 'bob@example.test', NULL),
    (3, 'disabled', '$2a$10$Hc0M7oHn35X368OOycJjYu8MZhILn/pYWdqwWpOacS3SBuQhupMIq', '禁用教学账号', 'CUSTOMER', 'DISABLED', 'disabled@example.test', NULL),
    (4, 'admin', '$2a$10$ZPOz0tj2SRebbCmJp1oi9OOeT6N3Gj6SEPSWdJFMNpLM66h9TjXRi', '商城管理员', 'ADMIN', 'ENABLED', 'admin@example.test', NULL);

INSERT INTO category (id, code, parent_id, name, sort_order) VALUES
    (1, 'LANDMARK', NULL, '校园地标', 10),
    (2, 'COLLEGE', NULL, '学院风采', 20),
    (3, 'CLUB', NULL, '社团活动', 30),
    (4, 'SPORTS', NULL, '校园运动', 40),
    (5, 'GRADUATION', NULL, '毕业纪念', 50);

INSERT INTO category (id, code, parent_id, name, sort_order) VALUES
    (101, 'LANDMARK_STATIONERY', 1, '文具', 10),
    (102, 'LANDMARK_SOUVENIR', 1, '纪念周边', 20),
    (201, 'COLLEGE_STATIONERY', 2, '文具', 10),
    (202, 'COLLEGE_SOUVENIR', 2, '纪念周边', 20),
    (301, 'CLUB_STATIONERY', 3, '文具', 10),
    (302, 'CLUB_SOUVENIR', 3, '纪念周边', 20),
    (401, 'SPORTS_STATIONERY', 4, '文具', 10),
    (402, 'SPORTS_SOUVENIR', 4, '纪念周边', 20),
    (501, 'GRADUATION_STATIONERY', 5, '文具', 10),
    (502, 'GRADUATION_SOUVENIR', 5, '纪念周边', 20);

INSERT INTO product
    (id, sku, category_id, name, summary, description, cover_image, price, stock, status, sort_order, version)
    VALUES
    (1, 'CSU-LMK-NOTE-01', 101, '潇湘校区图书馆方格本', '以潇湘校区图书馆为主题的方格本。演示库初始化后可售 10 本，用于购买与补货并发验证。', '以潇湘校区图书馆为主题的方格本。演示库初始化后可售 10 本，用于购买与补货并发验证。 商品和价格均为教学演示数据。', 'images/products/csu-lmk-note-01.svg', 18.00, 10, 'ON_SALE', 10, 0),
    (2, 'CSU-LMK-BOOKMARK-01', 101, '玉带河书签', '以潇湘校区玉带河为主题的纸质书签。', '以潇湘校区玉带河为主题的纸质书签。 商品和价格均为教学演示数据。', 'images/products/csu-lmk-bookmark-01.svg', 8.00, 25, 'ON_SALE', 20, 0),
    (3, 'CSU-LMK-FOLDER-01', 101, '潇湘阅览文件夹', '校园文创课程样品。设计主题为潇湘阅览文件夹。', '校园文创课程样品。设计主题为潇湘阅览文件夹。 商品和价格均为教学演示数据。', 'images/products/csu-lmk-folder-01.svg', 16.90, 22, 'ON_SALE', 30, 0),
    (4, 'CSU-LMK-TABS-01', 101, '图书馆索引便利贴', '校园文创课程样品。设计主题为图书馆索引便利贴。', '校园文创课程样品。设计主题为图书馆索引便利贴。 商品和价格均为教学演示数据。', 'images/products/csu-lmk-tabs-01.svg', 9.90, 45, 'ON_SALE', 40, 0),
    (5, 'CSU-LMK-NOTE-02', 101, '玉带河横线本', '校园文创课程样品。设计主题为玉带河横线本。', '校园文创课程样品。设计主题为玉带河横线本。 商品和价格均为教学演示数据。', 'images/products/csu-lmk-note-02.svg', 16.00, 24, 'ON_SALE', 50, 0),
    (6, 'CSU-LMK-NOTE-03', 101, '校史参观纪事册', '校园文创课程样品。设计主题为校史参观纪事册。', '校园文创课程样品。设计主题为校史参观纪事册。 商品和价格均为教学演示数据。', 'images/products/csu-lmk-note-03.svg', 22.00, 8, 'ON_SALE', 60, 0),
    (7, 'CSU-LMK-MAGNET-01', 102, '校史馆冰箱贴', '以玉带河畔的中南大学校史馆为设计主题。', '以玉带河畔的中南大学校史馆为设计主题。 商品和价格均为教学演示数据。', 'images/products/csu-lmk-magnet-01.svg', 24.00, 25, 'ON_SALE', 70, 0),
    (8, 'CSU-LMK-CARDS-01', 102, '潇湘校区地标明信片套装', '固定套装，按套购买及计库存。', '固定套装，按套购买及计库存。 商品和价格均为教学演示数据。', 'images/products/csu-lmk-cards-01.svg', 19.90, 30, 'ON_SALE', 80, 0),
    (9, 'CSU-LMK-KEY-01', 102, '图书馆线稿挂件', '校园文创课程样品。设计主题为图书馆线稿挂件。', '校园文创课程样品。设计主题为图书馆线稿挂件。 商品和价格均为教学演示数据。', 'images/products/csu-lmk-key-01.svg', 12.90, 14, 'ON_SALE', 90, 0),
    (10, 'CSU-LMK-PIN-01', 102, '校史馆线描徽章', '校园文创课程样品。设计主题为校史馆线描徽章。', '校园文创课程样品。设计主题为校史馆线描徽章。 商品和价格均为教学演示数据。', 'images/products/csu-lmk-pin-01.svg', 14.90, 20, 'ON_SALE', 100, 0),
    (11, 'CSU-LMK-ART-01', 102, '玉带河插画装饰画', '上架售罄示例，可浏览，不能购买。', '上架售罄示例，可浏览，不能购买。 商品和价格均为教学演示数据。', 'images/products/csu-lmk-art-01.svg', 32.00, 0, 'ON_SALE', 110, 0),
    (12, 'CSU-LMK-STICKER-01', 102, '潇湘地标贴纸包', '下架示例。', '下架示例。 商品和价格均为教学演示数据。', 'images/products/csu-lmk-sticker-01.svg', 9.90, 18, 'DRAFT', 120, 0),
    (13, 'CSU-COL-MEMO-01', 201, '计算机学院代码便签', '以计算机学院为主题的代码风格便签。', '以计算机学院为主题的代码风格便签。 商品和价格均为教学演示数据。', 'images/products/csu-col-memo-01.svg', 12.80, 35, 'ON_SALE', 130, 0),
    (14, 'CSU-COL-NOTE-01', 201, '材料科学与工程学院晶格笔记本', '校园文创课程样品。设计主题为材料科学与工程学院晶格笔记本。', '校园文创课程样品。设计主题为材料科学与工程学院晶格笔记本。 商品和价格均为教学演示数据。', 'images/products/csu-col-note-01.svg', 25.00, 23, 'ON_SALE', 140, 0),
    (15, 'CSU-COL-SKETCH-01', 201, '建筑与艺术学院草图本', '校园文创课程样品。设计主题为建筑与艺术学院草图本。', '校园文创课程样品。设计主题为建筑与艺术学院草图本。 商品和价格均为教学演示数据。', 'images/products/csu-col-sketch-01.svg', 28.00, 12, 'ON_SALE', 150, 0),
    (16, 'CSU-COL-BOOKMARK-01', 201, '材料科学与工程学院晶格书签', '校园文创课程样品。设计主题为材料科学与工程学院晶格书签。', '校园文创课程样品。设计主题为材料科学与工程学院晶格书签。 商品和价格均为教学演示数据。', 'images/products/csu-col-bookmark-01.svg', 8.80, 17, 'ON_SALE', 160, 0),
    (17, 'CSU-COL-NOTE-02', 201, '计算机学院算法练习本', '校园文创课程样品。设计主题为计算机学院算法练习本。', '校园文创课程样品。设计主题为计算机学院算法练习本。 商品和价格均为教学演示数据。', 'images/products/csu-col-note-02.svg', 15.50, 12, 'ON_SALE', 170, 0),
    (18, 'CSU-COL-PEN-01', 201, '建筑与艺术学院线稿铅笔套装', '低库存示例，购物车可预置超过当前库存的数量。', '低库存示例，购物车可预置超过当前库存的数量。 商品和价格均为教学演示数据。', 'images/products/csu-col-pen-01.svg', 13.00, 1, 'ON_SALE', 180, 0),
    (19, 'CSU-COL-PIN-01', 202, '计算机学院像素徽章', '校园文创课程样品。设计主题为计算机学院像素徽章。', '校园文创课程样品。设计主题为计算机学院像素徽章。 商品和价格均为教学演示数据。', 'images/products/csu-col-pin-01.svg', 16.00, 26, 'ON_SALE', 190, 0),
    (20, 'CSU-COL-STAND-01', 202, '建筑与艺术学院建筑线稿立牌', '校园文创课程样品。设计主题为建筑与艺术学院建筑线稿立牌。', '校园文创课程样品。设计主题为建筑与艺术学院建筑线稿立牌。 商品和价格均为教学演示数据。', 'images/products/csu-col-stand-01.svg', 29.90, 15, 'ON_SALE', 200, 0),
    (21, 'CSU-COL-MAGNET-01', 202, '材料科学与工程学院晶格磁贴', '校园文创课程样品。设计主题为材料科学与工程学院晶格磁贴。', '校园文创课程样品。设计主题为材料科学与工程学院晶格磁贴。 商品和价格均为教学演示数据。', 'images/products/csu-col-magnet-01.svg', 19.00, 17, 'ON_SALE', 210, 0),
    (22, 'CSU-COL-KEY-01', 202, '计算机学院像素钥匙扣', '校园文创课程样品。设计主题为计算机学院像素钥匙扣。', '校园文创课程样品。设计主题为计算机学院像素钥匙扣。 商品和价格均为教学演示数据。', 'images/products/csu-col-key-01.svg', 14.90, 20, 'ON_SALE', 220, 0),
    (23, 'CSU-COL-CARDS-01', 202, '学院风采明信片套装', '校园文创课程样品。设计主题为学院风采明信片套装。', '校园文创课程样品。设计主题为学院风采明信片套装。 商品和价格均为教学演示数据。', 'images/products/csu-col-cards-01.svg', 23.00, 18, 'ON_SALE', 230, 0),
    (24, 'CSU-COL-STICKER-01', 202, '学院风采插画贴纸包', '下架示例。', '下架示例。 商品和价格均为教学演示数据。', 'images/products/csu-col-sticker-01.svg', 12.90, 12, 'DRAFT', 240, 0),
    (25, 'CSU-CLB-FOLDER-01', 301, '社团招新文件夹', '校园文创课程样品。设计主题为社团招新文件夹。', '校园文创课程样品。设计主题为社团招新文件夹。 商品和价格均为教学演示数据。', 'images/products/csu-clb-folder-01.svg', 11.90, 30, 'ON_SALE', 250, 0),
    (26, 'CSU-CLB-NOTE-01', 301, '校园摄影手账本', '校园文创课程样品。设计主题为校园摄影手账本。', '校园文创课程样品。设计主题为校园摄影手账本。 商品和价格均为教学演示数据。', 'images/products/csu-clb-note-01.svg', 21.00, 30, 'ON_SALE', 260, 0),
    (27, 'CSU-CLB-NOTE-02', 301, '校园乐队练习记事本', '校园文创课程样品。设计主题为校园乐队练习记事本。', '校园文创课程样品。设计主题为校园乐队练习记事本。 商品和价格均为教学演示数据。', 'images/products/csu-clb-note-02.svg', 16.90, 15, 'ON_SALE', 270, 0),
    (28, 'CSU-CLB-MEMO-01', 301, '校园志愿活动便利贴', '校园文创课程样品。设计主题为校园志愿活动便利贴。', '校园文创课程样品。设计主题为校园志愿活动便利贴。 商品和价格均为教学演示数据。', 'images/products/csu-clb-memo-01.svg', 8.90, 35, 'ON_SALE', 280, 0),
    (29, 'CSU-CLB-BOOKMARK-01', 301, '社团读书会纸质书签', '上架售罄示例。', '上架售罄示例。 商品和价格均为教学演示数据。', 'images/products/csu-clb-bookmark-01.svg', 6.90, 0, 'ON_SALE', 290, 0),
    (30, 'CSU-CLB-FOLDER-02', 301, '社团活动记录册', '下架示例。', '下架示例。 商品和价格均为教学演示数据。', 'images/products/csu-clb-folder-02.svg', 18.50, 6, 'DRAFT', 300, 0),
    (31, 'CSU-CLB-KEY-01', 302, '摄影主题钥匙扣', '校园文创课程样品。设计主题为摄影主题钥匙扣。', '校园文创课程样品。设计主题为摄影主题钥匙扣。 商品和价格均为教学演示数据。', 'images/products/csu-clb-key-01.svg', 14.00, 22, 'ON_SALE', 310, 0),
    (32, 'CSU-CLB-PIN-01', 302, '校园乐队主题徽章', '校园文创课程样品。设计主题为校园乐队主题徽章。', '校园文创课程样品。设计主题为校园乐队主题徽章。 商品和价格均为教学演示数据。', 'images/products/csu-clb-pin-01.svg', 15.00, 19, 'ON_SALE', 320, 0),
    (33, 'CSU-CLB-CARDS-01', 302, '社团活动主题明信片套装', '校园文创课程样品。设计主题为社团活动主题明信片套装。', '校园文创课程样品。设计主题为社团活动主题明信片套装。 商品和价格均为教学演示数据。', 'images/products/csu-clb-cards-01.svg', 18.00, 13, 'ON_SALE', 330, 0),
    (34, 'CSU-CLB-STICKER-01', 302, '校园舞台贴纸套装', '校园文创课程样品。设计主题为校园舞台贴纸套装。', '校园文创课程样品。设计主题为校园舞台贴纸套装。 商品和价格均为教学演示数据。', 'images/products/csu-clb-sticker-01.svg', 9.90, 24, 'ON_SALE', 340, 0),
    (35, 'CSU-CLB-MAGNET-01', 302, '摄影取景框冰箱贴', '校园文创课程样品。设计主题为摄影取景框冰箱贴。', '校园文创课程样品。设计主题为摄影取景框冰箱贴。 商品和价格均为教学演示数据。', 'images/products/csu-clb-magnet-01.svg', 21.00, 9, 'ON_SALE', 350, 0),
    (36, 'CSU-CLB-STAND-01', 302, '校园演出亚克力立牌', '覆盖封面资源缺失的教学场景，页面应回退到默认占位图。', '覆盖封面资源缺失的教学场景，页面应回退到默认占位图。 商品和价格均为教学演示数据。', 'images/demo-missing.svg', 29.00, 7, 'ON_SALE', 360, 0),
    (37, 'CSU-SPT-NOTE-01', 401, '潇湘校区体育场赛事记录本', '以潇湘校区体育场为主题的比赛记录本。', '以潇湘校区体育场为主题的比赛记录本。 商品和价格均为教学演示数据。', 'images/products/csu-spt-note-01.svg', 19.00, 18, 'ON_SALE', 370, 0),
    (38, 'CSU-SPT-CASE-01', 401, '跑道主题笔袋', '校园文创课程样品。设计主题为跑道主题笔袋。', '校园文创课程样品。设计主题为跑道主题笔袋。 商品和价格均为教学演示数据。', 'images/products/csu-spt-case-01.svg', 24.00, 20, 'ON_SALE', 380, 0),
    (39, 'CSU-SPT-MEMO-01', 401, '训练计划便利贴', '校园文创课程样品。设计主题为训练计划便利贴。', '校园文创课程样品。设计主题为训练计划便利贴。 商品和价格均为教学演示数据。', 'images/products/csu-spt-memo-01.svg', 10.00, 16, 'ON_SALE', 390, 0),
    (40, 'CSU-SPT-NOTE-02', 401, '校园运动积分记录册', '校园文创课程样品。设计主题为校园运动积分记录册。', '校园文创课程样品。设计主题为校园运动积分记录册。 商品和价格均为教学演示数据。', 'images/products/csu-spt-note-02.svg', 16.00, 21, 'ON_SALE', 400, 0),
    (41, 'CSU-SPT-BOOKMARK-01', 401, '田径主题书签', '校园文创课程样品。设计主题为田径主题书签。', '校园文创课程样品。设计主题为田径主题书签。 商品和价格均为教学演示数据。', 'images/products/csu-spt-bookmark-01.svg', 7.90, 18, 'ON_SALE', 410, 0),
    (42, 'CSU-SPT-FOLDER-01', 401, '校园球赛文件夹', '下架示例。', '下架示例。 商品和价格均为教学演示数据。', 'images/products/csu-spt-folder-01.svg', 13.00, 11, 'DRAFT', 420, 0),
    (43, 'CSU-SPT-PIN-01', 402, '校园运动纪念章', '校园文创课程样品。设计主题为校园运动纪念章。', '校园文创课程样品。设计主题为校园运动纪念章。 商品和价格均为教学演示数据。', 'images/products/csu-spt-pin-01.svg', 17.00, 18, 'ON_SALE', 430, 0),
    (44, 'CSU-SPT-KEY-01', 402, '体育场跑道挂件', '校园文创课程样品。设计主题为体育场跑道挂件。', '校园文创课程样品。设计主题为体育场跑道挂件。 商品和价格均为教学演示数据。', 'images/products/csu-spt-key-01.svg', 15.00, 21, 'ON_SALE', 440, 0),
    (45, 'CSU-SPT-MAGNET-01', 402, '潇湘校区体育场冰箱贴', '校园文创课程样品。设计主题为潇湘校区体育场冰箱贴。', '校园文创课程样品。设计主题为潇湘校区体育场冰箱贴。 商品和价格均为教学演示数据。', 'images/products/csu-spt-magnet-01.svg', 22.00, 14, 'ON_SALE', 450, 0),
    (46, 'CSU-SPT-CARDS-01', 402, '校园运动主题明信片套装', '校园文创课程样品。设计主题为校园运动主题明信片套装。', '校园文创课程样品。设计主题为校园运动主题明信片套装。 商品和价格均为教学演示数据。', 'images/products/csu-spt-cards-01.svg', 18.90, 11, 'ON_SALE', 460, 0),
    (47, 'CSU-SPT-STAND-01', 402, '校园田径主题立牌', '上架售罄示例。', '上架售罄示例。 商品和价格均为教学演示数据。', 'images/products/csu-spt-stand-01.svg', 27.00, 0, 'ON_SALE', 470, 0),
    (48, 'CSU-SPT-STICKER-01', 402, '校运会纪念贴纸包', '校园文创课程样品。设计主题为校运会纪念贴纸包。', '校园文创课程样品。设计主题为校运会纪念贴纸包。 商品和价格均为教学演示数据。', 'images/products/csu-spt-sticker-01.svg', 10.90, 16, 'ON_SALE', 480, 0),
    (49, 'CSU-GRAD-NOTE-01', 501, '毕业留言本', '校园文创课程样品。设计主题为毕业留言本。', '校园文创课程样品。设计主题为毕业留言本。 商品和价格均为教学演示数据。', 'images/products/csu-grad-note-01.svg', 25.00, 26, 'ON_SALE', 490, 0),
    (50, 'CSU-GRAD-CARDS-01', 501, '毕业祝福卡片套装', '多张祝福卡片成套出售，按套计库存。', '多张祝福卡片成套出售，按套计库存。 商品和价格均为教学演示数据。', 'images/products/csu-grad-cards-01.svg', 18.00, 19, 'ON_SALE', 500, 0),
    (51, 'CSU-GRAD-FOLDER-01', 501, '毕业合影收纳夹', '校园文创课程样品。设计主题为毕业合影收纳夹。', '校园文创课程样品。设计主题为毕业合影收纳夹。 商品和价格均为教学演示数据。', 'images/products/csu-grad-folder-01.svg', 19.90, 16, 'ON_SALE', 510, 0),
    (52, 'CSU-GRAD-BOOKMARK-01', 501, '毕业季书签', '校园文创课程样品。设计主题为毕业季书签。', '校园文创课程样品。设计主题为毕业季书签。 商品和价格均为教学演示数据。', 'images/products/csu-grad-bookmark-01.svg', 9.90, 20, 'ON_SALE', 520, 0),
    (53, 'CSU-GRAD-MEMO-01', 501, '毕业季纪念便签', '校园文创课程样品。设计主题为毕业季纪念便签。', '校园文创课程样品。设计主题为毕业季纪念便签。 商品和价格均为教学演示数据。', 'images/products/csu-grad-memo-01.svg', 12.90, 16, 'ON_SALE', 530, 0),
    (54, 'CSU-GRAD-NOTE-02', 501, '毕业季回忆册', '下架示例。', '下架示例。 商品和价格均为教学演示数据。', 'images/products/csu-grad-note-02.svg', 29.90, 13, 'DRAFT', 540, 0),
    (55, 'CSU-GRAD-KEY-01', 502, '毕业帽钥匙扣', '独立 SKU。作为礼盒成分另行销售时使用自身库存。', '独立 SKU。作为礼盒成分另行销售时使用自身库存。 商品和价格均为教学演示数据。', 'images/products/csu-grad-key-01.svg', 12.00, 29, 'ON_SALE', 550, 0),
    (56, 'CSU-GRAD-BOX-01', 502, '中南毕业纪念礼盒', '成品礼盒含潇湘校区地标明信片套装、毕业徽章和毕业帽钥匙扣。按盒定价、按盒计库存。', '成品礼盒含潇湘校区地标明信片套装、毕业徽章和毕业帽钥匙扣。按盒定价、按盒计库存。 商品和价格均为教学演示数据。', 'images/products/csu-grad-box-01.svg', 49.00, 13, 'ON_SALE', 560, 0),
    (57, 'CSU-GRAD-PIN-01', 502, '毕业徽章', '独立 SKU。作为礼盒成分另行销售时使用自身库存。', '独立 SKU。作为礼盒成分另行销售时使用自身库存。 商品和价格均为教学演示数据。', 'images/products/csu-grad-pin-01.svg', 15.00, 30, 'ON_SALE', 570, 0),
    (58, 'CSU-GRAD-MAGNET-01', 502, '毕业合影主题磁贴', '校园文创课程样品。设计主题为毕业合影主题磁贴。', '校园文创课程样品。设计主题为毕业合影主题磁贴。 商品和价格均为教学演示数据。', 'images/products/csu-grad-magnet-01.svg', 21.00, 18, 'ON_SALE', 580, 0),
    (59, 'CSU-GRAD-STAND-01', 502, '毕业帽亚克力立牌', '校园文创课程样品。设计主题为毕业帽亚克力立牌。', '校园文创课程样品。设计主题为毕业帽亚克力立牌。 商品和价格均为教学演示数据。', 'images/products/csu-grad-stand-01.svg', 28.00, 11, 'ON_SALE', 590, 0),
    (60, 'CSU-GRAD-STICKER-01', 502, '毕业寄语贴纸套装', '下架示例。', '下架示例。 商品和价格均为教学演示数据。', 'images/products/csu-grad-sticker-01.svg', 11.90, 10, 'DRAFT', 600, 0);

INSERT INTO product_image (product_id, image_path, alt_text, sort_order)
SELECT p.id,
       CASE image_slot.slot_no
           WHEN 1 THEN p.cover_image
           WHEN 2 THEN CONCAT('images/products/', LOWER(p.sku), '-detail.svg')
           WHEN 3 THEN CASE
               WHEN p.category_id = 101 THEN 'images/themes/landmark-stationery.svg'
               WHEN p.category_id = 102 THEN 'images/themes/landmark-souvenir.svg'
               WHEN p.category_id = 201 THEN 'images/themes/college-stationery.svg'
               WHEN p.category_id = 202 THEN 'images/themes/college-souvenir.svg'
               WHEN p.category_id = 301 THEN 'images/themes/club-stationery.svg'
               WHEN p.category_id = 302 THEN 'images/themes/club-souvenir.svg'
               WHEN p.category_id = 401 THEN 'images/themes/sports-stationery.svg'
               WHEN p.category_id = 402 THEN 'images/themes/sports-souvenir.svg'
               WHEN p.category_id = 501 THEN 'images/themes/graduation-stationery.svg'
               ELSE 'images/themes/graduation-souvenir.svg'
           END
           ELSE CASE
               WHEN p.category_id IN (101, 102) THEN 'images/themes/landmark-stationery.svg'
               WHEN p.category_id IN (201, 202) THEN 'images/themes/college-stationery.svg'
               WHEN p.category_id IN (301, 302) THEN 'images/themes/club-souvenir.svg'
               WHEN p.category_id IN (401, 402) THEN 'images/themes/sports-stationery.svg'
               ELSE 'images/themes/graduation-box.svg'
           END
       END,
       CONCAT(p.name, CASE image_slot.slot_no WHEN 1 THEN ' · 商品主图' WHEN 2 THEN ' · 图案细节' WHEN 3 THEN ' · 主题场景' ELSE ' · 系列陈列' END),
       image_slot.slot_no * 10
FROM product p
CROSS JOIN (SELECT 1 AS slot_no UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4) AS image_slot
WHERE p.sku IN (
    'CSU-LMK-NOTE-01', 'CSU-LMK-BOOKMARK-01', 'CSU-LMK-MAGNET-01', 'CSU-LMK-CARDS-01',
    'CSU-COL-MEMO-01', 'CSU-COL-NOTE-01', 'CSU-COL-PIN-01', 'CSU-COL-STAND-01',
    'CSU-CLB-FOLDER-01', 'CSU-CLB-NOTE-01', 'CSU-CLB-KEY-01', 'CSU-CLB-PIN-01',
    'CSU-SPT-NOTE-01', 'CSU-SPT-CASE-01', 'CSU-SPT-PIN-01', 'CSU-SPT-KEY-01',
    'CSU-GRAD-NOTE-01', 'CSU-GRAD-CARDS-01', 'CSU-GRAD-KEY-01', 'CSU-GRAD-BOX-01'
)
ORDER BY p.id, image_slot.slot_no;

INSERT INTO product_image (product_id, image_path, alt_text, sort_order)
SELECT p.id, p.cover_image, CONCAT(p.name, ' · 主题展示图'), 10
FROM product p
WHERE p.sku IN (
    'CSU-LMK-FOLDER-01', 'CSU-LMK-TABS-01', 'CSU-LMK-KEY-01', 'CSU-LMK-PIN-01',
    'CSU-COL-SKETCH-01', 'CSU-COL-BOOKMARK-01', 'CSU-COL-MAGNET-01', 'CSU-COL-KEY-01',
    'CSU-CLB-NOTE-02', 'CSU-CLB-MEMO-01', 'CSU-CLB-CARDS-01', 'CSU-CLB-STICKER-01',
    'CSU-SPT-MEMO-01', 'CSU-SPT-NOTE-02', 'CSU-SPT-MAGNET-01', 'CSU-SPT-CARDS-01',
    'CSU-GRAD-FOLDER-01', 'CSU-GRAD-BOOKMARK-01', 'CSU-GRAD-PIN-01', 'CSU-GRAD-MAGNET-01'
)
ORDER BY p.id;

CREATE TEMPORARY TABLE _csucampuscraft_demo_orders (
    order_no VARCHAR(40) PRIMARY KEY,
    username VARCHAR(50) NOT NULL,
    status VARCHAR(16) NOT NULL,
    age_hours INTEGER NOT NULL,
    receiver_name VARCHAR(50) NOT NULL,
    receiver_phone VARCHAR(30) NOT NULL,
    receiver_address VARCHAR(255) NOT NULL
);

CREATE TEMPORARY TABLE _csucampuscraft_demo_items (
    order_no VARCHAR(40) NOT NULL,
    sku VARCHAR(40) NOT NULL,
    quantity INTEGER NOT NULL,
    unit_price DECIMAL(12,2) NOT NULL,
    PRIMARY KEY (order_no, sku)
);

CREATE TEMPORARY TABLE _csucampuscraft_demo_cart (
    username VARCHAR(50) NOT NULL,
    sku VARCHAR(40) NOT NULL,
    quantity INTEGER NOT NULL,
    PRIMARY KEY (username, sku)
);

INSERT INTO _csucampuscraft_demo_orders
    (order_no, username, status, age_hours, receiver_name, receiver_phone, receiver_address)
VALUES
    ('DEMO-202611-AL-01', 'alice', 'PENDING_PAYMENT', 1, '林同学', '13800000001', '课程测试地址 A'),
    ('DEMO-202611-AL-02', 'alice', 'PAID', 25, '林同学', '13800000001', '课程测试地址 A'),
    ('DEMO-202611-AL-03', 'alice', 'SHIPPED', 72, '林同学', '13800000001', '课程测试地址 A'),
    ('DEMO-202611-AL-04', 'alice', 'COMPLETED', 168, '林同学', '13800000001', '课程测试地址 A'),
    ('DEMO-202611-AL-05', 'alice', 'CANCELLED', 48, '林同学', '13800000001', '课程测试地址 A'),
    ('DEMO-202611-BO-01', 'bob', 'PENDING_PAYMENT', 2, '陈同学', '13800000002', '课程测试地址 B'),
    ('DEMO-202611-BO-02', 'bob', 'PAID', 49, '陈同学', '13800000002', '课程测试地址 B'),
    ('DEMO-202611-BO-03', 'bob', 'SHIPPED', 96, '陈同学', '13800000002', '课程测试地址 B'),
    ('DEMO-202611-BO-04', 'bob', 'COMPLETED', 192, '陈同学', '13800000002', '课程测试地址 B'),
    ('DEMO-202611-BO-05', 'bob', 'CANCELLED', 24, '陈同学', '13800000002', '课程测试地址 B');
INSERT INTO _csucampuscraft_demo_items (order_no, sku, quantity, unit_price) VALUES
    ('DEMO-202611-AL-01', 'CSU-COL-MEMO-01', 2, 12.80),
    ('DEMO-202611-AL-01', 'CSU-GRAD-BOX-01', 1, 49.00),
    ('DEMO-202611-AL-02', 'CSU-LMK-MAGNET-01', 1, 24.00),
    ('DEMO-202611-AL-02', 'CSU-CLB-NOTE-01', 1, 21.00),
    ('DEMO-202611-AL-03', 'CSU-COL-NOTE-01', 2, 25.00),
    ('DEMO-202611-AL-03', 'CSU-COL-PIN-01', 1, 16.00),
    ('DEMO-202611-AL-04', 'CSU-SPT-NOTE-01', 2, 17.00),
    ('DEMO-202611-AL-04', 'CSU-SPT-KEY-01', 1, 15.00),
    ('DEMO-202611-AL-05', 'CSU-CLB-PIN-01', 1, 15.00),
    ('DEMO-202611-AL-05', 'CSU-LMK-CARDS-01', 2, 19.90),
    ('DEMO-202611-BO-01', 'CSU-GRAD-NOTE-01', 2, 25.00),
    ('DEMO-202611-BO-01', 'CSU-CLB-KEY-01', 1, 14.00),
    ('DEMO-202611-BO-02', 'CSU-COL-STAND-01', 1, 29.90),
    ('DEMO-202611-BO-02', 'CSU-LMK-BOOKMARK-01', 2, 8.00),
    ('DEMO-202611-BO-03', 'CSU-GRAD-KEY-01', 1, 10.00),
    ('DEMO-202611-BO-03', 'CSU-GRAD-CARDS-01', 1, 18.00),
    ('DEMO-202611-BO-04', 'CSU-LMK-CARDS-01', 1, 19.90),
    ('DEMO-202611-BO-04', 'CSU-SPT-PIN-01', 2, 17.00),
    ('DEMO-202611-BO-05', 'CSU-CLB-CARDS-01', 1, 18.00),
    ('DEMO-202611-BO-05', 'CSU-SPT-CASE-01', 1, 24.00);

INSERT INTO _csucampuscraft_demo_cart (username, sku, quantity) VALUES
    ('alice', 'CSU-LMK-NOTE-01', 2),
    ('alice', 'CSU-GRAD-BOX-01', 1),
    ('alice', 'CSU-COL-PEN-01', 2),
    ('alice', 'CSU-CLB-FOLDER-02', 1),
    ('alice', 'CSU-SPT-STAND-01', 1),
    ('alice', 'CSU-COL-NOTE-01', 1),
    ('bob', 'CSU-LMK-CARDS-01', 1),
    ('bob', 'CSU-GRAD-KEY-01', 1),
    ('bob', 'CSU-CLB-NOTE-01', 2),
    ('bob', 'CSU-SPT-PIN-01', 1);

INSERT INTO sales_order
    (order_no, user_id, status, total_amount, receiver_name, receiver_phone, receiver_address,
     created_at, updated_at, payment_method, payment_no, paid_at, cancelled_at, shipped_at, completed_at)
WITH order_created AS (
    SELECT d.*, u.id AS user_id, CURRENT_TIMESTAMP - d.age_hours * INTERVAL '1 hour' AS created_at
    FROM _csucampuscraft_demo_orders d
    JOIN store_user u ON u.username = d.username
    WHERE u.role = 'CUSTOMER' AND u.status = 'ENABLED'
), order_timed AS (
    SELECT c.*,
           CASE WHEN status IN ('PAID', 'SHIPPED', 'COMPLETED') THEN created_at + INTERVAL '5 MINUTE' END AS paid_at,
           CASE WHEN status = 'CANCELLED' THEN created_at + INTERVAL '15 MINUTE' END AS cancelled_at,
           CASE WHEN status IN ('SHIPPED', 'COMPLETED') THEN created_at + INTERVAL '24 HOUR' END AS shipped_at,
           CASE WHEN status = 'COMPLETED' THEN created_at + INTERVAL '72 HOUR' END AS completed_at
    FROM order_created c
), order_totals AS (
    SELECT order_no, SUM(unit_price * quantity) AS amount
    FROM _csucampuscraft_demo_items
    GROUP BY order_no
)
SELECT d.order_no, d.user_id, d.status, t.amount, d.receiver_name, d.receiver_phone, d.receiver_address,
       d.created_at, COALESCE(d.completed_at, d.shipped_at, d.cancelled_at, d.paid_at, d.created_at),
       CASE WHEN d.paid_at IS NOT NULL THEN 'MOCK' END,
       CASE WHEN d.paid_at IS NOT NULL THEN CONCAT('MOCK-', d.order_no) END,
       d.paid_at, d.cancelled_at, d.shipped_at, d.completed_at
FROM order_timed d
JOIN order_totals t ON t.order_no = d.order_no
ORDER BY d.order_no;

INSERT INTO sales_order_item
    (order_id, product_id, sku_snapshot, product_name_snapshot, cover_image_snapshot,
     unit_price, quantity, line_amount)
SELECT o.id, p.id, p.sku, p.name, p.cover_image, i.unit_price, i.quantity, i.unit_price * i.quantity
FROM _csucampuscraft_demo_items i
JOIN sales_order o ON o.order_no = i.order_no
JOIN product p ON p.sku = i.sku
ORDER BY o.id, p.id;

WITH sold AS (
    SELECT i.product_id, SUM(i.quantity) AS quantity
    FROM sales_order_item i
    JOIN sales_order o ON o.id = i.order_id
    WHERE o.status <> 'CANCELLED'
    GROUP BY i.product_id
)
UPDATE product p SET stock=p.stock-s.quantity, version=p.version+1 FROM sold s WHERE p.id=s.product_id;

INSERT INTO cart_item (user_id, product_id, quantity, version)
SELECT u.id, p.id, d.quantity, 0
FROM _csucampuscraft_demo_cart d
JOIN store_user u ON u.username = d.username
JOIN product p ON p.sku = d.sku
ORDER BY u.id, p.id;

INSERT INTO user_address (user_id, label, receiver_name, receiver_phone, receiver_address, is_default)
SELECT u.id, '潇湘宿舍', '林同学', '13800000001', '湖南省长沙市岳麓区中南大学潇湘校区升华学生公寓 16 栋', 1
FROM store_user u WHERE u.username = 'alice'
UNION ALL
SELECT u.id, '图书馆自习', '林同学', '13800000001', '湖南省长沙市岳麓区中南大学潇湘校区新图书馆南门包裹站', 0
FROM store_user u WHERE u.username = 'alice'
UNION ALL
SELECT u.id, '铁道宿舍', '陈同学', '13800000002', '湖南省长沙市天心区中南大学铁道校区学生公寓 5 栋', 1
FROM store_user u WHERE u.username = 'bob'
UNION ALL
SELECT u.id, '杏林校区', '陈同学', '13800000002', '湖南省长沙市岳麓区中南大学杏林校区学生生活区驿站', 0
FROM store_user u WHERE u.username = 'bob';

INSERT INTO product_favorite (user_id, product_id)
SELECT u.id, p.id
FROM store_user u
JOIN product p ON (
    (u.username = 'alice' AND p.sku IN ('CSU-GRAD-BOX-01', 'CSU-LMK-NOTE-01', 'CSU-COL-PIN-01'))
    OR (u.username = 'bob' AND p.sku IN ('CSU-LMK-MAGNET-01', 'CSU-SPT-CASE-01'))
)
ORDER BY u.id, p.id;

INSERT INTO product_review
    (order_id, order_item_id, user_id, product_id, rating, content, status, admin_reply, replied_at, created_at)
SELECT o.id, oi.id, o.user_id, oi.product_id,
       CASE WHEN oi.sku_snapshot IN ('CSU-SPT-NOTE-01', 'CSU-LMK-CARDS-01') THEN 5 ELSE 4 END,
       CASE oi.sku_snapshot
           WHEN 'CSU-SPT-NOTE-01' THEN '潇湘体育场主题的纸张很厚实，方格内页记录运动打卡和实验笔记都很顺手！'
           WHEN 'CSU-SPT-KEY-01' THEN '跑道挂件质感不错，挂在书包上很有中南特色。'
           WHEN 'CSU-LMK-CARDS-01' THEN '明信片印刷非常清晰，图书馆和校史馆插画很适合寄给外校同学留念。'
           ELSE '金属微章做工细致，别在帆布包上很好看。'
       END,
       'VISIBLE',
       CASE WHEN oi.sku_snapshot = 'CSU-SPT-NOTE-01' THEN '感谢林同学支持校园文创，祝学习与运动都收获满满！' END,
       CASE WHEN oi.sku_snapshot = 'CSU-SPT-NOTE-01' THEN o.completed_at + INTERVAL '2 HOUR' END,
       o.completed_at + INTERVAL '1 HOUR'
FROM sales_order o
JOIN sales_order_item oi ON oi.order_id = o.id
WHERE o.status = 'COMPLETED'
ORDER BY oi.id;


CREATE TEMPORARY TABLE _csucampuscraft_demo_assert (
    assertion VARCHAR(40) NOT NULL PRIMARY KEY
);
INSERT INTO _csucampuscraft_demo_assert (assertion)
VALUES ('unexpected-demo-row-count'), ('demo-order-totals-mismatch');

INSERT INTO _csucampuscraft_demo_assert (assertion)
SELECT 'unexpected-demo-row-count'
WHERE (SELECT COUNT(*) FROM store_user) <> 4
   OR (SELECT COUNT(*) FROM category) <> 15
   OR (SELECT COUNT(*) FROM product) <> 60
   OR (SELECT COUNT(*) FROM product_image) <> 100
   OR (SELECT COUNT(*) FROM cart_item) <> 10
   OR (SELECT COUNT(*) FROM sales_order) <> 10
   OR (SELECT COUNT(*) FROM sales_order_item) <> 20
   OR (SELECT COUNT(*) FROM user_address) <> 4
   OR (SELECT COUNT(*) FROM product_favorite) <> 5
   OR (SELECT COUNT(*) FROM product_review) <> 4;

INSERT INTO _csucampuscraft_demo_assert (assertion)
SELECT 'demo-order-totals-mismatch'
WHERE EXISTS (
    SELECT 1
    FROM sales_order o
    LEFT JOIN sales_order_item i ON i.order_id = o.id
    GROUP BY o.id, o.total_amount
    HAVING COUNT(i.id) <> 2 OR NOT (SUM(i.line_amount) IS NOT DISTINCT FROM o.total_amount)
);

SELECT setval(pg_get_serial_sequence('store_user', 'id'),max(id)) FROM store_user;
SELECT setval(pg_get_serial_sequence('product', 'id'),max(id)) FROM product;
SELECT setval(pg_get_serial_sequence('category', 'id'),max(id)) FROM category;
COMMIT;
DROP TABLE pg_temp._csucampuscraft_demo_orders, _csucampuscraft_demo_items,
    _csucampuscraft_demo_cart, _csucampuscraft_demo_assert;

SELECT 'store_user' AS table_name, COUNT(*) AS row_count FROM store_user
UNION ALL SELECT 'category', COUNT(*) FROM category
UNION ALL SELECT 'product', COUNT(*) FROM product
UNION ALL SELECT 'product_image', COUNT(*) FROM product_image
UNION ALL SELECT 'cart_item', COUNT(*) FROM cart_item
UNION ALL SELECT 'sales_order', COUNT(*) FROM sales_order
UNION ALL SELECT 'sales_order_item', COUNT(*) FROM sales_order_item
UNION ALL SELECT 'user_address', COUNT(*) FROM user_address
UNION ALL SELECT 'product_favorite', COUNT(*) FROM product_favorite
UNION ALL SELECT 'product_review', COUNT(*) FROM product_review;
