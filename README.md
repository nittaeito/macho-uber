# Bento Delivery - 企業向け弁当デリバリープラットフォーム

企業の従業員向け弁当デリバリーサービスのWebアプリケーションです。
食事補助金を活用した注文管理、経理部門向けの利用状況管理機能を提供します。

## 🍱 機能概要

### 従業員向け機能
- **弁当注文**: カテゴリ・店舗・価格でフィルタリング、検索
- **補助金管理**: リアルタイムで残高表示、自動計算
- **注文履歴**: 過去の注文確認、再注文機能
- **お気に入り**: よく注文するメニューを保存

### 管理者向け機能
- **ダッシュボード**: 月次利用統計、部署別集計
- **注文管理**: 全注文のステータス管理
- **従業員管理**: 補助金設定、利用状況確認
- **レポート**: 月次レポート、CSV出力

## 🛠 技術スタック

### フロントエンド
- **Framework**: Next.js 14 (App Router)
- **言語**: TypeScript
- **UI**: Tailwind CSS + shadcn/ui
- **状態管理**: Zustand + TanStack Query
- **フォーム**: React Hook Form + Zod

### バックエンド
- **Framework**: FastAPI (Python 3.11+)
- **ORM**: SQLAlchemy 2.0
- **認証**: JWT + OAuth2
- **バリデーション**: Pydantic V2

### データベース
- **メインDB**: PostgreSQL 15+
- **キャッシュ**: Redis

## 🚀 セットアップ

### 必要条件
- Docker & Docker Compose
- Node.js 18+
- Python 3.11+

### 1. リポジトリのクローン
```bash
git clone <repository-url>
cd マッチョバー
```

### 2. Docker Composeで起動
```bash
# 全サービスを起動
docker-compose up -d

# ログを確認
docker-compose logs -f
```

### 3. 個別に起動する場合

#### バックエンド
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 環境変数を設定
export DATABASE_URL="postgresql://bento_user:bento_password@localhost:5432/bento_delivery"
export SECRET_KEY="your-secret-key"

# サーバー起動
uvicorn main:app --reload --port 8000
```

#### フロントエンド
```bash
cd frontend
npm install
npm run dev
```

## 📍 エンドポイント

| サービス | URL |
|---------|-----|
| フロントエンド | http://localhost:3000 |
| バックエンドAPI | http://localhost:8000 |
| APIドキュメント | http://localhost:8000/docs |
| PostgreSQL | localhost:5432 |
| Redis | localhost:6379 |

## 👤 テストアカウント

| 役割 | メールアドレス | パスワード |
|------|---------------|-----------|
| 従業員 | tanaka@techcompany.co.jp | password123 |
| 経理 | suzuki@techcompany.co.jp | password123 |
| 管理者 | admin@techcompany.co.jp | password123 |

## 📁 プロジェクト構造

```
マッチョバー/
├── frontend/                    # Next.js フロントエンド
│   ├── src/
│   │   ├── app/                 # App Router ページ
│   │   ├── components/          # UIコンポーネント
│   │   ├── lib/                 # ユーティリティ、APIクライアント
│   │   └── stores/              # Zustand ストア
│   └── package.json
│
├── backend/                     # FastAPI バックエンド
│   ├── app/
│   │   ├── api/v1/              # APIエンドポイント
│   │   ├── core/                # 設定、セキュリティ
│   │   ├── models/              # SQLAlchemy モデル
│   │   ├── schemas/             # Pydantic スキーマ
│   │   └── services/            # ビジネスロジック
│   ├── main.py
│   └── requirements.txt
│
├── database/
│   └── init.sql                 # データベース初期化スクリプト
│
└── docker-compose.yml
```

## 🔑 API仕様

### 認証
- `POST /api/v1/auth/login` - ログイン
- `GET /api/v1/auth/me` - 現在のユーザー情報取得

### 弁当・店舗
- `GET /api/v1/bento/menus` - メニュー一覧
- `GET /api/v1/bento/vendors` - 店舗一覧
- `GET /api/v1/bento/categories` - カテゴリ一覧

### 注文
- `POST /api/v1/orders/` - 注文作成
- `GET /api/v1/orders/` - 注文履歴
- `POST /api/v1/orders/{id}/cancel` - 注文キャンセル
- `GET /api/v1/orders/calculate` - 支払い計算

### お気に入り
- `GET /api/v1/favorites/` - お気に入り一覧
- `POST /api/v1/favorites/toggle/{menu_id}` - お気に入りトグル

### 管理
- `GET /api/v1/admin/dashboard` - ダッシュボード統計
- `GET /api/v1/admin/orders` - 全注文一覧
- `PUT /api/v1/admin/orders/{id}/status` - ステータス更新
- `GET /api/v1/admin/reports/monthly` - 月次レポート

## 🔧 開発

### バックエンドのテスト
```bash
cd backend
pytest
```

### フロントエンドのビルド
```bash
cd frontend
npm run build
```

### データベースマイグレーション
```bash
cd backend
alembic upgrade head
```

## 📋 今後の拡張予定

- [ ] レビュー・評価機能
- [ ] プッシュ通知
- [ ] モバイルアプリ対応
- [ ] 定期注文機能
- [ ] 栄養管理機能

## 📄 ライセンス

MIT License

