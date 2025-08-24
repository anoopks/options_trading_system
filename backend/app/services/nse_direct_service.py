"""
NSE Direct Service

This service fetches options chain data directly from NSE endpoints
without storing it in the database. This eliminates the need for
complex database tables and constraint management.

Supports both Index and Equity symbols with proper endpoint handling.
"""

import logging
import requests
import json
from typing import Dict, List, Optional, Any
from datetime import datetime, date
from decimal import Decimal
import time

logger = logging.getLogger(__name__)

class NSEDirectService:
    """Service for direct NSE data fetching without database storage."""
    
    def __init__(self):
        self.session = requests.Session()
        self._setup_nse_session()
    
    def _setup_nse_session(self):
        """Setup NSE session with proper headers and cookies."""
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Referer': 'https://www.nseindia.com/option-chain',
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-origin',
            'Cache-Control': 'no-cache',
            'Pragma': 'no-cache',
            'sec-ch-ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"macOS"',
            'Upgrade-Insecure-Requests': '1',
        })
        
        # Get initial cookies from NSE homepage
        try:
            logger.info("Establishing NSE session...")
            response = self.session.get('https://www.nseindia.com/', timeout=15)
            if response.status_code == 200:
                logger.info("Successfully established NSE session")
            else:
                logger.warning(f"NSE homepage returned status {response.status_code}")
                
            # Also try to access the option chain page to get additional cookies
            time.sleep(1)
            option_chain_response = self.session.get('https://www.nseindia.com/option-chain', timeout=15)
            if option_chain_response.status_code == 200:
                logger.info("Successfully accessed NSE option chain page")
            else:
                logger.warning(f"NSE option chain page returned status {option_chain_response.status_code}")
                
        except Exception as e:
            logger.warning(f"Could not establish NSE session: {e}")
    
    def get_symbol_type(self, symbol: str) -> str:
        """Determine if a symbol is an Index or Equity symbol."""
        # Standard NSE indices
        index_symbols = ['NIFTY', 'BANKNIFTY', 'FINNIFTY', 'MIDCPNIFTY', 'SENSEX', 'BANKEX']
        
        if symbol.upper() in index_symbols:
            return 'Indices'
        else:
            return 'Equity'
    
    def get_contract_info(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get contract information (expiry dates and strike prices) for a symbol.
        
        This replaces the need for expiries and strikes tables.
        """
        try:
            logger.info(f"Fetching contract info for {symbol}")
            
            url = f"https://www.nseindia.com/api/option-chain-contract-info?symbol={symbol}"
            response = self.session.get(url, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"Successfully fetched contract info for {symbol}")
                return data
            else:
                logger.error(f"Failed to fetch contract info for {symbol}: {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"Error fetching contract info for {symbol}: {e}")
            return None
    
    def get_options_chain(self, symbol: str, expiry_date: str, strike_price: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Get options chain data directly from NSE for a specific symbol and expiry.
        
        Args:
            symbol: The symbol (e.g., NIFTY, BANKNIFTY, ABB)
            expiry_date: Expiry date in DD-MMM-YYYY format (e.g., 21-Aug-2025)
            strike_price: Optional strike price for specific strike data
            
        This replaces the need for options_chains table.
        """
        try:
            logger.info(f"Fetching options chain for {symbol} expiry {expiry_date} strike {strike_price}")
            
            # Convert expiry date to NSE format (DD-MMM-YYYY)
            if isinstance(expiry_date, date):
                expiry_str = expiry_date.strftime('%d-%b-%Y')
            elif isinstance(expiry_date, str):
                # Try to parse and convert
                try:
                    parsed_date = datetime.strptime(expiry_date, '%Y-%m-%d').date()
                    expiry_str = parsed_date.strftime('%d-%b-%Y')
                except ValueError:
                    expiry_str = expiry_date
            else:
                expiry_str = str(expiry_date)
            
            # Use the new NSE API endpoint
            url = "https://www.nseindia.com/api/option-chain-v3"
            
            params = {
                "type": "Indices" if self.get_symbol_type(symbol) == 'Indices' else "Equity",
                "symbol": symbol,
                "expiry": expiry_str
            }
            
            # Add strike price if provided
            if strike_price:
                params["strike"] = strike_price
            
            response = self.session.get(url, params=params, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"Successfully fetched options chain for {symbol} expiry {expiry_date}")
                return data
            else:
                logger.error(f"Failed to fetch options chain for {symbol} expiry {expiry_date}: {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"Error fetching options chain for {symbol} expiry {expiry_date}: {e}")
            return None
    
    def get_underlying_value(self, symbol: str) -> Optional[float]:
        """
        Get current underlying value for a symbol.
        
        This can be extracted from options chain data or fetched separately.
        """
        try:
            # Try to get from options chain first
            # Use a recent expiry date
            contract_info = self.get_contract_info(symbol)
            if contract_info and 'expiryDates' in contract_info and contract_info['expiryDates']:
                # Use the first available expiry
                first_expiry = contract_info['expiryDates'][0]
                options_data = self.get_options_chain(symbol, first_expiry)
                
                if options_data and 'records' in options_data and 'underlyingValue' in options_data['records']:
                    underlying_value = options_data['records']['underlyingValue']
                    logger.info(f"Underlying value for {symbol}: {underlying_value}")
                    return float(underlying_value)
            
            logger.warning(f"Could not fetch underlying value for {symbol}")
            return None
            
        except Exception as e:
            logger.error(f"Error fetching underlying value for {symbol}: {e}")
            return None
    
    def get_symbols_list(self) -> List[Dict[str, Any]]:
        """
        Get list of available symbols from NSE.
        
        Returns both Index and Equity symbols.
        """
        try:
            # For Index symbols, return the standard NSE indices
            index_symbols = [
                {'symbol': 'NIFTY', 'name': 'NIFTY 50', 'type': 'Indices', 'category': 'Index'},
                {'symbol': 'BANKNIFTY', 'name': 'BANK NIFTY', 'type': 'Indices', 'category': 'Index'},
                {'symbol': 'FINNIFTY', 'name': 'FINANCIAL NIFTY', 'type': 'Indices', 'category': 'Index'},
                {'symbol': 'MIDCPNIFTY', 'name': 'MIDCAP NIFTY', 'type': 'Indices', 'category': 'Index'},
                {'symbol': 'SENSEX', 'name': 'SENSEX', 'type': 'Indices', 'category': 'Index'},
                {'symbol': 'BANKEX', 'name': 'BANKEX', 'type': 'Indices', 'category': 'Index'}
            ]
            
            # For Equity symbols, fetch from NSE master quote API
            equity_symbols = []
            try:
                equity_response = self.session.get('https://www.nseindia.com/api/master-quote', timeout=15)
                if equity_response.status_code == 200:
                    equity_data = equity_response.json()
                    
                    # The API returns a list of equity symbols
                    if isinstance(equity_data, list):
                        for symbol in equity_data:
                            if isinstance(symbol, str) and symbol.strip():
                                equity_symbols.append({
                                    'symbol': symbol.strip(),
                                    'name': symbol.strip(),
                                    'type': 'Equity',
                                    'category': 'Equity'
                                })
                        logger.info(f"Successfully fetched {len(equity_symbols)} equity symbols from NSE")
                    else:
                        logger.warning(f"Unexpected equity data format: {type(equity_data)}")
                        
                else:
                    logger.warning(f"Failed to fetch equity symbols: {equity_response.status_code}")
                    
            except Exception as e:
                logger.warning(f"Could not fetch equity symbols: {e}")
                # Fallback to common equity symbols
                common_equities = ['RELIANCE', 'TCS', 'HDFC', 'INFY', 'ICICIBANK', 'HINDUNILVR', 'ITC', 'SBIN', 'BHARTIARTL', 'AXISBANK']
                for eq_symbol in common_equities:
                    equity_symbols.append({
                        'symbol': eq_symbol,
                        'name': eq_symbol,
                        'type': 'Equity',
                        'category': 'Equity'
                    })
                logger.info(f"Using fallback equity symbols: {len(equity_symbols)} symbols")
            
            all_symbols = index_symbols + equity_symbols
            logger.info(f"Returning {len(all_symbols)} symbols: {len(index_symbols)} indices, {len(equity_symbols)} equities")
            return all_symbols
            
        except Exception as e:
            logger.error(f"Error getting symbols list: {e}")
            return []
    
    def format_options_chain_for_ui(self, symbol: str, expiry_date: str, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format raw NSE data for frontend consumption.
        
        This transforms the complex NSE response into a clean, UI-friendly format
        similar to the professional NSE options chain interface.
        Groups options by strike price for proper display.
        """
        try:
            if not raw_data or 'records' not in raw_data:
                return {'error': 'Invalid data received from NSE'}
            
            records = raw_data['records']
            
            # Extract basic info
            formatted_data = {
                'symbol': symbol,
                'expiry_date': expiry_date,
                'underlying_value': records.get('underlyingValue', 0),
                'timestamp': datetime.now().isoformat(),
                'data_source': 'NSE',
                'symbol_type': self.get_symbol_type(symbol),
                'options_by_strike': []
            }
            
            # Group options by strike price
            strike_groups = {}
            
            # Process options data - NSE returns data with separate PE and CE objects
            if 'data' in records:
                for option_data in records['data']:
                    strike_price = option_data.get('strikePrice', 0)
                    
                    if strike_price not in strike_groups:
                        strike_groups[strike_price] = {
                            'strike_price': strike_price,
                            'call_option': None,
                            'put_option': None
                        }
                    
                    # Process CE (Call) option
                    if 'CE' in option_data:
                        ce_data = option_data['CE']
                        strike_groups[strike_price]['call_option'] = {
                            'open_interest': ce_data.get('openInterest', 0),
                            'change_in_oi': ce_data.get('changeinOpenInterest', 0),
                            'volume': ce_data.get('totalTradedVolume', 0),
                            'implied_volatility': ce_data.get('impliedVolatility', 0),
                            'last_price': ce_data.get('lastPrice', 0),
                            'change': ce_data.get('change', 0),
                            'change_percent': ce_data.get('pchange', 0),
                            'bid_quantity': ce_data.get('buyQuantity1', 0),
                            'bid_price': ce_data.get('buyPrice1', 0),
                            'ask_price': ce_data.get('sellPrice1', 0),
                            'ask_quantity': ce_data.get('sellQuantity1', 0),
                            'total_buy_quantity': ce_data.get('totalBuyQuantity', 0),
                            'total_sell_quantity': ce_data.get('totalSellQuantity', 0),
                            'identifier': ce_data.get('identifier', ''),
                            'delta': ce_data.get('delta', 0),
                            'gamma': ce_data.get('gamma', 0),
                            'theta': ce_data.get('theta', 0),
                            'vega': ce_data.get('vega', 0)
                        }
                    
                    # Process PE (Put) option
                    if 'PE' in option_data:
                        pe_data = option_data['PE']
                        strike_groups[strike_price]['put_option'] = {
                            'bid_quantity': pe_data.get('buyQuantity1', 0),
                            'bid_price': pe_data.get('buyPrice1', 0),
                            'ask_price': pe_data.get('sellPrice1', 0),
                            'ask_quantity': pe_data.get('sellQuantity1', 0),
                            'change': pe_data.get('change', 0),
                            'change_percent': pe_data.get('pchange', 0),
                            'last_price': pe_data.get('lastPrice', 0),
                            'implied_volatility': pe_data.get('impliedVolatility', 0),
                            'volume': pe_data.get('totalTradedVolume', 0),
                            'change_in_oi': pe_data.get('changeinOpenInterest', 0),
                            'open_interest': pe_data.get('openInterest', 0),
                            'total_buy_quantity': pe_data.get('totalBuyQuantity', 0),
                            'total_sell_quantity': pe_data.get('totalSellQuantity', 0),
                            'identifier': pe_data.get('identifier', ''),
                            'delta': pe_data.get('delta', 0),
                            'gamma': pe_data.get('gamma', 0),
                            'theta': pe_data.get('theta', 0),
                            'vega': pe_data.get('vega', 0)
                        }
            
            # Convert grouped data to sorted list
            sorted_strikes = sorted(strike_groups.keys())
            for strike_price in sorted_strikes:
                formatted_data['options_by_strike'].append(strike_groups[strike_price])
            
            logger.info(f"Formatted options chain data for {symbol} {expiry_date}: {len(formatted_data['options_by_strike'])} strike prices")
            return formatted_data
            
        except Exception as e:
            logger.error(f"Error formatting options chain data: {e}")
            return {'error': f'Error formatting data: {str(e)}'}
    
    def get_formatted_options_chain(self, symbol: str, expiry_date: str, strike_price: Optional[str] = None) -> Dict[str, Any]:
        """
        Get formatted options chain data ready for UI consumption.
        
        This is the main method that frontend should call.
        """
        try:
            # Fetch raw data from NSE
            raw_data = self.get_options_chain(symbol, expiry_date, strike_price)
            
            if not raw_data:
                return {'error': 'Failed to fetch data from NSE'}
            
            # Format for UI
            formatted_data = self.format_options_chain_for_ui(symbol, expiry_date, raw_data)
            
            return formatted_data
            
        except Exception as e:
            logger.error(f"Error getting formatted options chain: {e}")
            return {'error': f'Error fetching data: {str(e)}'}


def get_nse_direct_service() -> NSEDirectService:
    """Get an NSE Direct Service instance."""
    return NSEDirectService()
