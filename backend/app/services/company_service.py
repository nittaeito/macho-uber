import random
import string
from typing import Optional
from sqlalchemy.orm import Session
from app.models.models import Company


class CompanyService:
    @staticmethod
    def generate_company_code() -> str:
        """企業コードを自動生成（例: COMP-A1B2C3D4）"""
        prefix = "COMP"
        random_part = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        return f"{prefix}-{random_part}"
    
    @staticmethod
    def verify_company_code(db: Session, company_code: str) -> Optional[Company]:
        """企業コードを検証して企業を取得"""
        return db.query(Company).filter(Company.company_code == company_code).first()
    
    @staticmethod
    def create_company_code_if_not_exists(db: Session, company: Company) -> Company:
        """企業に企業コードがなければ生成して設定"""
        if not company.company_code:
            while True:
                code = CompanyService.generate_company_code()
                existing = db.query(Company).filter(Company.company_code == code).first()
                if not existing:
                    company.company_code = code
                    break
            db.commit()
        return company

