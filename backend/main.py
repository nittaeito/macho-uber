from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import auth, bento, orders, favorites, admin, reviews
from app.core.config import settings

app = FastAPI(
    title="Bento Delivery API",
    description="企業向け弁当デリバリープラットフォーム API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS設定
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# ルーター登録
app.include_router(auth.router, prefix="/api/v1/auth", tags=["認証"])
app.include_router(bento.router, prefix="/api/v1/bento", tags=["弁当・店舗"])
app.include_router(orders.router, prefix="/api/v1/orders", tags=["注文"])
app.include_router(favorites.router, prefix="/api/v1/favorites", tags=["お気に入り"])
app.include_router(reviews.router, prefix="/api/v1/reviews", tags=["レビュー"])
app.include_router(admin.router, prefix="/api/v1/admin", tags=["管理"])


@app.get("/")
def root():
    return {
        "message": "Bento Delivery API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

