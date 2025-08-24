import asyncio
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Dict
from datetime import date, datetime, timedelta
from decimal import Decimal
from sqlalchemy import and_

from app.database.connection import get_db
from app.models.enhanced_models import Order, EnhancedPosition, EnhancedPaperTrade, User, TradeHistory
from app.schemas.schemas import (
    OrderCreate, Position, PositionListResponse
)
from app.services.nse_direct_service import get_nse_direct_service
import logging
from datetime import timezone
import requests

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": "2025-01-18T14:00:00Z"}

# WebSocket connections for real-time updates
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.connection_symbols: Dict[WebSocket, str] = {}

    async def connect(self, websocket: WebSocket, symbol: str = None):
        await websocket.accept()
        self.active_connections.append(websocket)
        if symbol:
            self.connection_symbols[websocket] = symbol

    def disconnect(self, websocket: WebSocket):
        try:
            if websocket in self.active_connections:
                self.active_connections.remove(websocket)
            if websocket in self.connection_symbols:
                symbol = self.connection_symbols.pop(websocket)
                logger.info(f"Removed WebSocket connection for symbol: {symbol}")
        except ValueError:
            # Connection already removed
            pass

    async def send_personal_message(self, message: str, websocket: WebSocket):
        try:
            await websocket.send_text(message)
        except Exception as e:
            logger.error(f"Failed to send personal message: {e}")
            self.disconnect(websocket)

    async def broadcast(self, message: str):
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.error(f"Failed to broadcast to connection: {e}")
                disconnected.append(connection)
        
        # Remove disconnected connections
        for connection in disconnected:
            self.disconnect(connection)

manager = ConnectionManager()

# Direct NSE Integration Endpoints
@router.get("/nse-symbols")
async def get_nse_symbols():
    """Get list of available symbols from NSE (both indices and equities)"""
    try:
        logger.info("Fetching NSE symbols list")
        
        service = get_nse_direct_service()
        symbols = service.get_symbols_list()
        
        if not symbols:
            raise HTTPException(status_code=404, detail="No symbols found")
        
        logger.info(f"Successfully fetched {len(symbols)} NSE symbols")
        return {"symbols": symbols, "total": len(symbols)}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching NSE symbols: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching NSE symbols: {str(e)}")

@router.get("/options-chain/{symbol}")
async def get_options_chain(symbol: str, expiry_date: str, strike_price: Optional[str] = None):
    """Get options chain data directly from NSE for a specific symbol and expiry"""
    try:
        logger.info(f"Fetching options chain for {symbol} expiry {expiry_date} strike {strike_price}")
        
        service = get_nse_direct_service()
        options_data = service.get_formatted_options_chain(symbol, expiry_date, strike_price)
        
        if not options_data:
            raise HTTPException(status_code=404, detail=f"No options data found for {symbol}")
        
        logger.info(f"Successfully fetched options chain for {symbol}")
        return options_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching options chain: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching options chain: {str(e)}")

@router.get("/options-chain/{symbol}/contract-info")
async def get_contract_info(symbol: str):
    """Get contract information (expiry dates and strike prices) for a symbol from NSE"""
    try:
        logger.info(f"Fetching contract info for {symbol}")
        
        service = get_nse_direct_service()
        contract_info = service.get_contract_info(symbol)
        
        if not contract_info:
            raise HTTPException(status_code=404, detail=f"No contract info found for {symbol}")
        
        logger.info(f"Successfully fetched contract info for {symbol}")
        return contract_info
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching contract info: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching contract info: {str(e)}")

