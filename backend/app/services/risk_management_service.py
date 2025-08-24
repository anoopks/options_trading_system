import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, func, desc
from decimal import Decimal

from ..models.enhanced_models import User, EnhancedPosition, TradeHistory, DailyPnL
from ..database.connection import get_db

logger = logging.getLogger(__name__)

class RiskManagementService:
    """Service for comprehensive risk management and monitoring"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def check_position_limits(self, user_id: int, new_position_value: float) -> Dict:
        """Check if new position violates position limits"""
        try:
            user = self.db.query(User).filter(User.id == user_id).first()
            if not user:
                raise ValueError("User not found")
            
            # Get current positions
            current_positions = self.db.query(EnhancedPosition).filter(
                and_(
                    EnhancedPosition.user_id == user_id,
                    EnhancedPosition.status == 'OPEN'
                )
            ).all()
            
            # Calculate current exposure
            current_exposure = sum(float(pos.current_price * pos.quantity) for pos in current_positions)
            total_exposure = current_exposure + new_position_value
            
            # Check max position size
            max_position_violation = new_position_value > user.max_position_size
            
            # Check portfolio concentration
            portfolio_concentration = (total_exposure / user.balance * 100) if user.balance > 0 else 0
            concentration_violation = portfolio_concentration > 70  # 70% threshold
            
            # Check margin utilization
            total_margin_used = sum(float(pos.margin_used) for pos in current_positions)
            new_total_margin = total_margin_used + new_position_value
            margin_utilization = (new_total_margin / user.balance * 100) if user.balance > 0 else 0
            margin_violation = margin_utilization > 80  # 80% threshold
            
            return {
                'position_allowed': not any([max_position_violation, concentration_violation, margin_violation]),
                'max_position_violation': max_position_violation,
                'concentration_violation': concentration_violation,
                'margin_violation': margin_violation,
                'current_exposure': current_exposure,
                'total_exposure': total_exposure,
                'portfolio_concentration': portfolio_concentration,
                'margin_utilization': margin_utilization,
                'max_position_size': user.max_position_size,
                'daily_loss_limit': user.daily_loss_limit
            }
            
        except Exception as e:
            logger.error(f"Error checking position limits: {e}")
            raise
    
    def check_daily_loss_limit(self, user_id: int) -> Dict:
        """Check if user has exceeded daily loss limit"""
        try:
            user = self.db.query(User).filter(User.id == user_id).first()
            if not user:
                raise ValueError("User not found")
            
            # Get today's P&L
            today = date.today()
            daily_pnl = self.db.query(DailyPnL).filter(
                and_(
                    DailyPnL.user_id == user_id,
                    DailyPnL.date == today
                )
            ).first()
            
            if not daily_pnl:
                return {
                    'limit_exceeded': False,
                    'current_loss': 0,
                    'daily_limit': user.daily_loss_limit,
                    'remaining_limit': user.daily_loss_limit
                }
            
            current_loss = abs(daily_pnl.total_pnl) if daily_pnl.total_pnl < 0 else 0
            limit_exceeded = current_loss > user.daily_loss_limit
            remaining_limit = max(0, user.daily_loss_limit - current_loss)
            
            return {
                'limit_exceeded': limit_exceeded,
                'current_loss': current_loss,
                'daily_limit': user.daily_loss_limit,
                'remaining_limit': remaining_limit,
                'limit_utilization': (current_loss / user.daily_loss_limit * 100) if user.daily_loss_limit > 0 else 0
            }
            
        except Exception as e:
            logger.error(f"Error checking daily loss limit: {e}")
            raise
    
    def calculate_portfolio_risk_metrics(self, user_id: int) -> Dict:
        """Calculate comprehensive portfolio risk metrics"""
        try:
            user = self.db.query(User).filter(User.id == user_id).first()
            if not user:
                raise ValueError("User not found")
            
            # Get all open positions
            positions = self.db.query(EnhancedPosition).filter(
                and_(
                    EnhancedPosition.user_id == user_id,
                    EnhancedPosition.status == 'OPEN'
                )
            ).all()
            
            if not positions:
                return {
                    'total_positions': 0,
                    'total_exposure': 0,
                    'portfolio_concentration': 0,
                    'margin_utilization': 0,
                    'risk_level': 'LOW',
                    'var_95': 0,
                    'max_drawdown': 0,
                    'beta': 0,
                    'correlation': 0
                }
            
            # Calculate basic metrics
            total_positions = len(positions)
            total_exposure = sum(float(pos.current_price * pos.quantity) for pos in positions)
            total_margin_used = sum(float(pos.margin_used) for pos in positions)
            
            # Portfolio concentration
            portfolio_concentration = (total_exposure / user.balance * 100) if user.balance > 0 else 0
            
            # Margin utilization
            margin_utilization = (total_margin_used / user.balance * 100) if user.balance > 0 else 0
            
            # Calculate Value at Risk (VaR) - simplified
            position_values = [float(pos.current_price * pos.quantity) for pos in positions]
            var_95 = self._calculate_var_95(position_values)
            
            # Calculate max drawdown from recent trades
            max_drawdown = self._calculate_max_drawdown(user_id)
            
            # Calculate portfolio beta (simplified)
            beta = self._calculate_portfolio_beta(positions)
            
            # Calculate correlation
            correlation = self._calculate_portfolio_correlation(positions)
            
            # Determine risk level
            risk_level = self._determine_risk_level(
                portfolio_concentration, margin_utilization, var_95, max_drawdown
            )
            
            return {
                'total_positions': total_positions,
                'total_exposure': total_exposure,
                'portfolio_concentration': portfolio_concentration,
                'margin_utilization': margin_utilization,
                'risk_level': risk_level,
                'var_95': var_95,
                'max_drawdown': max_drawdown,
                'beta': beta,
                'correlation': correlation,
                'available_margin': user.balance - total_margin_used,
                'max_position_size': user.max_position_size,
                'daily_loss_limit': user.daily_loss_limit
            }
            
        except Exception as e:
            logger.error(f"Error calculating portfolio risk metrics: {e}")
            raise
    
    def generate_risk_alerts(self, user_id: int) -> List[Dict]:
        """Generate risk alerts based on current portfolio status"""
        try:
            alerts = []
            
            # Check position limits
            position_check = self.check_position_limits(user_id, 0)
            if position_check['concentration_violation']:
                alerts.append({
                    'type': 'HIGH_CONCENTRATION',
                    'severity': 'HIGH',
                    'message': f"Portfolio concentration is {position_check['portfolio_concentration']:.1f}% - consider diversification",
                    'data': {
                        'concentration': position_check['portfolio_concentration'],
                        'threshold': 70
                    }
                })
            
            if position_check['margin_violation']:
                alerts.append({
                    'type': 'HIGH_MARGIN_UTILIZATION',
                    'severity': 'CRITICAL',
                    'message': f"Margin utilization is {position_check['margin_utilization']:.1f}% - approaching limit",
                    'data': {
                        'utilization': position_check['margin_utilization'],
                        'threshold': 80
                    }
                })
            
            # Check daily loss limit
            loss_check = self.check_daily_loss_limit(user_id)
            if loss_check['limit_exceeded']:
                alerts.append({
                    'type': 'DAILY_LOSS_LIMIT_EXCEEDED',
                    'severity': 'CRITICAL',
                    'message': f"Daily loss limit exceeded: ₹{loss_check['current_loss']:,.2f}",
                    'data': {
                        'current_loss': loss_check['current_loss'],
                        'daily_limit': loss_check['daily_limit']
                    }
                })
            elif loss_check['limit_utilization'] > 80:
                alerts.append({
                    'type': 'DAILY_LOSS_LIMIT_WARNING',
                    'severity': 'MEDIUM',
                    'message': f"Daily loss limit utilization: {loss_check['limit_utilization']:.1f}%",
                    'data': {
                        'utilization': loss_check['limit_utilization'],
                        'remaining': loss_check['remaining_limit']
                    }
                })
            
            # Check for large positions
            large_positions = self._check_large_positions(user_id)
            for position in large_positions:
                alerts.append({
                    'type': 'LARGE_POSITION',
                    'severity': 'MEDIUM',
                    'message': f"Large position in {position['symbol']} {position['option_type']}: ₹{position['value']:,.2f}",
                    'data': position
                })
            
            # Check for concentrated exposure
            concentrated_exposure = self._check_concentrated_exposure(user_id)
            if concentrated_exposure:
                alerts.append({
                    'type': 'CONCENTRATED_EXPOSURE',
                    'severity': 'HIGH',
                    'message': f"High exposure to {concentrated_exposure['symbol']}: {concentrated_exposure['percentage']:.1f}% of portfolio",
                    'data': concentrated_exposure
                })
            
            return alerts
            
        except Exception as e:
            logger.error(f"Error generating risk alerts: {e}")
            raise
    
    def apply_risk_controls(self, user_id: int, action: str, data: Dict) -> Dict:
        """Apply risk control measures"""
        try:
            if action == 'REDUCE_POSITION':
                return self._reduce_position(user_id, data)
            elif action == 'INCREASE_MARGIN':
                return self._increase_margin(user_id, data)
            elif action == 'CLOSE_POSITIONS':
                return self._close_positions(user_id, data)
            else:
                raise ValueError(f"Unsupported risk control action: {action}")
                
        except Exception as e:
            logger.error(f"Error applying risk controls: {e}")
            raise
    
    def _calculate_var_95(self, position_values: List[float]) -> float:
        """Calculate 95% Value at Risk (simplified)"""
        try:
            if not position_values:
                return 0
            
            # Simplified VaR calculation
            # In a real system, you'd use historical simulation or Monte Carlo
            total_value = sum(position_values)
            volatility = 0.2  # Assume 20% volatility
            var_95 = total_value * volatility * 1.645  # 95% confidence interval
            
            return var_95
            
        except Exception as e:
            logger.error(f"Error calculating VaR: {e}")
            return 0
    
    def _calculate_max_drawdown(self, user_id: int) -> float:
        """Calculate maximum drawdown from recent trades"""
        try:
            # Get recent trade history
            recent_trades = self.db.query(TradeHistory).filter(
                and_(
                    TradeHistory.user_id == user_id,
                    TradeHistory.close_date >= date.today() - timedelta(days=30)
                )
            ).order_by(TradeHistory.close_date).all()
            
            if not recent_trades:
                return 0
            
            # Calculate cumulative P&L
            cumulative_pnl = []
            running_total = 0
            
            for trade in recent_trades:
                running_total += float(trade.net_pnl or 0)
                cumulative_pnl.append(running_total)
            
            # Calculate max drawdown
            peak = cumulative_pnl[0]
            max_drawdown = 0
            
            for value in cumulative_pnl:
                if value > peak:
                    peak = value
                current_drawdown = peak - value
                if current_drawdown > max_drawdown:
                    max_drawdown = current_drawdown
            
            return max_drawdown
            
        except Exception as e:
            logger.error(f"Error calculating max drawdown: {e}")
            return 0
    
    def _calculate_portfolio_beta(self, positions: List[EnhancedPosition]) -> float:
        """Calculate portfolio beta (simplified)"""
        try:
            if not positions:
                return 0
            
            # Simplified beta calculation
            # In a real system, you'd use market data and regression
            total_value = sum(float(pos.current_price * pos.quantity) for pos in positions)
            
            # Weighted average beta (assuming different betas for different option types)
            weighted_beta = 0
            for pos in positions:
                if pos.option_type == 'CE':
                    beta = 0.8  # Call options have positive beta
                else:
                    beta = -0.8  # Put options have negative beta
                
                position_value = float(pos.current_price * pos.quantity)
                weight = position_value / total_value
                weighted_beta += beta * weight
            
            return weighted_beta
            
        except Exception as e:
            logger.error(f"Error calculating portfolio beta: {e}")
            return 0
    
    def _calculate_portfolio_correlation(self, positions: List[EnhancedPosition]) -> float:
        """Calculate portfolio correlation (simplified)"""
        try:
            if len(positions) < 2:
                return 0
            
            # Simplified correlation calculation
            # In a real system, you'd use historical price data
            symbols = list(set(pos.symbol for pos in positions))
            
            if len(symbols) == 1:
                return 1.0  # Perfect correlation for single symbol
            elif len(symbols) == 2:
                return 0.3  # Moderate correlation for different symbols
            else:
                return 0.1  # Low correlation for diversified portfolio
                
        except Exception as e:
            logger.error(f"Error calculating portfolio correlation: {e}")
            return 0
    
    def _determine_risk_level(self, concentration: float, margin_util: float, var_95: float, max_dd: float) -> str:
        """Determine overall portfolio risk level"""
        try:
            risk_score = 0
            
            # Portfolio concentration (0-100 points)
            if concentration > 80:
                risk_score += 100
            elif concentration > 60:
                risk_score += 60
            elif concentration > 40:
                risk_score += 30
            elif concentration > 20:
                risk_score += 10
            
            # Margin utilization (0-100 points)
            if margin_util > 90:
                risk_score += 100
            elif margin_util > 80:
                risk_score += 80
            elif margin_util > 60:
                risk_score += 50
            elif margin_util > 40:
                risk_score += 20
            
            # VaR (0-50 points)
            if var_95 > 100000:
                risk_score += 50
            elif var_95 > 50000:
                risk_score += 30
            elif var_95 > 25000:
                risk_score += 15
            
            # Max drawdown (0-50 points)
            if max_dd > 50000:
                risk_score += 50
            elif max_dd > 25000:
                risk_score += 30
            elif max_dd > 10000:
                risk_score += 15
            
            # Determine risk level
            if risk_score >= 200:
                return 'CRITICAL'
            elif risk_score >= 150:
                return 'HIGH'
            elif risk_score >= 100:
                return 'MEDIUM'
            elif risk_score >= 50:
                return 'LOW'
            else:
                return 'VERY_LOW'
                
        except Exception as e:
            logger.error(f"Error determining risk level: {e}")
            return 'UNKNOWN'
    
    def _check_large_positions(self, user_id: int) -> List[Dict]:
        """Check for unusually large positions"""
        try:
            user = self.db.query(User).filter(User.id == user_id).first()
            if not user:
                return []
            
            # Get positions larger than 20% of max position size
            threshold = user.max_position_size * 0.2
            
            large_positions = self.db.query(EnhancedPosition).filter(
                and_(
                    EnhancedPosition.user_id == user_id,
                    EnhancedPosition.status == 'OPEN',
                    func.abs(EnhancedPosition.current_price * EnhancedPosition.quantity) > threshold
                )
            ).all()
            
            return [{
                'symbol': pos.symbol,
                'option_type': pos.option_type,
                'strike_price': float(pos.strike_price),
                'quantity': pos.quantity,
                'value': float(pos.current_price * pos.quantity),
                'percentage_of_limit': (float(pos.current_price * pos.quantity) / user.max_position_size * 100)
            } for pos in large_positions]
            
        except Exception as e:
            logger.error(f"Error checking large positions: {e}")
            return []
    
    def _check_concentrated_exposure(self, user_id: int) -> Optional[Dict]:
        """Check for concentrated exposure to single symbol"""
        try:
            user = self.db.query(User).filter(User.id == user_id).first()
            if not user:
                return None
            
            # Get total portfolio value
            total_value = user.balance
            
            # Check exposure by symbol
            symbol_exposure = self.db.query(
                EnhancedPosition.symbol,
                func.sum(EnhancedPosition.current_price * EnhancedPosition.quantity).label('total_exposure')
            ).filter(
                and_(
                    EnhancedPosition.user_id == user_id,
                    EnhancedPosition.status == 'OPEN'
                )
            ).group_by(EnhancedPosition.symbol).all()
            
            for symbol, exposure in symbol_exposure:
                exposure_value = float(exposure)
                percentage = (exposure_value / total_value * 100) if total_value > 0 else 0
                
                if percentage > 50:  # More than 50% in single symbol
                    return {
                        'symbol': symbol,
                        'exposure': exposure_value,
                        'percentage': percentage,
                        'threshold': 50
                    }
            
            return None
            
        except Exception as e:
            logger.error(f"Error checking concentrated exposure: {e}")
            return None
    
    def _reduce_position(self, user_id: int, data: Dict) -> Dict:
        """Reduce position size to meet risk limits"""
        try:
            position_id = data['position_id']
            reduction_amount = data['reduction_amount']
            
            position = self.db.query(EnhancedPosition).filter(
                and_(
                    EnhancedPosition.id == position_id,
                    EnhancedPosition.user_id == user_id
                )
            ).first()
            
            if not position:
                raise ValueError("Position not found")
            
            # Reduce position
            current_value = float(position.current_price * position.quantity)
            new_value = max(0, current_value - reduction_amount)
            
            if new_value == 0:
                position.status = 'CLOSED'
            else:
                # Adjust quantity proportionally
                reduction_ratio = new_value / current_value
                position.quantity = int(position.quantity * reduction_ratio)
            
            self.db.commit()
            
            return {
                'action': 'POSITION_REDUCED',
                'position_id': position_id,
                'reduction_amount': reduction_amount,
                'new_value': new_value,
                'status': 'SUCCESS'
            }
            
        except Exception as e:
            logger.error(f"Error reducing position: {e}")
            self.db.rollback()
            raise
    
    def _increase_margin(self, user_id: int, data: Dict) -> Dict:
        """Increase available margin for user"""
        try:
            user = self.db.query(User).filter(User.id == user_id).first()
            if not user:
                raise ValueError("User not found")
            
            increase_amount = data['increase_amount']
            user.balance += increase_amount
            user.updated_at = datetime.now()
            
            self.db.commit()
            
            return {
                'action': 'MARGIN_INCREASED',
                'user_id': user_id,
                'increase_amount': increase_amount,
                'new_balance': user.balance,
                'status': 'SUCCESS'
            }
            
        except Exception as e:
            logger.error(f"Error increasing margin: {e}")
            self.db.rollback()
            raise
    
    def _close_positions(self, user_id: int, data: Dict) -> Dict:
        """Close positions to meet risk limits"""
        try:
            symbol = data.get('symbol')
            option_type = data.get('option_type')
            
            query = self.db.query(EnhancedPosition).filter(
                and_(
                    EnhancedPosition.user_id == user_id,
                    EnhancedPosition.status == 'OPEN'
                )
            )
            
            if symbol:
                query = query.filter(EnhancedPosition.symbol == symbol)
            if option_type:
                query = query.filter(EnhancedPosition.option_type == option_type)
            
            positions = query.all()
            
            closed_count = 0
            total_value = 0
            
            for position in positions:
                position.status = 'CLOSED'
                position.close_date = datetime.now()
                closed_count += 1
                total_value += float(position.current_price * position.quantity)
            
            self.db.commit()
            
            return {
                'action': 'POSITIONS_CLOSED',
                'user_id': user_id,
                'closed_count': closed_count,
                'total_value': total_value,
                'status': 'SUCCESS'
            }
            
        except Exception as e:
            logger.error(f"Error closing positions: {e}")
            self.db.rollback()
            raise
