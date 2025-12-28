-- Migration V4: 配達員・出店者向けMVP機能

-- ===== 配達員用テーブル =====

-- 配達注文テーブル
CREATE TABLE IF NOT EXISTS delivery_orders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id UUID REFERENCES orders(id) ON DELETE CASCADE,
    staff_id UUID REFERENCES employees(id) ON DELETE SET NULL, -- 配達員
    
    -- ステータス管理
    status VARCHAR(20) DEFAULT 'pending' CHECK (status IN (
        'pending',           -- 配達員募集中
        'accepted',          -- 配達員受諾
        'picking_up',        -- 店舗へ移動中
        'at_restaurant',     -- 店舗到着
        'picked_up',         -- 商品受取完了
        'delivering',        -- 配達中
        'at_destination',    -- 配達先到着
        'completed',         -- 配達完了
        'cancelled'          -- キャンセル
    )),
    
    -- 時刻記録
    accepted_at TIMESTAMP,
    picked_up_at TIMESTAMP,
    delivered_at TIMESTAMP,
    
    -- 配達情報
    pickup_location JSONB,      -- 店舗位置情報
    delivery_location JSONB,    -- 配達先位置情報
    delivery_fee DECIMAL(10,2) DEFAULT 0,
    delivery_distance DECIMAL(10,2), -- km
    estimated_time INTEGER,     -- 推定時間(分)
    
    -- 配達詳細
    delivery_method VARCHAR(20) DEFAULT 'hand_to_hand' CHECK (delivery_method IN ('hand_to_hand', 'contactless')),
    pickup_photo_url TEXT,
    delivery_photo_url TEXT,
    delivery_notes TEXT,
    
    -- 評価
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    review_comment TEXT,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_delivery_order_id ON delivery_orders(order_id);
CREATE INDEX IF NOT EXISTS idx_delivery_staff_id ON delivery_orders(staff_id);
CREATE INDEX IF NOT EXISTS idx_delivery_status ON delivery_orders(status);

-- 配達員位置情報テーブル（リアルタイムトラッキング）
CREATE TABLE IF NOT EXISTS delivery_locations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    delivery_order_id UUID REFERENCES delivery_orders(id) ON DELETE CASCADE,
    staff_id UUID REFERENCES employees(id) ON DELETE CASCADE,
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    accuracy DECIMAL(10, 2), -- メートル
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_delivery_order ON delivery_locations(delivery_order_id);
CREATE INDEX IF NOT EXISTS idx_recorded_at ON delivery_locations(recorded_at);

-- 配達員売上テーブル
CREATE TABLE IF NOT EXISTS delivery_earnings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    staff_id UUID REFERENCES employees(id) ON DELETE CASCADE,
    delivery_order_id UUID REFERENCES delivery_orders(id) ON DELETE SET NULL,
    amount DECIMAL(10,2) NOT NULL,
    earned_at TIMESTAMP NOT NULL,
    
    -- 振込管理
    withdrawal_status VARCHAR(20) DEFAULT 'pending' CHECK (withdrawal_status IN ('pending', 'requested', 'processed')),
    withdrawal_requested_at TIMESTAMP,
    withdrawal_processed_at TIMESTAMP,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_delivery_earnings_staff ON delivery_earnings(staff_id);
CREATE INDEX IF NOT EXISTS idx_delivery_earnings_status ON delivery_earnings(withdrawal_status);

-- 配達員評価テーブル
CREATE TABLE IF NOT EXISTS delivery_ratings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    delivery_order_id UUID REFERENCES delivery_orders(id) ON DELETE CASCADE,
    staff_id UUID REFERENCES employees(id) ON DELETE CASCADE,
    rated_by UUID REFERENCES employees(id) ON DELETE SET NULL, -- 評価者（顧客）
    rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
    comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(delivery_order_id)
);

CREATE INDEX IF NOT EXISTS idx_delivery_rating_staff ON delivery_ratings(staff_id);

-- ===== 出店者用テーブル =====

