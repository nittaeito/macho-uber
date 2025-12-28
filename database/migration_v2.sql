-- Migration V2: 新機能追加（企業コード、マッチョレベル、コミュニティ機能、月次予算管理）

-- 1. Companiesテーブルにフィールド追加
ALTER TABLE companies
ADD COLUMN IF NOT EXISTS company_code VARCHAR(20) UNIQUE,
ADD COLUMN IF NOT EXISTS postal_code VARCHAR(10),
ADD COLUMN IF NOT EXISTS prefecture VARCHAR(20),
ADD COLUMN IF NOT EXISTS city VARCHAR(50),
ADD COLUMN IF NOT EXISTS building VARCHAR(100);

-- 既存の企業に企業コードを生成（既にcompany_codeがある場合はスキップ）
DO $$
DECLARE
    company_record RECORD;
    new_code VARCHAR(20);
    code_exists BOOLEAN;
BEGIN
    FOR company_record IN SELECT id FROM companies WHERE company_code IS NULL LOOP
        LOOP
            new_code := 'COMP-' || upper(substring(md5(random()::text || company_record.id::text) from 1 for 8));
            SELECT EXISTS(SELECT 1 FROM companies WHERE company_code = new_code) INTO code_exists;
            EXIT WHEN NOT code_exists;
        END LOOP;
        
        UPDATE companies SET company_code = new_code WHERE id = company_record.id;
    END LOOP;
END $$;

-- company_codeをNOT NULLに変更
ALTER TABLE companies
ALTER COLUMN company_code SET NOT NULL;

-- 2. Employeesテーブルにフィールド追加
ALTER TABLE employees
ADD COLUMN IF NOT EXISTS first_name VARCHAR(50),
ADD COLUMN IF NOT EXISTS last_name VARCHAR(50),
ADD COLUMN IF NOT EXISTS subscription_started_at DATE,
ADD COLUMN IF NOT EXISTS subscription_fee INTEGER DEFAULT 1000,
ADD COLUMN IF NOT EXISTS avatar_url TEXT,
ADD COLUMN IF NOT EXISTS bio TEXT,
ADD COLUMN IF NOT EXISTS macho_level INTEGER DEFAULT 1,
ADD COLUMN IF NOT EXISTS total_orders INTEGER DEFAULT 0;

-- 既存ユーザーのmacho_levelとtotal_ordersを計算
UPDATE employees
SET 
    total_orders = (
        SELECT COUNT(*) 
        FROM orders 
        WHERE orders.employee_id = employees.id 
        AND orders.status = 'delivered'
    ),
    macho_level = CASE
        WHEN (SELECT COUNT(*) FROM orders WHERE orders.employee_id = employees.id AND orders.status = 'delivered') >= 41 THEN 5
        WHEN (SELECT COUNT(*) FROM orders WHERE orders.employee_id = employees.id AND orders.status = 'delivered') >= 21 THEN 4
        WHEN (SELECT COUNT(*) FROM orders WHERE orders.employee_id = employees.id AND orders.status = 'delivered') >= 11 THEN 3
        WHEN (SELECT COUNT(*) FROM orders WHERE orders.employee_id = employees.id AND orders.status = 'delivered') >= 6 THEN 2
        ELSE 1
    END;

-- 3. Vendorsテーブルにフィールド追加
ALTER TABLE vendors
ADD COLUMN IF NOT EXISTS address TEXT,
ADD COLUMN IF NOT EXISTS postal_code VARCHAR(10),
ADD COLUMN IF NOT EXISTS preparation_time INTEGER DEFAULT 30,
ADD COLUMN IF NOT EXISTS is_approved BOOLEAN DEFAULT false;

-- 既存のベンダーを承認済みにする
UPDATE vendors SET is_approved = true WHERE is_approved IS NULL;

-- 4. Ordersテーブルにフィールド追加
ALTER TABLE orders
ADD COLUMN IF NOT EXISTS delivery_time_slot VARCHAR(20),
ADD COLUMN IF NOT EXISTS subtotal INTEGER,
ADD COLUMN IF NOT EXISTS company_subsidy INTEGER DEFAULT 0,
ADD COLUMN IF NOT EXISTS user_payment INTEGER DEFAULT 0,
ADD COLUMN IF NOT EXISTS ordered_at TIMESTAMP DEFAULT NOW();