@router.get("/options-chain/{symbol}/available-contracts")
async def get_available_contracts(symbol: str):
    """Get available expiry dates and strike prices for a symbol"""
    try:
        logger.info(f"Fetching available contracts for {symbol}")
        
        # For now, return hardcoded data for common symbols to get the frontend working
        if symbol.upper() == "NIFTY":
            # Common NIFTY expiry dates (monthly and weekly)
            expiry_dates = [
                {
                    'expiry_date': '28-Aug-2025',
                    'formatted_date': '28 Aug 2025',
                    'day_of_week': 'Thursday',
                    'days_until_expiry': 5
                },
                {
                    'expiry_date': '25-Sep-2025',
                    'formatted_date': '25 Sep 2025',
                    'day_of_week': 'Thursday',
                    'days_until_expiry': 33
                },
                {
                    'expiry_date': '30-Oct-2025',
                    'formatted_date': '30 Oct 2025',
                    'day_of_week': 'Thursday',
                    'days_until_expiry': 68
                },
                {
                    'expiry_date': '27-Nov-2025',
                    'formatted_date': '27 Nov 2025',
                    'day_of_week': 'Thursday',
                    'days_until_expiry': 96
                }
            ]
            
            # Common NIFTY strike prices around current market price
            strike_prices = [
                24500, 24600, 24700, 24800, 24900, 25000, 25100, 25200, 25300, 25400,
                25500, 25600, 25700, 25800, 25900, 26000, 26100, 26200, 26300, 26400,
                26500, 26600, 26700, 26800, 26900, 27000, 27100, 27200, 27300, 27400
            ]
            
        elif symbol.upper() == "BANKNIFTY":
            # Common BANKNIFTY expiry dates
            expiry_dates = [
                {
                    'expiry_date': '28-Aug-2025',
                    'formatted_date': '28 Aug 2025',
                    'day_of_week': 'Thursday',
                    'days_until_expiry': 5
                },
                {
                    'expiry_date': '25-Sep-2025',
                    'formatted_date': '25 Sep 2025',
                    'day_of_week': 'Thursday',
                    'days_until_expiry': 33
                }
            ]
            
            # Common BANKNIFTY strike prices
            strike_prices = [
                52000, 52500, 53000, 53500, 54000, 54500, 55000, 55500, 56000, 56500,
                57000, 57500, 58000, 58500, 59000, 59500, 60000, 60500, 61000, 61500
            ]
            
        else:
            # For other symbols, try to get from NSE service
            service = get_nse_direct_service()
            
            # Try to get contract info first
            contract_info = service.get_contract_info(symbol)
            
            expiry_dates = []
            strike_prices = []
            
            if contract_info and 'expiryDates' in contract_info and isinstance(contract_info['expiryDates'], list):
                # Handle expiry dates from contract info
                for expiry_date in contract_info['expiryDates']:
                    try:
                        # Parse the date (format: "21-Aug-2025")
                        parsed_date = datetime.strptime(expiry_date, "%d-%b-%Y")
                        
                        # Calculate days until expiry
                        days_until_expiry = (parsed_date.date() - datetime.now().date()).days
                        
                        # Only include non-expired dates (days_until_expiry >= 0)
                        if days_until_expiry >= 0:
                            # Format date for display
                            formatted_date = parsed_date.strftime("%d %b %Y")
                            day_of_week = parsed_date.strftime("%A")
                            
                            expiry_dates.append({
                                'expiry_date': expiry_date,
                                'formatted_date': formatted_date,
                                'day_of_week': day_of_week,
                                'days_until_expiry': days_until_expiry
                            })
                    except ValueError as e:
                        logger.warning(f"Could not parse expiry date {expiry_date}: {e}")
                        continue
                
                # Handle strike prices from contract info
                if 'strikePrice' in contract_info and isinstance(contract_info['strikePrice'], list):
                    for strike_price in contract_info['strikePrice']:
                        try:
                            # Convert string to number
                            price = float(strike_price)
                            strike_prices.append(price)
                        except ValueError as e:
                            logger.warning(f"Could not parse strike price {strike_price}: {e}")
                            continue
        
        result = {
            'expiry_dates': {
                'dates': expiry_dates
            },
            'strike_prices': {
                'prices': strike_prices
            }
        }
        
        logger.info(f"Successfully fetched available contracts for {symbol}: {len(expiry_dates)} expiries, {len(strike_prices)} strikes")
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching available contracts: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching available contracts: {str(e)}")

@router.get("/nse/square-off-price")
async def get_square_off_price(
    symbol: str,
    strike: str,
    expiry_date: str,
    option_type: str,
    db: Session = Depends(get_db)
):
    """Get current market price from NSE for square-off calculations"""
    try:
        logger.info(f"Fetching square-off price for {symbol} {strike} {option_type} expiry {expiry_date}")
        
        service = get_nse_direct_service()
        contract_info = service.get_contract_info(symbol, expiry_date, strike, option_type)
        
        if not contract_info:
            raise HTTPException(status_code=404, detail="Contract not found")
        
        # Extract price information
        price_data = {
            'last_price': contract_info.get('lastPrice'),
            'bid_price': contract_info.get('bidPrice'),
            'ask_price': contract_info.get('askPrice'),
            'expiry_date': expiry_date
        }
        
        logger.info(f"Successfully fetched square-off price for {symbol} {strike} {option_type}")
        return price_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching square-off price: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching square-off price: {str(e)}")

