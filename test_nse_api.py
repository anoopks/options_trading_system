#!/usr/bin/env python3
"""
Test script to fetch data from NSE option-chain-contract-info API
"""

import requests
import json
import time

def test_nse_api():
    """Test the NSE option-chain-contract-info API"""
    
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
            print(f"📋 Session cookies: {dict(session.cookies)}")
        else:
            print(f"⚠️ NSE homepage returned status {response.status_code}")
        
        # Access option chain page to get additional cookies
        time.sleep(1)
        option_chain_response = session.get('https://www.nseindia.com/option-chain', timeout=15)
        if option_chain_response.status_code == 200:
            print("✅ Successfully accessed NSE option chain page")
            print(f"📋 Updated session cookies: {dict(session.cookies)}")
        else:
            print(f"⚠️ NSE option chain page returned status {option_chain_response.status_code}")
        
        # Now test the contract info API
        time.sleep(1)
        print("\n🔄 Testing option-chain-contract-info API...")
        
        contract_info_url = "https://www.nseindia.com/api/option-chain-contract-info?symbol=NIFTY"
        contract_response = session.get(contract_info_url, timeout=15)
        
        print(f"📡 API Response Status: {contract_response.status_code}")
        print(f"📋 Response Headers: {dict(contract_response.headers)}")
        
        if contract_response.status_code == 200:
            try:
                data = contract_response.json()
                print("\n✅ Successfully fetched contract info!")
                print(f"📊 Response keys: {list(data.keys())}")
                
                # Pretty print the response structure
                print("\n📋 Full Response Structure:")
                print(json.dumps(data, indent=2)[:3000])
                
                # If there's more data, show it
                if len(json.dumps(data, indent=2)) > 3000:
                    print("\n... (truncated for readability)")
                
            except json.JSONDecodeError as e:
                print(f"❌ Failed to parse JSON: {e}")
                print(f"📄 Raw response: {contract_response.text[:500]}")
        else:
            print(f"❌ API request failed with status {contract_response.status_code}")
            print(f"📄 Response text: {contract_response.text[:500]}")
            
    except Exception as e:
        print(f"💥 Error: {e}")

if __name__ == "__main__":
    test_nse_api()
