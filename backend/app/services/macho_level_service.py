from typing import Optional
from sqlalchemy.orm import Session
from uuid import UUID
from app.models.models import Employee, Order


class MachoLevelService:
    """マッチョレベル計算サービス"""
    
    LEVEL_THRESHOLDS = {
        1: (0, 5),
        2: (6, 10),
        3: (11, 20),
        4: (21, 40),
        5: (41, float('inf'))
    }
    
    LEVEL_NAMES = {
        1: "ヒョロガリ",
        2: "普通体型",
        3: "細マッチョ",
        4: "マッチョ",
        5: "ゴリマッチョ"
    }
    
    def __init__(self, db: Session):
        self.db = db
    
    def calculate_level(self, total_orders: int) -> int:
        """注文回数からマッチョレベルを計算"""
        for level, (min_orders, max_orders) in self.LEVEL_THRESHOLDS.items():
            if min_orders <= total_orders <= max_orders:
                return level
        return 5
    
    def update_macho_level(self, employee_id: UUID) -> Employee:
        """ユーザーのマッチョレベルを更新"""
        employee = self.db.query(Employee).filter(Employee.id == employee_id).first()
        if not employee:
            raise ValueError("ユーザーが見つかりません")
        
        completed_orders = self.db.query(Order).filter(
            Order.employee_id == employee_id,
            Order.status == "delivered"
        ).count()
        
        employee.total_orders = completed_orders
        employee.macho_level = self.calculate_level(completed_orders)
        
        self.db.commit()
        self.db.refresh(employee)
        
        return employee
    
    def get_level_info(self, employee_id: UUID) -> dict:
        """マッチョレベル情報を取得"""
        employee = self.db.query(Employee).filter(Employee.id == employee_id).first()
        if not employee:
            raise ValueError("ユーザーが見つかりません")
        
        return {
            "level": employee.macho_level,
            "level_name": self.LEVEL_NAMES.get(employee.macho_level, "不明"),
            "total_orders": employee.total_orders,
            "next_level_threshold": self._get_next_threshold(employee.total_orders)
        }
    
    def _get_next_threshold(self, current_orders: int) -> Optional[int]:
        """次のレベルに上がるための必要注文数を取得"""
        for level, (min_orders, max_orders) in self.LEVEL_THRESHOLDS.items():
            if current_orders < min_orders:
                return min_orders
        return None

