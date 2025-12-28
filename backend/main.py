from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
import traceback

from app.api.v1 import auth, bento, orders, favorites, admin, reviews, community, delivery, restaurant
from app.core.config import settings

app = FastAPI(
    title="Bento Delivery API",
    description="企業向け弁当デリバリープラットフォーム API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS設定（最初に設定することが重要）
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# エラーハンドラー（CORSヘッダーを含める）
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers={
            "Access-Control-Allow-Origin": "http://localhost:3000",
            "Access-Control-Allow-Credentials": "true",
        }
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": exc.errors()},
        headers={
            "Access-Control-Allow-Origin": "http://localhost:3000",
            "Access-Control-Allow-Credentials": "true",
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    if settings.DEBUG:
        error_detail = {
            "detail": str(exc),
            "traceback": traceback.format_exc()
        }
    else:
        error_detail = {"detail": "Internal server error"}
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=error_detail,
        headers={
            "Access-Control-Allow-Origin": "http://localhost:3000",
            "Access-Control-Allow-Credentials": "true",
        }
    )

# ルーター登録
app.include_router(auth.router, prefix="/api/v1/auth", tags=["認証"])
app.include_router(bento.router, prefix="/api/v1/bento", tags=["弁当・店舗"])
app.include_router(orders.router, prefix="/api/v1/orders", tags=["注文"])
app.include_router(favorites.router, prefix="/api/v1/favorites", tags=["お気に入り"])
app.include_router(reviews.router, prefix="/api/v1/reviews", tags=["レビュー"])
app.include_router(admin.router, prefix="/api/v1/admin", tags=["管理"])
app.include_router(community.router, prefix="/api/v1/community", tags=["コミュニティ"])
app.include_router(delivery.router, prefix="/api/v1/delivery", tags=["配達員"])
app.include_router(restaurant.router, prefix="/api/v1/restaurant", tags=["出店者"])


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

