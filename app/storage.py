from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from . import models
import logging

logger = logging.getLogger(__name__)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def create_message(db: Session, message_data: dict):
    """
    Inserts a message. 
    Returns: (created_boolean, duplicate_boolean)
    """
    db_message = models.Message(
        message_id=message_data['message_id'],
        from_msisdn=message_data['from'],
        to_msisdn=message_data['to'],
        ts=message_data['ts'],
        text=message_data.get('text')
    )
    try:
        db.add(db_message)
        db.commit()
        db.refresh(db_message)
        return True, False
    except IntegrityError:
        db.rollback()
        # Check if it's actually a duplicate message_id
        return False, True

def get_messages(db: Session, limit: int, offset: int, from_filter: str = None, since: str = None, q: str = None):
    query = db.query(models.Message)
    
    if from_filter:
        query = query.filter(models.Message.from_msisdn == from_filter)
    if since:
        query = query.filter(models.Message.ts >= since)
    if q:
        query = query.filter(models.Message.text.ilike(f"%{q}%"))
    
    total = query.count()
    # Ordering per requirement: ts ASC, message_id ASC
    messages = query.order_by(models.Message.ts.asc(), models.Message.message_id.asc())\
                    .offset(offset)\
                    .limit(limit)\
                    .all()
                    
    return messages, total

def get_stats(db: Session):
    from sqlalchemy import func
    
    total_messages = db.query(models.Message).count()
    senders_count = db.query(func.count(func.distinct(models.Message.from_msisdn))).scalar()
    
    # Top 10 senders
    per_sender = db.query(
        models.Message.from_msisdn.label("from"), 
        func.count(models.Message.message_id).label("count")
    ).group_by(models.Message.from_msisdn)\
     .order_by(func.count(models.Message.message_id).desc())\
     .limit(10).all()
    
    # Min/Max timestamps
    first_ts = db.query(func.min(models.Message.ts)).scalar()
    last_ts = db.query(func.max(models.Message.ts)).scalar()
    
    return {
        "total_messages": total_messages,
        "senders_count": senders_count,
        "messages_per_sender": [{"from": row[0], "count": row[1]} for row in per_sender],
        "first_message_ts": first_ts,
        "last_message_ts": last_ts
    }