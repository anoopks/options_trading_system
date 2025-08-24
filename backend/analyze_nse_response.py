#!/usr/bin/env python3
"""
Analyze the complete NSE option-chain-contract-info API response
"""

import requests
import json
import time
from datetime import datetime

def analyze_nse_response():
    """Analyze the complete NSE API response"""
    
    # Create session with proper headers
    session = requests.Session()
    session.headers.update({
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
    
    try:
        print("🔄 Establishing NSE session...")
        
        # Get initial cookies from NSE homepage
        response = session.get('https://www.nseindia.com/', timeout=15)
        if response.status_code == 200:
            print("✅ Successfully established NSE session")
        else:
            print(f"⚠️ NSE homepage returned status {response.status_code}")
        
        # Access option chain page to get additional cookies
        time.sleep(1)
        option_chain_response = session.get('https://www.nseindia.com/option-chain', timeout=15)
        if option_chain_response.status_code == 200:
            print("✅ Successfully accessed NSE option chain page")
        else:
            print(f"⚠️ NSE option chain page returned status {option_chain_response.status_code}")
        
        # Now test the contract info API
        time.sleep(1)
        print("\n🔄 Fetching option-chain-contract-info...")
        
        contract_info_url = "https://www.nseindia.com/api/option-chain-contract-info?symbol=NIFTY"
        contract_response = session.get(contract_info_url, timeout=15)
        
        print(f"📡 API Response Status: {contract_response.status_code}")
        
        if contract_response.status_code == 200:
            try:
                data = contract_response.json()
                print("\n✅ Successfully fetched contract info!")
                
                # Analyze the response structure
                print(f"\n📊 Response Structure Analysis:")
                print(f"   - Total keys: {len(data.keys())}")
                print(f"   - Keys: {list(data.keys())}")
                
                # Analyze expiry dates
                if 'expiryDates' in data:
                    expiry_dates = data['expiryDates']
                    print(f"\n📅 Expiry Dates Analysis:")
                    print(f"   - Total expiry dates: {len(expiry_dates)}")
                    print(f"   - First 5 dates: {expiry_dates[:5]}")
                    print(f"   - Last 5 dates: {expiry_dates[-5:]}")
                    
                    # Parse and categorize dates
                    weekly_dates = []
                    monthly_dates = []
                    quarterly_dates = []
                    
                    for date_str in expiry_dates:
                        try:
                            # Parse date (format: "21-Aug-2025")
                            parsed_date = datetime.strptime(date_str, "%d-%b-%Y")
                            
                            # Categorize by expiry type
                            if parsed_date.day <= 7:  # First week
                                weekly_dates.append(date_str)
                            elif parsed_date.month in [3, 6, 9, 12] and parsed_date.day >= 25:  # Quarter end
                                quarterly_dates.append(date_str)
                            else:
                                monthly_dates.append(date_str)
                                
                        except ValueError:
                            print(f"⚠️ Could not parse date: {date_str}")
                    
                    print(f"   - Weekly expiries: {len(weekly_dates)}")
                    print(f"   - Monthly expiries: {len(monthly_dates)}")
                    print(f"   - Quarterly expiries: {len(quarterly_dates)}")
                
                # Analyze strike prices
                if 'strikePrice' in data:
                    strike_prices = data['strikePrice']
                    print(f"\n💰 Strike Prices Analysis:")
                    print(f"   - Total strike prices: {len(strike_prices)}")
                    print(f"   - First 10 strikes: {strike_prices[:10]}")
                    print(f"   - Last 10 strikes: {strike_prices[-10:]}")
                    
                    # Convert to numbers and analyze range
                    numeric_strikes = []
                    for strike in strike_prices:
                        try:
                            numeric_strikes.append(float(strike))
                        except ValueError:
                            print(f"⚠️ Could not parse strike: {strike}")
                    
                    if numeric_strikes:
                        print(f"   - Strike range: {min(numeric_strikes):,.0f} to {max(numeric_strikes):,.0f}")
                        print(f"   - Average strike: {sum(numeric_strikes)/len(numeric_strikes):,.0f}")
                        
                        # Find current market level (around 25,000)
                        current_level = 25000
                        closest_strikes = sorted(numeric_strikes, key=lambda x: abs(x - current_level))[:5]
                        print(f"   - Closest to current level ({current_level:,}): {[f'{s:,.0f}' for s in closest_strikes]}")
                
                # Save complete response to file for detailed analysis
                with open('nse_contract_info_response.json', 'w') as f:
                    json.dump(data, f, indent=2)
                print(f"\n💾 Complete response saved to: nse_contract_info_response.json")
                
                # Show sample of complete data
                print(f"\n📋 Complete Response Sample:")
                print(json.dumps(data, indent=2))
                
            except json.JSONDecodeError as e:
                print(f"❌ Failed to parse JSON: {e}")
                print(f"📄 Raw response: {contract_response.text[:500]}")
        else:
            print(f"❌ API request failed with status {contract_response.status_code}")
            print(f"📄 Response text: {contract_response.text[:500]}")
            
    except Exception as e:
        print(f"💥 Error: {e}")

if __name__ == "__main__":
    analyze_nse_response()
