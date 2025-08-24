import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, date
from sqlalchemy.orm import Session
from sqlalchemy import and_, func, desc
from datetime import datetime, timedelta

from ..models.enhanced_models import EnhancedPosition, User
from ..database.connection import get_db

logger = logging.getLogger(__name__)

class AdvancedStrategiesService:
    """Service for advanced options strategies"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def calculate_bull_call_spread(self, symbol: str, lower_strike: float, upper_strike: float, 
                                 expiry_date: date, quantity: int) -> Dict:
        """Calculate Bull Call Spread strategy"""
        try:
            # Get the two options
            lower_call = self.db.query(Instrument).filter(
                and_(
                    Instrument.symbol == symbol,
                    Instrument.strike_price == lower_strike,
                    Instrument.expiry_date == expiry_date,
                    Instrument.option_type == 'CE'
                )
            ).first()
            
            upper_call = self.db.query(Instrument).filter(
                and_(
                    Instrument.symbol == symbol,
                    Instrument.strike_price == upper_strike,
                    Instrument.expiry_date == expiry_date,
                    Instrument.option_type == 'CE'
                )
            ).first()
            
            if not lower_call or not upper_call:
                raise ValueError("Required options not found")
            
            # Calculate strategy metrics
            net_debit = (lower_call.last_traded_price - upper_call.last_traded_price) * quantity
            max_profit = (upper_strike - lower_strike - net_debit) * quantity
            max_loss = net_debit
            break_even = lower_strike + net_debit
            
            return {
                'strategy': 'BULL_CALL_SPREAD',
                'symbol': symbol,
                'lower_strike': lower_strike,
                'upper_strike': upper_strike,
                'expiry_date': expiry_date.isoformat(),
                'quantity': quantity,
                'net_debit': net_debit,
                'max_profit': max_profit,
                'max_loss': max_loss,
                'break_even': break_even,
                'lower_call_price': float(lower_call.last_traded_price) if lower_call.last_traded_price else 0,
                'upper_call_price': float(upper_call.last_traded_price) if upper_call.last_traded_price else 0,
                'risk_reward_ratio': abs(max_profit / max_loss) if max_loss > 0 else 0
            }
            
        except Exception as e:
            logger.error(f"Error calculating bull call spread: {e}")
            raise
    
    def calculate_bear_put_spread(self, symbol: str, lower_strike: float, upper_strike: float,
                                expiry_date: date, quantity: int) -> Dict:
        """Calculate Bear Put Spread strategy"""
        try:
            # Get the two options
            lower_put = self.db.query(Instrument).filter(
                and_(
                    Instrument.symbol == symbol,
                    Instrument.strike_price == lower_strike,
                    Instrument.expiry_date == expiry_date,
                    Instrument.option_type == 'PE'
                )
            ).first()
            
            upper_put = self.db.query(Instrument).filter(
                and_(
                    Instrument.symbol == symbol,
                    Instrument.strike_price == upper_strike,
                    Instrument.expiry_date == expiry_date,
                    Instrument.option_type == 'PE'
                )
            ).first()
            
            if not lower_put or not upper_put:
                raise ValueError("Required options not found")
            
            # Calculate strategy metrics
            net_debit = (upper_put.last_traded_price - lower_put.last_traded_price) * quantity
            max_profit = (upper_strike - lower_strike - net_debit) * quantity
            max_loss = net_debit
            break_even = upper_strike - net_debit
            
            return {
                'strategy': 'BEAR_PUT_SPREAD',
                'symbol': symbol,
                'lower_strike': lower_strike,
                'upper_strike': upper_strike,
                'expiry_date': expiry_date.isoformat(),
                'quantity': quantity,
                'net_debit': net_debit,
                'max_profit': max_profit,
                'max_loss': max_loss,
                'break_even': break_even,
                'lower_put_price': float(lower_put.last_traded_price) if lower_put.last_traded_price else 0,
                'upper_put_price': float(upper_put.last_traded_price) if upper_put.last_traded_price else 0,
                'risk_reward_ratio': abs(max_profit / max_loss) if max_loss > 0 else 0
            }
            
        except Exception as e:
            logger.error(f"Error calculating bear put spread: {e}")
            raise
    
    def calculate_long_straddle(self, symbol: str, strike_price: float, expiry_date: date,
                              quantity: int) -> Dict:
        """Calculate Long Straddle strategy"""
        try:
            # Get both call and put options
            call_option = self.db.query(Instrument).filter(
                and_(
                    Instrument.symbol == symbol,
                    Instrument.strike_price == strike_price,
                    Instrument.expiry_date == expiry_date,
                    Instrument.option_type == 'CE'
                )
            ).first()
            
            put_option = self.db.query(Instrument).filter(
                and_(
                    Instrument.symbol == symbol,
                    Instrument.strike_price == strike_price,
                    Instrument.expiry_date == expiry_date,
                    Instrument.option_type == 'PE'
                )
            ).first()
            
            if not call_option or not put_option:
                raise ValueError("Required options not found")
            
            # Calculate strategy metrics
            total_cost = (call_option.last_traded_price + put_option.last_traded_price) * quantity
            break_even_up = strike_price + total_cost
            break_even_down = strike_price - total_cost
            max_loss = total_cost
            
            return {
                'strategy': 'LONG_STRADDLE',
                'symbol': symbol,
                'strike_price': strike_price,
                'expiry_date': expiry_date.isoformat(),
                'quantity': quantity,
                'total_cost': total_cost,
                'break_even_up': break_even_up,
                'break_even_down': break_even_down,
                'max_loss': max_loss,
                'call_price': float(call_option.last_traded_price) if call_option.last_traded_price else 0,
                'put_price': float(put_option.last_traded_price) if put_option.last_traded_price else 0,
                'profit_potential': 'Unlimited',
                'risk_profile': 'High volatility strategy'
            }
            
        except Exception as e:
            logger.error(f"Error calculating long straddle: {e}")
            raise
    
    def calculate_iron_condor(self, symbol: str, put_spread: Tuple[float, float], 
                             call_spread: Tuple[float, float], expiry_date: date, 
                             quantity: int) -> Dict:
        """Calculate Iron Condor strategy"""
        try:
            # Get all four options
            put_lower = self.db.query(Instrument).filter(
                and_(
                    Instrument.symbol == symbol,
                    Instrument.strike_price == put_spread[0],
                    Instrument.expiry_date == expiry_date,
                    Instrument.option_type == 'PE'
                )
            ).first()
            
            put_upper = self.db.query(Instrument).filter(
                and_(
                    Instrument.symbol == symbol,
                    Instrument.strike_price == put_spread[1],
                    Instrument.expiry_date == expiry_date,
                    Instrument.option_type == 'PE'
                )
            ).first()
            
            call_lower = self.db.query(Instrument).filter(
                and_(
                    Instrument.symbol == symbol,
                    Instrument.strike_price == call_spread[0],
                    Instrument.expiry_date == expiry_date,
                    Instrument.option_type == 'CE'
                )
            ).first()
            
            call_upper = self.db.query(Instrument).filter(
                and_(
                    Instrument.symbol == symbol,
                    Instrument.strike_price == call_spread[1],
                    Instrument.expiry_date == expiry_date,
                    Instrument.option_type == 'CE'
                )
            ).first()
            
            if not all([put_lower, put_upper, call_lower, call_upper]):
                raise ValueError("Required options not found")
            
            # Calculate strategy metrics
            put_credit = (put_upper.last_traded_price - put_lower.last_traded_price) * quantity
            call_credit = (call_lower.last_traded_price - call_upper.last_traded_price) * quantity
            net_credit = put_credit + call_credit
            
            max_profit = net_credit
            max_loss = (put_spread[1] - put_spread[0]) * quantity - net_credit
            
            profit_zone_lower = put_spread[1] + net_credit
            profit_zone_upper = call_spread[0] - net_credit
            
            return {
                'strategy': 'IRON_CONDOR',
                'symbol': symbol,
                'put_spread': put_spread,
                'call_spread': call_spread,
                'expiry_date': expiry_date.isoformat(),
                'quantity': quantity,
                'net_credit': net_credit,
                'max_profit': max_profit,
                'max_loss': max_loss,
                'profit_zone_lower': profit_zone_lower,
                'profit_zone_upper': profit_zone_upper,
                'risk_reward_ratio': abs(max_profit / max_loss) if max_loss > 0 else 0,
                'put_credit': put_credit,
                'call_credit': call_credit
            }
            
        except Exception as e:
            logger.error(f"Error calculating iron condor: {e}")
            raise
    
    def execute_strategy(self, user_id: int, strategy_data: Dict) -> Dict:
        """Execute a complex options strategy"""
        try:
            user = self.db.query(User).filter(User.id == user_id).first()
            if not user:
                raise ValueError("User not found")
            
            # Calculate total margin requirement
            total_margin = self._calculate_strategy_margin(strategy_data)
            
            # Check if user has sufficient margin
            if user.balance - user.margin_used < total_margin:
                raise ValueError("Insufficient margin for strategy execution")
            
            # Create positions for each leg
            positions = []
            for leg in strategy_data.get('legs', []):
                position = self._create_strategy_position(user_id, leg)
                positions.append(position)
            
            # Update user margin
            user.margin_used += total_margin
            user.updated_at = datetime.now()
            
            self.db.commit()
            
            return {
                'strategy_id': f"strategy_{datetime.now().timestamp()}",
                'strategy_type': strategy_data['strategy'],
                'positions_created': len(positions),
                'total_margin_used': total_margin,
                'status': 'EXECUTED'
            }
            
        except Exception as e:
            logger.error(f"Error executing strategy: {e}")
            self.db.rollback()
            raise
    
    def _calculate_strategy_margin(self, strategy_data: Dict) -> float:
        """Calculate total margin requirement for a strategy"""
        try:
            strategy_type = strategy_data['strategy']
            
            if strategy_type == 'BULL_CALL_SPREAD':
                # For spreads, margin is the net debit
                return abs(strategy_data['net_debit'])
            
            elif strategy_type == 'BEAR_PUT_SPREAD':
                # For spreads, margin is the net debit
                return abs(strategy_data['net_debit'])
            
            elif strategy_type == 'LONG_STRADDLE':
                # For long straddle, margin is the total cost
                return strategy_data['total_cost']
            
            elif strategy_type == 'IRON_CONDOR':
                # For iron condor, margin is the max loss potential
                return abs(strategy_data['max_loss'])
            
            else:
                # Default margin calculation
                return strategy_data.get('total_cost', 0)
                
        except Exception as e:
            logger.error(f"Error calculating strategy margin: {e}")
            return 0
    
    def _create_strategy_position(self, user_id: int, leg: Dict) -> EnhancedPosition:
        """Create a position for a strategy leg"""
        try:
            position = EnhancedPosition(
                user_id=user_id,
                instrument_id=leg['instrument_id'],
                symbol=leg['symbol'],
                option_type=leg['option_type'],
                strike_price=leg['strike_price'],
                expiry_date=leg['expiry_date'],
                quantity=leg['quantity'],
                avg_price=leg['price'],
                current_price=leg['price'],
                margin_used=leg['margin'],
                status='OPEN'
            )
            
            self.db.add(position)
            return position
            
        except Exception as e:
            logger.error(f"Error creating strategy position: {e}")
            raise
    
    def get_strategy_performance(self, user_id: int, strategy_type: str = None) -> List[Dict]:
        """Get performance metrics for strategies"""
        try:
            query = self.db.query(EnhancedPosition).filter(
                and_(
                    EnhancedPosition.user_id == user_id,
                    EnhancedPosition.status == 'OPEN'
                )
            )
            
            if strategy_type:
                # Filter by strategy type if specified
                pass  # Implementation depends on strategy tagging
            
            positions = query.all()
            
            # Group positions by strategy and calculate performance
            strategy_performance = {}
            for position in positions:
                # This is a simplified implementation
                # In a real system, you'd have strategy grouping logic
                strategy_key = f"{position.symbol}_{position.option_type}"
                
                if strategy_key not in strategy_performance:
                    strategy_performance[strategy_key] = {
                        'symbol': position.symbol,
                        'option_type': position.option_type,
                        'total_positions': 0,
                        'total_pnl': 0,
                        'avg_pnl': 0
                    }
                
                strategy_performance[strategy_key]['total_positions'] += 1
                strategy_performance[strategy_key]['total_pnl'] += position.total_pnl or 0
            
            # Calculate averages
            for strategy in strategy_performance.values():
                if strategy['total_positions'] > 0:
                    strategy['avg_pnl'] = strategy['total_pnl'] / strategy['total_positions']
            
            return list(strategy_performance.values())
            
        except Exception as e:
            logger.error(f"Error getting strategy performance: {e}")
            raise
