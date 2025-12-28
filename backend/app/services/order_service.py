from sqlalchemy.orm import Session
from datetime import datetime, date, timedelta
from uuid import UUID
import random
import string
from typing import List
from app.models.models import Order, OrderItem, BentoMenu, Vendor
from app.schemas.schemas import OrderCreate, WeeklyOrderCreate
from app.services.subsidy_service import SubsidyService
from app.services.monthly_budget_service import MonthlyBudgetService
from app.services.macho_level_service import MachoLevelService


class OrderService:
    def __init__(self, db: Session):
        self.db = db
        self.subsidy_service = SubsidyService(db)
        self.budget_service = MonthlyBudgetService(db)
        self.macho_service = MachoLevelService(db)
    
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
        """注文を作成（月次予算チェック付き）"""
        # 合計金額を計算
        total_amount, item_details = self.calculate_order_total(order_data.items)
        
        # 配送料を取得（ベンダーから）
        vendor = self.db.query(Vendor).filter(Vendor.id == order_data.vendor_id).first()
        delivery_fee = vendor.delivery_fee if vendor else 0
        subtotal = total_amount
        total_with_delivery = subtotal + delivery_fee
        
        # 月次予算チェック（7,000円上限）
        can_order, remaining = self.budget_service.check_budget(employee_id, company_id, total_with_delivery)
        if not can_order:
            raise ValueError(f"月次予算が不足しています。残額: {remaining}円、必要額: {total_with_delivery}円")
        
        # 旧システムの補助金計算（互換性のため）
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
            delivery_time_slot=getattr(order_data, 'delivery_time_slot', None),
            delivery_address=order_data.delivery_address,
            subtotal=subtotal,
            delivery_fee=delivery_fee,
            total_amount=total_with_delivery,
            subsidy_used=payment_calc.subsidy_to_use,
            self_payment=total_with_delivery,
            company_subsidy=0,
            user_payment=total_with_delivery,
            status="pending",
            notes=order_data.notes,
            ordered_at=datetime.now()
        )
        
        self.db.add(order)
        self.db.flush()
        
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
        
        # 月次予算を使用
        self.budget_service.use_budget(employee_id, company_id, total_with_delivery)
        
        # 旧システムの補助金も使用（互換性のため）
        if payment_calc.subsidy_to_use > 0:
            self.subsidy_service.use_subsidy(
                employee_id, company_id, payment_calc.subsidy_to_use
            )
        
        self.db.commit()
        self.db.refresh(order)
        
        return order
    
    def is_friday(self) -> bool:
        """今日が金曜日かどうかをチェック"""
        return datetime.now().weekday() == 4  # 0=月曜日, 4=金曜日
    
    def get_next_week_dates(self) -> List[date]:
        """翌週の月〜金の日付リストを取得"""
        today = datetime.now().date()
        # 次の月曜日を計算
        days_until_monday = (7 - today.weekday()) % 7
        if days_until_monday == 0:
            days_until_monday = 7  # 今日が月曜日なら来週の月曜日
        next_monday = today + timedelta(days=days_until_monday)
        
        # 月〜金の5日分
        week_dates = [next_monday + timedelta(days=i) for i in range(5)]
        return week_dates
    
    def create_weekly_orders(
        self,
        employee_id: UUID,
        company_id: UUID,
        weekly_order_data: WeeklyOrderCreate
    ) -> List[Order]:
        """翌週（月〜金）5日分の注文を一度に作成（金曜日のみ可能）"""
        # 金曜日チェック
        if not self.is_friday():
            raise ValueError("事前注文は金曜日のみ可能です。金曜日に翌週分の注文を行ってください。")
        
        # 翌週の日付を取得
        week_dates = self.get_next_week_dates()
        
        # 各日の合計金額を計算
        total_amount, item_details = self.calculate_order_total(weekly_order_data.items)
        
        # 配送料を取得
        vendor = self.db.query(Vendor).filter(Vendor.id == weekly_order_data.vendor_id).first()
        delivery_fee = vendor.delivery_fee if vendor else 0
        subtotal = total_amount
        total_with_delivery = subtotal + delivery_fee
        
        # 5日分の合計金額
        weekly_total = total_with_delivery * 5
        
        # 月次予算チェック（5日分）
        can_order, remaining = self.budget_service.check_budget(employee_id, company_id, weekly_total)
        if not can_order:
            raise ValueError(
                f"月次予算が不足しています。5日分の必要額: {weekly_total}円、残額: {remaining}円。"
                f"1日分あたり: {total_with_delivery}円"
            )
        
        # 旧システムの補助金計算（互換性のため）
        payment_calc = self.subsidy_service.calculate_order_payment(
            employee_id, company_id, total_amount
        )
        
        created_orders = []
        
        # 5日分の注文を作成
        for delivery_date in week_dates:
            order = Order(
                employee_id=employee_id,
                company_id=company_id,
                vendor_id=weekly_order_data.vendor_id,
                order_number=self.generate_order_number(),
                delivery_date=delivery_date,
                delivery_time=weekly_order_data.delivery_time,
                delivery_time_slot=weekly_order_data.delivery_time_slot,
                delivery_address=weekly_order_data.delivery_address,
                subtotal=subtotal,
                delivery_fee=delivery_fee,
                total_amount=total_with_delivery,
                subsidy_used=payment_calc.subsidy_to_use,
                self_payment=total_with_delivery,
                company_subsidy=0,
                user_payment=total_with_delivery,
                status="pending",
                notes=weekly_order_data.notes,
                ordered_at=datetime.now()
            )
            
            self.db.add(order)
            self.db.flush()
            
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
            
            created_orders.append(order)
        
        # 月次予算を使用（5日分）
        self.budget_service.use_budget(employee_id, company_id, weekly_total)
        
        # 旧システムの補助金も使用（互換性のため、1日分のみ）
        if payment_calc.subsidy_to_use > 0:
            self.subsidy_service.use_subsidy(
                employee_id, company_id, payment_calc.subsidy_to_use
            )
        
        self.db.commit()
        
        # リフレッシュ
        for order in created_orders:
            self.db.refresh(order)
        
        return created_orders
    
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
        
        # 月次予算を返金
        self.budget_service.refund_budget(order.employee_id, order.company_id, order.total_amount)
        
        # 旧システムの補助金も返金（互換性のため）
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
        valid_statuses = ["pending", "confirmed", "preparing", "delivering", "delivered", "cancelled"]
        if status not in valid_statuses:
            raise ValueError(f"無効なステータスです: {status}")
        
        order = self.db.query(Order).filter(Order.id == order_id).first()
        if not order:
            raise ValueError("注文が見つかりません")
        
        old_status = order.status
        order.status = status
        order.updated_at = datetime.now()
        
        # 配達完了時にマッチョレベルを更新
        if status == "delivered" and old_status != "delivered":
            self.macho_service.update_macho_level(order.employee_id)
        
        # キャンセル時の予算返金
        if status == "cancelled" and old_status != "cancelled":
            self.budget_service.refund_budget(
                order.employee_id, order.company_id, order.total_amount
            )
            if order.subsidy_used > 0:
                self.subsidy_service.refund_subsidy(
                    order.employee_id, order.company_id, order.subsidy_used
                )
        
        self.db.commit()
        self.db.refresh(order)
        
        return order