# Paper Trading Endpoints
@router.post("/paper-trading/execute-trade")
async def execute_trade(order: OrderCreate, db: Session = Depends(get_db)):
    """Execute a paper trade order"""
    try:
        # Get user
        user = db.query(User).filter(User.id == order.user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Calculate margin requirement
        if order.action == "SELL":
            margin_required = (order.strike_price * order.quantity) * 0.1
        else:
            margin_required = order.price * order.quantity
        
        # Convert expiry_date string to date
        expiry_date = datetime.strptime(order.expiry_date, "%d-%b-%Y").date()
        
        # Create order in database (no instrument needed)
        db_order = Order(
            order_id=f"ORD_{int(datetime.now().timestamp())}_{user.id}",
            user_id=user.id,
            action=order.action,
            order_type=order.order_type,
            price=order.price,
            quantity=order.quantity,
            status="EXECUTED",  # For paper trading, assume immediate execution
            executed_price=order.price,
            executed_quantity=order.quantity,
            executed_at=datetime.now(),
            margin_required=margin_required,
            symbol=order.symbol,
            strike_price=order.strike_price,
            expiry_date=expiry_date,
            option_type=order.option_type
        )
        
        db.add(db_order)
        db.commit()
        db.refresh(db_order)
        
        # Create enhanced paper trade
        db_trade = EnhancedPaperTrade(
            trade_id=f"TRD_{int(datetime.now().timestamp())}_{user.id}",
            user_id=user.id,
            order_id=db_order.id,
            symbol=order.symbol,
            option_type=order.option_type,
            strike_price=order.strike_price,
            expiry_date=expiry_date,
            trade_type=order.action,
            quantity=order.quantity,
            trade_price=order.price,
            trade_value=order.price * order.quantity,
            margin_required=margin_required,
            net_amount=order.price * order.quantity,
            trade_status='OPEN'
        )
        
        db.add(db_trade)
        db.commit()
        db.refresh(db_trade)
        
        # Update or create position
        await update_position_from_order(db, db_order, user.id)
        
        logger.info(f"Order created successfully: {db_order.order_id}")
        return {
            "id": db_order.id,
            "order_id": db_order.order_id,
            "user_id": db_order.user_id,
            "action": db_order.action,
            "order_type": db_order.order_type,
            "price": db_order.price,
            "quantity": db_order.quantity,
            "symbol": order.symbol,
            "option_type": order.option_type,
            "strike_price": order.strike_price,
            "expiry_date": order.expiry_date,
            "margin_required": db_order.margin_required,
            "status": db_order.status,
            "created_at": db_order.created_at
        }
        
    except Exception as e:
        logger.error(f"Error creating order: {e}")
        raise HTTPException(status_code=500, detail=f"Error creating order: {str(e)}")

async def update_position_from_order(db: Session, order: Order, user_id: int):
    """Update or create position based on order execution"""
    try:
        # Find existing position with same symbol, strike, expiry, and option type
        existing_position = db.query(EnhancedPosition).filter(
            and_(
                EnhancedPosition.user_id == user_id,
                EnhancedPosition.symbol == order.symbol,
                EnhancedPosition.option_type == order.option_type,
                EnhancedPosition.strike_price == order.strike_price,
                EnhancedPosition.expiry_date == order.expiry_date
            )
        ).first()
        
        if existing_position:
            # Update existing position
            if order.action == "BUY":
                # Add to long position
                new_quantity = existing_position.quantity + order.quantity
                new_avg_price = ((existing_position.quantity * existing_position.avg_price) + 
                               (order.quantity * order.executed_price)) / new_quantity
                existing_position.quantity = new_quantity
                existing_position.avg_price = new_avg_price
            else:
                # Reduce from long position or create short position
                new_quantity = existing_position.quantity - order.quantity
                if new_quantity == 0:
                    existing_position.status = "CLOSED"
                elif new_quantity < 0:
                    # Position flipped to short
                    existing_position.quantity = abs(new_quantity)
                    existing_position.avg_price = order.executed_price
                else:
                    existing_position.quantity = new_quantity
            
            existing_position.current_price = order.executed_price
            existing_position.updated_at = datetime.now()
            
        else:
            # Create new position
            new_position = EnhancedPosition(
                user_id=user_id,
                symbol=order.symbol,
                option_type=order.option_type,
                strike_price=order.strike_price,
                expiry_date=order.expiry_date,
                quantity=order.quantity if order.action == "BUY" else -order.quantity,
                avg_price=order.executed_price,
                current_price=order.executed_price,
                status="OPEN"
            )
            db.add(new_position)
        
        db.commit()
        logger.info(f"Position updated for user {user_id}")
        
    except Exception as e:
        logger.error(f"Error updating position: {e}")
        db.rollback()
        raise

@router.get("/paper-trading/positions/{user_id}")
async def get_user_positions(user_id: int, db: Session = Depends(get_db)):
    """Get all positions for a specific user"""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Get positions directly (no instrument join needed)
        positions = db.query(EnhancedPosition).filter(EnhancedPosition.user_id == user_id).all()
        
        result = []
        for position in positions:
            result.append({
                "id": position.id,
                "symbol": position.symbol,
                "option_type": position.option_type,
                "strike_price": position.strike_price,
                "expiry_date": position.expiry_date.strftime("%d-%b-%Y"),
                "quantity": position.quantity,
                "avg_price": position.avg_price,
                "current_price": position.current_price,
                "unrealized_pnl": position.unrealized_pnl,
                "realized_pnl": position.realized_pnl,
                "total_pnl": position.total_pnl,
                "status": position.status,
                "created_at": position.created_at
            })
        
        return result
        
    except Exception as e:
        logger.error(f"Error fetching positions: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching positions: {str(e)}")

@router.post("/paper-trading/close-position/{position_id}")
async def close_position(
    position_id: int,
    close_price: float = Query(..., description="Price at which to close the position"),
    db: Session = Depends(get_db)
):
    """Close a specific position"""
    try:
        position = db.query(EnhancedPosition).filter(EnhancedPosition.id == position_id).first()
        if not position:
            raise HTTPException(status_code=404, detail="Position not found")
        
        # Calculate P&L
        if position.quantity > 0:  # Long position
            pnl = (close_price - position.avg_price) * position.quantity
        else:  # Short position
            pnl = (position.avg_price - close_price) * abs(position.quantity)
        
        # Create closing trade
        closing_trade = EnhancedPaperTrade(
            trade_id=f"CLOSE_{int(datetime.now().timestamp())}_{position.user_id}",
            user_id=position.user_id,
            order_id=None,  # No order for closing
            symbol=position.symbol,
            option_type=position.option_type,
            strike_price=position.strike_price,
            expiry_date=position.expiry_date,
            trade_type="SELL" if position.quantity > 0 else "BUY",
            quantity=abs(position.quantity),
            trade_price=close_price,
            trade_value=close_price * abs(position.quantity),
            margin_required=0,  # No margin for closing
            net_amount=close_price * abs(position.quantity),
            trade_status='CLOSED'
        )
        
        db.add(closing_trade)
        
        # Update position
        position.status = "CLOSED"
        position.realized_pnl = pnl
        position.total_pnl = position.realized_pnl + position.unrealized_pnl
        position.updated_at = datetime.now()
        
        db.commit()
        
        return {
            "message": "Position closed successfully",
            "position_id": position_id,
            "realized_pnl": pnl,
            "closing_price": close_price
        }
        
    except Exception as e:
        logger.error(f"Error closing position: {e}")
        raise HTTPException(status_code=500, detail=f"Error closing position: {str(e)}")

@router.get("/paper-trading/orders/{user_id}")
async def get_user_orders(user_id: int, db: Session = Depends(get_db)):
    """Get all orders for a specific user"""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Get orders directly (no instrument join needed)
        orders = db.query(Order).filter(Order.user_id == user.id).all()
        
        result = []
        for order in orders:
            result.append({
                "id": order.id,
                "order_id": order.order_id,
                "user_id": order.user_id,
                "action": order.action,
                "order_type": order.order_type,
                "price": order.price,
                "quantity": order.quantity,
                "status": order.status,
                "symbol": order.symbol,
                "option_type": order.option_type,
                "strike_price": order.strike_price,
                "expiry_date": order.expiry_date.strftime("%d-%b-%Y") if order.expiry_date else None,
                "margin_required": order.margin_required,
                "created_at": order.created_at
            })
        
        return result
        
    except Exception as e:
        logger.error(f"Error fetching orders: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching orders: {str(e)}")

@router.get("/paper-trading/trades/{user_id}")
async def get_user_trades(user_id: int, db: Session = Depends(get_db)):
    """Get all trades for a specific user"""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Get trades directly (no instrument join needed)
        trades = db.query(EnhancedPaperTrade).filter(EnhancedPaperTrade.user_id == user.id).all()
        
        result = []
        for trade in trades:
            result.append({
                "id": trade.id,
                "trade_id": trade.trade_id,
                "user_id": trade.user_id,
                "symbol": trade.symbol,
                "option_type": trade.option_type,
                "strike_price": trade.strike_price,
                "expiry_date": trade.expiry_date.strftime("%d-%b-%Y") if trade.expiry_date else None,
                "trade_type": trade.trade_type,
                "quantity": trade.quantity,
                "trade_price": trade.trade_price,
                "trade_value": trade.trade_value,
                "margin_required": trade.margin_required,
                "net_amount": trade.net_amount,
                "trade_status": trade.trade_status,
                "trade_date": trade.trade_date
            })
        
        return result
        
    except Exception as e:
        logger.error(f"Error fetching trades: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching trades: {str(e)}")

# WebSocket endpoint for real-time updates
@router.websocket("/ws/{symbol}")
async def websocket_endpoint(websocket: WebSocket, symbol: str):
    await manager.connect(websocket, symbol)
    try:
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
