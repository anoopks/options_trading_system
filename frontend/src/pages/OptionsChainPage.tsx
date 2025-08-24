import React, { useState, useEffect, useCallback } from 'react';
import { toast } from 'react-hot-toast';
import { useNavigate } from 'react-router-dom';

interface Symbol {
  symbol: string;
  name: string;
  type: string;
  category: string;
  is_active: boolean;
}

interface ExpiryDate {
  date: string;
  formatted_date: string;
  day_of_week: string;
  days_until_expiry: number;
  week: number;
}

interface StrikePrice {
  price: number;
  formatted_price: string;
}

interface OptionDetails {
  open_interest: number;
  change_in_oi: number;
  volume: number;
  implied_volatility: number;
  last_price: number;
  change: number;
  change_percent: number;
  bid_quantity: number;
  bid_price: number;
  ask_price: number;
  ask_quantity: number;
  total_buy_quantity: number;
  total_sell_quantity: number;
  identifier: string;
  delta: number;
  gamma: number;
  theta: number;
  vega: number;
}

// Simple P&L calculation for square off
interface SquareOffPnL {
  entryPrice: number;
  exitPrice: number;
  quantity: number;
  pnl: number;
  pnlPercent: number;
}

interface StrikeData {
  strike_price: number;
  call_option: OptionDetails | null;
  put_option: OptionDetails | null;
}

interface OptionsData {
  symbol: string;
  expiry_date: string;
  underlying_value: number;
  timestamp: string;
  data_source: string;
  symbol_type: string;
  options_by_strike: StrikeData[];
}

// Order Modal Component
interface OrderModalProps {
  isOpen: boolean;
  onClose: () => void;
  orderDetails: {
    action: string;
    optionType: string;
    strikePrice: number;
    optionData: OptionDetails;
    defaultAction: 'BUY' | 'SELL';
  };
  symbol: string;
  expiryDate: string;
  underlyingValue: number | null;
  optionType: string;
  selectedUserId: number;
}

