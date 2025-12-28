-- Migration V3: ユーザータイプシステムの実装
-- 4つのユーザータイプに対応: employee, company_admin, restaurant_owner, macho_staff

-- 1. employeesテーブルにuser_typeとemail_verifiedを追加
ALTER TABLE employees 
ADD COLUMN IF NOT EXISTS user_type VARCHAR(20) DEFAULT 'employee',
ADD COLUMN IF NOT EXISTS email_verified BOOLEAN DEFAULT FALSE,
ADD COLUMN IF NOT EXISTS phone_number VARCHAR(20),
ADD COLUMN IF NOT EXISTS last_login_at TIMESTAMP;

-- user_typeの値制約（CHECK制約はPostgreSQLで直接追加できないため、アプリケーション側で制御）
-- 有効な値: 'employee', 'company_admin', 'restaurant_owner', 'macho_staff'

-- 2. レストランオーナープロファイルテーブル
CREATE TABLE IF NOT EXISTS restaurant_owner_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    vendor_id UUID REFERENCES vendors(id) ON DELETE SET NULL,
    business_license_number VARCHAR(100),
    license_verification_status VARCHAR(20) DEFAULT 'pending', -- pending, verified, rejected
    bank_account_info JSONB, -- 暗号化推奨（実装時に検討）
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id)
);

CREATE INDEX IF NOT EXISTS idx_restaurant_owner_profiles_user_id ON restaurant_owner_profiles(user_id);
CREATE INDEX IF NOT EXISTS idx_restaurant_owner_profiles_vendor_id ON restaurant_owner_profiles(vendor_id);

-- 3. MACHOスタッフプロファイルテーブル
CREATE TABLE IF NOT EXISTS macho_staff_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    staff_type VARCHAR(20) DEFAULT 'delivery', -- delivery, admin, both
    permissions JSONB, -- 詳細権限設定
    delivery_areas JSONB, -- 配達可能エリア
    is_available BOOLEAN DEFAULT TRUE,
    rating DECIMAL(3,2) DEFAULT 0.0,
    total_deliveries INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id)
);

CREATE INDEX IF NOT EXISTS idx_macho_staff_profiles_user_id ON macho_staff_profiles(user_id);

-- 4. メール認証トークンテーブル
CREATE TABLE IF NOT EXISTS email_verification_tokens (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    token VARCHAR(255) UNIQUE NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_email_verification_tokens_user_id ON email_verification_tokens(user_id);
CREATE INDEX IF NOT EXISTS idx_email_verification_tokens_token ON email_verification_tokens(token);

-- 5. 企業管理者プロファイルテーブル（拡張情報用、既存のrole='admin'と併用）
CREATE TABLE IF NOT EXISTS company_admin_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    company_id UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    is_primary_admin BOOLEAN DEFAULT FALSE,
    permissions JSONB, -- 詳細権限設定
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id)
);

CREATE INDEX IF NOT EXISTS idx_company_admin_profiles_user_id ON company_admin_profiles(user_id);
CREATE INDEX IF NOT EXISTS idx_company_admin_profiles_company_id ON company_admin_profiles(company_id);

-- 6. 既存のデータを更新（すべてemployeeタイプとして設定）
UPDATE employees SET user_type = 'employee' WHERE user_type IS NULL;

-- 7. role='admin'のユーザーをcompany_adminに更新（オプション、必要に応じて）
-- UPDATE employees SET user_type = 'company_admin' WHERE role = 'admin' AND user_type = 'employee';

