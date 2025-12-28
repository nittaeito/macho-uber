#!/bin/bash

# データベースセットアップスクリプト

echo "=== データベースセットアップを開始します ==="

# PostgreSQLが起動しているか確認
if ! pg_isready -h localhost -p 5432 > /dev/null 2>&1; then
    echo "❌ PostgreSQLが起動していません"
    echo "PostgreSQLを起動してください"
    exit 1
fi

echo "✅ PostgreSQLは起動しています"

# データベースとユーザーを作成
echo ""
echo "データベースとユーザーを作成中..."
psql -U postgres <<EOF
-- ユーザーが存在しない場合のみ作成
DO \$\$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_user WHERE usename = 'bento_user') THEN
        CREATE USER bento_user WITH PASSWORD 'bento_password';
        RAISE NOTICE 'ユーザー bento_user を作成しました';
    ELSE
        RAISE NOTICE 'ユーザー bento_user は既に存在します';
    END IF;
END
\$\$;

-- データベースが存在しない場合のみ作成
SELECT 'CREATE DATABASE bento_delivery OWNER bento_user'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'bento_delivery')\gexec

-- 権限を付与
GRANT ALL PRIVILEGES ON DATABASE bento_delivery TO bento_user;
EOF

if [ $? -eq 0 ]; then
    echo "✅ データベースとユーザーの作成が完了しました"
else
    echo "❌ データベースとユーザーの作成に失敗しました"
    echo "手動で作成してください:"
    echo "  psql -U postgres"
    echo "  CREATE USER bento_user WITH PASSWORD 'bento_password';"
    echo "  CREATE DATABASE bento_delivery OWNER bento_user;"
    exit 1
fi

# init.sqlを実行
echo ""
echo "テーブルを作成中（init.sqlを実行）..."
psql -U bento_user -d bento_delivery -f database/init.sql

if [ $? -eq 0 ]; then
    echo "✅ テーブルの作成が完了しました"
else
    echo "⚠️  init.sqlの実行でエラーが発生しました（既にテーブルが存在する可能性があります）"
fi

# migration_v2.sqlを実行
echo ""
echo "新機能のテーブルを作成中（migration_v2.sqlを実行）..."
psql -U bento_user -d bento_delivery -f database/migration_v2.sql 2>&1 | grep -v "NOTICE" || echo "⚠️  マイグレーションでエラーが発生しました（既にテーブルが存在する可能性があります）"

echo ""
echo "=== データベースセットアップが完了しました ==="
echo ""
echo "バックエンドを再起動してください:"
echo "  cd backend"
echo "  python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload"

