import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, func, desc, text
import pandas as pd
import numpy as np

from ..models.enhanced_models import TradeHistory, User
from ..database.connection import get_db

logger = logging.getLogger(__name__)

class BacktestingService:
    """Service for backtesting options strategies"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def backtest_strategy(self, strategy_config: Dict, start_date: date, end_date: date) -> Dict:
        """Backtest a strategy over a historical period"""
        try:
            strategy_type = strategy_config['strategy_type']
            
            if strategy_type == 'BULL_CALL_SPREAD':
                return self._backtest_bull_call_spread(strategy_config, start_date, end_date)
            elif strategy_type == 'BEAR_PUT_SPREAD':
                return self._backtest_bear_put_spread(strategy_config, start_date, end_date)
            elif strategy_type == 'LONG_STRADDLE':
                return self._backtest_long_straddle(strategy_config, start_date, end_date)
            elif strategy_type == 'IRON_CONDOR':
                return self._backtest_iron_condor(strategy_config, start_date, end_date)
            else:
                raise ValueError(f"Unsupported strategy type: {strategy_type}")
                
        except Exception as e:
            logger.error(f"Error in strategy backtesting: {e}")
            raise
    
    def _backtest_bull_call_spread(self, config: Dict, start_date: date, end_date: date) -> Dict:
        """Backtest Bull Call Spread strategy"""
        try:
            symbol = config['symbol']
            lower_strike = config['lower_strike']
            upper_strike = config['upper_strike']
            quantity = config.get('quantity', 50)
            
            # Get historical data for both options
            lower_call_data = self._get_historical_option_data(
                symbol, lower_strike, 'CE', start_date, end_date
            )
            upper_call_data = self._get_historical_option_data(
                symbol, upper_strike, 'CE', start_date, end_date
            )
            
            if not lower_call_data or not upper_call_data:
                raise ValueError("Insufficient historical data for backtesting")
            
            # Calculate daily P&L
            daily_pnl = []
            entry_cost = None
            
            for date_key in sorted(lower_call_data.keys()):
                if date_key in upper_call_data:
                    lower_price = lower_call_data[date_key]['last_traded_price']
                    upper_price = upper_call_data[date_key]['last_traded_price']
                    
                    if entry_cost is None:
                        # Entry day
                        entry_cost = (lower_price - upper_price) * quantity
                        daily_pnl.append({
                            'date': date_key,
                            'pnl': 0,
                            'cumulative_pnl': 0,
                            'position_value': entry_cost
                        })
                    else:
                        # Calculate current position value
                        current_value = (lower_price - upper_price) * quantity
                        daily_pnl_change = current_value - entry_cost
                        
                        daily_pnl.append({
                            'date': date_key,
                            'pnl': daily_pnl_change,
                            'cumulative_pnl': daily_pnl_change,
                            'position_value': current_value
                        })
            
            # Calculate performance metrics
            performance_metrics = self._calculate_performance_metrics(daily_pnl)
            
            return {
                'strategy': 'BULL_CALL_SPREAD',
                'symbol': symbol,
                'lower_strike': lower_strike,
                'upper_strike': upper_strike,
                'quantity': quantity,
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'entry_cost': entry_cost,
                'daily_pnl': daily_pnl,
                'performance_metrics': performance_metrics
            }
            
        except Exception as e:
            logger.error(f"Error backtesting bull call spread: {e}")
            raise
    
    def _backtest_bear_put_spread(self, config: Dict, start_date: date, end_date: date) -> Dict:
        """Backtest Bear Put Spread strategy"""
        try:
            symbol = config['symbol']
            lower_strike = config['lower_strike']
            upper_strike = config['upper_strike']
            quantity = config.get('quantity', 50)
            
            # Get historical data for both options
            lower_put_data = self._get_historical_option_data(
                symbol, lower_strike, 'PE', start_date, end_date
            )
            upper_put_data = self._get_historical_option_data(
                symbol, upper_strike, 'PE', start_date, end_date
            )
            
            if not lower_put_data or not upper_put_data:
                raise ValueError("Insufficient historical data for backtesting")
            
            # Calculate daily P&L
            daily_pnl = []
            entry_cost = None
            
            for date_key in sorted(lower_put_data.keys()):
                if date_key in upper_put_data:
                    lower_price = lower_put_data[date_key]['last_traded_price']
                    upper_price = upper_put_data[date_key]['last_traded_price']
                    
                    if entry_cost is None:
                        # Entry day
                        entry_cost = (upper_price - lower_price) * quantity
                        daily_pnl.append({
                            'date': date_key,
                            'pnl': 0,
                            'cumulative_pnl': 0,
                            'position_value': entry_cost
                        })
                    else:
                        # Calculate current position value
                        current_value = (upper_price - lower_price) * quantity
                        daily_pnl_change = current_value - entry_cost
                        
                        daily_pnl.append({
                            'date': date_key,
                            'pnl': daily_pnl_change,
                            'cumulative_pnl': daily_pnl_change,
                            'position_value': current_value
                        })
            
            # Calculate performance metrics
            performance_metrics = self._calculate_performance_metrics(daily_pnl)
            
            return {
                'strategy': 'BEAR_PUT_SPREAD',
                'symbol': symbol,
                'lower_strike': lower_strike,
                'upper_strike': upper_strike,
                'quantity': quantity,
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'entry_cost': entry_cost,
                'daily_pnl': daily_pnl,
                'performance_metrics': performance_metrics
            }
            
        except Exception as e:
            logger.error(f"Error backtesting bear put spread: {e}")
            raise
    
    def _backtest_long_straddle(self, config: Dict, start_date: date, end_date: date) -> Dict:
        """Backtest Long Straddle strategy"""
        try:
            symbol = config['symbol']
            strike_price = config['strike_price']
            quantity = config.get('quantity', 50)
            
            # Get historical data for both options
            call_data = self._get_historical_option_data(
                symbol, strike_price, 'CE', start_date, end_date
            )
            put_data = self._get_historical_option_data(
                symbol, strike_price, 'PE', start_date, end_date
            )
            
            if not call_data or not put_data:
                raise ValueError("Insufficient historical data for backtesting")
            
            # Calculate daily P&L
            daily_pnl = []
            entry_cost = None
            
            for date_key in sorted(call_data.keys()):
                if date_key in put_data:
                    call_price = call_data[date_key]['last_traded_price']
                    put_price = put_data[date_key]['last_traded_price']
                    
                    if entry_cost is None:
                        # Entry day
                        entry_cost = (call_price + put_price) * quantity
                        daily_pnl.append({
                            'date': date_key,
                            'pnl': 0,
                            'cumulative_pnl': 0,
                            'position_value': entry_cost
                        })
                    else:
                        # Calculate current position value
                        current_value = (call_price + put_price) * quantity
                        daily_pnl_change = current_value - entry_cost
                        
                        daily_pnl.append({
                            'date': date_key,
                            'pnl': daily_pnl_change,
                            'cumulative_pnl': daily_pnl_change,
                            'position_value': current_value
                        })
            
            # Calculate performance metrics
            performance_metrics = self._calculate_performance_metrics(daily_pnl)
            
            return {
                'strategy': 'LONG_STRADDLE',
                'symbol': symbol,
                'strike_price': strike_price,
                'quantity': quantity,
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'entry_cost': entry_cost,
                'daily_pnl': daily_pnl,
                'performance_metrics': performance_metrics
            }
            
        except Exception as e:
            logger.error(f"Error backtesting long straddle: {e}")
            raise
    
    def _backtest_iron_condor(self, config: Dict, start_date: date, end_date: date) -> Dict:
        """Backtest Iron Condor strategy"""
        try:
            symbol = config['symbol']
            put_spread = config['put_spread']
            call_spread = config['call_spread']
            quantity = config.get('quantity', 50)
            
            # Get historical data for all four options
            put_lower_data = self._get_historical_option_data(
                symbol, put_spread[0], 'PE', start_date, end_date
            )
            put_upper_data = self._get_historical_option_data(
                symbol, put_spread[1], 'PE', start_date, end_date
            )
            call_lower_data = self._get_historical_option_data(
                symbol, call_spread[0], 'CE', start_date, end_date
            )
            call_upper_data = self._get_historical_option_data(
                symbol, call_spread[1], 'CE', start_date, end_date
            )
            
            if not all([put_lower_data, put_upper_data, call_lower_data, call_upper_data]):
                raise ValueError("Insufficient historical data for backtesting")
            
            # Calculate daily P&L
            daily_pnl = []
            entry_credit = None
            
            for date_key in sorted(put_lower_data.keys()):
                if all(date_key in data for data in [put_upper_data, call_lower_data, call_upper_data]):
                    put_lower_price = put_lower_data[date_key]['last_traded_price']
                    put_upper_price = put_upper_data[date_key]['last_traded_price']
                    call_lower_price = call_lower_data[date_key]['last_traded_price']
                    call_upper_price = call_upper_data[date_key]['last_traded_price']
                    
                    if entry_credit is None:
                        # Entry day
                        put_credit = (put_upper_price - put_lower_price) * quantity
                        call_credit = (call_lower_price - call_upper_price) * quantity
                        entry_credit = put_credit + call_credit
                        
                        daily_pnl.append({
                            'date': date_key,
                            'pnl': 0,
                            'cumulative_pnl': 0,
                            'position_value': entry_credit
                        })
                    else:
                        # Calculate current position value
                        current_put_credit = (put_upper_price - put_lower_price) * quantity
                        current_call_credit = (call_lower_price - call_upper_price) * quantity
                        current_value = current_put_credit + current_call_credit
                        daily_pnl_change = current_value - entry_credit
                        
                        daily_pnl.append({
                            'date': date_key,
                            'pnl': daily_pnl_change,
                            'cumulative_pnl': daily_pnl_change,
                            'position_value': current_value
                        })
            
            # Calculate performance metrics
            performance_metrics = self._calculate_performance_metrics(daily_pnl)
            
            return {
                'strategy': 'IRON_CONDOR',
                'symbol': symbol,
                'put_spread': put_spread,
                'call_spread': call_spread,
                'quantity': quantity,
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'entry_credit': entry_credit,
                'daily_pnl': daily_pnl,
                'performance_metrics': performance_metrics
            }
            
        except Exception as e:
            logger.error(f"Error backtesting iron condor: {e}")
            raise
    
    def _get_historical_option_data(self, symbol: str, strike_price: float, option_type: str,
                                  start_date: date, end_date: date) -> Dict:
        """Get historical option data for backtesting"""
        try:
            # This is a simplified implementation
            # In a real system, you'd have historical option price data
            # For now, we'll simulate historical data
            
            historical_data = {}
            current_date = start_date
            
            while current_date <= end_date:
                # Simulate option price movement
                base_price = 50 + (strike_price % 100) / 10
                volatility = 0.3 + (current_date.day % 10) / 100
                time_decay = max(0.1, 1 - (current_date - start_date).days / 30)
                
                # Simulate price with some randomness
                random_factor = 1 + (hash(f"{current_date}{strike_price}") % 20 - 10) / 100
                simulated_price = base_price * volatility * time_decay * random_factor
                
                historical_data[current_date.isoformat()] = {
                    'last_traded_price': max(0.01, simulated_price),
                    'bid_price': max(0.01, simulated_price * 0.95),
                    'ask_price': simulated_price * 1.05,
                    'implied_volatility': volatility,
                    'volume': 100 + (hash(f"{current_date}{strike_price}") % 100)
                }
                
                current_date += timedelta(days=1)
            
            return historical_data
            
        except Exception as e:
            logger.error(f"Error getting historical option data: {e}")
            return {}
    
    def _calculate_performance_metrics(self, daily_pnl: List[Dict]) -> Dict:
        """Calculate comprehensive performance metrics from daily P&L data"""
        try:
            if not daily_pnl:
                return {}
            
            # Extract P&L values
            pnl_values = [day['pnl'] for day in daily_pnl]
            cumulative_pnl = [day['cumulative_pnl'] for day in daily_pnl]
            
            # Basic metrics
            total_return = cumulative_pnl[-1] if cumulative_pnl else 0
            max_profit = max(cumulative_pnl) if cumulative_pnl else 0
            max_loss = min(cumulative_pnl) if cumulative_pnl else 0
            
            # Calculate drawdown
            peak = cumulative_pnl[0]
            drawdown = 0
            max_drawdown = 0
            
            for value in cumulative_pnl:
                if value > peak:
                    peak = value
                current_drawdown = peak - value
                if current_drawdown > max_drawdown:
                    max_drawdown = current_drawdown
            
            # Calculate Sharpe ratio (simplified)
            if len(pnl_values) > 1:
                returns = np.diff(pnl_values)
                sharpe_ratio = np.mean(returns) / np.std(returns) if np.std(returns) > 0 else 0
            else:
                sharpe_ratio = 0
            
            # Calculate win rate
            winning_days = sum(1 for pnl in pnl_values if pnl > 0)
            total_days = len(pnl_values)
            win_rate = (winning_days / total_days * 100) if total_days > 0 else 0
            
            # Calculate average win/loss
            wins = [pnl for pnl in pnl_values if pnl > 0]
            losses = [pnl for pnl in pnl_values if pnl < 0]
            
            avg_win = np.mean(wins) if wins else 0
            avg_loss = np.mean(losses) if losses else 0
            
            # Calculate profit factor
            total_wins = sum(wins) if wins else 0
            total_losses = abs(sum(losses)) if losses else 0
            profit_factor = total_wins / total_losses if total_losses > 0 else float('inf')
            
            return {
                'total_return': total_return,
                'max_profit': max_profit,
                'max_loss': max_loss,
                'max_drawdown': max_drawdown,
                'sharpe_ratio': sharpe_ratio,
                'win_rate': win_rate,
                'total_days': total_days,
                'winning_days': winning_days,
                'losing_days': total_days - winning_days,
                'avg_win': avg_win,
                'avg_loss': avg_loss,
                'profit_factor': profit_factor,
                'risk_reward_ratio': abs(avg_win / avg_loss) if avg_loss > 0 else 0
            }
            
        except Exception as e:
            logger.error(f"Error calculating performance metrics: {e}")
            return {}
    
    def compare_strategies(self, strategies: List[Dict], start_date: date, end_date: date) -> Dict:
        """Compare multiple strategies through backtesting"""
        try:
            comparison_results = {}
            
            for strategy in strategies:
                try:
                    result = self.backtest_strategy(strategy, start_date, end_date)
                    comparison_results[strategy['strategy_type']] = result
                except Exception as e:
                    logger.error(f"Error backtesting strategy {strategy['strategy_type']}: {e}")
                    comparison_results[strategy['strategy_type']] = {'error': str(e)}
            
            # Calculate comparative metrics
            comparative_analysis = self._calculate_comparative_metrics(comparison_results)
            
            return {
                'strategies': comparison_results,
                'comparative_analysis': comparative_analysis,
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error comparing strategies: {e}")
            raise
    
    def _calculate_comparative_metrics(self, strategy_results: Dict) -> Dict:
        """Calculate comparative metrics across strategies"""
        try:
            valid_results = {k: v for k, v in strategy_results.items() if 'error' not in v}
            
            if not valid_results:
                return {}
            
            # Find best and worst performers
            best_strategy = max(valid_results.keys(), 
                              key=lambda x: valid_results[x]['performance_metrics'].get('total_return', 0))
            worst_strategy = min(valid_results.keys(), 
                               key=lambda x: valid_results[x]['performance_metrics'].get('total_return', 0))
            
            # Calculate averages
            total_returns = [result['performance_metrics'].get('total_return', 0) 
                           for result in valid_results.values()]
            sharpe_ratios = [result['performance_metrics'].get('sharpe_ratio', 0) 
                           for result in valid_results.values()]
            win_rates = [result['performance_metrics'].get('win_rate', 0) 
                        for result in valid_results.values()]
            
            return {
                'best_strategy': best_strategy,
                'worst_strategy': worst_strategy,
                'avg_total_return': np.mean(total_returns),
                'avg_sharpe_ratio': np.mean(sharpe_ratios),
                'avg_win_rate': np.mean(win_rates),
                'strategy_count': len(valid_results),
                'performance_ranking': sorted(valid_results.keys(), 
                                           key=lambda x: valid_results[x]['performance_metrics'].get('total_return', 0),
                                           reverse=True)
            }
            
        except Exception as e:
            logger.error(f"Error calculating comparative metrics: {e}")
            return {}