-- 既存の注文データを更新
UPDATE orders
SET 
    subtotal = total_amount - COALESCE((SELECT delivery_fee FROM vendors WHERE vendors.id = orders.vendor_id), 0),
    user_payment = total_amount,
    ordered_at = created_at
WHERE subtotal IS NULL;

-- delivery_feeは既に存在する可能性があるので、存在しない場合のみ追加
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name = 'orders' AND column_name = 'delivery_fee'
    ) THEN
        ALTER TABLE orders ADD COLUMN delivery_fee INTEGER DEFAULT 0;
    END IF;
END $$;

-- 5. MonthlyUsageテーブル作成（月次予算管理）
CREATE TABLE IF NOT EXISTS monthly_usages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id UUID NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    company_id UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    year_month VARCHAR(7) NOT NULL,
    total_amount INTEGER DEFAULT 0,
    order_count INTEGER DEFAULT 0,
    subscription_fee INTEGER DEFAULT 1000,
    remaining_budget INTEGER DEFAULT 7000,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(employee_id, year_month)
);

CREATE INDEX IF NOT EXISTS idx_monthly_usages_employee_month ON monthly_usages(employee_id, year_month);
CREATE INDEX IF NOT EXISTS idx_monthly_usages_company_id ON monthly_usages(company_id);

-- 既存の注文データから月次利用額を集計
INSERT INTO monthly_usages (employee_id, company_id, year_month, total_amount, order_count, subscription_fee, remaining_budget)
SELECT 
    o.employee_id,
    o.company_id,
    TO_CHAR(o.delivery_date, 'YYYY-MM') AS year_month,
    COALESCE(SUM(o.total_amount), 0) AS total_amount,
    COUNT(*) AS order_count,
    1000 AS subscription_fee,
    GREATEST(0, 7000 - COALESCE(SUM(o.total_amount), 0)) AS remaining_budget
FROM orders o
WHERE o.status IN ('pending', 'confirmed', 'preparing', 'delivering', 'delivered')
GROUP BY o.employee_id, o.company_id, TO_CHAR(o.delivery_date, 'YYYY-MM')
ON CONFLICT (employee_id, year_month) DO NOTHING;

-- 6. Postsテーブル作成（投稿）
CREATE TABLE IF NOT EXISTS posts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id UUID NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    image_url TEXT,
    likes_count INTEGER DEFAULT 0,
    comments_count INTEGER DEFAULT 0,
    is_deleted BOOLEAN DEFAULT false,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_posts_employee_id ON posts(employee_id);
CREATE INDEX IF NOT EXISTS idx_posts_created_at ON posts(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_posts_is_deleted ON posts(is_deleted);

-- 7. PostLikesテーブル作成（投稿いいね）
CREATE TABLE IF NOT EXISTS post_likes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    post_id UUID NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    employee_id UUID NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(post_id, employee_id)
);

CREATE INDEX IF NOT EXISTS idx_post_likes_post_id ON post_likes(post_id);
CREATE INDEX IF NOT EXISTS idx_post_likes_employee_id ON post_likes(employee_id);

-- 8. Commentsテーブル作成（コメント）
CREATE TABLE IF NOT EXISTS comments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    post_id UUID NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    employee_id UUID NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    is_deleted BOOLEAN DEFAULT false,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_comments_post_id ON comments(post_id);
CREATE INDEX IF NOT EXISTS idx_comments_employee_id ON comments(employee_id);

-- 9. Followsテーブル作成（フォロー）
CREATE TABLE IF NOT EXISTS follows (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    follower_id UUID NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    following_id UUID NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(follower_id, following_id),
    CHECK (follower_id != following_id)
);

CREATE INDEX IF NOT EXISTS idx_follows_follower_id ON follows(follower_id);
CREATE INDEX IF NOT EXISTS idx_follows_following_id ON follows(following_id);

-- 10. 既存のインデックス確認・追加
CREATE INDEX IF NOT EXISTS idx_employees_company_id ON employees(company_id);
CREATE INDEX IF NOT EXISTS idx_employees_email ON employees(email);
CREATE INDEX IF NOT EXISTS idx_orders_delivery_date ON orders(delivery_date);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);
CREATE INDEX IF NOT EXISTS idx_orders_ordered_at ON orders(ordered_at);

-- 完了メッセージ
DO $$
BEGIN
    RAISE NOTICE 'Migration V2 completed successfully!';
END $$;

