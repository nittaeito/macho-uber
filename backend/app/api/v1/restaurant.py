"""
出店者（レストランオーナー）向けAPI
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from typing import Optional, List
from uuid import UUID
from datetime import date, datetime
from decimal import Decimal

from app.db.database import get_db
from app.models import (
    Employee, Order, Vendor, RestaurantMenu, MenuCategory,
    RestaurantOperatingHours, RestaurantSalesStats, RestaurantReview,
    RestaurantOwnerProfile, OrderItem
)
from app.schemas.schemas import (
    RestaurantDashboardResponse,
    RestaurantMenuResponse,
    RestaurantMenuCreate,
    RestaurantMenuUpdate,
    MenuCategoryResponse,
    MenuCategoryCreate,
    RestaurantOrderStatusUpdate,
    RestaurantSalesStatsResponse,
    RestaurantReviewResponse,
    RestaurantReviewReply,
    OrderResponse
)
from app.core.security import get_current_restaurant_owner

router = APIRouter()


def get_vendor_id_for_owner(current_user: Employee, db: Session) -> UUID:
    """レストランオーナーのvendor_idを取得"""
    profile = db.query(RestaurantOwnerProfile).filter(
        RestaurantOwnerProfile.user_id == current_user.id
    ).first()
    
    if not profile or not profile.vendor_id:
        raise HTTPException(status_code=404, detail="関連するレストランが見つかりません")
    
    return profile.vendor_id


@router.get("/dashboard", response_model=RestaurantDashboardResponse)
async def get_restaurant_dashboard(
    current_user: Employee = Depends(get_current_restaurant_owner),
    db: Session = Depends(get_db)
):
    """出店者ダッシュボード情報取得"""
    vendor_id = get_vendor_id_for_owner(current_user, db)
    
    vendor = db.query(Vendor).filter(Vendor.id == vendor_id).first()
    if not vendor:
        raise HTTPException(status_code=404, detail="レストランが見つかりません")
    
    operating_status = getattr(vendor, 'operating_status', 'open') or 'open'
    
    # 今日の注文数・売上
    today = date.today()
    today_orders_query = db.query(Order).filter(
        Order.vendor_id == vendor_id,
        func.date(Order.created_at) == today
    )
    
    today_orders = today_orders_query.count()
    today_sales = db.query(func.sum(Order.total_amount)).filter(
        Order.vendor_id == vendor_id,
        func.date(Order.created_at) == today,
        Order.status != 'cancelled'
    ).scalar() or Decimal("0")
    
    # 平均評価
    avg_rating = db.query(func.avg(RestaurantReview.rating)).filter(
        RestaurantReview.vendor_id == vendor_id
    ).scalar()
    
    # 進行中の注文（調理中・配達待ち）
    active_orders = db.query(Order).options(
        joinedload(Order.employee),
        joinedload(Order.items).joinedload(OrderItem.bento_menu)
    ).filter(
        Order.vendor_id == vendor_id,
        Order.status.in_(["confirmed", "preparing"])
    ).all()
    
    # 新規注文（確認待ち）
    new_orders = db.query(Order).options(
        joinedload(Order.employee),
        joinedload(Order.items).joinedload(OrderItem.bento_menu)
    ).filter(
        Order.vendor_id == vendor_id,
        Order.status == "pending"
    ).all()
    
    return RestaurantDashboardResponse(
        operating_status=operating_status,
        today_orders=today_orders,
        today_sales=Decimal(str(today_sales)),
        average_rating=Decimal(str(avg_rating)) if avg_rating else None,
        active_orders=[OrderResponse.model_validate(o) for o in active_orders],
        new_orders=[OrderResponse.model_validate(o) for o in new_orders]
    )


@router.get("/orders/new", response_model=List[OrderResponse])
async def get_new_orders(
    current_user: Employee = Depends(get_current_restaurant_owner),
    db: Session = Depends(get_db)
):
    """新規注文一覧取得"""
    vendor_id = get_vendor_id_for_owner(current_user, db)
    
    orders = db.query(Order).options(
        joinedload(Order.employee),
        joinedload(Order.items).joinedload(OrderItem.bento_menu)
    ).filter(
        Order.vendor_id == vendor_id,
        Order.status == "pending"
    ).order_by(Order.created_at.desc()).all()
    
    return [OrderResponse.model_validate(o) for o in orders]


@router.post("/orders/{order_id}/accept", response_model=OrderResponse)
async def accept_order(
    order_id: UUID,
    current_user: Employee = Depends(get_current_restaurant_owner),
    db: Session = Depends(get_db)
):
    """注文受諾"""
    vendor_id = get_vendor_id_for_owner(current_user, db)
    
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.vendor_id == vendor_id
    ).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="注文が見つかりません")
    
    if order.status != "pending":
        raise HTTPException(status_code=400, detail="この注文は既に処理されています")
    
    order.status = "confirmed"
    db.commit()
    db.refresh(order)
    
    return OrderResponse.model_validate(order)


@router.post("/orders/{order_id}/reject", response_model=OrderResponse)
async def reject_order(
    order_id: UUID,
    current_user: Employee = Depends(get_current_restaurant_owner),
    db: Session = Depends(get_db)
):
    """注文拒否"""
    vendor_id = get_vendor_id_for_owner(current_user, db)
    
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.vendor_id == vendor_id
    ).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="注文が見つかりません")
    
    if order.status != "pending":
        raise HTTPException(status_code=400, detail="この注文は既に処理されています")
    
    order.status = "cancelled"
    db.commit()
    db.refresh(order)
    
    return OrderResponse.model_validate(order)


@router.get("/orders/in-progress", response_model=List[OrderResponse])
async def get_in_progress_orders(
    current_user: Employee = Depends(get_current_restaurant_owner),
    db: Session = Depends(get_db)
):
    """調理進行中の注文一覧"""
    vendor_id = get_vendor_id_for_owner(current_user, db)
    
    orders = db.query(Order).options(
        joinedload(Order.employee),
        joinedload(Order.items).joinedload(OrderItem.bento_menu)
    ).filter(
        Order.vendor_id == vendor_id,
        Order.status.in_(["confirmed", "preparing"])
    ).order_by(Order.created_at.asc()).all()
    
    return [OrderResponse.model_validate(o) for o in orders]


@router.patch("/orders/{order_id}/cooking-complete", response_model=OrderResponse)
async def cooking_complete(
    order_id: UUID,
    current_user: Employee = Depends(get_current_restaurant_owner),
    db: Session = Depends(get_db)
):
    """調理完了"""
    vendor_id = get_vendor_id_for_owner(current_user, db)
    
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.vendor_id == vendor_id
    ).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="注文が見つかりません")
    
    order.status = "preparing"  # 配達員待機状態
    db.commit()
    db.refresh(order)
    
    return OrderResponse.model_validate(order)


@router.get("/orders/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: UUID,
    current_user: Employee = Depends(get_current_restaurant_owner),
    db: Session = Depends(get_db)
):
    """注文詳細取得"""
    vendor_id = get_vendor_id_for_owner(current_user, db)
    
    order = db.query(Order).options(
        joinedload(Order.employee),
        joinedload(Order.items).joinedload(OrderItem.bento_menu),
        joinedload(Order.vendor)
    ).filter(
        Order.id == order_id,
        Order.vendor_id == vendor_id
    ).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="注文が見つかりません")
    
    return OrderResponse.model_validate(order)


@router.get("/orders/history", response_model=List[OrderResponse])
async def get_order_history(
    period: str = Query("today", regex="^(today|week|month)$"),
    status: Optional[str] = None,
    current_user: Employee = Depends(get_current_restaurant_owner),
    db: Session = Depends(get_db)
):
    """注文履歴取得"""
    vendor_id = get_vendor_id_for_owner(current_user, db)
    
    query = db.query(Order).options(
        joinedload(Order.employee),
        joinedload(Order.items).joinedload(OrderItem.bento_menu)
    ).filter(Order.vendor_id == vendor_id)
    
    if status:
        query = query.filter(Order.status == status)
    
    today = date.today()
    if period == "today":
        query = query.filter(func.date(Order.created_at) == today)
    elif period == "week":
        from datetime import timedelta
        week_ago = today - timedelta(days=7)
        query = query.filter(Order.created_at >= week_ago)
    elif period == "month":
        from datetime import timedelta
        month_ago = today - timedelta(days=30)
        query = query.filter(Order.created_at >= month_ago)
    
    orders = query.order_by(Order.created_at.desc()).all()
    
    return [OrderResponse.model_validate(o) for o in orders]


# ===== メニュー管理 =====

@router.get("/menu", response_model=List[RestaurantMenuResponse])
async def get_menus(
    category_id: Optional[UUID] = None,
    available_only: bool = False,
    current_user: Employee = Depends(get_current_restaurant_owner),
    db: Session = Depends(get_db)
):
    """メニュー一覧取得"""
    vendor_id = get_vendor_id_for_owner(current_user, db)
    
    query = db.query(RestaurantMenu).filter(RestaurantMenu.vendor_id == vendor_id)
    
    if category_id:
        query = query.filter(RestaurantMenu.category_id == category_id)
    
    if available_only:
        query = query.filter(RestaurantMenu.is_available == True)
    
    menus = query.order_by(RestaurantMenu.display_order, RestaurantMenu.created_at).all()
    
    return [RestaurantMenuResponse.model_validate(m) for m in menus]


@router.post("/menu", response_model=RestaurantMenuResponse)
async def create_menu(
    menu_data: RestaurantMenuCreate,
    current_user: Employee = Depends(get_current_restaurant_owner),
    db: Session = Depends(get_db)
):
    """メニュー追加"""
    vendor_id = get_vendor_id_for_owner(current_user, db)
    
    menu = RestaurantMenu(
        vendor_id=vendor_id,
        **menu_data.dict()
    )
    db.add(menu)
    db.commit()
    db.refresh(menu)
    
    return RestaurantMenuResponse.model_validate(menu)


@router.put("/menu/{menu_id}", response_model=RestaurantMenuResponse)
async def update_menu(
    menu_id: UUID,
    menu_data: RestaurantMenuUpdate,
    current_user: Employee = Depends(get_current_restaurant_owner),
    db: Session = Depends(get_db)
):
    """メニュー更新"""
    vendor_id = get_vendor_id_for_owner(current_user, db)
    
    menu = db.query(RestaurantMenu).filter(
        RestaurantMenu.id == menu_id,
        RestaurantMenu.vendor_id == vendor_id
    ).first()
    
    if not menu:
        raise HTTPException(status_code=404, detail="メニューが見つかりません")
    
    update_data = menu_data.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(menu, key, value)
    
    db.commit()
    db.refresh(menu)
    
    return RestaurantMenuResponse.model_validate(menu)


@router.patch("/menu/{menu_id}/stock", response_model=RestaurantMenuResponse)
async def update_menu_stock(
    menu_id: UUID,
    is_available: bool,
    stock_status: Optional[str] = None,
    current_user: Employee = Depends(get_current_restaurant_owner),
    db: Session = Depends(get_db)
):
    """メニュー在庫状況変更"""
    vendor_id = get_vendor_id_for_owner(current_user, db)
    
    menu = db.query(RestaurantMenu).filter(
        RestaurantMenu.id == menu_id,
        RestaurantMenu.vendor_id == vendor_id
    ).first()
    
    if not menu:
        raise HTTPException(status_code=404, detail="メニューが見つかりません")
    
    menu.is_available = is_available
    if stock_status:
        menu.stock_status = stock_status
    
    db.commit()
    db.refresh(menu)
    
    return RestaurantMenuResponse.model_validate(menu)


@router.delete("/menu/{menu_id}")
async def delete_menu(
    menu_id: UUID,
    current_user: Employee = Depends(get_current_restaurant_owner),
    db: Session = Depends(get_db)
):
    """メニュー削除"""
    vendor_id = get_vendor_id_for_owner(current_user, db)
    
    menu = db.query(RestaurantMenu).filter(
        RestaurantMenu.id == menu_id,
        RestaurantMenu.vendor_id == vendor_id
    ).first()
    
    if not menu:
        raise HTTPException(status_code=404, detail="メニューが見つかりません")
    
    db.delete(menu)
    db.commit()
    
    return {"status": "ok"}


# ===== カテゴリ管理 =====

@router.get("/categories", response_model=List[MenuCategoryResponse])
async def get_categories(
    current_user: Employee = Depends(get_current_restaurant_owner),
    db: Session = Depends(get_db)
):
    """カテゴリ一覧取得"""
    vendor_id = get_vendor_id_for_owner(current_user, db)
    
    categories = db.query(MenuCategory).filter(
        MenuCategory.vendor_id == vendor_id
    ).order_by(MenuCategory.display_order, MenuCategory.created_at).all()
    
    return [MenuCategoryResponse.model_validate(c) for c in categories]


@router.post("/categories", response_model=MenuCategoryResponse)
async def create_category(
    category_data: MenuCategoryCreate,
    current_user: Employee = Depends(get_current_restaurant_owner),
    db: Session = Depends(get_db)
):
    """カテゴリ追加"""
    vendor_id = get_vendor_id_for_owner(current_user, db)
    
    category = MenuCategory(
        vendor_id=vendor_id,
        **category_data.dict()
    )
    db.add(category)
    db.commit()
    db.refresh(category)
    
    return MenuCategoryResponse.model_validate(category)


# ===== 売上統計 =====

@router.get("/sales", response_model=RestaurantSalesStatsResponse)
async def get_sales_stats(
    period: str = Query("month", regex="^(week|month)$"),
    current_user: Employee = Depends(get_current_restaurant_owner),
    db: Session = Depends(get_db)
):
    """売上統計取得"""
    vendor_id = get_vendor_id_for_owner(current_user, db)
    
    today = date.today()
    if period == "week":
        from datetime import timedelta
        start_date = today - timedelta(days=7)
        query = db.query(Order).filter(
            Order.vendor_id == vendor_id,
            Order.created_at >= start_date,
            Order.status != 'cancelled'
        )
    else:  # month
        from datetime import timedelta
        start_date = today - timedelta(days=30)
        query = db.query(Order).filter(
            Order.vendor_id == vendor_id,
            Order.created_at >= start_date,
            Order.status != 'cancelled'
        )
    
    orders = query.all()
    
    total_sales = sum(o.total_amount for o in orders)
    order_count = len(orders)
    average_order_value = total_sales / order_count if order_count > 0 else Decimal("0")
    
    # 平均評価
    avg_rating = db.query(func.avg(RestaurantReview.rating)).filter(
        RestaurantReview.vendor_id == vendor_id
    ).scalar()
    
    # プラットフォーム手数料（10%と仮定）
    platform_fee = total_sales * Decimal("0.1")
    net_sales = total_sales - platform_fee
    
    # 人気メニュー（注文アイテムから集計）
    from app.models import BentoMenu
    popular_query = db.query(
        BentoMenu.name,
        func.sum(OrderItem.quantity).label('count')
    ).join(OrderItem).join(Order).filter(
        Order.vendor_id == vendor_id,
        Order.created_at >= start_date,
        Order.status != 'cancelled'
    ).group_by(BentoMenu.id, BentoMenu.name).order_by(
        func.sum(OrderItem.quantity).desc()
    ).limit(5).all()
    
    popular_menus = [{"name": m.name, "count": m.count} for m in popular_query]
    
    return RestaurantSalesStatsResponse(
        period=period,
        total_sales=Decimal(str(total_sales)),
        order_count=order_count,
        average_order_value=Decimal(str(average_order_value)),
        average_rating=Decimal(str(avg_rating)) if avg_rating else None,
        platform_fee=Decimal(str(platform_fee)),
        net_sales=Decimal(str(net_sales)),
        popular_menus=popular_menus,
        daily_sales=[]
    )


# ===== レビュー管理 =====

@router.get("/reviews", response_model=List[RestaurantReviewResponse])
async def get_reviews(
    current_user: Employee = Depends(get_current_restaurant_owner),
    db: Session = Depends(get_db)
):
    """レビュー一覧取得"""
    vendor_id = get_vendor_id_for_owner(current_user, db)
    
    reviews = db.query(RestaurantReview).options(
        joinedload(RestaurantReview.user)
    ).filter(
        RestaurantReview.vendor_id == vendor_id
    ).order_by(RestaurantReview.created_at.desc()).all()
    
    return [RestaurantReviewResponse.model_validate(r) for r in reviews]


@router.post("/reviews/{review_id}/reply", response_model=RestaurantReviewResponse)
async def reply_to_review(
    review_id: UUID,
    reply_data: RestaurantReviewReply,
    current_user: Employee = Depends(get_current_restaurant_owner),
    db: Session = Depends(get_db)
):
    """レビュー返信"""
    vendor_id = get_vendor_id_for_owner(current_user, db)
    
    review = db.query(RestaurantReview).filter(
        RestaurantReview.id == review_id,
        RestaurantReview.vendor_id == vendor_id
    ).first()
    
    if not review:
        raise HTTPException(status_code=404, detail="レビューが見つかりません")
    
    review.reply = reply_data.reply
    review.replied_at = datetime.now()
    review.replied_by = current_user.id
    
    db.commit()
    db.refresh(review)
    
    return RestaurantReviewResponse.model_validate(review)


@router.patch("/status")
async def update_operating_status(
    operating_status: str,
    current_user: Employee = Depends(get_current_restaurant_owner),
    db: Session = Depends(get_db)
):
    """営業ステータス変更"""
    vendor_id = get_vendor_id_for_owner(current_user, db)
    
    vendor = db.query(Vendor).filter(Vendor.id == vendor_id).first()
    if not vendor:
        raise HTTPException(status_code=404, detail="レストランが見つかりません")
    
    vendor.operating_status = operating_status
    db.commit()
    
    return {"status": "ok", "operating_status": operating_status}

