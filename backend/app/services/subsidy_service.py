from sqlalchemy.orm import Session
from datetime import datetime
from uuid import UUID
from app.models.models import SubsidyUsage, Employee, Company
from app.schemas.schemas import SubsidyCalculation


class SubsidyService:
    def __init__(self, db: Session):
        self.db = db
    
    def get_current_year_month(self) -> str:
        """現在の年月を取得（YYYY-MM形式）"""
        return datetime.now().strftime("%Y-%m")
    
    def get_or_create_monthly_subsidy(self, employee_id: UUID, company_id: UUID) -> SubsidyUsage:
        """当月の補助金レコードを取得または作成"""
        year_month = self.get_current_year_month()
        
        usage = self.db.query(SubsidyUsage).filter(
            SubsidyUsage.employee_id == employee_id,
            SubsidyUsage.year_month == year_month
        ).first()
        
        if not usage:
            company = self.db.query(Company).filter(Company.id == company_id).first()
            if not company:
                raise ValueError("企業が見つかりません")
            
            usage = SubsidyUsage(
                employee_id=employee_id,
                company_id=company_id,
                year_month=year_month,
                total_subsidy_amount=company.subsidy_amount,
                used_amount=0,
                remaining_amount=company.subsidy_amount
            )
            self.db.add(usage)
            self.db.commit()
            self.db.refresh(usage)
        
        return usage
    
    def get_remaining_subsidy(self, employee_id: UUID, company_id: UUID) -> int:
        """残りの補助金額を取得"""
        usage = self.get_or_create_monthly_subsidy(employee_id, company_id)
        return usage.remaining_amount
    
    def calculate_order_payment(self, employee_id: UUID, company_id: UUID, order_total: int) -> SubsidyCalculation:
        """注文金額と補助金から支払い内訳を計算"""
        usage = self.get_or_create_monthly_subsidy(employee_id, company_id)
        
        subsidy_to_use = min(usage.remaining_amount, order_total)
        self_payment = order_total - subsidy_to_use
        remaining_after = usage.remaining_amount - subsidy_to_use
        
        return SubsidyCalculation(
            total_amount=order_total,
            subsidy_available=usage.remaining_amount,
            subsidy_to_use=subsidy_to_use,
            self_payment=self_payment,
            remaining_after=remaining_after
        )
    
    def use_subsidy(self, employee_id: UUID, company_id: UUID, amount: int) -> SubsidyUsage:
        """補助金を使用する"""
        usage = self.get_or_create_monthly_subsidy(employee_id, company_id)
        
        if amount > usage.remaining_amount:
            amount = usage.remaining_amount
        
        usage.used_amount += amount
        usage.remaining_amount -= amount
        usage.updated_at = datetime.now()
        
        self.db.commit()
        self.db.refresh(usage)
        return usage
    
    def refund_subsidy(self, employee_id: UUID, company_id: UUID, amount: int) -> SubsidyUsage:
        """補助金を返金する（注文キャンセル時）"""
        usage = self.get_or_create_monthly_subsidy(employee_id, company_id)
        
        usage.used_amount -= amount
        usage.remaining_amount += amount
        usage.updated_at = datetime.now()
        
        # 負の値にならないようにチェック
        if usage.used_amount < 0:
            usage.used_amount = 0
        if usage.remaining_amount > usage.total_subsidy_amount:
            usage.remaining_amount = usage.total_subsidy_amount
        
        self.db.commit()
        self.db.refresh(usage)
        return usage
    
    def get_usage_history(self, employee_id: UUID, limit: int = 12) -> list[SubsidyUsage]:
        """補助金使用履歴を取得（直近N ヶ月）"""
        return self.db.query(SubsidyUsage).filter(
            SubsidyUsage.employee_id == employee_id
        ).order_by(SubsidyUsage.year_month.desc()).limit(limit).all()