-- レストランメニューテーブル
CREATE TABLE IF NOT EXISTS restaurant_menus (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    vendor_id UUID REFERENCES vendors(id) ON DELETE CASCADE,
    category_id UUID, -- メニューカテゴリテーブルを参照（後で作成可能）
    
    name VARCHAR(200) NOT NULL,
    description TEXT,
    price DECIMAL(10,2) NOT NULL,
    image_url TEXT,
    
    -- 在庫管理
    is_available BOOLEAN DEFAULT TRUE,
    stock_status VARCHAR(20) DEFAULT 'in_stock' CHECK (stock_status IN ('in_stock', 'out_of_stock', 'limited')),
    
    -- アレルギー情報
    allergens JSONB, -- ['egg', 'milk', 'wheat', ...]
    
    -- 調理情報
    preparation_time INTEGER, -- 分
    calories INTEGER,
    
    -- 表示順
    display_order INTEGER DEFAULT 0,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_restaurant_menu_vendor ON restaurant_menus(vendor_id);
CREATE INDEX IF NOT EXISTS idx_restaurant_menu_category ON restaurant_menus(category_id);
CREATE INDEX IF NOT EXISTS idx_restaurant_menu_available ON restaurant_menus(is_available);

-- メニューカテゴリテーブル
CREATE TABLE IF NOT EXISTS menu_categories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    vendor_id UUID REFERENCES vendors(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    display_order INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_menu_category_vendor ON menu_categories(vendor_id);

-- レストラン営業時間テーブル
CREATE TABLE IF NOT EXISTS restaurant_operating_hours (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    vendor_id UUID REFERENCES vendors(id) ON DELETE CASCADE,
    day_of_week INTEGER CHECK (day_of_week >= 0 AND day_of_week <= 6), -- 0=日曜
    open_time TIME,
    close_time TIME,
    is_closed BOOLEAN DEFAULT FALSE,
    
    UNIQUE(vendor_id, day_of_week)
);

CREATE INDEX IF NOT EXISTS idx_restaurant_hours_vendor ON restaurant_operating_hours(vendor_id);

-- レストラン売上統計テーブル
CREATE TABLE IF NOT EXISTS restaurant_sales_stats (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    vendor_id UUID REFERENCES vendors(id) ON DELETE CASCADE,
    date DATE NOT NULL,
    
    total_orders INTEGER DEFAULT 0,
    completed_orders INTEGER DEFAULT 0,
    cancelled_orders INTEGER DEFAULT 0,
    
    gross_sales DECIMAL(10,2) DEFAULT 0,
    platform_fee DECIMAL(10,2) DEFAULT 0,
    net_sales DECIMAL(10,2) DEFAULT 0,
    
    average_order_value DECIMAL(10,2),
    average_rating DECIMAL(3,2),
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(vendor_id, date)
);

CREATE INDEX IF NOT EXISTS idx_restaurant_sales_vendor ON restaurant_sales_stats(vendor_id);
CREATE INDEX IF NOT EXISTS idx_restaurant_sales_date ON restaurant_sales_stats(date);

-- レストランレビューテーブル
CREATE TABLE IF NOT EXISTS restaurant_reviews (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    vendor_id UUID REFERENCES vendors(id) ON DELETE CASCADE,
    order_id UUID REFERENCES orders(id) ON DELETE CASCADE,
    user_id UUID REFERENCES employees(id) ON DELETE SET NULL,
    
    rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
    comment TEXT,
    
    -- 返信
    reply TEXT,
    replied_at TIMESTAMP,
    replied_by UUID REFERENCES employees(id) ON DELETE SET NULL,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(order_id)
);

CREATE INDEX IF NOT EXISTS idx_restaurant_review_vendor ON restaurant_reviews(vendor_id);
CREATE INDEX IF NOT EXISTS idx_restaurant_review_user ON restaurant_reviews(user_id);

-- 既存のbento_menusテーブルをrestaurant_menusに統合する準備
-- （既存のbento_menusをrestaurant_menusにコピーするマイグレーションが必要な場合は別途実装）

-- 既存のordersテーブルに配達関連のフィールドを追加（既に存在する場合はスキップ）
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name = 'orders' AND column_name = 'delivery_staff_id'
    ) THEN
        ALTER TABLE orders ADD COLUMN delivery_staff_id UUID REFERENCES employees(id) ON DELETE SET NULL;
    END IF;
END $$;

-- 既存のvendorsテーブルに営業ステータスを追加（既に存在する場合はスキップ）
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name = 'vendors' AND column_name = 'operating_status'
    ) THEN
        ALTER TABLE vendors ADD COLUMN operating_status VARCHAR(20) DEFAULT 'open' CHECK (operating_status IN ('open', 'preparing', 'closed'));
    END IF;
END $$;

