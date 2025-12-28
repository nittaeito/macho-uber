"""
配達員（MACHOスタッフ）向けAPI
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
    Employee, Order, DeliveryOrder, DeliveryLocation, 
    DeliveryEarning, DeliveryRating, Vendor
)
from app.schemas.schemas import (
    DeliveryOrderResponse,
    DeliveryRequestResponse,
    DeliveryDashboardResponse,
    DeliveryStatusUpdate,
    DeliveryLocationUpdate,
    DeliveryPickupComplete,
    DeliveryComplete,
    DeliveryHistoryResponse,
    DeliveryEarningsResponse,
    OrderResponse
)
from app.core.security import get_current_delivery_staff

router = APIRouter()


@router.get("/dashboard", response_model=DeliveryDashboardResponse)
async def get_delivery_dashboard(
    current_user: Employee = Depends(get_current_delivery_staff),
    db: Session = Depends(get_db)
):
    """配達員ダッシュボード情報取得"""
    # スタッフプロファイルからオンライン状態を取得
    from app.models import MachoStaffProfile
    staff_profile = db.query(MachoStaffProfile).filter(
        MachoStaffProfile.user_id == current_user.id
    ).first()
    is_online = staff_profile.is_available if staff_profile else False
    
    # 今日の配達実績
    today = date.today()
    today_deliveries = db.query(DeliveryOrder).filter(
        DeliveryOrder.staff_id == current_user.id,
        func.date(DeliveryOrder.delivered_at) == today,
        DeliveryOrder.status == "completed"
    ).all()
    
    today_completed = len(today_deliveries)
    today_earnings = sum(float(d.delivery_fee or 0) for d in today_deliveries)
    
    # 平均評価
    ratings = db.query(DeliveryRating).filter(
        DeliveryRating.staff_id == current_user.id
    ).all()
    average_rating = sum(r.rating for r in ratings) / len(ratings) if ratings else None
    
    # 進行中の配達
    active_deliveries = db.query(DeliveryOrder).options(
        joinedload(DeliveryOrder.order).joinedload(Order.vendor)
    ).filter(
        DeliveryOrder.staff_id == current_user.id,
        DeliveryOrder.status.in_(["accepted", "picking_up", "at_restaurant", "picked_up", "delivering", "at_destination"])
    ).all()
    
    # 新規リクエスト（配達員未割当の注文）
    # 注文ステータスが"confirmed"または"preparing"で、配達注文がまだ作成されていないもの
    from app.models import OrderItem
    new_orders = db.query(Order).options(
        joinedload(Order.vendor),
        joinedload(Order.items).joinedload(OrderItem.bento_menu)
    ).filter(
        Order.status.in_(["confirmed", "preparing"]),
        ~Order.id.in_(
            db.query(DeliveryOrder.order_id).filter(DeliveryOrder.status != "cancelled")
        )
    ).all()
    
    new_requests = []
    for order in new_orders:
        new_requests.append(DeliveryRequestResponse(
            order_id=order.id,
            order_number=order.order_number,
            vendor_name=order.vendor.name if order.vendor else "不明",
            vendor_address=order.vendor.address if order.vendor else None,
            delivery_address=order.delivery_address,
            delivery_date=order.delivery_date,
            delivery_time_slot=order.delivery_time_slot,
            total_amount=order.total_amount,
            delivery_fee=Decimal(str(order.delivery_fee or 0)),
            items=[{
                "name": item.bento_menu.name if item.bento_menu else "メニュー",
                "quantity": item.quantity
            } for item in order.items]
        ))
    
    return DeliveryDashboardResponse(
        is_online=is_online,
        today_completed=today_completed,
        today_earnings=Decimal(str(today_earnings)),
        average_rating=Decimal(str(average_rating)) if average_rating else None,
        active_deliveries=[DeliveryOrderResponse.model_validate(d) for d in active_deliveries],
        new_requests=new_requests
    )


@router.get("/requests", response_model=List[DeliveryRequestResponse])
async def get_delivery_requests(
    current_user: Employee = Depends(get_current_delivery_staff),
    db: Session = Depends(get_db)
):
    """配達リクエスト一覧取得"""
    from app.models import OrderItem
    new_orders = db.query(Order).options(
        joinedload(Order.vendor),
        joinedload(Order.items).joinedload(OrderItem.bento_menu)
    ).filter(
        Order.status.in_(["confirmed", "preparing"]),
        ~Order.id.in_(
            db.query(DeliveryOrder.order_id).filter(DeliveryOrder.status != "cancelled")
        )
    ).all()
    
    requests = []
    for order in new_orders:
        requests.append(DeliveryRequestResponse(
            order_id=order.id,
            order_number=order.order_number,
            vendor_name=order.vendor.name if order.vendor else "不明",
            vendor_address=order.vendor.address if order.vendor else None,
            delivery_address=order.delivery_address,
            delivery_date=order.delivery_date,
            delivery_time_slot=order.delivery_time_slot,
            total_amount=order.total_amount,
            delivery_fee=Decimal(str(order.delivery_fee or 0)),
            items=[{
                "name": item.bento_menu.name if item.bento_menu else "メニュー",
                "quantity": item.quantity
            } for item in order.items]
        ))
    
    return requests


@router.post("/requests/{order_id}/accept", response_model=DeliveryOrderResponse)
async def accept_delivery_request(
    order_id: UUID,
    current_user: Employee = Depends(get_current_delivery_staff),
    db: Session = Depends(get_db)
):
    """配達リクエスト受諾"""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="注文が見つかりません")
    
    # 既に配達注文が存在するかチェック
    existing = db.query(DeliveryOrder).filter(
        DeliveryOrder.order_id == order_id,
        DeliveryOrder.status != "cancelled"
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="この注文は既に配達員が割り当てられています")
    
    # 配達注文を作成
    delivery_order = DeliveryOrder(
        order_id=order_id,
        staff_id=current_user.id,
        status="accepted",
        accepted_at=datetime.now(),
        delivery_fee=Decimal("800")  # デフォルト配達料
    )
    db.add(delivery_order)
    db.commit()
    db.refresh(delivery_order)
    
    return DeliveryOrderResponse.model_validate(delivery_order)


@router.get("/orders/{delivery_order_id}", response_model=DeliveryOrderResponse)
async def get_delivery_order(
    delivery_order_id: UUID,
    current_user: Employee = Depends(get_current_delivery_staff),
    db: Session = Depends(get_db)
):
    """配達詳細取得"""
    delivery_order = db.query(DeliveryOrder).options(
        joinedload(DeliveryOrder.order).joinedload(Order.vendor)
    ).filter(
        DeliveryOrder.id == delivery_order_id,
        DeliveryOrder.staff_id == current_user.id
    ).first()
    
    if not delivery_order:
        raise HTTPException(status_code=404, detail="配達注文が見つかりません")
    
    return DeliveryOrderResponse.model_validate(delivery_order)


@router.patch("/orders/{delivery_order_id}/status", response_model=DeliveryOrderResponse)
async def update_delivery_status(
    delivery_order_id: UUID,
    status_update: DeliveryStatusUpdate,
    current_user: Employee = Depends(get_current_delivery_staff),
    db: Session = Depends(get_db)
):
    """配達ステータス更新"""
    delivery_order = db.query(DeliveryOrder).filter(
        DeliveryOrder.id == delivery_order_id,
        DeliveryOrder.staff_id == current_user.id
    ).first()
    
    if not delivery_order:
        raise HTTPException(status_code=404, detail="配達注文が見つかりません")
    
    delivery_order.status = status_update.status
    now = datetime.now()
    
    if status_update.status == "picked_up":
        delivery_order.picked_up_at = now
    elif status_update.status == "completed":
        delivery_order.delivered_at = now
        
        # 売上を記録
        earning = DeliveryEarning(
            staff_id=current_user.id,
            delivery_order_id=delivery_order.id,
            amount=delivery_order.delivery_fee or Decimal("0"),
            earned_at=now
        )
        db.add(earning)
    
    db.commit()
    db.refresh(delivery_order)
    
    return DeliveryOrderResponse.model_validate(delivery_order)


@router.post("/orders/{delivery_order_id}/location")
async def update_location(
    delivery_order_id: UUID,
    location: DeliveryLocationUpdate,
    current_user: Employee = Depends(get_current_delivery_staff),
    db: Session = Depends(get_db)
):
    """位置情報送信（リアルタイムトラッキング）"""
    delivery_order = db.query(DeliveryOrder).filter(
        DeliveryOrder.id == delivery_order_id,
        DeliveryOrder.staff_id == current_user.id
    ).first()
    
    if not delivery_order:
        raise HTTPException(status_code=404, detail="配達注文が見つかりません")
    
    location_record = DeliveryLocation(
        delivery_order_id=delivery_order_id,
        staff_id=current_user.id,
        latitude=location.latitude,
        longitude=location.longitude,
        accuracy=location.accuracy
    )
    db.add(location_record)
    db.commit()
    
    return {"status": "ok"}


@router.post("/orders/{delivery_order_id}/pickup", response_model=DeliveryOrderResponse)
async def complete_pickup(
    delivery_order_id: UUID,
    pickup_data: DeliveryPickupComplete,
    current_user: Employee = Depends(get_current_delivery_staff),
    db: Session = Depends(get_db)
):
    """商品受取完了"""
    delivery_order = db.query(DeliveryOrder).filter(
        DeliveryOrder.id == delivery_order_id,
        DeliveryOrder.staff_id == current_user.id
    ).first()
    
    if not delivery_order:
        raise HTTPException(status_code=404, detail="配達注文が見つかりません")
    
    delivery_order.status = "picked_up"
    delivery_order.picked_up_at = datetime.now()
    if pickup_data.photo_url:
        delivery_order.pickup_photo_url = pickup_data.photo_url
    if pickup_data.notes:
        delivery_order.delivery_notes = pickup_data.notes
    
    db.commit()
    db.refresh(delivery_order)
    
    return DeliveryOrderResponse.model_validate(delivery_order)


@router.post("/orders/{delivery_order_id}/complete", response_model=DeliveryOrderResponse)
async def complete_delivery(
    delivery_order_id: UUID,
    complete_data: DeliveryComplete,
    current_user: Employee = Depends(get_current_delivery_staff),
    db: Session = Depends(get_db)
):
    """配達完了"""
    delivery_order = db.query(DeliveryOrder).filter(
        DeliveryOrder.id == delivery_order_id,
        DeliveryOrder.staff_id == current_user.id
    ).first()
    
    if not delivery_order:
        raise HTTPException(status_code=404, detail="配達注文が見つかりません")
    
    delivery_order.status = "completed"
    delivery_order.delivered_at = datetime.now()
    delivery_order.delivery_method = complete_data.delivery_method
    if complete_data.photo_url:
        delivery_order.delivery_photo_url = complete_data.photo_url
    if complete_data.notes:
        delivery_order.delivery_notes = complete_data.notes
    
    # 売上を記録
    earning = DeliveryEarning(
        staff_id=current_user.id,
        delivery_order_id=delivery_order.id,
        amount=delivery_order.delivery_fee or Decimal("0"),
        earned_at=datetime.now()
    )
    db.add(earning)
    
    # 注文ステータスも更新
    order = db.query(Order).filter(Order.id == delivery_order.order_id).first()
    if order:
        order.status = "delivered"
    
    db.commit()
    db.refresh(delivery_order)
    
    return DeliveryOrderResponse.model_validate(delivery_order)


@router.get("/history", response_model=List[DeliveryHistoryResponse])
async def get_delivery_history(
    period: str = Query("today", regex="^(today|week|month)$"),
    current_user: Employee = Depends(get_current_delivery_staff),
    db: Session = Depends(get_db)
):
    """配達履歴取得"""
    query = db.query(DeliveryOrder).options(
        joinedload(DeliveryOrder.order).joinedload(Order.vendor)
    ).filter(
        DeliveryOrder.staff_id == current_user.id,
        DeliveryOrder.status == "completed"
    )
    
    today = date.today()
    if period == "today":
        query = query.filter(func.date(DeliveryOrder.delivered_at) == today)
    elif period == "week":
        from datetime import timedelta
        week_ago = today - timedelta(days=7)
        query = query.filter(DeliveryOrder.delivered_at >= week_ago)
    elif period == "month":
        from datetime import timedelta
        month_ago = today - timedelta(days=30)
        query = query.filter(DeliveryOrder.delivered_at >= month_ago)
    
    deliveries = query.order_by(DeliveryOrder.delivered_at.desc()).all()
    
    return [
        DeliveryHistoryResponse(
            id=d.id,
            order_id=d.order_id,
            order_number=d.order.order_number if d.order else "",
            vendor_name=d.order.vendor.name if d.order and d.order.vendor else "不明",
            delivery_address=d.order.delivery_address if d.order else "",
            completed_at=d.delivered_at or d.created_at,
            delivery_fee=d.delivery_fee or Decimal("0"),
            rating=d.rating
        )
        for d in deliveries
    ]


@router.get("/earnings", response_model=DeliveryEarningsResponse)
async def get_earnings(
    period: str = Query("month", regex="^(week|month)$"),
    current_user: Employee = Depends(get_current_delivery_staff),
    db: Session = Depends(get_db)
):
    """売上統計取得"""
    today = date.today()
    
    if period == "week":
        from datetime import timedelta
        start_date = today - timedelta(days=7)
        query = db.query(DeliveryEarning).filter(
            DeliveryEarning.staff_id == current_user.id,
            DeliveryEarning.earned_at >= start_date
        )
    else:  # month
        from datetime import timedelta
        start_date = today - timedelta(days=30)
        query = db.query(DeliveryEarning).filter(
            DeliveryEarning.staff_id == current_user.id,
            DeliveryEarning.earned_at >= start_date
        )
    
    earnings = query.all()
    
    total_earnings = sum(float(e.amount) for e in earnings)
    total_deliveries = len(earnings)
    
    # 平均評価
    ratings = db.query(DeliveryRating).filter(
        DeliveryRating.staff_id == current_user.id
    ).all()
    average_rating = sum(r.rating for r in ratings) / len(ratings) if ratings else None
    
    return DeliveryEarningsResponse(
        period=period,
        total_earnings=Decimal(str(total_earnings)),
        total_deliveries=total_deliveries,
        average_rating=Decimal(str(average_rating)) if average_rating else None,
        daily_earnings=[],
        weekly_summary=[]
    )


@router.patch("/staff/{staff_id}/status")
async def update_staff_status(
    staff_id: UUID,
    is_available: bool,
    current_user: Employee = Depends(get_current_delivery_staff),
    db: Session = Depends(get_db)
):
    """オンライン状態切替"""
    if staff_id != current_user.id:
        raise HTTPException(status_code=403, detail="自分のステータスのみ変更できます")
    
    from app.models import MachoStaffProfile
    staff_profile = db.query(MachoStaffProfile).filter(
        MachoStaffProfile.user_id == current_user.id
    ).first()
    
    if not staff_profile:
        raise HTTPException(status_code=404, detail="スタッフプロファイルが見つかりません")
    
    staff_profile.is_available = is_available
    db.commit()
    
    return {"status": "ok", "is_available": is_available}

