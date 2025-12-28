from sqlalchemy.orm import Session
from datetime import datetime
from uuid import UUID
from app.models.models import MonthlyUsage


class MonthlyBudgetService:
    """月次予算管理サービス（7,000円固定サブスク型）"""
    
    MONTHLY_BUDGET = 7000  # 月次予算上限
    SUBSCRIPTION_FEE = 1000  # 月額サブスク費用
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_current_year_month(self) -> str:
        """現在の年月を取得（YYYY-MM形式）"""
        return datetime.now().strftime("%Y-%m")
    
    def get_or_create_monthly_usage(self, employee_id: UUID, company_id: UUID) -> MonthlyUsage:
        """当月の利用状況レコードを取得または作成"""
        year_month = self.get_current_year_month()
        
        usage = self.db.query(MonthlyUsage).filter(
            MonthlyUsage.employee_id == employee_id,
            MonthlyUsage.year_month == year_month
        ).first()
        
        if not usage:
            usage = MonthlyUsage(
                employee_id=employee_id,
                company_id=company_id,
                year_month=year_month,
                total_amount=0,
                order_count=0,
                subscription_fee=self.SUBSCRIPTION_FEE,
                remaining_budget=self.MONTHLY_BUDGET
            )
            self.db.add(usage)
            self.db.commit()
            self.db.refresh(usage)
        
        return usage
    
    def check_budget(self, employee_id: UUID, company_id: UUID, order_amount: int) -> tuple[bool, int]:
        """予算チェック（注文可能かどうか）"""
        usage = self.get_or_create_monthly_usage(employee_id, company_id)
        remaining = usage.remaining_budget
        
        can_order = remaining >= order_amount
        return can_order, remaining
    
    def use_budget(self, employee_id: UUID, company_id: UUID, amount: int) -> MonthlyUsage:
        """予算を使用（注文確定時）"""
        usage = self.get_or_create_monthly_usage(employee_id, company_id)
        
        if amount > usage.remaining_budget:
            raise ValueError(f"予算が不足しています。残額: {usage.remaining_budget}円")
        
        usage.total_amount += amount
        usage.order_count += 1
        usage.remaining_budget -= amount
        usage.updated_at = datetime.now()
        
        self.db.commit()
        self.db.refresh(usage)
        
        return usage
    
    def refund_budget(self, employee_id: UUID, company_id: UUID, amount: int) -> MonthlyUsage:
        """予算を返金（注文キャンセル時）"""
        usage = self.get_or_create_monthly_usage(employee_id, company_id)
        
        usage.total_amount -= amount
        usage.order_count -= 1
        usage.remaining_budget += amount
        
        # 負の値や上限超過を防止
        if usage.remaining_budget > self.MONTHLY_BUDGET:
            usage.remaining_budget = self.MONTHLY_BUDGET
        if usage.total_amount < 0:
            usage.total_amount = 0
        if usage.order_count < 0:
            usage.order_count = 0
        
        usage.updated_at = datetime.now()
        
        self.db.commit()
        self.db.refresh(usage)
        
        return usage
    
    def get_remaining_budget(self, employee_id: UUID, company_id: UUID) -> int:
        """残予算を取得"""
        usage = self.get_or_create_monthly_usage(employee_id, company_id)
        return usage.remaining_budget
    
    def get_budget_info(self, employee_id: UUID, company_id: UUID) -> dict:
        """予算情報を取得（食事権として表示用）"""
        usage = self.get_or_create_monthly_usage(employee_id, company_id)
        
        # 平均的な食事金額（1,000円）で換算した食事権残数
        avg_meal_price = 1000
        remaining_meals = usage.remaining_budget // avg_meal_price
        
        return {
            "total_budget": self.MONTHLY_BUDGET,
            "used_amount": usage.total_amount,
            "remaining_budget": usage.remaining_budget,
            "order_count": usage.order_count,
            "remaining_meals": remaining_meals,
            "year_month": usage.year_month
        }

