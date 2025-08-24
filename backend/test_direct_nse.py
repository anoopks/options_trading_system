#!/usr/bin/env python3
"""
Test Script for Direct NSE Integration

This script tests the new direct NSE integration system to ensure it works correctly
without database storage.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.nse_direct_service import NSEDirectService
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_direct_nse_service():
    """Test the direct NSE service"""
    try:
        logger.info("🧪 Testing Direct NSE Integration System...")
        
        # Create service instance
        service = NSEDirectService()
        logger.info("✅ NSEDirectService created successfully")
        
        # Test 1: Get symbols list
        logger.info("Test 1: Getting symbols list...")
        symbols = service.get_symbols_list()
        logger.info(f"✅ Found {len(symbols)} symbols: {symbols}")
        
        if not symbols:
            logger.error("❌ No symbols found")
            return False
        
        # Test 2: Get contract info for first symbol
        test_symbol = symbols[0]
        logger.info(f"Test 2: Getting contract info for {test_symbol}...")
        
        contract_info = service.get_contract_info(test_symbol)
        if contract_info:
            logger.info(f"✅ Contract info received for {test_symbol}")
            logger.info(f"📊 Expiry dates: {len(contract_info.get('expiry_dates', {}).get('dates', []))}")
            logger.info(f"💰 Strike prices: {len(contract_info.get('strike_prices', {}).get('prices', []))}")
        else:
            logger.error(f"❌ Failed to get contract info for {test_symbol}")
            return False
        
        # Test 3: Get underlying value
        logger.info(f"Test 3: Getting underlying value for {test_symbol}...")
        underlying_value = service.get_underlying_value(test_symbol)
        if underlying_value:
            logger.info(f"✅ Underlying value for {test_symbol}: {underlying_value}")
        else:
            logger.warning(f"⚠️ Could not get underlying value for {test_symbol}")
        
        # Test 4: Get options chain data
        if contract_info and 'expiry_dates' in contract_info and contract_info['expiry_dates']['dates']:
            first_expiry = contract_info['expiry_dates']['dates'][0]['expiry_date']
            logger.info(f"Test 4: Getting options chain for {test_symbol} expiry {first_expiry}...")
            
            options_data = service.get_options_chain(test_symbol, first_expiry)
            if options_data:
                logger.info(f"✅ Options chain data received for {test_symbol} expiry {first_expiry}")
                
                # Test 5: Format data for UI
                logger.info("Test 5: Formatting data for UI...")
                formatted_data = service.format_options_chain_for_ui(test_symbol, first_expiry, options_data)
                
                if 'error' not in formatted_data:
                    logger.info(f"✅ Data formatted successfully: {len(formatted_data.get('options', []))} options")
                    logger.info(f"📊 Underlying value: {formatted_data.get('underlying_value', 'N/A')}")
                else:
                    logger.error(f"❌ Data formatting failed: {formatted_data['error']}")
                    return False
            else:
                logger.error(f"❌ Failed to get options chain for {test_symbol} expiry {first_expiry}")
                return False
        
        # Test 6: Test the main formatted endpoint
        logger.info("Test 6: Testing main formatted endpoint...")
        if contract_info and 'expiry_dates' in contract_info and contract_info['expiry_dates']['dates']:
            first_expiry = contract_info['expiry_dates']['dates'][0]['expiry_date']
            formatted_result = service.get_formatted_options_chain(test_symbol, first_expiry)
            
            if 'error' not in formatted_result:
                logger.info(f"✅ Main endpoint working: {len(formatted_result.get('options', []))} options")
            else:
                logger.error(f"❌ Main endpoint failed: {formatted_result['error']}")
                return False
        
        logger.info("🎉 All tests completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        return False

def test_api_endpoints():
    """Test the API endpoints"""
    try:
        logger.info("🌐 Testing API endpoints...")
        
        import requests
        
        base_url = "http://localhost:8001"
        
        # Test 1: NSE Symbols endpoint
        logger.info("Test 1: Testing NSE symbols endpoint...")
        response = requests.get(f"{base_url}/api/nse-symbols")
        if response.status_code == 200:
            data = response.json()
            logger.info(f"✅ NSE Symbols endpoint working: {len(data.get('symbols', []))} symbols")
        else:
            logger.error(f"❌ NSE Symbols endpoint failed: {response.status_code}")
            return False
        
        # Test 2: Contract info endpoint
        logger.info("Test 2: Testing contract info endpoint...")
        response = requests.get(f"{base_url}/api/options-chain/NIFTY/contract-info")
        if response.status_code == 200:
            data = response.json()
            logger.info(f"✅ Contract info endpoint working: {len(data.get('expiry_dates', {}).get('dates', []))} expiries")
        else:
            logger.error(f"❌ Contract info endpoint failed: {response.status_code}")
            return False
        
        # Test 3: Options chain endpoint
        logger.info("Test 3: Testing options chain endpoint...")
        response = requests.get(f"{base_url}/api/options-chain/NIFTY?expiry_date=2025-08-28")
        if response.status_code == 200:
            data = response.json()
            if 'error' not in data:
                logger.info(f"✅ Options chain endpoint working: {len(data.get('options', []))} options")
            else:
                logger.error(f"❌ Options chain endpoint returned error: {data['error']}")
                return False
        else:
            logger.error(f"❌ Options chain endpoint failed: {response.status_code}")
            return False
        
        logger.info("🎉 API endpoint tests completed!")
        return True
        
    except Exception as e:
        logger.error(f"❌ API test failed: {e}")
        logger.info("💡 Make sure the backend server is running on port 8001")
        return False

if __name__ == "__main__":
    logger.info("🚀 Starting Direct NSE Integration Tests...")
    
    try:
        # Test the service
        service_test_passed = test_direct_nse_service()
        
        # Test the API endpoints
        api_test_passed = test_api_endpoints()
        
        if service_test_passed and api_test_passed:
            logger.info("🎉 All tests completed successfully!")
            logger.info("✅ Direct NSE Integration System is working correctly!")
        else:
            logger.error("❌ Some tests failed")
            sys.exit(1)
        
    except Exception as e:
        logger.error(f"❌ Test suite failed: {e}")
        sys.exit(1)
