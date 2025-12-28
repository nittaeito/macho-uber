-- テストデータ: ユーザータイプシステム用
-- 企業管理者、従業員、MACHOスタッフのテストデータを作成

-- 1. 企業管理者アカウントの作成（既存の企業に紐付け）
DO $$
DECLARE
    company_uuid UUID;
    admin_uuid UUID;
    dept_uuid UUID;
BEGIN
    -- 既存の企業を取得（なければ作成）
    SELECT id INTO company_uuid FROM companies WHERE email = 'admin@techcompany.co.jp' LIMIT 1;
    
    IF company_uuid IS NULL THEN
        -- 企業が存在しない場合は作成（すでに存在する場合があるので、ここでは既存のものを使用）
        SELECT id INTO company_uuid FROM companies LIMIT 1;
    END IF;
    
    -- 部署を取得または作成
    SELECT id INTO dept_uuid FROM departments WHERE company_id = company_uuid LIMIT 1;
    
    IF dept_uuid IS NULL THEN
        INSERT INTO departments (id, company_id, name) 
        VALUES (gen_random_uuid(), company_uuid, '管理部')
        RETURNING id INTO dept_uuid;
    END IF;
    
    -- 企業管理者ユーザーを作成（既存のadmin@techcompany.co.jpを更新）
    SELECT id INTO admin_uuid FROM employees WHERE email = 'admin@techcompany.co.jp';
    
    IF admin_uuid IS NOT NULL THEN
        -- 既存ユーザーを企業管理者に更新
        UPDATE employees 
        SET 
            user_type = 'company_admin',
            role = 'admin',
            email_verified = TRUE,
            is_active = TRUE
        WHERE id = admin_uuid;
        
        -- 企業管理者プロファイルを作成（存在しない場合）
        INSERT INTO company_admin_profiles (user_id, company_id, is_primary_admin, permissions)
        VALUES (admin_uuid, company_uuid, TRUE, '{"can_manage_employees": true, "can_export_reports": true, "can_manage_departments": true}'::jsonb)
        ON CONFLICT (user_id) DO NOTHING;
    ELSE
        -- 新規作成（通常は既存のadminユーザーを使用）
        INSERT INTO employees (
            id, company_id, department_id, email, hashed_password, 
            full_name, first_name, last_name, role, user_type, 
            email_verified, is_active, subscription_started_at, subscription_fee
        ) VALUES (
            gen_random_uuid(), company_uuid, dept_uuid, 'admin@techcompany.co.jp',
            '$2b$12$2VXXlgjY9Vy3iChPQ/tGQegLFDBuHKvIURy.ip2tDkk40WKd.re2W',  -- password123
            '山田管理者', '山田', '管理者', 'admin', 'company_admin',
            TRUE, TRUE, CURRENT_DATE, 1000
        ) RETURNING id INTO admin_uuid;
        
        INSERT INTO company_admin_profiles (user_id, company_id, is_primary_admin, permissions)
        VALUES (admin_uuid, company_uuid, TRUE, '{"can_manage_employees": true, "can_export_reports": true, "can_manage_departments": true}'::jsonb);
    END IF;
END $$;

-- 2. MACHOスタッフアカウントの作成
DO $$
DECLARE
    macho_uuid UUID;
BEGIN
    -- MACHOスタッフユーザーを作成
    INSERT INTO employees (
        id, company_id, email, hashed_password, 
        full_name, first_name, last_name, role, user_type, 
        email_verified, is_active, phone_number
    ) VALUES (
        gen_random_uuid(), NULL, 'staff@macho.co.jp',
        '$2b$12$2VXXlgjY9Vy3iChPQ/tGQegLFDBuHKvIURy.ip2tDkk40WKd.re2W',  -- password123
        'MACHO配達員', 'MACHO', '配達員', 'admin', 'macho_staff',
        TRUE, TRUE, '090-1234-5678'
    ) ON CONFLICT (email) DO UPDATE SET
        user_type = 'macho_staff',
        role = 'admin',
        email_verified = TRUE
    RETURNING id INTO macho_uuid;
    
    -- MACHOスタッフプロファイルを作成
    INSERT INTO macho_staff_profiles (
        user_id, staff_type, permissions, delivery_areas, is_available
    ) VALUES (
        macho_uuid, 'both', 
        '{"can_manage_orders": true, "can_view_all_companies": true}'::jsonb,
        '["東京都", "神奈川県"]'::jsonb,
        TRUE
    ) ON CONFLICT (user_id) DO UPDATE SET
        staff_type = 'both',
        is_available = TRUE;
END $$;

-- 3. 既存の従業員ユーザーにuser_typeを設定（まだ設定されていない場合）
UPDATE employees 
SET user_type = 'employee' 
WHERE user_type IS NULL OR user_type = '';

-- 4. 既存の従業員ユーザーにemail_verifiedを設定（テスト環境用）
UPDATE employees 
SET email_verified = TRUE 
WHERE email_verified = FALSE;

-- 確認用クエリ
SELECT 
    e.id,
    e.email,
    e.full_name,
    e.user_type,
    e.role,
    e.email_verified,
    e.is_active,
    CASE 
        WHEN e.user_type = 'company_admin' THEN '企業管理者'
        WHEN e.user_type = 'macho_staff' THEN 'MACHOスタッフ'
        WHEN e.user_type = 'restaurant_owner' THEN '出店者'
        ELSE '従業員'
    END as user_type_name
FROM employees e
WHERE e.user_type IN ('company_admin', 'macho_staff')
   OR e.email IN ('admin@techcompany.co.jp', 'staff@macho.co.jp', 'tanaka@techcompany.co.jp')
ORDER BY e.user_type, e.email;

