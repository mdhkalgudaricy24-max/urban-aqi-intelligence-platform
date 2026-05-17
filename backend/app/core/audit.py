# backend/app/core/audit.py
from sqlalchemy.orm import Session
from datetime import datetime
# FIX: Absolute import from app
from app.models.domain import AuditLog

def log_audit_event(db: Session, action_type: str, details: dict) -> None:
    try:
        log = AuditLog(
            action_type=action_type,
            timestamp=datetime.utcnow(),
            details=details
        )
        db.add(log)
        db.commit()
    except Exception as e:
        db.rollback()
        print(f"Audit log failed: {e}")