from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, func, ForeignKey, Text
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)
Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True)
    telegram_id = Column(Integer, unique=True, nullable=False)
    username = Column(String, nullable=True)
    balance = Column(Integer, default=0)
    referred_by = Column(Integer, nullable=True)
    referral_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

class StaticProfile(Base):
    __tablename__ = 'static_profiles'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.telegram_id'), nullable=False)
    profile_name = Column(String, nullable=False)
    uuid = Column(String, nullable=False)
    server_id = Column(Integer, nullable=False)
    client_email = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False)

class DynamicProfile(Base):
    __tablename__ = 'dynamic_profiles'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.telegram_id'), nullable=False)
    profile_name = Column(String, nullable=False)
    uuid = Column(String, nullable=False)
    server_id = Column(Integer, nullable=False)
    client_email = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)

class PromoCode(Base):
    __tablename__ = 'promocodes'
    id = Column(Integer, primary_key=True)
    code = Column(String, unique=True, nullable=False)
    discount = Column(Integer, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    uses_left = Column(Integer, default=1)

class Payment(Base):
    __tablename__ = 'payments'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.telegram_id'), nullable=False)
    amount = Column(Integer, nullable=False)
    payment_id = Column(String, unique=True, nullable=False)
    status = Column(String, default='pending')
    created_at = Column(DateTime, default=datetime.utcnow)

class Ticket(Base):
    __tablename__ = 'tickets'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.telegram_id'), nullable=False)
    status = Column(String, default='open')
    created_at = Column(DateTime, default=datetime.utcnow)

class SupportMessage(Base):
    __tablename__ = 'support_messages'
    id = Column(Integer, primary_key=True)
    ticket_id = Column(Integer, ForeignKey('tickets.id'), nullable=False)
    sender_id = Column(Integer, nullable=False)
    message_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

# Подключение к базе данных
engine = create_engine('sqlite:///users.db')
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)
session = Session()

# Базовые функции, которые ожидает бот
def get_user(telegram_id):
    return session.query(User).filter_by(telegram_id=telegram_id).first()

def add_user(telegram_id, username=None, referred_by=None):
    user = User(telegram_id=telegram_id, username=username, referred_by=referred_by)
    session.add(user)
    session.commit()
    return user

def update_balance(telegram_id, amount):
    user = get_user(telegram_id)
    if user:
        user.balance += amount
        session.commit()
        return user.balance
    return 0

def get_static_profile(profile_name):
    return session.query(StaticProfile).filter_by(profile_name=profile_name).first()

def get_user_static_profiles(user_id):
    return session.query(StaticProfile).filter_by(user_id=user_id).all()

def get_user_dynamic_profiles(user_id):
    return session.query(DynamicProfile).filter_by(user_id=user_id).all()