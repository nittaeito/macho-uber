-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 1. 企業（Company）
CREATE TABLE companies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(20),
    address TEXT,
    subsidy_amount INTEGER NOT NULL,
    subsidy_reset_day INTEGER DEFAULT 1,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 2. 部署（Department）
CREATE TABLE departments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id UUID REFERENCES companies(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

-- 3. ユーザー（Employee）
CREATE TABLE employees (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id UUID REFERENCES companies(id) ON DELETE CASCADE,
    department_id UUID REFERENCES departments(id) ON DELETE SET NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    employee_number VARCHAR(50),
    role VARCHAR(20) DEFAULT 'employee',
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 4. 弁当店（Vendor）
CREATE TABLE vendors (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    image_url TEXT,
    phone VARCHAR(20),
    business_hours JSONB,
    min_order_amount INTEGER DEFAULT 0,
    delivery_fee INTEGER DEFAULT 0,
    rating DECIMAL(2,1) DEFAULT 0.0,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT NOW()
);

-- 5. 弁当メニュー（BentoMenu）
CREATE TABLE bento_menus (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    vendor_id UUID REFERENCES vendors(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    image_url TEXT,
    price INTEGER NOT NULL,
    category VARCHAR(50),
    allergens TEXT[],
    calories INTEGER,
    is_available BOOLEAN DEFAULT true,
    available_days INTEGER[],
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 6. 注文（Order）
CREATE TABLE orders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id UUID REFERENCES employees(id) ON DELETE SET NULL,
    company_id UUID REFERENCES companies(id) ON DELETE CASCADE,
    vendor_id UUID REFERENCES vendors(id) ON DELETE SET NULL,
    order_number VARCHAR(50) UNIQUE NOT NULL,
    delivery_date DATE NOT NULL,
    delivery_time TIME NOT NULL,
    delivery_address TEXT NOT NULL,
    total_amount INTEGER NOT NULL,
    subsidy_used INTEGER DEFAULT 0,
    self_payment INTEGER DEFAULT 0,
    status VARCHAR(20) DEFAULT 'pending',
    notes TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 7. 注文明細（OrderItem）
CREATE TABLE order_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id UUID REFERENCES orders(id) ON DELETE CASCADE,
    bento_menu_id UUID REFERENCES bento_menus(id) ON DELETE SET NULL,
    quantity INTEGER NOT NULL DEFAULT 1,
    unit_price INTEGER NOT NULL,
    subtotal INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

-- 8. 補助金利用履歴（SubsidyUsage）
CREATE TABLE subsidy_usages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id UUID REFERENCES employees(id) ON DELETE CASCADE,
    company_id UUID REFERENCES companies(id) ON DELETE CASCADE,
    year_month VARCHAR(7) NOT NULL,
    total_subsidy_amount INTEGER NOT NULL,
    used_amount INTEGER DEFAULT 0,
    remaining_amount INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(employee_id, year_month)
);

-- 9. お気に入り（Favorite）
CREATE TABLE favorites (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id UUID REFERENCES employees(id) ON DELETE CASCADE,
    bento_menu_id UUID REFERENCES bento_menus(id) ON DELETE CASCADE,
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(employee_id, bento_menu_id)
);

-- 10. レビュー（Review）
CREATE TABLE reviews (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id UUID REFERENCES orders(id) ON DELETE CASCADE,
    employee_id UUID REFERENCES employees(id) ON DELETE CASCADE,
    vendor_id UUID REFERENCES vendors(id) ON DELETE CASCADE,
    bento_menu_id UUID REFERENCES bento_menus(id) ON DELETE CASCADE,
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    comment TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);

-- インデックス
CREATE INDEX idx_orders_employee ON orders(employee_id);
CREATE INDEX idx_orders_delivery_date ON orders(delivery_date);
CREATE INDEX idx_orders_company ON orders(company_id);
CREATE INDEX idx_orders_status ON orders(status);
CREATE INDEX idx_bento_menus_vendor ON bento_menus(vendor_id);
CREATE INDEX idx_bento_menus_category ON bento_menus(category);
CREATE INDEX idx_subsidy_usages_employee_month ON subsidy_usages(employee_id, year_month);
CREATE INDEX idx_employees_company ON employees(company_id);
CREATE INDEX idx_favorites_employee ON favorites(employee_id);

-- サンプルデータ挿入
-- 企業
INSERT INTO companies (id, name, email, phone, address, subsidy_amount, subsidy_reset_day) VALUES
('11111111-1111-1111-1111-111111111111', '株式会社テックカンパニー', 'admin@techcompany.co.jp', '03-1234-5678', '東京都渋谷区渋谷1-1-1', 10000, 1),
('22222222-2222-2222-2222-222222222222', '株式会社クリエイティブ', 'admin@creative.co.jp', '03-2345-6789', '東京都港区六本木2-2-2', 8000, 1);

-- 部署
INSERT INTO departments (id, company_id, name) VALUES
('aaaa1111-1111-1111-1111-111111111111', '11111111-1111-1111-1111-111111111111', '開発部'),
('aaaa2222-2222-2222-2222-222222222222', '11111111-1111-1111-1111-111111111111', '営業部'),
('aaaa3333-3333-3333-3333-333333333333', '11111111-1111-1111-1111-111111111111', '経理部'),
('bbbb1111-1111-1111-1111-111111111111', '22222222-2222-2222-2222-222222222222', 'デザイン部');

-- 従業員 (パスワードは全て 'password123' のハッシュ)
INSERT INTO employees (id, company_id, department_id, email, hashed_password, full_name, employee_number, role) VALUES
('eeee1111-1111-1111-1111-111111111111', '11111111-1111-1111-1111-111111111111', 'aaaa1111-1111-1111-1111-111111111111', 'tanaka@techcompany.co.jp', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4.gGLYx.GQzPzlWW', '田中太郎', 'EMP001', 'employee'),
('eeee2222-2222-2222-2222-222222222222', '11111111-1111-1111-1111-111111111111', 'aaaa3333-3333-3333-3333-333333333333', 'suzuki@techcompany.co.jp', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4.gGLYx.GQzPzlWW', '鈴木花子', 'EMP002', 'accounting'),
('eeee3333-3333-3333-3333-333333333333', '11111111-1111-1111-1111-111111111111', 'aaaa1111-1111-1111-1111-111111111111', 'admin@techcompany.co.jp', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4.gGLYx.GQzPzlWW', '山田管理者', 'EMP003', 'admin');

-- 弁当店
INSERT INTO vendors (id, name, description, image_url, phone, business_hours, min_order_amount, delivery_fee, rating) VALUES
('c0001111-1111-1111-1111-111111111111', '和食処 さくら', '新鮮な素材を使った本格和食弁当をお届けします', '/images/vendors/sakura.jpg', '03-1111-2222', '{"mon": "10:00-14:00", "tue": "10:00-14:00", "wed": "10:00-14:00", "thu": "10:00-14:00", "fri": "10:00-14:00"}', 500, 0, 4.5),
('c0002222-2222-2222-2222-222222222222', 'イタリアン キッチン', 'シェフ特製のイタリアン弁当', '/images/vendors/italian.jpg', '03-2222-3333', '{"mon": "10:00-14:00", "tue": "10:00-14:00", "wed": "10:00-14:00", "thu": "10:00-14:00", "fri": "10:00-14:00"}', 600, 100, 4.2),
('c0003333-3333-3333-3333-333333333333', '中華厨房 龍', 'ボリューム満点の本格中華', '/images/vendors/dragon.jpg', '03-3333-4444', '{"mon": "10:00-14:00", "tue": "10:00-14:00", "wed": "10:00-14:00", "thu": "10:00-14:00", "fri": "10:00-14:00"}', 500, 0, 4.3),
('c0004444-4444-4444-4444-444444444444', 'ヘルシーボウル', '低カロリー・高タンパクなヘルシー弁当', '/images/vendors/healthy.jpg', '03-4444-5555', '{"mon": "10:00-14:00", "tue": "10:00-14:00", "wed": "10:00-14:00", "thu": "10:00-14:00", "fri": "10:00-14:00"}', 400, 0, 4.7);

-- 弁当メニュー
INSERT INTO bento_menus (id, vendor_id, name, description, image_url, price, category, allergens, calories, is_available, available_days) VALUES
-- 和食処 さくら
('d0001111-1111-1111-1111-111111111111', 'c0001111-1111-1111-1111-111111111111', '幕の内弁当', '定番の幕の内弁当。焼き魚、卵焼き、煮物など', '/images/menus/makunouchi.jpg', 850, '和食', ARRAY['卵', '魚'], 650, true, ARRAY[1,2,3,4,5]),
('d0001112-1111-1111-1111-111111111111', 'c0001111-1111-1111-1111-111111111111', '鮭弁当', '脂の乗った銀鮭をメインに', '/images/menus/sake.jpg', 750, '和食', ARRAY['魚'], 580, true, ARRAY[1,2,3,4,5]),
('d0001113-1111-1111-1111-111111111111', 'c0001111-1111-1111-1111-111111111111', '天ぷら弁当', 'サクサク天ぷらがたっぷり', '/images/menus/tempura.jpg', 900, '和食', ARRAY['小麦', 'えび'], 720, true, ARRAY[1,2,3,4,5]),
-- イタリアン キッチン
('d0002221-2222-2222-2222-222222222222', 'c0002222-2222-2222-2222-222222222222', 'パスタランチBOX', '日替わりパスタと前菜のセット', '/images/menus/pasta.jpg', 980, '洋食', ARRAY['小麦', '乳'], 750, true, ARRAY[1,2,3,4,5]),
('d0002222-2222-2222-2222-222222222222', 'c0002222-2222-2222-2222-222222222222', 'チキンステーキ弁当', 'ジューシーなチキンステーキ', '/images/menus/chicken.jpg', 880, '洋食', ARRAY['乳'], 680, true, ARRAY[1,2,3,4,5]),
-- 中華厨房 龍
('d0003331-3333-3333-3333-333333333333', 'c0003333-3333-3333-3333-333333333333', '麻婆豆腐弁当', 'ピリ辛本格麻婆豆腐', '/images/menus/mapo.jpg', 780, '中華', ARRAY['大豆'], 620, true, ARRAY[1,2,3,4,5]),
('d0003332-3333-3333-3333-333333333333', 'c0003333-3333-3333-3333-333333333333', '回鍋肉弁当', 'キャベツたっぷり回鍋肉', '/images/menus/hoikoro.jpg', 820, '中華', ARRAY['大豆', '小麦'], 700, true, ARRAY[1,2,3,4,5]),
('d0003333-3333-3333-3333-333333333333', 'c0003333-3333-3333-3333-333333333333', '炒飯セット', 'パラパラ炒飯と餃子のセット', '/images/menus/chahan.jpg', 750, '中華', ARRAY['卵', '小麦'], 780, true, ARRAY[1,2,3,4,5]),
-- ヘルシーボウル
('d0004441-4444-4444-4444-444444444444', 'c0004444-4444-4444-4444-444444444444', 'グリルチキンサラダボウル', '高タンパク・低脂質のサラダボウル', '/images/menus/salad.jpg', 780, 'ヘルシー', ARRAY[]::TEXT[], 380, true, ARRAY[1,2,3,4,5]),
('d0004442-4444-4444-4444-444444444444', 'c0004444-4444-4444-4444-444444444444', 'サーモンポキボウル', '新鮮サーモンのポキボウル', '/images/menus/poke.jpg', 880, 'ヘルシー', ARRAY['魚', '大豆'], 420, true, ARRAY[1,2,3,4,5]),
('d0004443-4444-4444-4444-444444444444', 'c0004444-4444-4444-4444-444444444444', 'プロテインBOX', '鶏むね肉と玄米のプロテイン弁当', '/images/menus/protein.jpg', 850, 'ヘルシー', ARRAY[]::TEXT[], 450, true, ARRAY[1,2,3,4,5]);

-- 補助金利用状況（当月）
INSERT INTO subsidy_usages (employee_id, company_id, year_month, total_subsidy_amount, used_amount, remaining_amount) VALUES
('eeee1111-1111-1111-1111-111111111111', '11111111-1111-1111-1111-111111111111', TO_CHAR(NOW(), 'YYYY-MM'), 10000, 2500, 7500),
('eeee2222-2222-2222-2222-222222222222', '11111111-1111-1111-1111-111111111111', TO_CHAR(NOW(), 'YYYY-MM'), 10000, 0, 10000),
('eeee3333-3333-3333-3333-333333333333', '11111111-1111-1111-1111-111111111111', TO_CHAR(NOW(), 'YYYY-MM'), 10000, 5000, 5000);

