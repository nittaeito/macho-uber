from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from typing import List
from uuid import UUID

from app.db.database import get_db
from app.models.models import Review, Order, Employee, Vendor
from app.schemas.schemas import ReviewCreate, ReviewResponse
from app.core.security import get_current_user

router = APIRouter()


@router.post("/", response_model=ReviewResponse)
async def create_review(
    review_data: ReviewCreate,
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """レビューを投稿"""
    # 注文の存在確認と所有者確認
    order = db.query(Order).filter(
        Order.id == review_data.order_id,
        Order.employee_id == current_user.id
    ).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="注文が見つかりません")
    
    if order.status != "delivered":
        raise HTTPException(status_code=400, detail="配達完了した注文のみレビューできます")
    
    # 既にレビュー済みかチェック
    existing = db.query(Review).filter(Review.order_id == review_data.order_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="この注文は既にレビュー済みです")
    
    review = Review(
        order_id=review_data.order_id,
        employee_id=current_user.id,
        vendor_id=order.vendor_id,
        bento_menu_id=review_data.bento_menu_id,
        rating=review_data.rating,
        comment=review_data.comment
    )
    
    db.add(review)
    db.commit()
    db.refresh(review)
    
    # 店舗の評価を更新
    avg_rating = db.query(func.avg(Review.rating)).filter(
        Review.vendor_id == order.vendor_id
    ).scalar()
    
    if avg_rating:
        vendor = db.query(Vendor).filter(Vendor.id == order.vendor_id).first()
        vendor.rating = round(avg_rating, 1)
        db.commit()
    
    return review


@router.get("/menu/{menu_id}", response_model=List[ReviewResponse])
async def get_menu_reviews(
    menu_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=50),
    db: Session = Depends(get_db)
):
    """メニューのレビュー一覧を取得"""
    reviews = db.query(Review).filter(
        Review.bento_menu_id == menu_id
    ).order_by(Review.created_at.desc()).offset(skip).limit(limit).all()
    
    return reviews


@router.get("/vendor/{vendor_id}", response_model=List[ReviewResponse])
async def get_vendor_reviews(
    vendor_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=50),
    db: Session = Depends(get_db)
):
    """店舗のレビュー一覧を取得"""
    reviews = db.query(Review).filter(
        Review.vendor_id == vendor_id
    ).order_by(Review.created_at.desc()).offset(skip).limit(limit).all()
    
    return reviews


@router.get("/my", response_model=List[ReviewResponse])
async def get_my_reviews(
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """自分のレビュー一覧を取得"""
    reviews = db.query(Review).filter(
        Review.employee_id == current_user.id
    ).order_by(Review.created_at.desc()).all()
    
    return reviews

