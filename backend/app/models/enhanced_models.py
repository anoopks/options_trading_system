from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey, Index, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
from decimal import Decimal

Base = declarative_base()

class User(Base):
    """Enhanced user model with balance and margin tracking"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    balance = Column(Float, default=1000000.0)  # Starting balance: 10 Lakhs
    margin_used = Column(Float, default=0.0)
    max_position_size = Column(Float, default=100000.0)  # Max position size limit
    daily_loss_limit = Column(Float, default=50000.0)    # Daily MTM loss limit
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    trades = relationship("EnhancedPaperTrade", back_populates="user")
    positions = relationship("EnhancedPosition", back_populates="user")
    orders = relationship("Order", back_populates="user")

class Order(Base):
    """Order model for trade execution"""
    __tablename__ = "orders"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String(50), unique=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Order details
    action = Column(String(4), nullable=False)  # BUY or SELL
    order_type = Column(String(10), default="MARKET")  # MARKET, LIMIT, STOP
    price = Column(Float, nullable=False)
    quantity = Column(Integer, nullable=False)
    status = Column(String(20), default="PENDING")  # PENDING, EXECUTED, CANCELLED, REJECTED
    
    # Instrument details (stored directly, no foreign key needed)
    symbol = Column(String(20), nullable=False)
    strike_price = Column(Float, nullable=False)
    expiry_date = Column(DateTime, nullable=False)
    option_type = Column(String(2), nullable=False)  # CE or PE
    
    # Execution details
    executed_price = Column(Float, nullable=True)
    executed_quantity = Column(Integer, nullable=True)
    executed_at = Column(DateTime, nullable=True)
    
    # Risk checks
    margin_required = Column(Float)
    balance_check = Column(Boolean, default=True)
    margin_check = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="orders")

class EnhancedPosition(Base):
    """Enhanced position model with real-time P&L tracking"""
    __tablename__ = "enhanced_positions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Position details (stored directly, no foreign key needed)
    symbol = Column(String(20), nullable=False)
    option_type = Column(String(2), nullable=False)
    strike_price = Column(Float, nullable=False)
    expiry_date = Column(DateTime, nullable=False)
    
    # Quantity and pricing
    quantity = Column(Integer, nullable=False)  # Positive for long, negative for short
    avg_price = Column(Float, nullable=False)
    current_price = Column(Float)
    
    # P&L tracking
    unrealized_pnl = Column(Float, default=0.0)
    realized_pnl = Column(Float, default=0.0)
    total_pnl = Column(Float, default=0.0)
    
    # Risk metrics
    margin_used = Column(Float, default=0.0)
    delta_exposure = Column(Float, default=0.0)
    gamma_exposure = Column(Float, default=0.0)
    
    # Position status
    status = Column(String(20), default="OPEN")  # OPEN, CLOSED, EXPIRED
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="positions")

class EnhancedPaperTrade(Base):
    """Enhanced paper trade model with comprehensive tracking"""
    __tablename__ = "enhanced_paper_trades"
    
    id = Column(Integer, primary_key=True, index=True)
    trade_id = Column(String(50), unique=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    
    # Trade details
    symbol = Column(String(20), nullable=False)
    option_type = Column(String(2), nullable=False)
    strike_price = Column(Float, nullable=False)
    expiry_date = Column(DateTime, nullable=False)
    trade_type = Column(String(4), nullable=False)  # BUY or SELL
    quantity = Column(Integer, nullable=False)
    
    # Pricing
    trade_price = Column(Float, nullable=False)
    trade_value = Column(Float, nullable=False)
    
    # Margin and charges
    margin_required = Column(Float, nullable=False)
    brokerage_charges = Column(Float, default=0.0)
    stt_charges = Column(Float, default=0.0)
    exchange_transaction_charges = Column(Float, default=0.0)
    gst_charges = Column(Float, default=0.0)
    sebi_charges = Column(Float, default=0.0)
    total_charges = Column(Float, default=0.0)
    net_amount = Column(Float, nullable=False)
    
    # Market context
    current_spot_price = Column(Float)
    implied_volatility = Column(Float)
    
    # Trade status
    trade_status = Column(String(20), default="OPEN")
    trade_date = Column(DateTime, default=func.now())
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="trades")
    order = relationship("Order")

class TradeHistory(Base):
    """Comprehensive trade history for reporting and analytics"""
    __tablename__ = "trade_history"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    trade_id = Column(String(50), nullable=False)
    
    # Trade details
    symbol = Column(String(20), nullable=False)
    option_type = Column(String(2), nullable=False)
    strike_price = Column(Float, nullable=False)
    expiry_date = Column(DateTime, nullable=False)
    trade_type = Column(String(4), nullable=False)
    quantity = Column(Integer, nullable=False)
    
    # Pricing
    entry_price = Column(Float, nullable=False)
    exit_price = Column(Float)
    entry_value = Column(Float, nullable=False)
    exit_value = Column(Float)
    
    # P&L
    gross_pnl = Column(Float)
    net_pnl = Column(Float)
    total_charges = Column(Float)
    
    # Duration and timing
    entry_time = Column(DateTime, nullable=False)
    exit_time = Column(DateTime)
    duration_days = Column(Integer)
    
    # Strategy classification
    strategy = Column(String(50))  # LONG_CALL, SHORT_PUT, SPREAD, etc.
    exit_reason = Column(String(50))  # MANUAL, EXPIRY, STOP_LOSS, etc.
    
    # Risk metrics
    max_profit = Column(Float)
    max_loss = Column(Float)
    break_even_price = Column(Float)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    user = relationship("User")

class DailyPnL(Base):
    """Daily P&L tracking for risk management"""
    __tablename__ = "daily_pnl"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    date = Column(DateTime, nullable=False)
    
    # P&L metrics
    opening_balance = Column(Float, nullable=False)
    closing_balance = Column(Float, nullable=False)
    daily_pnl = Column(Float, nullable=False)
    cumulative_pnl = Column(Float, nullable=False)
    
    # Trade metrics
    total_trades = Column(Integer, default=0)
    winning_trades = Column(Integer, default=0)
    losing_trades = Column(Integer, default=0)
    win_rate = Column(Float, default=0.0)
    
    # Risk metrics
    max_drawdown = Column(Float, default=0.0)
    sharpe_ratio = Column(Float, default=0.0)
    max_loss = Column(Float, default=0.0)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    user = relationship("User")
    
    # Indexes
    __table_args__ = (
        Index('idx_user_date', 'user_id', 'date'),
        UniqueConstraint('user_id', 'date', name='unique_user_date')
    )

class StrategyPerformance(Base):
    """Strategy performance tracking and comparison"""
    __tablename__ = "strategy_performance"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    strategy_name = Column(String(50), nullable=False)
    
    # Performance metrics
    total_trades = Column(Integer, default=0)
    winning_trades = Column(Integer, default=0)
    losing_trades = Column(Integer, default=0)
    win_rate = Column(Float, default=0.0)
    
    # P&L metrics
    total_pnl = Column(Float, default=0.0)
    avg_profit = Column(Float, default=0.0)
    avg_loss = Column(Float, default=0.0)
    profit_factor = Column(Float, default=0.0)
    
    # Risk metrics
    max_drawdown = Column(Float, default=0.0)
    sharpe_ratio = Column(Float, default=0.0)
    max_consecutive_losses = Column(Integer, default=0)
    
    # Time period
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User")
    
    # Indexes
    __table_args__ = (
        Index('idx_user_strategy', 'user_id', 'strategy_name'),
        UniqueConstraint('user_id', 'strategy_name', name='unique_user_strategy')
    )
