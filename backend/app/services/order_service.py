from sqlalchemy.orm import Session
from datetime import datetime
from uuid import UUID
import random
import string
from app.models.models import Order, OrderItem, BentoMenu
from app.schemas.schemas import OrderCreate
from app.services.subsidy_service import SubsidyService


class OrderService:
    def __init__(self, db: Session):
        self.db = db
        self.subsidy_service = SubsidyService(db)
    
    def generate_order_number(self) -> str:
        """注文番号を生成"""
        date_part = datetime.now().strftime("%Y%m%d")
        random_part = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        return f"ORD-{date_part}-{random_part}"
    
    def calculate_order_total(self, items: list) -> tuple[int, list]:
        """注文の合計金額と詳細を計算"""
        total = 0
        item_details = []
        
        for item in items:
            menu = self.db.query(BentoMenu).filter(BentoMenu.id == item.bento_menu_id).first()
            if not menu:
                raise ValueError(f"メニューが見つかりません: {item.bento_menu_id}")
            if not menu.is_available:
                raise ValueError(f"このメニューは現在注文できません: {menu.name}")
            
            subtotal = menu.price * item.quantity
            total += subtotal
            item_details.append({
                "bento_menu_id": item.bento_menu_id,
                "quantity": item.quantity,
                "unit_price": menu.price,
                "subtotal": subtotal
            })
        
        return total, item_details
    
    def create_order(
        self, 
        employee_id: UUID, 
        company_id: UUID, 
        order_data: OrderCreate
    ) -> Order:
        """注文を作成"""
        # 合計金額を計算
        total_amount, item_details = self.calculate_order_total(order_data.items)
        
        # 補助金計算
        payment_calc = self.subsidy_service.calculate_order_payment(
            employee_id, company_id, total_amount
        )
        
        # 注文を作成
        order = Order(
            employee_id=employee_id,
            company_id=company_id,
            vendor_id=order_data.vendor_id,
            order_number=self.generate_order_number(),
            delivery_date=order_data.delivery_date,
            delivery_time=order_data.delivery_time,
            delivery_address=order_data.delivery_address,
            total_amount=total_amount,
            subsidy_used=payment_calc.subsidy_to_use,
            self_payment=payment_calc.self_payment,
            status="pending",
            notes=order_data.notes
        )
        
        self.db.add(order)
        self.db.flush()  # IDを取得するためにflush
        
        # 注文明細を作成
        for item in item_details:
            order_item = OrderItem(
                order_id=order.id,
                bento_menu_id=item["bento_menu_id"],
                quantity=item["quantity"],
                unit_price=item["unit_price"],
                subtotal=item["subtotal"]
            )
            self.db.add(order_item)
        
        # 補助金を使用
        self.subsidy_service.use_subsidy(
            employee_id, company_id, payment_calc.subsidy_to_use
        )
        
        self.db.commit()
        self.db.refresh(order)
        
        return order
    
    def cancel_order(self, order_id: UUID, employee_id: UUID) -> Order:
        """注文をキャンセル"""
        order = self.db.query(Order).filter(
            Order.id == order_id,
            Order.employee_id == employee_id
        ).first()
        
        if not order:
            raise ValueError("注文が見つかりません")
        
        if order.status not in ["pending", "confirmed"]:
            raise ValueError("この注文はキャンセルできません")
        
        # 補助金を返金
        if order.subsidy_used > 0:
            self.subsidy_service.refund_subsidy(
                order.employee_id, order.company_id, order.subsidy_used
            )
        
        order.status = "cancelled"
        order.updated_at = datetime.now()
        
        self.db.commit()
        self.db.refresh(order)
        
        return order
    
    def update_order_status(self, order_id: UUID, status: str) -> Order:
        """注文ステータスを更新（管理者用）"""
        valid_statuses = ["pending", "confirmed", "preparing", "delivered", "cancelled"]
        if status not in valid_statuses:
            raise ValueError(f"無効なステータスです: {status}")
        
        order = self.db.query(Order).filter(Order.id == order_id).first()
        if not order:
            raise ValueError("注文が見つかりません")
        
        # キャンセル時の補助金返金処理
        if status == "cancelled" and order.status != "cancelled" and order.subsidy_used > 0:
            self.subsidy_service.refund_subsidy(
                order.employee_id, order.company_id, order.subsidy_used
            )
        
        order.status = status
        order.updated_at = datetime.now()
        
        self.db.commit()
        self.db.refresh(order)
        
        return order

