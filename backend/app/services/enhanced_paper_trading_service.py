import uuid
import logging
from datetime import datetime, date, timedelta, timezone
from typing import Dict, List, Optional, Tuple
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import and_, func, desc, asc
from sqlalchemy.sql import text

from ..models.enhanced_models import (
    User, Order, EnhancedPosition, EnhancedPaperTrade,
    TradeHistory, DailyPnL, StrategyPerformance
)

logger = logging.getLogger(__name__)

class EnhancedPaperTradingService:
    """Enhanced paper trading service with comprehensive functionality"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_user(self, username: str, email: str, initial_balance: float = 1000000.0) -> Dict:
        """Create a new user with initial balance"""
        try:
            user = User(
                username=username,
                email=email,
                balance=initial_balance,
                margin_used=0.0,
                max_position_size=100000.0,
                daily_loss_limit=50000.0
            )
            self.db.add(user)
            self.db.commit()
            self.db.refresh(user)
            
            return {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'balance': float(user.balance),
                'margin_used': float(user.margin_used),
                'max_position_size': float(user.max_position_size),
                'daily_loss_limit': float(user.daily_loss_limit)
            }
        except Exception as e:
            logger.error(f"Error creating user: {e}")
            self.db.rollback()
            raise
    
    def get_user_balance(self, user_id: int) -> Dict:
        """Get user's current balance and margin utilization"""
        try:
            user = self.db.query(User).filter(User.id == user_id).first()
            if not user:
                raise ValueError("User not found")
            
            return {
                'balance': float(user.balance),
                'margin_used': float(user.margin_used),
                'available_margin': float(user.balance - user.margin_used),
                'max_position_size': float(user.max_position_size),
                'daily_loss_limit': float(user.daily_loss_limit)
            }
        except Exception as e:
            logger.error(f"Error getting user balance: {e}")
            raise
    
    def get_all_users(self) -> List[Dict]:
        """Get all users from the database"""
        try:
            users = self.db.query(User).all()
            return [
                {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'balance': float(user.balance),
                    'margin_used': float(user.margin_used),
                    'max_position_size': float(user.max_position_size),
                    'daily_loss_limit': float(user.daily_loss_limit),
                    'created_at': user.created_at.isoformat() if user.created_at else None
                }
                for user in users
            ]
        except Exception as e:
            logger.error(f"Error getting all users: {e}")
            raise
    
    def update_instrument_data(self, symbol: str, strike_price: float, expiry_date: date, 
                              option_type: str, market_data: Dict) -> Dict:
        """Update or create instrument with live market data"""
        try:
            # This function is no longer needed as instruments are removed.
            # Keeping it for now, but it will always return an error.
            raise NotImplementedError("Instrument data update is no longer supported.")
        except Exception as e:
            logger.error(f"Error updating instrument data: {e}")
            self.db.rollback()
            raise
    
    def place_order(self, user_id: int, symbol: str, strike_price: float, expiry_date: date, option_type: str, action: str, 
                   order_type: str, price: float, quantity: int) -> Dict:
        """Place a new order with risk checks"""
        try:
            # Get user
            user = self.db.query(User).filter(User.id == user_id).first()
            
            if not user:
                raise ValueError("User not found")
            
            # Calculate margin requirement (simplified for now)
            margin_required = price * quantity * 0.1  # 10% margin requirement
            
            # Risk checks
            balance_check = user.balance >= price * quantity
            margin_check = (user.balance - user.margin_used) >= margin_required
            
            if not balance_check:
                raise ValueError("Insufficient balance for this trade")
            
            if not margin_check:
                raise ValueError("Insufficient margin for this trade")
            
            # Create order
            order = Order(
                order_id=str(uuid.uuid4()),
                user_id=user_id,
                action=action,
                order_type=order_type,
                price=price,
                quantity=quantity,
                status="PENDING",
                symbol=symbol,
                strike_price=strike_price,
                expiry_date=expiry_date,
                option_type=option_type,
                margin_required=margin_required,
                balance_check=balance_check,
                margin_check=margin_check
            )
            
            self.db.add(order)
            self.db.commit()
            self.db.refresh(order)
            
            return {
                'id': order.id,
                'order_id': order.order_id,
                'user_id': order.user_id,
                'symbol': order.symbol,
                'strike_price': order.strike_price,
                'expiry_date': order.expiry_date.isoformat(),
                'option_type': order.option_type,
                'action': order.action,
                'order_type': order.order_type,
                'price': float(order.price),
                'quantity': order.quantity,
                'status': order.status,
                'margin_required': float(order.margin_required),
                'balance_check': order.balance_check,
                'margin_check': order.margin_check
            }
        except Exception as e:
            logger.error(f"Error placing order: {e}")
            self.db.rollback()
            raise
    
    def execute_order(self, order_id: str, executed_price: float) -> Dict:
        """Execute a pending order and create trade/position"""
        try:
            order = self.db.query(Order).filter(Order.order_id == order_id).first()
            if not order:
                raise ValueError("Order not found")
            
            if order.status != "PENDING":
                raise ValueError("Order cannot be executed")
            
            # Update order status
            order.status = "EXECUTED"
            order.executed_price = executed_price
            order.executed_quantity = order.quantity
            order.executed_at = datetime.now(timezone.utc)
            
            # Create trade
            trade = self._create_trade_from_order(order, executed_price)
            
            # Update position
            position = self._update_position_from_trade(trade)
            
            # Update user balance and margin
            self._update_user_balance_and_margin(order.user_id, trade)
            
            self.db.commit()
            
            return {
                'order_id': order.order_id,
                'trade_id': trade.trade_id,
                'position_id': position.id if position else None,
                'executed_price': float(executed_price),
                'status': 'EXECUTED'
            }
        except Exception as e:
            logger.error(f"Error executing order: {e}")
            self.db.rollback()
            raise
    
    def get_positions(self, user_id: int) -> List[Dict]:
        """Get user's current positions with real-time P&L"""
        try:
            positions = self.db.query(EnhancedPosition).filter(
                and_(
                    EnhancedPosition.user_id == user_id,
                    EnhancedPosition.status == "OPEN"
                )
            ).all()
            
            result = []
            for position in positions:
                # Get current market data
                # instrument = self.db.query(Instrument).filter( # Removed Instrument import
                #     Instrument.id == position.instrument_id
                # ).first()
                
                # current_price = instrument.last_traded_price if instrument else position.current_price # Removed Instrument import
                
                # Update position with current price
                # if current_price and current_price != position.current_price: # Removed Instrument import
                #     position.current_price = current_price # Removed Instrument import
                #     # Trigger will update P&L automatically # Removed Instrument import
                
                result.append({
                    'id': position.id,
                    'symbol': position.symbol,
                    'option_type': position.option_type,
                    'strike_price': float(position.strike_price),
                    'expiry_date': position.expiry_date.isoformat(),
                    'quantity': position.quantity,
                    'avg_price': float(position.avg_price),
                    'current_price': float(position.current_price) if position.current_price else None,
                    'unrealized_pnl': float(position.unrealized_pnl),
                    'realized_pnl': float(position.realized_pnl),
                    'total_pnl': float(position.total_pnl),
                    'margin_used': float(position.margin_used),
                    'status': position.status,
                    # 'implied_volatility': float(instrument.implied_volatility) if instrument and instrument.implied_volatility else None, # Removed Instrument import
                    # 'delta': float(instrument.delta) if instrument and instrument.delta else None, # Removed Instrument import
                    # 'gamma': float(instrument.gamma) if instrument and instrument.gamma else None, # Removed Instrument import
                    # 'theta': float(instrument.theta) if instrument and instrument.theta else None, # Removed Instrument import
                    # 'vega': float(instrument.vega) if instrument and instrument.vega else None # Removed Instrument import
                })
            
            self.db.commit()  # Commit P&L updates
            return result
        except Exception as e:
            logger.error(f"Error getting positions: {e}")
            raise
    
    def close_position(self, position_id: int, exit_price: float, exit_reason: str = "MANUAL") -> Dict:
        """Close a position and calculate realized P&L"""
        try:
            position = self.db.query(EnhancedPosition).filter(
                and_(
                    EnhancedPosition.id == position_id,
                    EnhancedPosition.status == "OPEN"
                )
            ).first()
            
            if not position:
                raise ValueError("Position not found or already closed")
            
            # Calculate realized P&L
            if position.quantity > 0:  # Long position
                realized_pnl = (exit_price - position.avg_price) * position.quantity
            else:  # Short position
                realized_pnl = (position.avg_price - exit_price) * abs(position.quantity)
            
            # Update position
            position.status = "CLOSED"
            position.realized_pnl = realized_pnl
            position.total_pnl = realized_pnl
            position.updated_at = datetime.now(timezone.utc)
            
            # Create exit trade record
            exit_trade = self._create_exit_trade(position, exit_price, exit_reason)
            
            # Update trade history
            self._update_trade_history(position, exit_trade)
            
            # Update user balance and margin
            self._update_user_balance_on_exit(position.user_id, position, exit_trade)
            
            # Update daily P&L
            self._update_daily_pnl(position.user_id)
            
            self.db.commit()
            
            return {
                'position_id': position.id,
                'realized_pnl': float(realized_pnl),
                'exit_price': float(exit_price),
                'exit_reason': exit_reason,
                'status': 'CLOSED'
            }
        except Exception as e:
            logger.error(f"Error closing position: {e}")
            self.db.rollback()
            raise

    def square_off_position(self, position_id: int, exit_price: float, exit_reason: str = "SQUARE_OFF") -> Dict:
        """Square off a position with comprehensive P&L calculation and trade recording"""
        try:
            position = self.db.query(EnhancedPosition).filter(
                and_(
                    EnhancedPosition.id == position_id,
                    EnhancedPosition.status == "OPEN"
                )
            ).first()
            
            if not position:
                raise ValueError("Position not found or already closed")
            
            logger.info(f"Squaring off position {position_id}: {position.symbol} {position.strike_price} {position.option_type}")
            
            # Calculate comprehensive P&L
            trade_details = self._calculate_square_off_pnl(position, exit_price)
            
            # Update position status
            position.status = "CLOSED"
            position.realized_pnl = trade_details['realized_pnl']
            position.total_pnl = trade_details['realized_pnl']
            position.updated_at = datetime.now(timezone.utc)
            
            # Create comprehensive exit trade record
            exit_trade = self._create_square_off_trade(position, exit_price, trade_details)
            
            # Update trade history with complete trade cycle
            self._update_trade_history_with_square_off(position, exit_trade, trade_details)
            
            # Update user balance and margin
            self._update_user_balance_after_square_off(position.user_id, position, exit_trade, trade_details)
            
            # Update daily P&L
            self._update_daily_pnl(position.user_id)
            
            # Update strategy performance
            strategy_name = f"{'LONG' if position.quantity > 0 else 'SHORT'}_{position.option_type}"
            self._update_strategy_performance(position.user_id, strategy_name)
            
            self.db.commit()
            
            logger.info(f"Position {position_id} squared off successfully. P&L: ₹{trade_details['realized_pnl']:.2f}")
            
            return {
                'position_id': position.id,
                'exit_price': float(exit_price),
                'realized_pnl': float(trade_details['realized_pnl']),
                'exit_reason': exit_reason,
                'trade_details': trade_details,
                'status': 'SQUARED_OFF'
            }
            
        except Exception as e:
            logger.error(f"Error squaring off position: {e}")
            self.db.rollback()
            raise
    
    def get_trade_history(self, user_id: int, strategy: Optional[str] = None, 
                         start_date: Optional[date] = None, end_date: Optional[date] = None) -> List[Dict]:
        """Get comprehensive trade history with filtering"""
        try:
            query = self.db.query(TradeHistory).filter(TradeHistory.user_id == user_id)
            
            if strategy:
                query = query.filter(TradeHistory.strategy == strategy)
            
            if start_date:
                query = query.filter(TradeHistory.entry_time >= start_date)
            
            if end_date:
                query = query.filter(TradeHistory.entry_time <= end_date)
            
            trades = query.order_by(desc(TradeHistory.entry_time)).all()
            
            result = []
            for trade in trades:
                result.append({
                    'id': trade.id,
                    'symbol': trade.symbol,
                    'option_type': trade.option_type,
                    'strike_price': float(trade.strike_price),
                    'expiry_date': trade.expiry_date.isoformat(),
                    'trade_type': trade.trade_type,
                    'quantity': trade.quantity,
                    'entry_price': float(trade.entry_price),
                    'exit_price': float(trade.exit_price) if trade.exit_price else None,
                    'entry_value': float(trade.entry_value),
                    'exit_value': float(trade.exit_value) if trade.exit_value else None,
                    'gross_pnl': float(trade.gross_pnl) if trade.gross_pnl else None,
                    'net_pnl': float(trade.net_pnl) if trade.net_pnl else None,
                    'total_charges': float(trade.total_charges) if trade.total_charges else None,
                    'entry_time': trade.entry_time.isoformat(),
                    'exit_time': trade.exit_time.isoformat() if trade.exit_time else None,
                    'duration_days': trade.duration_days,
                    'strategy': trade.strategy,
                    'exit_reason': trade.exit_reason,
                    'max_profit': float(trade.max_profit) if trade.max_profit else None,
                    'max_loss': float(trade.max_loss) if trade.max_loss else None,
                    'break_even_price': float(trade.break_even_price) if trade.break_even_price else None
                })
            
            return result
        except Exception as e:
            logger.error(f"Error getting trade history: {e}")
            raise
    
    def get_daily_pnl(self, user_id: int, start_date: Optional[date] = None, 
                      end_date: Optional[date] = None) -> List[Dict]:
        """Get daily P&L data for risk management"""
        try:
            query = self.db.query(DailyPnL).filter(DailyPnL.user_id == user_id)
            
            if start_date:
                query = query.filter(DailyPnL.date >= start_date)
            
            if end_date:
                query = query.filter(DailyPnL.date <= end_date)
            
            daily_pnl_data = query.order_by(asc(DailyPnL.date)).all()
            
            result = []
            for pnl in daily_pnl_data:
                result.append({
                    'date': pnl.date.isoformat(),
                    'opening_balance': float(pnl.opening_balance),
                    'closing_balance': float(pnl.closing_balance),
                    'daily_pnl': float(pnl.daily_pnl),
                    'cumulative_pnl': float(pnl.cumulative_pnl),
                    'total_trades': pnl.total_trades,
                    'winning_trades': pnl.winning_trades,
                    'losing_trades': pnl.losing_trades,
                    'win_rate': float(pnl.win_rate),
                    'max_drawdown': float(pnl.max_drawdown),
                    'sharpe_ratio': float(pnl.sharpe_ratio),
                    'max_loss': float(pnl.max_loss)
                })
            
            return result
        except Exception as e:
            logger.error(f"Error getting daily P&L: {e}")
            raise
    
    def get_strategy_performance(self, user_id: int) -> List[Dict]:
        """Get strategy performance comparison"""
        try:
            strategies = self.db.query(StrategyPerformance).filter(
                StrategyPerformance.user_id == user_id
            ).all()
            
            result = []
            for strategy in strategies:
                result.append({
                    'strategy_name': strategy.strategy_name,
                    'total_trades': strategy.total_trades,
                    'winning_trades': strategy.winning_trades,
                    'losing_trades': strategy.losing_trades,
                    'win_rate': float(strategy.win_rate),
                    'total_pnl': float(strategy.total_pnl),
                    'avg_profit': float(strategy.avg_profit),
                    'avg_loss': float(strategy.avg_loss),
                    'profit_factor': float(strategy.profit_factor),
                    'max_drawdown': float(strategy.max_drawdown),
                    'sharpe_ratio': float(strategy.sharpe_ratio),
                    'max_consecutive_losses': strategy.max_consecutive_losses,
                    'start_date': strategy.start_date.isoformat(),
                    'end_date': strategy.end_date.isoformat() if strategy.end_date else None
                })
            
            return result
        except Exception as e:
            logger.error(f"Error getting strategy performance: {e}")
            raise
    
    def get_risk_metrics(self, user_id: int) -> Dict:
        """Get comprehensive risk metrics for the user"""
        try:
            # Get current positions
            positions = self.db.query(EnhancedPosition).filter(
                and_(
                    EnhancedPosition.user_id == user_id,
                    EnhancedPosition.status == "OPEN"
                )
            ).all()
            
            # Calculate risk metrics
            total_exposure = sum(abs(pos.quantity * pos.current_price) for pos in positions if pos.current_price)
            max_loss_potential = sum(abs(pos.quantity * pos.strike_price) for pos in positions)
            total_margin_used = sum(pos.margin_used for pos in positions)
            
            # Get user balance
            user = self.db.query(User).filter(User.id == user_id).first()
            balance = float(user.balance) if user else 0
            
            # Calculate portfolio concentration
            portfolio_concentration = (total_exposure / balance * 100) if balance > 0 else 0
            
            # Determine risk level
            if portfolio_concentration > 80 or total_margin_used > balance * 0.7:
                risk_level = "HIGH"
            elif portfolio_concentration > 50 or total_margin_used > balance * 0.4:
                risk_level = "MEDIUM"
            else:
                risk_level = "LOW"
            
            return {
                'total_positions': len(positions),
                'total_exposure': total_exposure,
                'max_loss_potential': max_loss_potential,
                'total_margin_used': total_margin_used,
                'available_margin': balance - total_margin_used,
                'portfolio_concentration': portfolio_concentration,
                'risk_level': risk_level,
                'balance': balance
            }
        except Exception as e:
            logger.error(f"Error getting risk metrics: {e}")
            raise
    
    def _calculate_margin_requirement(self, action: str, price: float, quantity: int, 
                                    strike_price: float, option_type: str) -> float:
        """Calculate margin requirement for the trade"""
        try:
            if action == "BUY":
                # For buying options, margin = price * quantity
                return price * quantity
            else:  # SELL
                # For selling options, use SPAN-like margin calculation
                # Simplified: 10% of (strike price * quantity) + premium received
                span_margin = strike_price * quantity * 0.1
                premium_margin = price * quantity
                return span_margin + premium_margin
        except Exception as e:
            logger.error(f"Error calculating margin requirement: {e}")
            raise
    
    def _create_trade_from_order(self, order: Order, executed_price: float) -> EnhancedPaperTrade:
        """Create a trade record from an executed order"""
        try:
            # instrument = self.db.query(Instrument).filter(Instrument.id == order.instrument_id).first() # Removed Instrument import
            
            # Calculate charges
            brokerage_charges = 20.0  # Fixed brokerage
            stt_charges = executed_price * order.quantity * 0.0005  # 0.05%
            exchange_charges = executed_price * order.quantity * 0.00053  # 0.053%
            gst_charges = (brokerage_charges + exchange_charges) * 0.18  # 18% GST
            sebi_charges = 10.0  # Fixed SEBI charges
            
            total_charges = brokerage_charges + stt_charges + exchange_charges + gst_charges + sebi_charges
            trade_value = executed_price * order.quantity
            net_amount = trade_value + total_charges if order.action == "BUY" else trade_value - total_charges
            
            # Calculate margin required (simplified calculation)
            margin_required = trade_value * 0.1  # 10% of trade value as margin
            
            trade = EnhancedPaperTrade(
                trade_id=str(uuid.uuid4()),
                user_id=order.user_id,
                order_id=order.id,
                symbol=order.symbol, # Assuming symbol is available in Order model or passed
                option_type=order.option_type, # Assuming option_type is available in Order model or passed
                strike_price=order.strike_price, # Assuming strike_price is available in Order model or passed
                expiry_date=order.expiry_date, # Assuming expiry_date is available in Order model or passed
                trade_type=order.action,
                quantity=order.quantity,
                trade_price=executed_price,
                trade_value=trade_value,
                margin_required=margin_required,
                brokerage_charges=brokerage_charges,
                stt_charges=stt_charges,
                exchange_transaction_charges=exchange_charges,
                gst_charges=gst_charges,
                sebi_charges=sebi_charges,
                total_charges=total_charges,
                net_amount=net_amount,
                current_spot_price=executed_price, # Assuming current_spot_price is available
                implied_volatility=None # Removed Instrument import
            )
            
            self.db.add(trade)
            return trade
        except Exception as e:
            logger.error(f"Error creating trade from order: {e}")
            raise
    
    def _update_position_from_trade(self, trade: EnhancedPaperTrade) -> Optional[EnhancedPosition]:
        """Update or create position based on trade"""
        try:
            # Find existing position
            position = self.db.query(EnhancedPosition).filter(
                and_(
                    EnhancedPosition.user_id == trade.user_id,
                    EnhancedPosition.symbol == trade.symbol,
                    EnhancedPosition.option_type == trade.option_type,
                    EnhancedPosition.strike_price == trade.strike_price,
                    EnhancedPosition.expiry_date == trade.expiry_date,
                    EnhancedPosition.status == "OPEN"
                )
            ).first()
            
            if position:
                # Update existing position
                if trade.trade_type == "BUY":
                    # Long position
                    new_quantity = position.quantity + trade.quantity
                    new_avg_price = ((position.quantity * position.avg_price) + (trade.quantity * trade.trade_price)) / new_quantity
                    position.quantity = new_quantity
                    position.avg_price = new_avg_price
                else:
                    # Short position
                    new_quantity = position.quantity - trade.quantity
                    if new_quantity == 0:
                        position.status = "CLOSED"
                    else:
                        position.quantity = new_quantity
                        position.avg_price = trade.trade_price
                
                position.margin_used = trade.margin_required
                position.updated_at = datetime.now(timezone.utc)
            else:
                # Create new position - we need to get instrument_id from the order
                order = self.db.query(Order).filter(Order.id == trade.order_id).first()
                if order:
                    position = EnhancedPosition(
                        user_id=trade.user_id,
                        # instrument_id=order.instrument_id, # Removed Instrument import
                        symbol=trade.symbol,
                        option_type=trade.option_type,
                        strike_price=trade.strike_price,
                        expiry_date=trade.expiry_date,
                        quantity=trade.quantity if trade.trade_type == "BUY" else -trade.quantity,
                        avg_price=trade.trade_price,
                        current_price=trade.trade_price,
                        margin_used=trade.margin_required
                    )
                    self.db.add(position)
                else:
                    raise ValueError("Order not found for trade")
            
            return position
        except Exception as e:
            logger.error(f"Error updating position from trade: {e}")
            raise
    
    def _update_user_balance_and_margin(self, user_id: int, trade: EnhancedPaperTrade):
        """Update user balance and margin after trade"""
        try:
            user = self.db.query(User).filter(User.id == user_id).first()
            
            if trade.trade_type == "BUY":
                # Deduct amount for buying
                user.balance -= trade.net_amount
                user.margin_used += trade.margin_required
            else:
                # Add amount for selling
                user.balance += trade.net_amount
                user.margin_used += trade.margin_required
            
            user.updated_at = datetime.now(timezone.utc)
        except Exception as e:
            logger.error(f"Error updating user balance and margin: {e}")
            raise
    
    def _create_exit_trade(self, position: EnhancedPosition, exit_price: float, exit_reason: str) -> EnhancedPaperTrade:
        """Create exit trade record when closing position"""
        try:
            # Find the original trade to get instrument details
            original_trade = self.db.query(EnhancedPaperTrade).filter(
                and_(
                    EnhancedPaperTrade.user_id == position.user_id,
                    EnhancedPaperTrade.symbol == position.symbol,
                    EnhancedPaperTrade.option_type == position.option_type,
                    EnhancedPaperTrade.strike_price == position.strike_price,
                    EnhancedPaperTrade.expiry_date == position.expiry_date,
                    EnhancedPaperTrade.trade_type == ("BUY" if position.quantity > 0 else "SELL")
                )
            ).first()
            
            if not original_trade:
                raise ValueError("Original trade not found")
            
            # Create exit trade (opposite action)
            exit_trade_type = "SELL" if position.quantity > 0 else "BUY"
            
            # Calculate charges for exit
            brokerage_charges = 20.0
            stt_charges = exit_price * abs(position.quantity) * 0.0005
            exchange_charges = exit_price * abs(position.quantity) * 0.00053
            gst_charges = (brokerage_charges + exchange_charges) * 0.18
            sebi_charges = 10.0
            
            total_charges = brokerage_charges + stt_charges + exchange_charges + gst_charges + sebi_charges
            trade_value = exit_price * abs(position.quantity)
            net_amount = trade_value - total_charges if exit_trade_type == "SELL" else trade_value + total_charges
            
            exit_trade = EnhancedPaperTrade(
                trade_id=str(uuid.uuid4()),
                user_id=position.user_id,
                order_id=None,  # No new order for square off
                symbol=position.symbol,
                option_type=position.option_type,
                strike_price=position.strike_price,
                expiry_date=position.expiry_date,
                trade_type=exit_trade_type,
                quantity=abs(position.quantity),
                trade_price=exit_price,
                trade_value=trade_value,
                margin_required=0,  # No margin needed for exit
                brokerage_charges=brokerage_charges,
                stt_charges=stt_charges,
                exchange_transaction_charges=exchange_charges,
                gst_charges=gst_charges,
                sebi_charges=sebi_charges,
                total_charges=total_charges,
                net_amount=net_amount,
                current_spot_price=exit_price,
                implied_volatility=None,
                trade_status="CLOSED"
            )
            
            self.db.add(exit_trade)
            return exit_trade
        except Exception as e:
            logger.error(f"Error creating exit trade: {e}")
            raise
    
    def _update_trade_history(self, position: EnhancedPosition, exit_trade: EnhancedPaperTrade):
        """Update trade history with complete trade cycle"""
        try:
            # Find entry trade
            entry_trade = self.db.query(EnhancedPaperTrade).filter(
                and_(
                    EnhancedPaperTrade.user_id == position.user_id,
                    EnhancedPaperTrade.symbol == position.symbol,
                    EnhancedPaperTrade.option_type == position.option_type,
                    EnhancedPaperTrade.strike_price == position.strike_price,
                    EnhancedPaperTrade.expiry_date == position.expiry_date,
                    EnhancedPaperTrade.trade_type == ("BUY" if position.quantity > 0 else "SELL")
                )
            ).first()
            
            if not entry_trade:
                return
            
            # Calculate P&L
            if position.quantity > 0:  # Long position
                gross_pnl = (exit_trade.trade_price - entry_trade.trade_price) * position.quantity
            else:  # Short position
                gross_pnl = (entry_trade.trade_price - exit_trade.trade_price) * abs(position.quantity)
            
            net_pnl = gross_pnl - entry_trade.total_charges - exit_trade.total_charges
            total_charges = entry_trade.total_charges + exit_trade.total_charges
            
            # Calculate duration
            # Ensure both datetimes are timezone-aware for proper subtraction
            entry_time = entry_trade.created_at
            if entry_time.tzinfo is None:
                # If entry_time is timezone-naive, assume it's UTC
                entry_time = entry_time.replace(tzinfo=timezone.utc)
            
            current_time = datetime.now(timezone.utc)
            duration_days = (current_time - entry_time).days
            
            # Determine strategy
            strategy = f"{entry_trade.trade_type}_{position.option_type}"
            
            # Calculate risk metrics
            max_profit = entry_trade.trade_price * position.quantity if position.quantity > 0 else None
            max_loss = entry_trade.trade_price * abs(position.quantity) if position.quantity < 0 else None
            break_even_price = entry_trade.trade_price + (total_charges / position.quantity) if position.quantity > 0 else None
            
            # Create or update trade history
            trade_history = TradeHistory(
                user_id=position.user_id,
                trade_id=entry_trade.trade_id,
                symbol=position.symbol,
                option_type=position.option_type,
                strike_price=position.strike_price,
                expiry_date=position.expiry_date,
                trade_type=entry_trade.trade_type,
                quantity=abs(position.quantity),
                entry_price=entry_trade.trade_price,
                exit_price=exit_trade.trade_price,
                entry_value=entry_trade.trade_value,
                exit_value=exit_trade.trade_value,
                gross_pnl=gross_pnl,
                net_pnl=net_pnl,
                total_charges=total_charges,
                entry_time=entry_trade.created_at,
                exit_time=datetime.now(timezone.utc),
                duration_days=duration_days,
                strategy=strategy,
                exit_reason="MANUAL",
                max_profit=max_profit,
                max_loss=max_loss,
                break_even_price=break_even_price
            )
            
            self.db.add(trade_history)
            
            # Update strategy performance
            self._update_strategy_performance(position.user_id, strategy)
            
        except Exception as e:
            logger.error(f"Error updating trade history: {e}")
            raise
    
    def _update_user_balance_on_exit(self, user_id: int, position: EnhancedPosition, exit_trade: EnhancedPaperTrade):
        """Update user balance when closing position"""
        try:
            user = self.db.query(User).filter(User.id == user_id).first()
            
            if position.quantity > 0:  # Long position
                # Add proceeds from selling
                user.balance += exit_trade.net_amount
            else:  # Short position
                # Deduct amount for buying to cover
                user.balance -= exit_trade.net_amount
            
            # Reduce margin used
            user.margin_used -= position.margin_used
            user.updated_at = datetime.now(timezone.utc)
            
        except Exception as e:
            logger.error(f"Error updating user balance on exit: {e}")
            raise
    
    def _update_daily_pnl(self, user_id: int):
        """Update daily P&L for the user"""
        try:
            today = date.today()
            
            # Call the database function
            self.db.execute(
                text("SELECT calculate_daily_pnl(:user_id, :date)"),
                {"user_id": user_id, "date": today}
            )
            
        except Exception as e:
            logger.error(f"Error updating daily P&L: {e}")
            raise
    
    def _update_strategy_performance(self, user_id: int, strategy_name: str):
        """Update strategy performance for the user"""
        try:
            # Call the database function
            self.db.execute(
                text("SELECT update_strategy_performance(:user_id, :strategy_name)"),
                {"user_id": user_id, "strategy_name": strategy_name}
            )
            
        except Exception as e:
            logger.error(f"Error updating strategy performance: {e}")
            raise

    def create_trade_from_options_chain(self, trade_data: Dict) -> Dict:
        """Create a trade directly from options chain data"""
        try:
            symbol = trade_data['symbol']
            strike_price = trade_data['strike_price']
            option_type = trade_data['option_type']
            expiry_date = trade_data['expiry_date']
            action = trade_data['action']
            quantity = trade_data['quantity']
            price = trade_data['price']
            user_id = trade_data['user_id']
            
            logger.info(f"Creating trade from options chain: {symbol} {strike_price} {option_type} {action} {quantity} @ {price}")
            
            # Create order directly (no instrument needed)
            order_id = str(uuid.uuid4())
            
            # Create order
            order = Order(
                order_id=order_id,
                user_id=user_id,
                action=action,
                order_type="MARKET",
                price=price,
                quantity=quantity,
                status="EXECUTED",
                symbol=symbol,
                strike_price=strike_price,
                expiry_date=expiry_date,
                option_type=option_type,
                executed_price=price,
                executed_quantity=quantity,
                executed_at=datetime.now(timezone.utc),
                margin_required=price * quantity * 0.1,
                balance_check=True,
                margin_check=True
            )
            
            self.db.add(order)
            self.db.flush()  # Get the ID without committing
            
            # Create trade record
            trade = EnhancedPaperTrade(
                trade_id=str(uuid.uuid4()),
                user_id=user_id,
                order_id=order.id,
                symbol=symbol,
                option_type=option_type,
                strike_price=strike_price,
                expiry_date=expiry_date,
                trade_type=action,
                quantity=quantity,
                trade_price=price,
                trade_value=price * quantity,
                margin_required=price * quantity * 0.1,
                net_amount=price * quantity,
                trade_status="OPEN",
                trade_date=datetime.now(timezone.utc)
            )
            
            self.db.add(trade)
            
            # Create or update position
            position = self._update_position_from_trade(trade)
            
            # Update user balance and margin
            self._update_user_balance_and_margin(user_id, trade)
            
            # Commit all changes
            self.db.commit()
            
            return {
                'success': True,
                'message': f'{action} order executed successfully for {quantity} {symbol} {strike_price} {option_type}',
                'order_id': order.id,
                'trade_id': trade.trade_id,
                'position_id': position.id if position else None
            }
            
        except Exception as e:
            logger.error(f"Error creating trade from options chain: {e}")
            self.db.rollback()
            raise

    def _calculate_square_off_pnl(self, position: EnhancedPosition, exit_price: float) -> Dict:
        """Calculate comprehensive P&L for square off using proper options payoff formulas"""
        try:
            # Get the original entry trade
            entry_trade = self.db.query(EnhancedPaperTrade).filter(
                and_(
                    EnhancedPaperTrade.user_id == position.user_id,
                    EnhancedPaperTrade.symbol == position.symbol,
                    EnhancedPaperTrade.option_type == position.option_type,
                    EnhancedPaperTrade.strike_price == position.strike_price,
                    EnhancedPaperTrade.expiry_date == position.expiry_date,
                    EnhancedPaperTrade.trade_type == ("BUY" if position.quantity > 0 else "SELL")
                )
            ).first()
            
            if not entry_trade:
                raise ValueError("Entry trade not found for position")
            
            # Calculate exit trade charges
            exit_charges = self._calculate_trade_charges(exit_price, abs(position.quantity))
            
            # Extract key parameters for options P&L calculation
            P = position.avg_price  # Premium (entry price)
            K = position.strike_price  # Strike Price
            S = exit_price  # Spot Price at exit (current market price)
            L = abs(position.quantity)  # Lot Size (quantity)
            option_type = position.option_type  # CE or PE
            
            # Calculate P&L based on position type and option type using proper formulas
            if position.quantity > 0:  # Long position (BUY)
                # Long Call (CE) or Long Put (PE)
                if option_type == "CE":  # Long Call
                    # P&L = (S - K - P) × L if S > K, else (-P × L)
                    if S > K:
                        gross_pnl = (S - K - P) * L
                    else:
                        gross_pnl = -P * L
                    
                    # Max Profit = Unlimited (as S → ∞)
                    # Max Loss = P × L (premium paid)
                    # Break-even = K + P
                    max_profit = float('inf')
                    max_loss = P * L
                    break_even = K + P
                    
                elif option_type == "PE":  # Long Put
                    # P&L = (K - S - P) × L if S < K, else (-P × L)
                    if S < K:
                        gross_pnl = (K - S - P) * L
                    else:
                        gross_pnl = -P * L
                    
                    # Max Profit = (K - 0 - P) × L = (K - P) × L (if S → 0)
                    # Max Loss = P × L (premium paid)
                    # Break-even = K - P
                    max_profit = (K - P) * L
                    max_loss = P * L
                    break_even = K - P
                    
                else:
                    raise ValueError(f"Invalid option type: {option_type}")
                    
            else:  # Short position (SELL)
                # Short Call (CE) or Short Put (PE)
                if option_type == "CE":  # Short Call
                    # P&L = P × L if S ≤ K, else (P - (S - K)) × L
                    if S <= K:
                        gross_pnl = P * L  # Option expires worthless
                    else:
                        gross_pnl = (P - (S - K)) * L
                    
                    # Max Profit = P × L (when S ≤ K)
                    # Max Loss = Unlimited (as S → ∞)
                    # Break-even = K + P
                    max_profit = P * L
                    max_loss = float('inf')
                    break_even = K + P
                    
                elif option_type == "PE":  # Short Put
                    # P&L = P × L if S ≥ K, else (P - (K - S)) × L
                    if S >= K:
                        gross_pnl = P * L  # Option expires worthless
                    else:
                        gross_pnl = (P - (K - S)) * L
                    
                    # Max Profit = P × L (when S ≥ K)
                    # Max Loss = (K - 0 - P) × L = (K - P) × L (if S → 0)
                    # Break-even = K - P
                    max_profit = P * L
                    max_loss = (K - P) * L
                    break_even = K - P
                    
                else:
                    raise ValueError(f"Invalid option type: {option_type}")
            
            # Calculate net P&L after deducting charges
            net_pnl = gross_pnl - entry_trade.total_charges - exit_charges['total_charges']
            
            # Calculate duration
            entry_time = entry_trade.created_at
            if entry_time.tzinfo is None:
                entry_time = entry_time.replace(tzinfo=timezone.utc)
            
            current_time = datetime.now(timezone.utc)
            duration_days = (current_time - entry_time).days
            
            # Calculate ROI percentage
            if position.quantity > 0:  # Long position
                roi_percent = (net_pnl / (entry_trade.trade_value + entry_trade.total_charges)) * 100
            else:  # Short position
                roi_percent = (net_pnl / max_profit) * 100 if max_profit != float('inf') else 0
            
            return {
                'entry_price': float(P),
                'exit_price': float(S),
                'strike_price': float(K),
                'option_type': option_type,
                'quantity': L,
                'gross_pnl': float(gross_pnl),
                'net_pnl': float(net_pnl),
                'realized_pnl': float(net_pnl),
                'entry_charges': float(entry_trade.total_charges),
                'exit_charges': float(exit_charges['total_charges']),
                'total_charges': float(entry_trade.total_charges + exit_charges['total_charges']),
                'max_profit': float(max_profit) if max_profit != float('inf') else None,
                'max_loss': float(max_loss) if max_loss != float('inf') else None,
                'break_even': float(break_even),
                'duration_days': duration_days,
                'position_type': 'LONG' if position.quantity > 0 else 'SHORT',
                'roi_percent': float(roi_percent),
                'payoff_formula': self._get_payoff_formula_description(option_type, position.quantity > 0),
                'calculation_details': {
                    'premium': float(P),
                    'strike_price': float(K),
                    'spot_price': float(S),
                    'lot_size': L,
                    'option_type': option_type,
                    'position_type': 'LONG' if position.quantity > 0 else 'SHORT'
                }
            }
            
        except Exception as e:
            logger.error(f"Error calculating square off P&L: {e}")
            raise

    def calculate_theoretical_pnl(self, position: EnhancedPosition, current_spot_price: float) -> Dict:
        """Calculate theoretical P&L for an open position using options payoff formulas"""
        try:
            # Extract key parameters for options P&L calculation
            P = position.avg_price  # Premium (entry price)
            K = position.strike_price  # Strike Price
            S = current_spot_price  # Current Spot Price
            L = abs(position.quantity)  # Lot Size (quantity)
            option_type = position.option_type  # CE or PE
            
            # Calculate theoretical P&L based on position type and option type
            if position.quantity > 0:  # Long position (BUY)
                if option_type == "CE":  # Long Call
                    if S > K:
                        theoretical_pnl = (S - K - P) * L
                    else:
                        theoretical_pnl = -P * L
                    
                    max_profit = float('inf')
                    max_loss = P * L
                    break_even = K + P
                    
                elif option_type == "PE":  # Long Put
                    if S < K:
                        theoretical_pnl = (K - S - P) * L
                    else:
                        theoretical_pnl = -P * L
                    
                    max_profit = (K - P) * L
                    max_loss = P * L
                    break_even = K - P
                    
                else:
                    raise ValueError(f"Invalid option type: {option_type}")
                    
            else:  # Short position (SELL)
                if option_type == "CE":  # Short Call
                    if S <= K:
                        theoretical_pnl = P * L
                    else:
                        theoretical_pnl = (P - (S - K)) * L
                    
                    max_profit = P * L
                    max_loss = float('inf')
                    break_even = K + P
                    
                elif option_type == "PE":  # Short Put
                    if S >= K:
                        theoretical_pnl = P * L
                    else:
                        theoretical_pnl = (P - (K - S)) * L
                    
                    max_profit = P * L
                    max_loss = (K - P) * L
                    break_even = K - P
                    
                else:
                    raise ValueError(f"Invalid option type: {option_type}")
            
            # Calculate intrinsic and time value
            if option_type == "CE":
                intrinsic_value = max(0, S - K)
                time_value = max(0, P - intrinsic_value)
            else:  # PE
                intrinsic_value = max(0, K - S)
                time_value = max(0, P - intrinsic_value)
            
            return {
                'position_id': position.id,
                'symbol': position.symbol,
                'option_type': option_type,
                'strike_price': float(K),
                'entry_price': float(P),
                'current_spot': float(S),
                'quantity': L,
                'position_type': 'LONG' if position.quantity > 0 else 'SHORT',
                'theoretical_pnl': float(theoretical_pnl),
                'intrinsic_value': float(intrinsic_value),
                'time_value': float(time_value),
                'max_profit': float(max_profit) if max_profit != float('inf') else None,
                'max_loss': float(max_loss) if max_loss != float('inf') else None,
                'break_even': float(break_even),
                'payoff_formula': self._get_payoff_formula_description(option_type, position.quantity > 0),
                'calculation_details': {
                    'premium': float(P),
                    'strike_price': float(K),
                    'spot_price': float(S),
                    'lot_size': L,
                    'option_type': option_type,
                    'position_type': 'LONG' if position.quantity > 0 else 'SHORT'
                }
            }
            
        except Exception as e:
            logger.error(f"Error calculating theoretical P&L: {e}")
            raise

    def _get_payoff_formula_description(self, option_type: str, is_long: bool) -> str:
        """Get human-readable description of the payoff formula used"""
        if option_type == "CE":
            if is_long:
                return "Long Call: P&L = (Spot - Strike - Premium) × Lot Size if Spot > Strike, else -Premium × Lot Size"
            else:
                return "Short Call: P&L = Premium × Lot Size if Spot ≤ Strike, else (Premium - (Spot - Strike)) × Lot Size"
        elif option_type == "PE":
            if is_long:
                return "Long Put: P&L = (Strike - Spot - Premium) × Lot Size if Spot < Strike, else -Premium × Lot Size"
            else:
                return "Short Put: P&L = Premium × Lot Size if Spot ≥ Strike, else (Premium - (Strike - Spot)) × Lot Size"
        else:
            return "Unknown option type"

    def _create_square_off_trade(self, position: EnhancedPosition, exit_price: float, trade_details: Dict) -> EnhancedPaperTrade:
        """Create comprehensive exit trade record for square off"""
        try:
            # Determine exit action (opposite of entry)
            exit_action = "SELL" if position.quantity > 0 else "BUY"
            
            # Calculate charges for exit
            exit_charges = self._calculate_trade_charges(exit_price, abs(position.quantity))
            
            # Create exit trade
            exit_trade = EnhancedPaperTrade(
                trade_id=str(uuid.uuid4()),
                user_id=position.user_id,
                order_id=None,  # No new order for square off
                symbol=position.symbol,
                option_type=position.option_type,
                strike_price=position.strike_price,
                expiry_date=position.expiry_date,
                trade_type=exit_action,
                quantity=abs(position.quantity),
                trade_price=exit_price,
                trade_value=exit_price * abs(position.quantity),
                margin_required=0,  # No margin needed for exit
                brokerage_charges=exit_charges['brokerage_charges'],
                stt_charges=exit_charges['stt_charges'],
                exchange_transaction_charges=exit_charges['exchange_charges'],
                gst_charges=exit_charges['gst_charges'],
                sebi_charges=exit_charges['sebi_charges'],
                total_charges=exit_charges['total_charges'],
                net_amount=exit_charges['net_amount'],
                current_spot_price=exit_price,
                implied_volatility=None,
                trade_status="CLOSED"
            )
            
            self.db.add(exit_trade)
            return exit_trade
            
        except Exception as e:
            logger.error(f"Error creating square off trade: {e}")
            raise

    def _calculate_trade_charges(self, price: float, quantity: int) -> Dict:
        """Calculate all charges for a trade"""
        try:
            trade_value = price * quantity
            
            # Fixed charges
            brokerage_charges = 20.0  # Fixed brokerage
            sebi_charges = 10.0  # Fixed SEBI charges
            
            # Variable charges
            stt_charges = trade_value * 0.0005  # 0.05% STT
            exchange_charges = trade_value * 0.00053  # 0.053% Exchange charges
            gst_charges = (brokerage_charges + exchange_charges) * 0.18  # 18% GST
            
            total_charges = brokerage_charges + stt_charges + exchange_charges + gst_charges + sebi_charges
            
            return {
                'brokerage_charges': brokerage_charges,
                'stt_charges': stt_charges,
                'exchange_charges': exchange_charges,
                'gst_charges': gst_charges,
                'sebi_charges': sebi_charges,
                'total_charges': total_charges,
                'net_amount': trade_value - total_charges
            }
            
        except Exception as e:
            logger.error(f"Error calculating trade charges: {e}")
            raise

    def _update_trade_history_with_square_off(self, position: EnhancedPosition, exit_trade: EnhancedPaperTrade, trade_details: Dict):
        """Update trade history with complete square off cycle"""
        try:
            # Find entry trade
            entry_trade = self.db.query(EnhancedPaperTrade).filter(
                and_(
                    EnhancedPaperTrade.user_id == position.user_id,
                    EnhancedPaperTrade.symbol == position.symbol,
                    EnhancedPaperTrade.option_type == position.option_type,
                    EnhancedPaperTrade.strike_price == position.strike_price,
                    EnhancedPaperTrade.expiry_date == position.expiry_date,
                    EnhancedPaperTrade.trade_type == ("BUY" if position.quantity > 0 else "SELL")
                )
            ).first()
            
            if not entry_trade:
                return
            
            # Create comprehensive trade history record
            trade_history = TradeHistory(
                user_id=position.user_id,
                trade_id=entry_trade.trade_id,
                symbol=position.symbol,
                option_type=position.option_type,
                strike_price=position.strike_price,
                expiry_date=position.expiry_date,
                trade_type=f"{'LONG' if position.quantity > 0 else 'SHORT'}_{position.option_type}",
                quantity=abs(position.quantity),
                entry_price=entry_trade.trade_price,
                exit_price=exit_trade.trade_price,
                entry_value=entry_trade.trade_value,
                exit_value=exit_trade.trade_price,
                gross_pnl=trade_details['gross_pnl'],
                net_pnl=trade_details['net_pnl'],
                total_charges=trade_details['total_charges'],
                entry_time=entry_trade.created_at,
                exit_time=datetime.now(timezone.utc),
                duration_days=trade_details['duration_days'],
                strategy=f"{'LONG' if position.quantity > 0 else 'SHORT'}_{position.option_type}_SQUARE_OFF",
                exit_reason="SQUARE_OFF",
                max_profit=trade_details['max_profit'],
                max_loss=trade_details['max_loss'],
                break_even_price=trade_details['break_even']
            )
            
            self.db.add(trade_history)
            
        except Exception as e:
            logger.error(f"Error updating trade history with square off: {e}")
            raise

    def _update_user_balance_after_square_off(self, user_id: int, position: EnhancedPosition, exit_trade: EnhancedPaperTrade, trade_details: Dict):
        """Update user balance after square off including P&L and margin release"""
        try:
            user = self.db.query(User).filter(User.id == user_id).first()
            
            if position.quantity > 0:  # Long position
                # Add proceeds from selling
                user.balance += exit_trade.net_amount
                # Release margin (if any was used)
                user.margin_used = max(0, user.margin_used - position.margin_used)
            else:  # Short position
                # Deduct amount for buying to cover
                user.balance -= exit_trade.net_amount
                # Release margin
                user.margin_used = max(0, user.margin_used - position.margin_used)
            
            # Add P&L to balance
            user.balance += trade_details['realized_pnl']
            user.updated_at = datetime.now(timezone.utc)
            
            logger.info(f"Updated user {user_id} balance: +₹{trade_details['realized_pnl']:.2f} P&L, margin released: ₹{position.margin_used:.2f}")
            
        except Exception as e:
            logger.error(f"Error updating user balance after square off: {e}")
            raise

    def get_analytics_data(self, user_id: int, date_range: str = "30d") -> Dict:
        """Get comprehensive analytics data for a user"""
        try:
            # Get trade history for the user
            trade_history = self.db.query(TradeHistory).filter(
                TradeHistory.user_id == user_id
            ).all()
            
            if not trade_history:
                return self._get_empty_analytics()
            
            # Filter by date range
            filtered_trades = self._filter_trades_by_date_range(trade_history, date_range)
            
            # Calculate basic metrics
            total_trades = len(filtered_trades)
            total_pnl = sum(trade.net_pnl or 0 for trade in filtered_trades)
            winning_trades = len([t for t in filtered_trades if (t.net_pnl or 0) > 0])
            win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
            
            # Calculate profit factor
            gross_profit = sum(t.net_pnl or 0 for t in filtered_trades if (t.net_pnl or 0) > 0)
            gross_loss = abs(sum(t.net_pnl or 0 for t in filtered_trades if (t.net_pnl or 0) < 0))
            profit_factor = gross_profit / gross_loss if gross_loss > 0 else 999999.0  # Use large finite number instead of inf
            
            # Calculate monthly performance
            monthly_performance = self._calculate_monthly_performance(filtered_trades)
            
            # Calculate strategy performance
            strategy_performance = self._calculate_strategy_performance(filtered_trades)
            
            # Calculate risk metrics
            risk_metrics = self._calculate_risk_metrics(filtered_trades)
            
            # Calculate P&L over time for chart
            pnl_over_time = self._calculate_pnl_over_time(filtered_trades)
            
            return {
                'total_trades': total_trades,
                'total_pnl': total_pnl,
                'win_rate': win_rate,
                'profit_factor': profit_factor,
                'monthly_performance': monthly_performance,
                'strategy_performance': strategy_performance,
                'max_drawdown': risk_metrics['max_drawdown'],
                'sharpe_ratio': risk_metrics['sharpe_ratio'],
                'avg_trade_duration': risk_metrics['avg_trade_duration'],
                'pnl_over_time': pnl_over_time
            }
            
        except Exception as e:
            logger.error(f"Error getting analytics data: {e}")
            raise
    
    def _get_empty_analytics(self) -> Dict:
        """Return empty analytics data structure"""
        return {
            'total_trades': 0,
            'total_pnl': 0,
            'win_rate': 0,
            'profit_factor': 0,
            'monthly_performance': [],
            'strategy_performance': [],
            'max_drawdown': 0,
            'sharpe_ratio': 0,
            'avg_trade_duration': 0,
            'pnl_over_time': []
        }
    
    def _filter_trades_by_date_range(self, trades: List[TradeHistory], date_range: str) -> List[TradeHistory]:
        """Filter trades by date range"""
        if date_range == "all":
            return trades
        
        now = datetime.now(timezone.utc)
        if date_range == "7d":
            cutoff_date = now - timedelta(days=7)
        elif date_range == "30d":
            cutoff_date = now - timedelta(days=30)
        elif date_range == "90d":
            cutoff_date = now - timedelta(days=90)
        elif date_range == "1y":
            cutoff_date = now - timedelta(days=365)
        else:
            return trades
        
        filtered_trades = []
        for trade in trades:
            if trade.entry_time:
                # Ensure entry_time is timezone-aware for proper comparison
                entry_time = trade.entry_time
                if entry_time.tzinfo is None:
                    # If entry_time is timezone-naive, assume it's UTC
                    entry_time = entry_time.replace(tzinfo=timezone.utc)
                
                if entry_time >= cutoff_date:
                    filtered_trades.append(trade)
        
        return filtered_trades
    
    def _calculate_monthly_performance(self, trades: List[TradeHistory]) -> List[Dict]:
        """Calculate monthly performance breakdown"""
        monthly_data = {}
        
        for trade in trades:
            if trade.entry_time:
                month_key = trade.entry_time.strftime("%B %Y")
                if month_key not in monthly_data:
                    monthly_data[month_key] = {'pnl': 0, 'trades': 0}
                
                monthly_data[month_key]['pnl'] += trade.net_pnl or 0
                monthly_data[month_key]['trades'] += 1
        
        return [
            {'month': month, 'pnl': data['pnl'], 'trades': data['trades']}
            for month, data in sorted(monthly_data.items(), key=lambda x: datetime.strptime(x[0], "%B %Y"))
        ]
    
    def _calculate_strategy_performance(self, trades: List[TradeHistory]) -> List[Dict]:
        """Calculate performance by strategy"""
        strategy_data = {}
        
        for trade in trades:
            strategy = trade.strategy or 'Unknown'
            if strategy not in strategy_data:
                strategy_data[strategy] = {'pnl': 0, 'trades': 0, 'wins': 0}
            
            strategy_data[strategy]['pnl'] += trade.net_pnl or 0
            strategy_data[strategy]['trades'] += 1
            if (trade.net_pnl or 0) > 0:
                strategy_data[strategy]['wins'] += 1
        
        return [
            {
                'name': strategy,
                'pnl': data['pnl'],
                'total_trades': data['trades'],
                'win_rate': (data['wins'] / data['trades'] * 100) if data['trades'] > 0 else 0
            }
            for strategy, data in strategy_data.items()
        ]
    
    def _calculate_risk_metrics(self, trades: List[TradeHistory]) -> Dict:
        """Calculate risk metrics"""
        if not trades:
            return {'max_drawdown': 0, 'sharpe_ratio': 0, 'avg_trade_duration': 0}
        
        # Calculate max drawdown (simplified)
        cumulative_pnl = 0
        peak_pnl = 0
        max_drawdown = 0
        
        for trade in trades:
            cumulative_pnl += trade.net_pnl or 0
            if cumulative_pnl > peak_pnl:
                peak_pnl = cumulative_pnl
            
            drawdown = (peak_pnl - cumulative_pnl) / peak_pnl * 100 if peak_pnl > 0 else 0
            max_drawdown = max(max_drawdown, drawdown)
        
        # Calculate average trade duration
        durations = []
        for trade in trades:
            if trade.entry_time and trade.exit_time:
                # Ensure both datetimes are timezone-aware for proper subtraction
                entry_time = trade.entry_time
                exit_time = trade.exit_time
                
                if entry_time.tzinfo is None:
                    # If entry_time is timezone-naive, assume it's UTC
                    entry_time = entry_time.replace(tzinfo=timezone.utc)
                
                if exit_time.tzinfo is None:
                    # If exit_time is timezone-naive, assume it's UTC
                    exit_time = exit_time.replace(tzinfo=timezone.utc)
                
                duration = (exit_time - entry_time).days
                durations.append(duration)
        
        avg_trade_duration = sum(durations) / len(durations) if durations else 0
        
        # Calculate Sharpe ratio (simplified)
        returns = [t.net_pnl or 0 for t in trades if t.net_pnl]
        if returns:
            avg_return = sum(returns) / len(returns)
            variance = sum((r - avg_return) ** 2 for r in returns) / len(returns)
            std_dev = variance ** 0.5
            sharpe_ratio = avg_return / std_dev if std_dev > 0 else 0
        else:
            sharpe_ratio = 0
        
        return {
            'max_drawdown': max_drawdown,
            'sharpe_ratio': sharpe_ratio,
            'avg_trade_duration': avg_trade_duration
        }

    def _calculate_pnl_over_time(self, trades: List[TradeHistory]) -> List[Dict]:
        """Calculate cumulative P&L over time for chart visualization"""
        if not trades:
            return []
        
        # Sort trades by entry time - ensure timezone consistency
        def get_sortable_time(trade):
            entry_time = trade.entry_time
            if entry_time.tzinfo is None:
                # If entry_time is timezone-naive, assume it's UTC
                entry_time = entry_time.replace(tzinfo=timezone.utc)
            return entry_time
        
        sorted_trades = sorted(trades, key=get_sortable_time)
        
        # Calculate cumulative P&L
        cumulative_pnl = 0
        pnl_data = []
        
        for trade in sorted_trades:
            if trade.net_pnl is not None:
                cumulative_pnl += trade.net_pnl
                
                # Ensure entry_time is timezone-aware for consistent formatting
                entry_time = trade.entry_time
                if entry_time.tzinfo is None:
                    entry_time = entry_time.replace(tzinfo=timezone.utc)
                
                pnl_data.append({
                    'date': entry_time.isoformat(),
                    'cumulative_pnl': float(cumulative_pnl),
                    'trade_pnl': float(trade.net_pnl),
                    'strategy': trade.strategy
                })
        
        return pnl_data
            