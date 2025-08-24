from fastapi import APIRouter, Depends, HTTPException, Query, Body, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from typing import List, Optional, Dict
from datetime import date, datetime
from pydantic import BaseModel
import logging

from ..database.connection import get_db
from ..services.enhanced_paper_trading_service import EnhancedPaperTradingService
from ..services.market_data_service import market_data_service

# Set up logging
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/enhanced-paper-trading", tags=["Enhanced Paper Trading"])

# Pydantic models for API requests/responses
class UserCreateRequest(BaseModel):
    username: str
    email: str
    initial_balance: float = 1000000.0

class OrderRequest(BaseModel):
    instrument_id: int
    action: str  # BUY or SELL
    order_type: str = "MARKET"  # MARKET, LIMIT, STOP
    price: float
    quantity: int

class OrderExecutionRequest(BaseModel):
    executed_price: float

class PositionCloseRequest(BaseModel):
    exit_price: float
    exit_reason: str = "MANUAL"

class PositionSquareOffRequest(BaseModel):
    """Request model for squaring off positions"""
    exit_price: float
    exit_reason: str = "SQUARE_OFF"

class MarketDataUpdate(BaseModel):
    symbol: str
    strike_price: float
    expiry_date: date
    option_type: str
    last_traded_price: Optional[float] = None
    bid_price: Optional[float] = None
    ask_price: Optional[float] = None
    volume: Optional[int] = None
    open_interest: Optional[int] = None
    delta: Optional[float] = None
    gamma: Optional[float] = None
    theta: Optional[float] = None
    vega: Optional[float] = None
    implied_volatility: Optional[float] = None
    historical_volatility: Optional[float] = None

class OptionsChainTradeRequest(BaseModel):
    """Request model for trades from Options Chain UI"""
    user_id: int = 1  # Default to user 1
    symbol: str
    strike_price: float
    expiry_date: date
    option_type: str  # CE or PE
    action: str  # BUY or SELL
    quantity: int
    price: float

