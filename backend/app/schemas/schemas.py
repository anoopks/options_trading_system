from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, date
from decimal import Decimal

# Note: Symbol schemas have been removed as the symbols table has been dropped
# The system now uses direct NSE integration through NSEDirectService
# which eliminates the need for storing symbol configuration in the database.

# All symbol-related functionality is now handled by:
# - /api/nse-symbols endpoint (gets symbols directly from NSE)
# - /api/options-chain/{symbol} endpoint (gets options data directly from NSE)
# - /api/options-chain/{symbol}/contract-info endpoint (gets contract info directly from NSE)

# Order schemas
class OrderBase(BaseModel):
    action: str  # BUY or SELL
    order_type: str  # MARKET or LIMIT
    price: float
    quantity: int
    symbol: str
    option_type: str  # CE or PE
    strike_price: float
    expiry_date: str

class OrderCreate(OrderBase):
    pass

class Order(OrderBase):
    id: int
    order_id: str
    user_id: int
    status: str
    margin_required: float
    created_at: datetime
    
    class Config:
        from_attributes = True

# Position schemas
class PositionBase(BaseModel):
    symbol: str
    option_type: str
    strike_price: float
    expiry_date: str
    quantity: int
    avg_price: float
    current_price: float
    unrealized_pnl: float
    margin_used: float

class Position(PositionBase):
    id: int
    user_id: int
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True

# Position List Response
class PositionListResponse(BaseModel):
    positions: List[Position]
    total: int