const OrderModal: React.FC<OrderModalProps> = ({
  isOpen,
  onClose,
  orderDetails,
  symbol,
  expiryDate,
  underlyingValue,
  optionType,
  selectedUserId
}) => {
    const [quantity, setQuantity] = useState(75);
  const [price, setPrice] = useState(orderDetails.optionData.last_price);
  const [orderMode, setOrderMode] = useState<'Market' | 'Limit'>('Limit');
  const [orderAction, setOrderAction] = useState<'BUY' | 'SELL'>(orderDetails.defaultAction);

  // Calculate required margin based on trade type
  // For sell trades: 10% of (strike price * quantity)
  // For buy trades: quantity * price
  const requiredMargin = orderDetails.action === 'SELL' 
    ? (orderDetails.strikePrice * quantity) * 0.1
    : quantity * price;
  const availableBalance = 2658.50; // Mock data

  const handleSubmit = async () => {
    try {
      // Convert date format from DD-MMM-YYYY to YYYY-MM-DD
      const convertDateFormat = (dateStr: string) => {
        // Parse date like "28-Aug-2025" to "2025-08-28"
        const months: { [key: string]: string } = {
          'Jan': '01', 'Feb': '02', 'Mar': '03', 'Apr': '04',
          'May': '05', 'Jun': '06', 'Jul': '07', 'Aug': '08',
          'Sep': '09', 'Oct': '10', 'Nov': '11', 'Dec': '12'
        };
        
        const parts = dateStr.split('-');
        if (parts.length === 3) {
          const day = parts[0].padStart(2, '0');
          const month = months[parts[1]];
          const year = parts[2];
          return `${year}-${month}-${day}`;
        }
        return dateStr; // Return as-is if parsing fails
      };

      // Prepare order data as query parameters
      const params = new URLSearchParams({
        user_id: selectedUserId.toString(),
        action: orderAction,
        order_type: orderMode,
        price: price.toString(),
        quantity: quantity.toString(),
        symbol: symbol,
        option_type: orderDetails.optionType,
        strike_price: orderDetails.strikePrice.toString(),
        expiry_date: convertDateFormat(expiryDate)
      });

      console.log(`🚀 Submitting order with params:`, params.toString());
      console.log(`📊 Order details in modal:`, orderDetails);

      // Send order to backend using query parameters
      const response = await fetch(`http://localhost:8001/api/enhanced-paper-trading/orders?${params.toString()}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (response.ok) {
        const order = await response.json();
        console.log('Order submitted successfully:', order);
        toast.success(`Trade order placed successfully! Order ID: ${order.order_id}`);
        onClose();
      } else {
        const error = await response.json();
        toast.error(`Failed to place order: ${error.detail}`);
      }
    } catch (error) {
      console.error('Error submitting order:', error);
      toast.error('Failed to place order. Please try again.');
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-xl max-w-md w-full mx-4 max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className="bg-blue-600 text-white p-4 rounded-t-lg">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-lg font-semibold">
                Trade {symbol} {expiryDate} {orderDetails.strikePrice} {orderDetails.optionType}
              </div>
              <div className="text-sm opacity-90">NFO ₹{orderDetails.optionData.last_price}</div>
              <div className="text-xs opacity-75 mt-1">
                Bid: ₹{orderDetails.optionData.bid_price} | Ask: ₹{orderDetails.optionData.ask_price}
              </div>
            </div>
            <button
              onClick={onClose}
              className="text-white hover:text-gray-200 text-2xl font-bold"
            >
              ×
            </button>
          </div>
        </div>



        {/* Order Form */}
        <div className="p-4 space-y-4">
          {/* Action Selection - BUY/SELL */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Action</label>
            <div className="flex space-x-4">
              {(['BUY', 'SELL'] as const).map((action) => (
                <label key={action} className="flex items-center">
                  <input
                    type="radio"
                    name="orderAction"
                    value={action}
                    checked={orderAction === action}
                    onChange={(e) => setOrderAction(e.target.value as 'BUY' | 'SELL')}
                    className="mr-2"
                  />
                  <span className="text-sm">{action}</span>
                </label>
              ))}
            </div>
          </div>



          {/* Quantity */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Qty.</label>
            <div className="flex items-center space-x-2">
              <input
                type="number"
                value={quantity}
                onChange={(e) => setQuantity(Number(e.target.value))}
                className="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                min="1"
              />
              <button
                onClick={() => setQuantity(prev => Math.max(1, prev - 1))}
                className="px-2 py-1 border border-gray-300 rounded hover:bg-gray-50"
              >
                ▼
              </button>
              <button
                onClick={() => setQuantity(prev => prev + 1)}
                className="px-2 py-1 border border-gray-300 rounded hover:bg-gray-50"
              >
                ▲
              </button>
              <div className="text-sm text-gray-500">1 lot</div>
            </div>
          </div>

          {/* Price */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Price</label>
            <input
              type="number"
              value={price}
              onChange={(e) => setPrice(Number(e.target.value))}
              disabled={orderMode === 'Market'}
              className={`w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 ${
                orderMode === 'Market' ? 'bg-gray-100 text-gray-500 cursor-not-allowed' : ''
              }`}
              step="0.01"
            />
            {orderMode === 'Market' && (
              <div className="text-xs text-gray-500 mt-1">Market orders use current market price</div>
            )}
          </div>

          {/* Order Mode */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Order Type</label>
            <div className="flex space-x-4">
              {(['Market', 'Limit'] as const).map((mode) => (
                <label key={mode} className="flex items-center">
                  <input
                    type="radio"
                    name="orderMode"
                    value={mode}
                    checked={orderMode === mode}
                    onChange={(e) => setOrderMode(e.target.value as 'Market' | 'Limit')}
                    className="mr-2"
                  />
                  <span className="text-sm">{mode}</span>
                </label>
              ))}
            </div>
          </div>



          {/* Financial Summary */}
          <div className="bg-gray-50 p-3 rounded-lg">
            <div className="flex justify-between items-center mb-2">
              <div>
                <span className="text-sm text-gray-600">
                  Required ₹{requiredMargin.toFixed(2)}
                </span>
                <div className="text-xs text-gray-500 mt-1">
                  {orderDetails.action === 'SELL' 
                    ? `10% of (${orderDetails.strikePrice} × ${quantity})` 
                    : `(${quantity} × ${price})`
                  }
                </div>
              </div>
              <span className="text-sm text-green-600">+27.18</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-sm text-gray-600">
                Available ₹{availableBalance.toFixed(2)}
              </span>
              <button className="text-blue-600 hover:text-blue-800">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                </svg>
              </button>
            </div>
          </div>



          {/* Action Buttons */}
          <div className="flex space-x-3">
            <button
              onClick={handleSubmit}
              className={`flex-1 py-3 px-4 rounded-md font-medium text-white transition-colors duration-200 ${
                orderAction === 'BUY' ? 'bg-green-600 hover:bg-green-700' : 'bg-red-600 hover:bg-red-700'
              }`}
            >
              {orderAction} {orderDetails.optionType}
            </button>
            <button
              onClick={onClose}
              className="flex-1 py-3 px-4 bg-gray-200 text-gray-700 rounded-md font-medium hover:bg-gray-300 transition-colors duration-200"
            >
              Cancel
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};


const OptionsChainPage: React.FC = () => {
  const navigate = useNavigate();
  
  // State management
  const [symbols, setSymbols] = useState<Symbol[]>([]);
  const [selectedSymbol, setSelectedSymbol] = useState<string>('');
  const [expiries, setExpiries] = useState<ExpiryDate[]>([]);
  const [selectedExpiry, setSelectedExpiry] = useState<string>('');
  const [strikes, setStrikes] = useState<StrikePrice[]>([]);
  const [selectedStrike, setSelectedStrike] = useState<string>('');
  const [optionsData, setOptionsData] = useState<OptionsData | null>(null);
  const [currentUnderlyingValue, setCurrentUnderlyingValue] = useState<number | null>(null);
  const [lastPriceUpdate, setLastPriceUpdate] = useState<Date | null>(null);
  
  // Order modal state
  const [orderModalOpen, setOrderModalOpen] = useState(false);
  const [orderDetails, setOrderDetails] = useState<{
    action: string;
    optionType: string;
    strikePrice: number;
    optionData: OptionDetails;
    defaultAction: 'BUY' | 'SELL';
  } | null>(null);

  // User selection for paper trading
  const [users, setUsers] = useState<any[]>([]);
  const [loadingUsers, setLoadingUsers] = useState(false);
  const [selectedUserId, setSelectedUserId] = useState<number>(1);

  // Loading states
  const [symbolsLoading, setSymbolsLoading] = useState(true);
  const [expiryLoading, setExpiryLoading] = useState(false);
  const [optionsLoading, setOptionsLoading] = useState(false);
  const [downloadingData, setDownloadingData] = useState(false);

  // Initialize symbols when component mounts
  useEffect(() => {
    fetchSymbols();
    fetchUsers();
  }, []);

  // Fetch symbols when selected symbol changes
  useEffect(() => {
    if (selectedSymbol) {
      fetchExpiries();
    }
  }, [selectedSymbol]);

  // Fetch options data when expiry or strike changes
  useEffect(() => {
    if (selectedSymbol && selectedExpiry) {
      fetchOptionsData();
    }
  }, [selectedSymbol, selectedExpiry, selectedStrike]);

  // Fetch available symbols
  const fetchSymbols = async () => {
    try {
      setSymbolsLoading(true);
      const response = await fetch('http://localhost:8001/api/nse-symbols');
      
      if (!response.ok) {
        throw new Error(`Failed to fetch NSE symbols: ${response.status}`);
      }
      
      const data = await response.json();
      if (data.symbols && Array.isArray(data.symbols)) {
        setSymbols(data.symbols);
        
        // Auto-select first symbol
        if (data.symbols.length > 0) {
          setSelectedSymbol(data.symbols[0].symbol);
        }
      }
    } catch (error: any) {
      console.error('Error fetching NSE symbols:', error);
      toast.error(`Failed to load NSE symbols: ${error.message}`);
    } finally {
      setSymbolsLoading(false);
    }
  };

  // Fetch users for paper trading
  const fetchUsers = async () => {
    try {
      setLoadingUsers(true);
      const response = await fetch('http://localhost:8001/api/enhanced-paper-trading/users');
      if (response.ok) {
        const usersData = await response.json();
        setUsers(usersData);
        console.log('✅ Users loaded:', usersData);
      } else {
        console.error('Failed to fetch users');
      }
    } catch (error) {
      console.error('Error fetching users:', error);
    } finally {
      setLoadingUsers(false);
    }
  };

  // Fetch expiry dates for selected symbol
  const fetchExpiries = async () => {
    if (!selectedSymbol) return;
    
    try {
      setExpiryLoading(true);
      const response = await fetch(`http://localhost:8001/api/options-chain/${selectedSymbol}/contract-info`);
      
      if (!response.ok) {
        throw new Error(`Failed to fetch contract info: ${response.status}`);
      }
      
      const data = await response.json();
      
      if (data.expiryDates && Array.isArray(data.expiryDates)) {
        const transformedExpiries = data.expiryDates.map((expiry: any) => {
          // Parse the NSE date format (e.g., "28-Aug-2025")
          let dayOfWeek = 'N/A';
          let daysUntilExpiry = 0;
          
          try {
            // Parse the date string (format: "28-Aug-2025")
            const dateParts = expiry.split('-');
            if (dateParts.length === 3) {
              const day = parseInt(dateParts[0]);
              const month = dateParts[1];
              const year = parseInt(dateParts[2]);
              
              // Create a proper date object
              const dateObj = new Date(`${month} ${day}, ${year}`);
              
              if (!isNaN(dateObj.getTime())) {
                // Get day of week
                const days = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
                dayOfWeek = days[dateObj.getDay()];
                
                // Calculate days until expiry
                const today = new Date();
                const timeDiff = dateObj.getTime() - today.getTime();
                daysUntilExpiry = Math.ceil(timeDiff / (1000 * 3600 * 24));
              }
            }
          } catch (error) {
            console.warn('Could not parse expiry date:', expiry, error);
          }
          
          return {
            date: expiry,
            formatted_date: expiry,
            day_of_week: dayOfWeek,
            days_until_expiry: daysUntilExpiry,
            week: Math.ceil(daysUntilExpiry / 7)
          };
        });
        
        setExpiries(transformedExpiries);
        
        // Auto-select first expiry
        if (transformedExpiries.length > 0) {
          setSelectedExpiry(transformedExpiries[0].date);
        }
      }
      
      // Set strikes
      if (data.strikePrice && Array.isArray(data.strikePrice)) {
        const transformedStrikes = data.strikePrice.map((price: number) => ({
          price,
          formatted_price: price.toLocaleString('en-IN', { minimumFractionDigits: 2 })
        }));
        setStrikes(transformedStrikes);
      }
      
    } catch (error: any) {
      console.error('Error fetching expiries:', error);
      toast.error(`Failed to load contract information: ${error.message}`);
    } finally {
      setExpiryLoading(false);
    }
  };

  // Fetch options chain data
  const fetchOptionsData = async () => {
    if (!selectedSymbol || !selectedExpiry) return;
    
    try {
      setOptionsLoading(true);
      
      // Build URL with optional strike parameter
      let url = `http://localhost:8001/api/options-chain/${selectedSymbol}?expiry_date=${selectedExpiry}`;
      if (selectedStrike) {
        url += `&strike_price=${selectedStrike}`;
      }
      
      const response = await fetch(url);
      
      if (!response.ok) {
        throw new Error(`Failed to fetch options data: ${response.status}`);
      }
      
      const data = await response.json();
      
      if (data.error) {
        throw new Error(data.error);
      }
      
      setOptionsData(data);
      
      // Set underlying value
      if (data.underlying_value) {
        setCurrentUnderlyingValue(data.underlying_value);
      }
      
      setLastPriceUpdate(new Date());
      
    } catch (error: any) {
      console.error('Error fetching options data:', error);
      toast.error(`Failed to load options data: ${error.message}`);
    } finally {
      setOptionsLoading(false);
    }
  };

  // Handle symbol change
  const handleSymbolChange = (newSymbol: string) => {
    setSelectedSymbol(newSymbol);
    setSelectedExpiry('');
    setSelectedStrike('');
    setExpiries([]);
    setStrikes([]);
    setOptionsData(null);
    setCurrentUnderlyingValue(null);
  };

  // Handle expiry change
  const handleExpiryChange = (newExpiry: string) => {
    setSelectedExpiry(newExpiry);
    setSelectedStrike('');
    setOptionsData(null);
  };

  // Handle strike change
  const handleStrikeChange = (newStrike: string) => {
    setSelectedStrike(newStrike);
    // Options data will be fetched automatically via useEffect
  };

  // Refresh underlying value
  const refreshUnderlyingValue = async () => {
    if (!selectedSymbol) return;
    
    try {
      const response = await fetch(`http://localhost:8001/api/options-chain/${selectedSymbol}/underlying-value`);
      if (response.ok) {
        const data = await response.json();
        setCurrentUnderlyingValue(data.underlying_value);
        setLastPriceUpdate(new Date());
        toast.success('Underlying value refreshed');
      }
    } catch (error: any) {
      toast.error('Failed to refresh underlying value');
    }
  };

  // Download data as CSV
  const downloadCSV = () => {
    if (!optionsData || !optionsData.options_by_strike) return;
    
    const headers = [
      'Strike Price', 'Call LTP', 'Call Change', 'Call OI', 'Call Volume', 'Call IV',
      'Put LTP', 'Put Change', 'Put OI', 'Put Volume', 'Put IV'
    ];
    
    const csvRows = optionsData.options_by_strike.map(strikeData => {
      const call = strikeData.call_option;
      const put = strikeData.put_option;
      
      return [
        strikeData.strike_price,
        call ? call.last_price : '',
        call ? call.change : '',
        call ? call.open_interest : '',
        call ? call.volume : '',
        call ? call.implied_volatility : '',
        put ? put.last_price : '',
        put ? put.change : '',
        put ? put.open_interest : '',
        put ? put.volume : '',
        put ? put.implied_volatility : ''
      ].join(',');
    });
    
    const csvContent = [headers.join(','), ...csvRows].join('\n');
    
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${selectedSymbol}_${selectedExpiry}_options.csv`;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  // Format number with Indian locale
  const formatNumber = (num: number) => {
    return num.toLocaleString('en-IN', { minimumFractionDigits: 2 });
  };

  // Helper function to safely access option data
  const safeNumber = (value: any, defaultValue: number = 0) => {
    return typeof value === 'number' && !isNaN(value) ? value : defaultValue;
  };



  // Open order modal
  const openOrderModal = (action: string, optionType: string, strikePrice: number, optionData: OptionDetails) => {
    // Debug logging to ensure correct strike price
    console.log(`🎯 Opening order modal for ${optionType} at strike price: ${strikePrice}`);
    console.log('Strike data:', { strikePrice, optionType, action });
    console.log('Option data LTP:', optionData.last_price);
    console.log('Underlying value:', currentUnderlyingValue);
    
    // Set default action based on option type
    // CE (Call) defaults to BUY, PE (Put) defaults to SELL
    const defaultAction = optionType === 'CE' ? 'BUY' : 'SELL';
    
    setOrderDetails({
      action,
      optionType,
      strikePrice,
      optionData,
      defaultAction
    });
    
    setOrderModalOpen(true);
  };

  // Close order modal
  const closeOrderModal = () => {
    setOrderModalOpen(false);
    setOrderDetails(null);
  };


  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100">
      {/* Header */}
      <div className="bg-white shadow-sm border-b">
        <div className="w-full px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex items-center justify-between">
            <div>
            <h1 className="text-3xl font-bold text-gray-900">Option Chain</h1>
            <p className="text-gray-600 mt-2">Index and Equity Symbol Options</p>
            </div>
            <div className="flex items-center space-x-4">
              {/* User Selection for Paper Trading */}
              <div className="flex flex-col justify-center">
                <label className="block text-xs font-medium text-gray-600 mb-1">
                  Paper Trading User:
                </label>
                <select
                  value={selectedUserId}
                  onChange={(e) => setSelectedUserId(Number(e.target.value))}
                  disabled={loadingUsers}
                  className="px-3 py-2 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                >
                  <option value="">Select User</option>
                  {users.map((user) => (
                    <option key={user.id} value={user.id}>
                      {user.username || `User ${user.id}`}
                    </option>
                  ))}
                </select>
              </div>
              
              <button
                onClick={downloadCSV}
                disabled={!optionsData}
                className="inline-flex items-center px-3 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 disabled:opacity-50"
              >
                <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01-2 2z" />
                </svg>
                Download (.csv)
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Controls */}
      <div className="bg-white shadow-sm border-b">
        <div className="w-full px-4 sm:px-6 lg:px-8 py-6">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {/* Symbol Selection */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-3">
                View Options Contracts for:
              </label>
              <select
                value={selectedSymbol}
                onChange={(e) => handleSymbolChange(e.target.value)}
                disabled={symbolsLoading}
                className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
              >
                <option value="">Select Symbol</option>
                {symbols.map((symbol) => (
                  <option key={symbol.symbol} value={symbol.symbol}>
                    {symbol.name} ({symbol.category})
                  </option>
                ))}
              </select>
            </div>



            {/* Expiry Selection */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-3">
                Select Expiry Date
              </label>
              <select
                value={selectedExpiry}
                onChange={(e) => handleExpiryChange(e.target.value)}
                disabled={!selectedSymbol || expiryLoading}
                className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
              >
                <option value="">Select Expiry Date</option>
                {expiries.map((expiry) => (
                  <option key={expiry.date} value={expiry.date}>
                    {expiry.formatted_date} ({expiry.day_of_week})
                  </option>
                ))}
              </select>
            </div>

            {/* Strike Selection */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-3">
                Strike Price
              </label>
              <select
                value={selectedStrike}
                onChange={(e) => handleStrikeChange(e.target.value)}
                disabled={!selectedExpiry}
                className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
              >
                <option value="">Select Strike Price</option>
                {strikes.map((strike) => (
                  <option key={strike.price} value={strike.price}>
                    {strike.formatted_price}
                  </option>
                ))}
              </select>
            </div>

            {/* Refresh Button */}
            <div className="flex items-end">
              <button
                onClick={refreshUnderlyingValue}
                disabled={!selectedSymbol}
                className="w-full px-4 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 disabled:opacity-50"
              >
                Refresh
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Underlying Index Information */}
      {currentUnderlyingValue && (
        <div className="bg-white shadow-sm border-b">
          <div className="w-full px-4 sm:px-6 lg:px-8 py-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <span className="text-sm text-gray-600">Underlying Index:</span>
                <span className="text-lg font-semibold text-gray-900">
                  {selectedSymbol} {formatNumber(currentUnderlyingValue)}
                </span>
                <span className="text-sm text-gray-500">
                  As on {lastPriceUpdate?.toLocaleDateString('en-IN')} {lastPriceUpdate?.toLocaleTimeString('en-IN')} IST
                </span>
              </div>
              <button
                onClick={refreshUnderlyingValue}
                className="p-2 text-gray-400 hover:text-gray-600 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 rounded-full"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                </svg>
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Options Chain Table */}
      <div className="w-full px-2 sm:px-4 lg:px-6 py-4">
        {optionsLoading ? (
          <div className="text-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mx-auto"></div>
            <p className="mt-4 text-gray-600">Loading options chain data...</p>
          </div>
        ) : optionsData && optionsData.options_by_strike ? (
          <div className="bg-white shadow-xl rounded-xl overflow-hidden border border-gray-200">
            <div className="overflow-x-auto w-full">
              <table className="w-full divide-y divide-gray-200 min-w-full">
                <thead className="bg-gray-50">
                  <tr>
                    {/* CALLS Headers */}
                    {/* CALLS Headers */}
                    <th className="px-3 py-3 text-center text-xs font-bold text-white uppercase tracking-wider bg-green-600">OI</th>
                    <th className="px-3 py-3 text-center text-xs font-bold text-white uppercase tracking-wider bg-green-600">CHG OI</th>
                    <th className="px-3 py-3 text-center text-xs font-bold text-white uppercase tracking-wider bg-green-600">VOL</th>
                    <th className="px-3 py-3 text-center text-xs font-bold text-white uppercase tracking-wider bg-green-600">IV</th>
                    <th className="px-3 py-3 text-center text-xs font-bold text-white uppercase tracking-wider bg-green-600">LTP</th>
                    <th className="px-3 py-3 text-center text-xs font-bold text-white uppercase tracking-wider bg-green-600">CHG</th>
                    <th className="px-3 py-3 text-center text-xs font-bold text-white uppercase tracking-wider bg-green-600">BID Q</th>
                    <th className="px-3 py-3 text-center text-xs font-bold text-white uppercase tracking-wider bg-green-600">BID</th>
                    <th className="px-3 py-3 text-center text-xs font-bold text-white uppercase tracking-wider bg-green-600">ASK</th>
                    <th className="px-3 py-3 text-center text-xs font-bold text-white uppercase tracking-wider bg-green-600">ASK Q</th>
                    
                    {/* STRIKE Header */}
                    <th className="px-4 py-3 text-center text-xs font-bold text-gray-800 uppercase tracking-wider bg-yellow-100 border-x-2 border-yellow-300">STRIKE</th>
                    
                    {/* PUTS Headers */}
                    <th className="px-3 py-3 text-center text-xs font-bold text-white uppercase tracking-wider bg-red-600">BID Q</th>
                    <th className="px-3 py-3 text-center text-xs font-bold text-white uppercase tracking-wider bg-red-600">BID</th>
                    <th className="px-3 py-3 text-center text-xs font-bold text-white uppercase tracking-wider bg-red-600">ASK</th>
                    <th className="px-3 py-3 text-center text-xs font-bold text-white uppercase tracking-wider bg-red-600">ASK Q</th>
                    <th className="px-3 py-3 text-center text-xs font-bold text-white uppercase tracking-wider bg-red-600">CHG</th>
                    <th className="px-3 py-3 text-center text-xs font-bold text-white uppercase tracking-wider bg-red-600">LTP</th>
                    <th className="px-3 py-3 text-center text-xs font-bold text-white uppercase tracking-wider bg-red-600">IV</th>
                    <th className="px-3 py-3 text-center text-xs font-bold text-white uppercase tracking-wider bg-red-600">VOL</th>
                    <th className="px-3 py-3 text-center text-xs font-bold text-white uppercase tracking-wider bg-red-600">CHG OI</th>
                    <th className="px-3 py-3 text-center text-xs font-bold text-white uppercase tracking-wider bg-red-600">OI</th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-100">
                  {optionsData.options_by_strike.map((strikeData, index) => {
                    const call = strikeData.call_option;
                    const put = strikeData.put_option;
                    const underlyingValue = currentUnderlyingValue || 0;
                    const isCallITM = call && underlyingValue > strikeData.strike_price;
                    const isPutITM = put && underlyingValue < strikeData.strike_price;
                    
                    return (
                      <tr key={strikeData.strike_price} className="hover:bg-blue-100 hover:shadow-md relative group transition-all duration-300 border-l-4 border-l-transparent hover:border-l-blue-500">
                        {/* CALLS Data */}
                        <td className={`px-3 py-2 text-xs text-center ${isCallITM ? 'bg-green-100 font-semibold' : 'bg-green-50'}`}>
                          {call ? (call.open_interest > 1000 ? (call.open_interest/1000).toFixed(1) + 'K' : call.open_interest.toLocaleString()) : '-'}
                        </td>
                        <td className={`px-3 py-2 text-xs text-center ${isCallITM ? 'bg-green-100 font-semibold' : 'bg-green-50'}`}>
                          {call ? (call.change_in_oi > 1000 ? (call.change_in_oi/1000).toFixed(1) + 'K' : call.change_in_oi.toLocaleString()) : '-'}
                        </td>
                        <td className={`px-3 py-2 text-xs text-center ${isCallITM ? 'bg-green-100 font-semibold' : 'bg-green-50'}`}>
                          {call ? (call.volume > 1000 ? (call.volume/1000).toFixed(1) + 'K' : call.volume.toLocaleString()) : '-'}
                        </td>
                        <td className={`px-3 py-2 text-xs text-center ${isCallITM ? 'bg-green-100 font-semibold' : 'bg-green-50'}`}>
                          {call && call.implied_volatility ? call.implied_volatility.toFixed(2) : '-'}
                        </td>
                        <td className={`px-3 py-2 text-xs text-center font-semibold ${isCallITM ? 'bg-green-100' : 'bg-green-50'}`}>
                          {call ? (
                            <span className="cursor-pointer hover:text-blue-600">
                              {formatNumber(call.last_price)}
                            </span>
                          ) : '-'}
                        </td>
                        <td className={`px-3 py-2 text-xs text-center ${isCallITM ? 'bg-green-100 font-semibold' : 'bg-green-50'}`}>
                          {call ? (
                            <span className={call.change >= 0 ? 'text-green-600' : 'text-red-600'}>
                              {call.change >= 0 ? '+' : ''}{call.change.toFixed(2)}
                            </span>
                          ) : '-'}
                        </td>
                        <td className={`px-3 py-2 text-xs text-center ${isCallITM ? 'bg-green-100 font-semibold' : 'bg-green-50'}`}>
                          {call ? (call.bid_quantity > 1000 ? (call.bid_quantity/1000).toFixed(1) + 'K' : call.bid_quantity.toLocaleString()) : '-'}
                        </td>
                        <td className={`px-3 py-2 text-xs text-center ${isCallITM ? 'bg-green-100 font-semibold' : 'bg-green-50'}`}>
                          {call ? formatNumber(call.bid_price) : '-'}
                        </td>
                        <td className={`px-3 py-2 text-xs text-center ${isCallITM ? 'bg-green-100 font-semibold' : 'bg-green-50'}`}>
                          {call ? formatNumber(call.ask_price) : '-'}
                        </td>
                        <td className={`px-3 py-2 text-xs text-center ${isCallITM ? 'bg-green-100 font-semibold' : 'bg-green-50'}`}>
                          {call ? (call.ask_quantity > 1000 ? (call.ask_quantity/1000).toFixed(1) + 'K' : call.ask_quantity.toLocaleString()) : '-'}
                        </td>
                        
                        {/* STRIKE Price with Trade Buttons on Row Hover */}
                        <td className="px-3 py-2 text-center text-sm font-bold text-gray-900 bg-yellow-100 border-x-2 border-yellow-300 relative">
                          {/* Trade Buttons - Appear on row hover */}
                          <div className="absolute inset-0 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity duration-200 z-20">
                            <div className="flex space-x-2">
                              {call && (
                                <button
                                  onClick={(e) => {
                                    e.preventDefault();
                                    e.stopPropagation();
                                    const currentStrike = strikeData.strike_price;
                                    console.log(`🎯 CE Button clicked for strike: ${currentStrike}`);
                                    openOrderModal('TRADE', 'CE', currentStrike, call);
                                  }}
                                  className="px-3 py-1 bg-green-600 hover:bg-green-700 text-white rounded font-medium text-xs flex items-center justify-center shadow-lg transition-colors duration-200 whitespace-nowrap"
                                  title={`Trade Call Option - Strike: ${formatNumber(strikeData.strike_price)}`}
                                >
                                  Trade CE
                                </button>
                              )}
                              {put && (
                                <button
                                  onClick={(e) => {
                                    e.preventDefault();
                                    e.stopPropagation();
                                    const currentStrike = strikeData.strike_price;
                                    console.log(`🎯 PE Button clicked for strike: ${currentStrike}`);
                                    openOrderModal('TRADE', 'PE', currentStrike, put);
                                  }}
                                  className="px-3 py-1 bg-red-600 hover:bg-red-700 text-white rounded font-medium text-xs flex items-center justify-center shadow-lg transition-colors duration-200 whitespace-nowrap"
                                  title={`Trade Put Option - Strike: ${formatNumber(strikeData.strike_price)}`}
                                >
                                  Trade PE
                                </button>
                              )}
                            </div>
                          </div>
                          
                          {/* Strike Price - Visible when buttons are not shown */}
                          <span className="group-hover:opacity-0 transition-opacity duration-200">
                            {formatNumber(strikeData.strike_price)}
                          </span>
                        </td>
                        
                        {/* PUTS Data */}
                        <td className={`px-3 py-2 text-xs text-center ${isPutITM ? 'bg-red-100 font-semibold' : 'bg-red-50'}`}>
                          {put ? (put.bid_quantity > 1000 ? (put.bid_quantity/1000).toFixed(1) + 'K' : put.bid_quantity.toLocaleString()) : '-'}
                        </td>
                        <td className={`px-3 py-2 text-xs text-center ${isPutITM ? 'bg-red-100 font-semibold' : 'bg-red-50'}`}>
                          {put ? formatNumber(put.bid_price) : '-'}
                        </td>
                        <td className={`px-3 py-2 text-xs text-center ${isPutITM ? 'bg-red-100 font-semibold' : 'bg-red-50'}`}>
                          {put ? formatNumber(put.ask_price) : '-'}
                        </td>
                        <td className={`px-3 py-2 text-xs text-center ${isPutITM ? 'bg-red-100 font-semibold' : 'bg-red-50'}`}>
                          {put ? (put.ask_quantity > 1000 ? (put.ask_quantity/1000).toFixed(1) + 'K' : put.ask_quantity.toLocaleString()) : '-'}
                        </td>
                        <td className={`px-3 py-2 text-xs text-center ${isPutITM ? 'bg-red-100 font-semibold' : 'bg-red-50'}`}>
                          {put ? (
                            <span className={put.change >= 0 ? 'text-green-600' : 'text-red-600'}>
                              {put.change >= 0 ? '+' : ''}{put.change.toFixed(2)}
                            </span>
                          ) : '-'}
                        </td>
                        <td className={`px-3 py-2 text-xs text-center font-semibold ${isPutITM ? 'bg-red-100' : 'bg-red-50'}`}>
                          {put ? (
                            <span className="cursor-pointer hover:text-blue-600">
                              {formatNumber(put.last_price)}
                            </span>
                          ) : '-'}
                        </td>
                        <td className={`px-3 py-2 text-xs text-center ${isPutITM ? 'bg-red-100 font-semibold' : 'bg-red-50'}`}>
                          {put && put.implied_volatility ? put.implied_volatility.toFixed(2) : '-'}
                        </td>
                        <td className={`px-3 py-2 text-xs text-center ${isPutITM ? 'bg-red-100 font-semibold' : 'bg-red-50'}`}>
                          {put ? (put.volume > 1000 ? (put.volume/1000).toFixed(1) + 'K' : put.volume.toLocaleString()) : '-'}
                        </td>
                        <td className={`px-3 py-2 text-xs text-center ${isPutITM ? 'bg-red-100 font-semibold' : 'bg-red-50'}`}>
                          {put ? (put.change_in_oi > 1000 ? (put.change_in_oi/1000).toFixed(1) + 'K' : put.change_in_oi.toLocaleString()) : '-'}
                        </td>
                        <td className={`px-3 py-2 text-xs text-center ${isPutITM ? 'bg-red-100 font-semibold' : 'bg-red-50'}`}>
                          {put ? (put.open_interest > 1000 ? (put.open_interest/1000).toFixed(1) + 'K' : put.open_interest.toLocaleString()) : '-'}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        ) : (
          <div className="text-center py-12">
            <div className="text-gray-500">
              {!selectedSymbol ? (
                <p>Please select a symbol to view options chain data</p>
              ) : !selectedExpiry ? (
                <p>Please select an expiry date to view options chain data</p>
              ) : (
                <p>No options data available for the selected criteria</p>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Order Modal */}
      {orderModalOpen && orderDetails && (
        <OrderModal
          isOpen={orderModalOpen}
          onClose={closeOrderModal}
          orderDetails={orderDetails}
          symbol={selectedSymbol}
          expiryDate={selectedExpiry}
          underlyingValue={currentUnderlyingValue}
          optionType={orderDetails.optionType}
          selectedUserId={selectedUserId}
        />
      )}
    </div>
  );
};

export default OptionsChainPage;