# User Management Endpoints
@router.post("/users", response_model=Dict)
async def create_user(
    request: UserCreateRequest,
    db: Session = Depends(get_db)
):
    """Create a new user with initial balance"""
    try:
        service = EnhancedPaperTradingService(db)
        return service.create_user(
            username=request.username,
            email=request.email,
            initial_balance=request.initial_balance
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/users/{user_id}/balance", response_model=Dict)
async def get_user_balance(
    user_id: int,
    db: Session = Depends(get_db)
):
    """Get user's current balance and margin utilization"""
    try:
        service = EnhancedPaperTradingService(db)
        return service.get_user_balance(user_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/users", response_model=List[Dict])
async def get_all_users(db: Session = Depends(get_db)):
    """Get all users from the database"""
    try:
        service = EnhancedPaperTradingService(db)
        return service.get_all_users()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Market Data Management Endpoints
@router.post("/instruments/update", response_model=Dict)
async def update_instrument_data(
    request: MarketDataUpdate,
    db: Session = Depends(get_db)
):
    """Update or create instrument with live market data - DEPRECATED"""
    raise HTTPException(status_code=410, detail="Instrument data updates are no longer supported. The system now uses direct NSE integration.")

# Options Chain Integration Endpoint
@router.post("/options-chain-trade", response_model=Dict)
async def create_trade_from_options_chain(
    request: OptionsChainTradeRequest,
    db: Session = Depends(get_db)
):
    """Create a trade from Options Chain UI and integrate with enhanced system"""
    try:
        service = EnhancedPaperTradingService(db)
        return service.create_trade_from_options_chain(request.dict())
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Order Management Endpoints (Auto-Execution)
@router.post("/orders", response_model=Dict)
async def place_order(
    user_id: int = Query(..., description="User ID"),
    symbol: str = Query(..., description="Symbol (e.g., NIFTY)"),
    strike_price: float = Query(..., description="Strike price"),
    expiry_date: date = Query(..., description="Expiry date"),
    option_type: str = Query(..., description="Option type (CE/PE)"),
    action: str = Query(..., description="Action (BUY/SELL)"),
    order_type: str = Query("MARKET", description="Order type"),
    price: float = Query(..., description="Price"),
    quantity: int = Query(..., description="Quantity"),
    db: Session = Depends(get_db)
):
    """Place and automatically execute a new order with risk checks"""
    try:
        logger.info(f"Placing order for user {user_id}: {action} {quantity} {symbol} {option_type} {strike_price} @ {price}")
        
        service = EnhancedPaperTradingService(db)
        
        # 1. Place the order (creates PENDING order)
        order_result = service.place_order(
            user_id=user_id,
            symbol=symbol,
            strike_price=strike_price,
            expiry_date=expiry_date,
            option_type=option_type,
            action=action,
            order_type=order_type,
            price=price,
            quantity=quantity
        )
        
        logger.info(f"Order placed successfully: {order_result.get('order_id')}")
        
        # 2. Automatically execute the order using the order price
        if order_result and "order_id" in order_result:
            logger.info(f"Executing order {order_result['order_id']} at price {price}")
            
            executed_result = service.execute_order(
                order_id=order_result["order_id"],
                executed_price=price
            )
            
            logger.info(f"Order executed successfully, position created")
            
            # Return the executed order result with position details
            return {
                **executed_result,
                "order_placed": True,
                "order_executed": True,
                "position_created": True,
                "message": "Order placed and executed successfully"
            }
        
        logger.warning("Order placed but execution failed - no order_id returned")
        return order_result
        
    except Exception as e:
        logger.error(f"Error in place_order: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/orders/{order_id}/execute", response_model=Dict)
async def execute_order(
    order_id: str,
    request: OrderExecutionRequest = Body(...),
    db: Session = Depends(get_db)
):
    """Execute a pending order and create trade/position"""
    try:
        service = EnhancedPaperTradingService(db)
        return service.execute_order(order_id, request.executed_price)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Position Management Endpoints
@router.get("/positions/{user_id}", response_model=List[Dict])
async def get_positions(
    user_id: int,
    db: Session = Depends(get_db)
):
    """Get user's current positions with real-time P&L"""
    try:
        service = EnhancedPaperTradingService(db)
        return service.get_positions(user_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/positions/{position_id}/close", response_model=Dict)
async def close_position(
    position_id: int,
    request: PositionCloseRequest = Body(...),
    db: Session = Depends(get_db)
):
    """Close a position and calculate realized P&L"""
    try:
        service = EnhancedPaperTradingService(db)
        return service.close_position(
            position_id=position_id,
            exit_price=request.exit_price,
            exit_reason=request.exit_reason
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/positions/{position_id}/theoretical-pnl")
async def get_theoretical_pnl(
    position_id: int,
    current_spot_price: float = Query(..., description="Current spot price for P&L calculation"),
    db: Session = Depends(get_db)
):
    """Calculate theoretical P&L for an open position"""
    try:
        service = EnhancedPaperTradingService(db)
        
        # First get the position
        position = service.get_position_by_id(position_id)
        if not position:
            raise HTTPException(status_code=404, detail="Position not found")
        
        # Calculate theoretical P&L
        return service.calculate_theoretical_pnl(position, current_spot_price)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/positions/{position_id}/square-off", response_model=Dict)
async def square_off_position(
    position_id: int,
    request: PositionSquareOffRequest = Body(...),
    db: Session = Depends(get_db)
):
    """Square off a position with comprehensive P&L calculation"""
    try:
        service = EnhancedPaperTradingService(db)
        return service.square_off_position(
            position_id=position_id,
            exit_price=request.exit_price,
            exit_reason=request.exit_reason
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Trade History Endpoints
@router.get("/trade-history/{user_id}", response_model=List[Dict])
async def get_trade_history(
    user_id: int,
    strategy: Optional[str] = Query(None, description="Filter by strategy"),
    start_date: Optional[date] = Query(None, description="Start date for filtering"),
    end_date: Optional[date] = Query(None, description="End date for filtering"),
    db: Session = Depends(get_db)
):
    """Get comprehensive trade history with filtering"""
    try:
        service = EnhancedPaperTradingService(db)
        return service.get_trade_history(
            user_id=user_id,
            strategy=strategy,
            start_date=start_date,
            end_date=end_date
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Daily P&L Endpoints
@router.get("/daily-pnl/{user_id}", response_model=List[Dict])
async def get_daily_pnl(
    user_id: int,
    start_date: Optional[date] = Query(None, description="Start date for filtering"),
    end_date: Optional[date] = Query(None, description="End date for filtering"),
    db: Session = Depends(get_db)
):
    """Get daily P&L data for risk management"""
    try:
        service = EnhancedPaperTradingService(db)
        return service.get_daily_pnl(
            user_id=user_id,
            start_date=start_date,
            end_date=end_date
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Strategy Performance Endpoints
@router.get("/strategy-performance/{user_id}", response_model=List[Dict])
async def get_strategy_performance(
    user_id: int,
    db: Session = Depends(get_db)
):
    """Get strategy performance comparison"""
    try:
        service = EnhancedPaperTradingService(db)
        return service.get_strategy_performance(user_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Risk Management Endpoints
@router.get("/risk-metrics/{user_id}", response_model=Dict)
async def get_risk_metrics(
    user_id: int,
    db: Session = Depends(get_db)
):
    """Get comprehensive risk metrics for the user"""
    try:
        service = EnhancedPaperTradingService(db)
        return service.get_risk_metrics(user_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Portfolio Analytics Endpoints
@router.get("/portfolio-summary/{user_id}", response_model=Dict)
async def get_portfolio_summary(
    user_id: int,
    db: Session = Depends(get_db)
):
    """Get comprehensive portfolio summary"""
    try:
        service = EnhancedPaperTradingService(db)
        
        # Get all the data
        balance = service.get_user_balance(user_id)
        positions = service.get_positions(user_id)
        risk_metrics = service.get_risk_metrics(user_id)
        daily_pnl = service.get_daily_pnl(user_id)  # Get all daily P&L data
        strategy_performance = service.get_strategy_performance(user_id)
        
        # Calculate portfolio metrics
        total_positions_value = sum(
            abs(pos['quantity'] * (pos['current_price'] or pos['avg_price'])) 
            for pos in positions
        )
        
        # Calculate P&L trends
        if daily_pnl:
            recent_pnl = daily_pnl[-7:]  # Last 7 days
            pnl_trend = sum(day['daily_pnl'] for day in recent_pnl)
            avg_daily_pnl = sum(day['daily_pnl'] for day in recent_pnl) / len(recent_pnl)
        else:
            pnl_trend = 0
            avg_daily_pnl = 0
        
        return {
            'user_info': balance,
            'portfolio_summary': {
                'total_positions': len(positions),
                'total_positions_value': total_positions_value,
                'total_margin_used': balance['margin_used'],
                'available_margin': balance['available_margin'],
                'portfolio_concentration': risk_metrics['portfolio_concentration'],
                'risk_level': risk_metrics['risk_level']
            },
            'pnl_summary': {
                'total_unrealized_pnl': sum(pos['unrealized_pnl'] for pos in positions),
                'total_realized_pnl': sum(pos['realized_pnl'] for pos in positions),
                'pnl_trend_7_days': pnl_trend,
                'avg_daily_pnl': avg_daily_pnl
            },
            'risk_summary': {
                'total_exposure': risk_metrics['total_exposure'],
                'max_loss_potential': risk_metrics['max_loss_potential'],
                'portfolio_concentration': risk_metrics['portfolio_concentration']
            },
            'strategy_summary': {
                'total_strategies': len(strategy_performance),
                'best_strategy': max(strategy_performance, key=lambda x: x['total_pnl']) if strategy_performance else None,
                'worst_strategy': min(strategy_performance, key=lambda x: x['total_pnl']) if strategy_performance else None
            }
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Market Data Endpoints
# Note: Instruments endpoint removed as instruments table has been removed
# The system now uses direct NSE integration for all market data

# Advanced Analytics Endpoints
@router.get("/analytics/{user_id}/payoff-chart")
async def get_payoff_chart(
    user_id: int,
    position_id: Optional[int] = Query(None, description="Specific position ID"),
    db: Session = Depends(get_db)
):
    """Get payoff chart data for positions"""
    try:
        service = EnhancedPaperTradingService(db)
        
        if position_id:
            # Get specific position
            positions = [p for p in service.get_positions(user_id) if p['id'] == position_id]
        else:
            # Get all positions
            positions = service.get_positions(user_id)
        
        payoff_data = []
        for position in positions:
            # Generate payoff chart data points
            current_spot = position.get('current_price') or position['avg_price']
            strike = position['strike_price']
            premium = position['avg_price']
            quantity = abs(position['quantity'])
            option_type = position['option_type']
            
            # Generate spot price range for chart
            spot_range = []
            if option_type == 'CE':
                # For call options, range from strike-200 to strike+200
                spot_range = range(int(strike - 200), int(strike + 200), 10)
            else:
                # For put options, range from strike-200 to strike+200
                spot_range = range(int(strike - 200), int(strike + 200), 10)
            
            for spot in spot_range:
                if option_type == 'CE':
                    # Call option payoff
                    intrinsic_value = max(0, spot - strike)
                    payoff = (intrinsic_value - premium) * quantity
                else:
                    # Put option payoff
                    intrinsic_value = max(0, strike - spot)
                    payoff = (intrinsic_value - premium) * quantity
                
                payoff_data.append({
                    'position_id': position['id'],
                    'symbol': position['symbol'],
                    'option_type': position['option_type'],
                    'strike_price': strike,
                    'spot_price': spot,
                    'intrinsic_value': intrinsic_value,
                    'payoff': payoff,
                    'break_even': strike + premium if option_type == 'CE' else strike - premium
                })
        
        return payoff_data
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/analytics/{user_id}/correlation-matrix")
async def get_correlation_matrix(
    user_id: int,
    db: Session = Depends(get_db)
):
    """Get correlation matrix for different strategies"""
    try:
        service = EnhancedPaperTradingService(db)
        
        # Get trade history for different strategies
        trade_history = service.get_trade_history(user_id)
        
        # Group trades by strategy and date
        strategy_daily_pnl = {}
        for trade in trade_history:
            if trade['strategy'] and trade['net_pnl']:
                strategy = trade['strategy']
                trade_date = trade['entry_time'][:10]  # Get date part
                
                if strategy not in strategy_daily_pnl:
                    strategy_daily_pnl[strategy] = {}
                
                if trade_date not in strategy_daily_pnl[strategy]:
                    strategy_daily_pnl[strategy][trade_date] = 0
                
                strategy_daily_pnl[strategy][trade_date] += trade['net_pnl']
        
        # Calculate correlation matrix
        strategies = list(strategy_daily_pnl.keys())
        correlation_matrix = {}
        
        for i, strategy1 in enumerate(strategies):
            correlation_matrix[strategy1] = {}
            for j, strategy2 in enumerate(strategies):
                if i == j:
                    correlation_matrix[strategy1][strategy2] = 1.0
                else:
                    # Calculate correlation between two strategies
                    dates1 = set(strategy_daily_pnl[strategy1].keys())
                    dates2 = set(strategy_daily_pnl[strategy2].keys())
                    common_dates = dates1.intersection(dates2)
                    
                    if len(common_dates) > 1:
                        pnl1 = [strategy_daily_pnl[strategy1][date] for date in common_dates]
                        pnl2 = [strategy_daily_pnl[strategy2][date] for date in common_dates]
                        
                        # Calculate correlation coefficient
                        correlation = calculate_correlation(pnl1, pnl2)
                        correlation_matrix[strategy1][strategy2] = correlation
                    else:
                        correlation_matrix[strategy1][strategy2] = 0.0
        
        return {
            'strategies': strategies,
            'correlation_matrix': correlation_matrix,
            'analysis': {
                'highly_correlated': get_highly_correlated_strategies(correlation_matrix, threshold=0.7),
                'negatively_correlated': get_highly_correlated_strategies(correlation_matrix, threshold=-0.3),
                'diversification_score': calculate_diversification_score(correlation_matrix)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/analytics/{user_id}", response_model=Dict)
async def get_analytics_data(
    user_id: int,
    date_range: str = Query("30d", description="Date range: 7d, 30d, 90d, 1y, all"),
    db: Session = Depends(get_db)
):
    """Get comprehensive analytics data for a user"""
    try:
        service = EnhancedPaperTradingService(db)
        return service.get_analytics_data(user_id, date_range)
    except Exception as e:
        logger.error(f"Error getting analytics data: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Helper functions for analytics
def calculate_correlation(x, y):
    """Calculate correlation coefficient between two lists"""
    if len(x) != len(y) or len(x) < 2:
        return 0.0
    
    n = len(x)
    sum_x = sum(x)
    sum_y = sum(y)
    sum_xy = sum(x[i] * y[i] for i in range(n))
    sum_x2 = sum(x[i] ** 2 for i in range(n))
    sum_y2 = sum(y[i] ** 2 for i in range(n))
    
    numerator = n * sum_xy - sum_x * sum_y
    denominator = ((n * sum_x2 - sum_x ** 2) * (n * sum_y2 - sum_y ** 2)) ** 0.5
    
    if denominator == 0:
        return 0.0
    
    return numerator / denominator

def get_highly_correlated_strategies(correlation_matrix, threshold):
    """Get strategies with correlation above/below threshold"""
    highly_correlated = []
    
    for strategy1 in correlation_matrix:
        for strategy2 in correlation_matrix[strategy1]:
            if strategy1 != strategy2:
                correlation = correlation_matrix[strategy1][strategy2]
                if abs(correlation) >= abs(threshold):
                    highly_correlated.append({
                        'strategy1': strategy1,
                        'strategy2': strategy2,
                        'correlation': correlation
                    })
    
    return highly_correlated

def calculate_diversification_score(correlation_matrix):
    """Calculate portfolio diversification score"""
    if not correlation_matrix:
        return 0.0
    
    strategies = list(correlation_matrix.keys())
    if len(strategies) < 2:
        return 1.0  # Perfect diversification for single strategy
    
    total_correlation = 0
    count = 0
    
    for i, strategy1 in enumerate(strategies):
        for j, strategy2 in enumerate(strategies):
            if i < j:  # Avoid double counting
                correlation = correlation_matrix[strategy1][strategy2]
                total_correlation += abs(correlation)
                count += 1
    
    if count == 0:
        return 1.0
    
    avg_correlation = total_correlation / count
    diversification_score = 1.0 - avg_correlation
    
    return max(0.0, min(1.0, diversification_score))

# WebSocket endpoints for real-time updates
@router.websocket("/ws/market-data/{symbol}")
async def websocket_market_data(websocket: WebSocket, symbol: str):
    """WebSocket endpoint for real-time market data"""
    await market_data_service.connect(websocket, symbol)
    try:
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        market_data_service.disconnect(websocket, symbol)

@router.websocket("/ws/portfolio/{user_id}")
async def websocket_portfolio(websocket: WebSocket, user_id: int):
    """WebSocket endpoint for real-time portfolio updates"""
    await market_data_service.connect(websocket, f"portfolio_{user_id}")
    try:
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        market_data_service.disconnect(websocket, f"portfolio_{user_id}")

@router.websocket("/ws/alerts/{user_id}")
async def websocket_alerts(websocket: WebSocket, user_id: int):
    """WebSocket endpoint for real-time risk alerts"""
    await market_data_service.connect(websocket, f"alerts_{user_id}")
    try:
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        market_data_service.disconnect(websocket, f"alerts_{user_id}")
