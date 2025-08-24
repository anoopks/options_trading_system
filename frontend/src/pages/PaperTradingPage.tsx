import React, { useState, useEffect } from 'react';
import { TrendingUp, TrendingDown, RefreshCw, Download, Calendar, Target, Activity, DollarSign, BarChart3, PieChart, AlertTriangle } from 'lucide-react';
import toast from 'react-hot-toast';
import { format } from 'date-fns';

interface PaperTrade {
  trade_id: string;
  symbol: string;
  option_type: string;
  strike_price: string;
  expiry_date: string;
  quantity: number;
  trade_type: string;
  trade_price: string;
  trade_value: string;
  margin_required: string;
  total_charges: string;
  net_amount: string;
  trade_status: string;
  trade_date: string;
}

interface PaperPosition {
  position_id: string;
  symbol: string;
  option_type: string;
  strike_price: string;
  expiry_date: string;
  quantity: number;
  avg_buy_price: string;
  current_price: string;
  unrealized_pnl: string;
  realized_pnl: string;
  total_invested: string;
  margin_utilized: string;
  position_status: string;
}

interface MarginCalculation {
  margin_required: number;
  brokerage_charges: number;
  stt_charges: number;
  exchange_transaction_charges: number;
  gst_charges: number;
  sebi_charges: number;
  total_charges: number;
  net_amount: number;
  total_value: number;
}

interface TradingSummary {
  total_trades: number;
  winning_trades: number;
  losing_trades: number;
  total_pnl: number;
  total_invested: number;
  win_rate: number;
  profit_factor: number;
}

const PaperTradingPage: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'trade' | 'positions' | 'history' | 'analysis'>('trade');
  const [trades, setTrades] = useState<PaperTrade[]>([]);
  const [tradePairs, setTradePairs] = useState<any[]>([]);
  const [positions, setPositions] = useState<PaperPosition[]>([]);
  const [summary, setSummary] = useState<TradingSummary | null>(null);
  const [loading, setLoading] = useState(false);
  
  // Trade form state
  const [tradeForm, setTradeForm] = useState({
    symbol: 'NIFTY',
    option_type: 'CE',
    strike_price: '',
    expiry_date: '',
    quantity: '',
    trade_type: 'BUY',
    trade_price: '',
    current_spot_price: ''
  });
  
  const [marginCalculation, setMarginCalculation] = useState<MarginCalculation | null>(null);
  const [showMarginCalc, setShowMarginCalc] = useState(false);
  const [closingPosition, setClosingPosition] = useState<string | null>(null);
  const [analysisData, setAnalysisData] = useState<any>(null);
  const [analysisLoading, setAnalysisLoading] = useState(false);

  useEffect(() => {
    loadData();
  }, []);

  useEffect(() => {
    if (activeTab === 'analysis') {
      fetchAnalysisData();
    }
  }, [activeTab]);

  const loadData = async () => {
    setLoading(true);
    try {
      // Load positions
      const positionsResponse = await fetch('/api/paper-trading/positions');
      if (positionsResponse.ok) {
        const positionsData = await positionsResponse.json();
        setPositions(positionsData);
      }

      // Load summary
      const summaryResponse = await fetch('/api/paper-trading/trading-summary');
      if (summaryResponse.ok) {
        const summaryData = await summaryResponse.json();
        setSummary(summaryData);
      }

      // Load trade history
      const historyResponse = await fetch('/api/paper-trading/trade-history?limit=50');
      if (historyResponse.ok) {
        const historyData = await historyResponse.json();
        setTrades(historyData);
      }

      // Load trade pairs for enhanced history
      const pairsResponse = await fetch('/api/paper-trading/trade-pairs?limit=50');
      if (pairsResponse.ok) {
        const pairsData = await pairsResponse.json();
        setTradePairs(pairsData);
      }
    } catch (error) {
      console.error('Error loading data:', error);
      toast.error('Failed to load data');
    } finally {
      setLoading(false);
    }
  };

  const calculateMargin = async () => {
    if (!tradeForm.strike_price || !tradeForm.expiry_date || !tradeForm.quantity || !tradeForm.current_spot_price) {
      toast.error('Please fill all required fields for margin calculation');
      return;
    }

    try {
      const response = await fetch('/api/paper-trading/calculate-margin', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          symbol: tradeForm.symbol,
          option_type: tradeForm.option_type,
          strike_price: parseFloat(tradeForm.strike_price),
          expiry_date: tradeForm.expiry_date,
          quantity: parseInt(tradeForm.quantity),
          current_spot_price: parseFloat(tradeForm.current_spot_price),
          trade_type: tradeForm.trade_type,  // Include trade_type for margin calculation
          ask_price: tradeForm.trade_type === 'BUY' ? parseFloat(tradeForm.trade_price) : null  // Include ask_price for BUY trades
        })
      });

      if (response.ok) {
        const marginData = await response.json();
        setMarginCalculation(marginData);
        setShowMarginCalc(true);
      } else {
        toast.error('Failed to calculate margin');
      }
    } catch (error) {
      console.error('Error calculating margin:', error);
      toast.error('Failed to calculate margin');
    }
  };

  // Simple margin calculation - different logic for BUY vs SELL
  const calculateSimpleMargin = () => {
    if (!tradeForm.strike_price || !tradeForm.quantity) return null;
    
    const strikePrice = parseFloat(tradeForm.strike_price);
    const quantity = parseInt(tradeForm.quantity);
    const totalValue = strikePrice * quantity;
    
    if (tradeForm.trade_type === 'SELL') {
      // For SELL trades: Use 10% of (strike price × quantity)
      const marginRate = 0.10;
      const requiredMargin = totalValue * marginRate;
      
      return {
        totalValue: totalValue.toFixed(2),
        requiredMargin: requiredMargin.toFixed(2),
        marginRate: (marginRate * 100).toFixed(0),
        formula: `(${strikePrice} × ${quantity}) × ${(marginRate * 100).toFixed(0)}% = ₹${requiredMargin.toFixed(2)}`,
        tradeType: tradeForm.trade_type,
        calculationType: 'Strike Price Based (10%)',
        note: 'Required margin is 10% of strike price × quantity for naked options'
      };
    } else {
      // For BUY trades: Use ask price when available
      if (tradeForm.trade_price && parseFloat(tradeForm.trade_price) > 0) {
        // Use ask price (trade_price) for margin calculation
        const askPrice = parseFloat(tradeForm.trade_price);
        const requiredMargin = askPrice * quantity;
        
        return {
          totalValue: totalValue.toFixed(2),
          requiredMargin: requiredMargin.toFixed(2),
          marginRate: 'Ask Price',
          formula: `Ask Price × Quantity = ${askPrice} × ${quantity} = ₹${requiredMargin.toFixed(2)}`,
          tradeType: tradeForm.trade_type,
          calculationType: 'Ask Price Based',
          note: 'Margin equals the premium paid (ask price × quantity)'
        };
      } else {
        // Fallback to estimated calculation when ask price not available
        const estimatedMargin = totalValue * 0.15; // Rough estimate of original logic
        
        return {
          totalValue: totalValue.toFixed(2),
          requiredMargin: estimatedMargin.toFixed(2),
          marginRate: '~15%',
          formula: `Complex calculation (intrinsic + time value + volatility buffer)`,
          tradeType: tradeForm.trade_type,
          calculationType: 'Original Logic (Estimated)',
          note: 'Uses intrinsic value, time value, volatility buffer, and margin multiplier'
        };
      }
    }
  };

  const executeTrade = async () => {
    if (!tradeForm.strike_price || !tradeForm.expiry_date || !tradeForm.quantity || !tradeForm.trade_price || !tradeForm.current_spot_price) {
      toast.error('Please fill all required fields');
      return;
    }

    try {
      const response = await fetch('/api/paper-trading/execute-trade?current_spot_price=' + tradeForm.current_spot_price, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          symbol: tradeForm.symbol,
          option_type: tradeForm.option_type,
          strike_price: parseFloat(tradeForm.strike_price),
          expiry_date: tradeForm.expiry_date,
          quantity: parseInt(tradeForm.quantity),
          trade_type: tradeForm.trade_type,
          trade_price: parseFloat(tradeForm.trade_price)
        })
      });

      if (response.ok) {
        const tradeData = await response.json();
        toast.success(`Trade executed successfully! Trade ID: ${tradeData.trade_id}`);
        
        // Reset form
        setTradeForm({
          symbol: 'NIFTY',
          option_type: 'CE',
          strike_price: '',
          expiry_date: '',
          quantity: '',
          trade_type: 'BUY',
          trade_price: '',
          current_spot_price: ''
        });
        
        // Reload data
        loadData();
      } else {
        const errorData = await response.json();
        toast.error(errorData.detail || 'Failed to execute trade');
      }
    } catch (error) {
      console.error('Error executing trade:', error);
      toast.error('Failed to execute trade');
    }
  };

  const fetchAnalysisData = async () => {
    try {
      setAnalysisLoading(true);
      
      // Fetch all analysis data in parallel
      const [marginResponse, riskResponse, performanceResponse] = await Promise.all([
        fetch('/api/paper-trading/margin-utilization'),
        fetch('/api/paper-trading/risk-analysis'),
        fetch('/api/paper-trading/performance-metrics')
      ]);
      
      if (marginResponse.ok && riskResponse.ok && performanceResponse.ok) {
        const [marginData, riskData, performanceData] = await Promise.all([
          marginResponse.json(),
          riskResponse.json(),
          performanceResponse.json()
        ]);
        
        setAnalysisData({
          margin: marginData,
          risk: riskData,
          performance: performanceData
        });
      } else {
        throw new Error('Failed to fetch analysis data');
      }
    } catch (error) {
      console.error('Error fetching analysis data:', error);
      toast.error('Failed to load analysis data');
    } finally {
      setAnalysisLoading(false);
    }
  };

  const fetchLatestPrice = async (symbol: string, optionType: string, strikePrice: string, expiryDate: string) => {
    try {
      // First, get the current options chain data to find the latest price
      const response = await fetch(`/api/options-chain/${symbol}?expiry_date=${expiryDate}`);
      
      if (response.ok) {
        const data = await response.json();
        
        // Find the option with matching strike price and type
        const option = data.data.find((item: any) => 
          item.strike_price === strikePrice && item.strike_type === optionType
        );
        
        if (option) {
          // Use last_price if available, otherwise fallback to ask_price or bid_price
          const latestPrice = option.last_price || option.ask_price || option.bid_price || '0';
          return parseFloat(latestPrice);
        } else {
          throw new Error('Option not found in current data');
        }
      } else {
          throw new Error('Failed to fetch options chain data');
        }
      } catch (error) {
        console.error('Error fetching latest price:', error);
        throw error;
      }
    };

  const closePosition = async (positionId: string, closePrice: number) => {
    try {
      const response = await fetch(`/api/paper-trading/close-position/${positionId}?close_price=${closePrice}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (response.ok) {
        toast.success('Position closed successfully');
        loadData();
      } else {
        toast.error('Failed to close position');
      }
    } catch (error) {
      console.error('Error closing position:', error);
      toast.error('Failed to close position');
    }
  };

  const getOptionTypeColor = (optionType: string) => {
    return optionType === 'CE' ? 'text-green-600' : 'text-red-600';
  };

  const getOptionTypeIcon = (optionType: string) => {
    return optionType === 'CE' ? <TrendingUp className="w-4 h-4" /> : <TrendingDown className="w-4 h-4" />;
  };

  const getPnLColor = (pnl: number) => {
    return pnl >= 0 ? 'text-green-600' : 'text-red-600';
  };

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="max-w-8xl mx-auto">
        {/* Header */}
        <div className="bg-white rounded-lg shadow-sm p-6 mb-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Paper Trading</h1>
              <p className="text-gray-600 mt-2">Practice options trading with virtual money</p>
            </div>
            <div className="flex items-center space-x-4">
              <button
                onClick={loadData}
                disabled={loading}
                className="flex items-center space-x-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
              >
                <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
                <span>Refresh</span>
              </button>
            </div>
          </div>
        </div>

        {/* Summary Cards */}
        {summary && (
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-6">
            <div className="bg-white rounded-lg shadow-sm p-6">
              <div className="flex items-center">
                <div className="p-2 bg-blue-100 rounded-lg">
                  <BarChart3 className="w-6 h-6 text-blue-600" />
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-600">Total Trades</p>
                  <p className="text-2xl font-bold text-gray-900">{summary.total_trades}</p>
                </div>
              </div>
            </div>
            
            <div className="bg-white rounded-lg shadow-sm p-6">
              <div className="flex items-center">
                <div className="p-2 bg-green-100 rounded-lg">
                  <TrendingUp className="w-6 h-6 text-green-600" />
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-600">Win Rate</p>
                  <p className="text-2xl font-bold text-gray-900">{summary.win_rate.toFixed(1)}%</p>
                </div>
              </div>
            </div>
            
            <div className="bg-white rounded-lg shadow-sm p-6">
              <div className="flex items-center">
                <div className="p-2 bg-purple-100 rounded-lg">
                  <DollarSign className="w-6 h-6 text-purple-600" />
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-600">Total P&L</p>
                  <p className={`text-2xl font-bold ${getPnLColor(summary.total_pnl)}`}>
                    ₹{summary.total_pnl.toFixed(2)}
                  </p>
                </div>
              </div>
            </div>
            
            <div className="bg-white rounded-lg shadow-sm p-6">
              <div className="flex items-center">
                <div className="p-2 bg-orange-100 rounded-lg">
                  <Target className="w-6 h-6 text-orange-600" />
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-600">Total Invested</p>
                  <p className="text-2xl font-bold text-gray-900">₹{summary.total_invested.toFixed(2)}</p>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Tabs */}
        <div className="bg-white rounded-lg shadow-sm mb-6">
          <div className="border-b border-gray-200">
            <nav className="-mb-px flex space-x-8 px-6">
              {[
                { id: 'trade', label: 'Execute Trade', icon: Activity },
                { id: 'positions', label: 'Positions', icon: BarChart3 },
                { id: 'history', label: 'Trade History', icon: Calendar },
                { id: 'analysis', label: 'Analysis', icon: PieChart }
              ].map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id as any)}
                  className={`py-4 px-1 border-b-2 font-medium text-sm flex items-center space-x-2 ${
                    activeTab === tab.id
                      ? 'border-blue-500 text-blue-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                  }`}
                >
                  <tab.icon className="w-4 h-4" />
                  <span>{tab.label}</span>
                </button>
              ))}
            </nav>
          </div>

          <div className="p-6">
            {/* Trade Execution Tab */}
            {activeTab === 'trade' && (
              <div className="space-y-6">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  {/* Trade Form */}
                  <div className="space-y-4">
                    <h3 className="text-lg font-semibold text-gray-900">Trade Details</h3>
                    
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">Symbol</label>
                        <select
                          value={tradeForm.symbol}
                          onChange={(e) => setTradeForm({...tradeForm, symbol: e.target.value})}
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        >
                          <option value="NIFTY">NIFTY</option>
                          <option value="BANKNIFTY">BANKNIFTY</option>
                          <option value="FINNIFTY">FINNIFTY</option>
                        </select>
                      </div>
                      
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">Option Type</label>
                        <select
                          value={tradeForm.option_type}
                          onChange={(e) => setTradeForm({...tradeForm, option_type: e.target.value})}
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        >
                          <option value="CE">Call (CE)</option>
                          <option value="PE">Put (PE)</option>
                        </select>
                      </div>
                    </div>
                    
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">Strike Price</label>
                        <input
                          type="number"
                          step="0.01"
                          value={tradeForm.strike_price}
                          onChange={(e) => setTradeForm({...tradeForm, strike_price: e.target.value})}
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                          placeholder="e.g., 19000"
                        />
                      </div>
                      
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">Expiry Date</label>
                        <input
                          type="date"
                          value={tradeForm.expiry_date}
                          onChange={(e) => setTradeForm({...tradeForm, expiry_date: e.target.value})}
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                      </div>
                    </div>
                    
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">Quantity (Lots)</label>
                        <input
                          type="number"
                          min="1"
                          value={tradeForm.quantity}
                          onChange={(e) => setTradeForm({...tradeForm, quantity: e.target.value})}
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                          placeholder="e.g., 1"
                        />
                      </div>
                      
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">Trade Type</label>
                        <select
                          value={tradeForm.trade_type}
                          onChange={(e) => setTradeForm({...tradeForm, trade_type: e.target.value})}
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        >
                          <option value="BUY">BUY</option>
                          <option value="SELL">SELL</option>
                        </select>
                      </div>
                    </div>
                    
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">Trade Price</label>
                        <input
                          type="number"
                          step="0.01"
                          value={tradeForm.trade_price}
                          onChange={(e) => setTradeForm({...tradeForm, trade_price: e.target.value})}
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                          placeholder="e.g., 150.50"
                        />
                      </div>
                      
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">Current Spot Price</label>
                        <input
                          type="number"
                          step="0.01"
                          value={tradeForm.current_spot_price}
                          onChange={(e) => setTradeForm({...tradeForm, current_spot_price: e.target.value})}
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                          placeholder="e.g., 19250"
                        />
                      </div>
                    </div>
                    
                    {/* Simple Margin Calculation Display */}
                    {tradeForm.strike_price && tradeForm.quantity && (
                      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                        <h4 className="text-sm font-medium text-blue-800 mb-2">Quick Margin Estimate</h4>
                        {(() => {
                          const simpleMargin = calculateSimpleMargin();
                          if (!simpleMargin) return null;
                          return (
                            <div className="space-y-2 text-sm">
                              <div className="flex justify-between">
                                <span className="text-blue-700">Total Value:</span>
                                <span className="font-medium">₹{simpleMargin.totalValue}</span>
                              </div>
                              <div className="flex justify-between">
                                <span className="text-blue-700">Required Margin:</span>
                                <span className="font-medium text-blue-800">₹{simpleMargin.requiredMargin}</span>
                              </div>
                              <div className="text-xs text-blue-600 bg-blue-100 p-2 rounded">
                                <strong>Calculation Type:</strong> {simpleMargin.calculationType}
                              </div>
                              <div className="text-xs text-blue-600 bg-blue-100 p-2 rounded">
                                <strong>Formula:</strong> {simpleMargin.formula}
                              </div>
                              <div className="text-xs text-blue-600">
                                <strong>Trade Type:</strong> {simpleMargin.tradeType}
                              </div>
                              <div className="text-xs text-blue-600 italic">
                                {simpleMargin.note}
                              </div>
                            </div>
                          );
                        })()}
                      </div>
                    )}

                    <div className="flex space-x-4">
                      <button
                        onClick={calculateMargin}
                        className="flex-1 px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700"
                      >
                        Calculate Margin
                      </button>
                      <button
                        onClick={executeTrade}
                        className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
                      >
                        Execute Trade
                      </button>
                    </div>
                  </div>

                  {/* Margin Calculation */}
                  {showMarginCalc && marginCalculation && (
                    <div className="space-y-4">
                      <h3 className="text-lg font-semibold text-gray-900">Margin & Charges</h3>
                      <div className="bg-gray-50 rounded-lg p-4 space-y-3">
                        <div className="flex justify-between">
                          <span className="text-sm text-gray-600">Margin Required:</span>
                          <span className="font-semibold text-red-600">₹{marginCalculation.margin_required.toFixed(2)}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-sm text-gray-600">Trade Value:</span>
                          <span className="font-semibold">₹{marginCalculation.total_value.toFixed(2)}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-sm text-gray-600">Brokerage:</span>
                          <span className="font-semibold">₹{marginCalculation.brokerage_charges.toFixed(2)}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-sm text-gray-600">STT:</span>
                          <span className="font-semibold">₹{marginCalculation.stt_charges.toFixed(2)}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-sm text-gray-600">Exchange Charges:</span>
                          <span className="font-semibold">₹{marginCalculation.exchange_transaction_charges.toFixed(2)}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-sm text-gray-600">GST:</span>
                          <span className="font-semibold">₹{marginCalculation.gst_charges.toFixed(2)}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-sm text-gray-600">SEBI Charges:</span>
                          <span className="font-semibold">₹{marginCalculation.sebi_charges.toFixed(2)}</span>
                        </div>
                        <hr className="border-gray-300" />
                        <div className="flex justify-between">
                          <span className="text-sm font-medium text-gray-700">Total Charges:</span>
                          <span className="font-semibold text-red-600">₹{marginCalculation.total_charges.toFixed(2)}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-sm font-medium text-gray-700">Net Amount:</span>
                          <span className="font-semibold text-blue-600">₹{marginCalculation.net_amount.toFixed(2)}</span>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Positions Tab */}
            {activeTab === 'positions' && (
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-lg font-semibold text-gray-900">Open Positions</h3>
                  <span className="text-sm text-gray-600">{positions.length} positions</span>
                </div>
                
                {positions.length === 0 ? (
                  <div className="text-center py-12">
                    <AlertTriangle className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                    <p className="text-gray-500">No open positions</p>
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-gray-200">
                      <thead className="bg-gray-50">
                        <tr>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Symbol</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Option</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Strike</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Expiry</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Qty</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Avg Price</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Current Price</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">P&L</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Invested</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Actions</th>
                        </tr>
                      </thead>
                      <tbody className="bg-white divide-y divide-gray-200">
                        {positions.map((position) => (
                          <tr key={position.position_id} className="hover:bg-gray-50">
                            <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                              {position.symbol}
                            </td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                              <span className={`inline-flex items-center space-x-1 ${getOptionTypeColor(position.option_type)}`}>
                                {getOptionTypeIcon(position.option_type)}
                                <span>{position.option_type}</span>
                              </span>
                            </td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                              ₹{parseFloat(position.strike_price).toFixed(2)}
                            </td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                              {format(new Date(position.expiry_date), 'dd MMM yyyy')}
                            </td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                              {position.quantity}
                            </td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                              ₹{parseFloat(position.avg_buy_price).toFixed(2)}
                            </td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                              ₹{parseFloat(position.current_price).toFixed(2)}
                            </td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm">
                              <span className={getPnLColor(parseFloat(position.unrealized_pnl))}>
                                ₹{parseFloat(position.unrealized_pnl).toFixed(2)}
                              </span>
                            </td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                              ₹{parseFloat(position.total_invested).toFixed(2)}
                            </td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                              <button
                                onClick={async () => {
                                  if (closingPosition === position.position_id) return; // Prevent double-click
                                  
                                  setClosingPosition(position.position_id);
                                  try {
                                    // Fetch latest price from NSE
                                    const latestPrice = await fetchLatestPrice(
                                      position.symbol,
                                      position.option_type,
                                      position.strike_price,
                                      position.expiry_date
                                    );
                                    
                                    // Close position with latest price
                                    await closePosition(position.position_id, latestPrice);
                                  } catch (error) {
                                    toast.error('Failed to fetch latest price. Please try again.');
                                    console.error('Error:', error);
                                  } finally {
                                    setClosingPosition(null);
                                  }
                                }}
                                disabled={closingPosition === position.position_id}
                                className={`px-3 py-1 text-white text-xs rounded ${
                                  closingPosition === position.position_id
                                    ? 'bg-gray-400 cursor-not-allowed'
                                    : 'bg-red-600 hover:bg-red-700'
                                }`}
                              >
                                {closingPosition === position.position_id ? (
                                  <div className="flex items-center space-x-1">
                                    <RefreshCw className="w-3 h-3 animate-spin" />
                                    <span>Fetching...</span>
                                  </div>
                                ) : (
                                  'Close'
                                )}
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}

            {/* Trade History Tab */}
            {activeTab === 'history' && (
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-lg font-semibold text-gray-900">Trade History</h3>
                  <span className="text-sm text-gray-600">{trades.length} trades</span>
                </div>
                
                {/* P&L Calculation Explanation */}
                {tradePairs.length > 0 && (
                  <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-4">
                    <h4 className="text-sm font-semibold text-blue-900 mb-2">📊 P&L Calculation Method</h4>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs text-blue-800">
                      <div>
                        <strong>Amount Invested:</strong> Entry price × Quantity + Entry charges
                      </div>
                      <div>
                        <strong>Amount Received:</strong> Close price × Quantity (before closing charges)
                      </div>
                      <div>
                        <strong>Net P&L:</strong> Amount Received - Amount Invested - Total Charges
                      </div>
                    </div>
                  </div>
                )}
                
                {trades.length === 0 ? (
                  <div className="text-center py-12">
                    <Calendar className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                    <p className="text-gray-500">No trades found</p>
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-gray-200">
                      <thead className="bg-gray-50">
                        <tr>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Date</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Symbol</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Option</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Strike</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Type</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Qty</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Entry Price</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Close Price</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Amount Invested</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Amount Received</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Gross P&L</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Total Charges</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Net P&L</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Duration</th>
                        </tr>
                      </thead>
                      <tbody className="bg-white divide-y divide-gray-200">
                        {tradePairs.length > 0 ? (
                          // Show enhanced trade pairs with complete buy/sell cycle
                          tradePairs.map((pair) => (
                            <tr key={pair.pair_id} className="hover:bg-gray-50">
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                <div className="text-xs text-gray-500">Buy: {format(new Date(pair.buy_date), 'dd MMM')}</div>
                                <div className="text-xs text-gray-500">Sell: {pair.sell_date ? format(new Date(pair.sell_date), 'dd MMM') : '-'}</div>
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                                {pair.symbol}
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                <span className={`inline-flex items-center space-x-1 ${getOptionTypeColor(pair.option_type)}`}>
                                  {getOptionTypeIcon(pair.option_type)}
                                  <span>{pair.option_type}</span>
                                </span>
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                ₹{pair.strike_price.toFixed(2)}
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                <span className="px-2 py-1 text-xs rounded-full bg-blue-100 text-blue-800">
                                  COMPLETE
                                </span>
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                {pair.quantity}
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                ₹{pair.buy_price.toFixed(2)}
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                ₹{pair.sell_price ? pair.sell_price.toFixed(2) : '-'}
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                <div className="text-xs text-gray-500">Entry: ₹{pair.buy_price.toFixed(2)}</div>
                                <div className="font-medium">₹{pair.buy_value.toFixed(2)}</div>
                                <div className="text-xs text-gray-400">(Including charges)</div>
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                <div className="text-xs text-gray-500">Close: ₹{pair.sell_price ? pair.sell_price.toFixed(2) : '-'}</div>
                                <div className="font-medium">₹{pair.sell_value ? pair.sell_value.toFixed(2) : '-'}</div>
                                <div className="text-xs text-gray-400">(Before charges)</div>
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                <span className={getPnLColor(pair.sell_value - pair.buy_value)}>
                                  ₹{(pair.sell_value - pair.buy_value).toFixed(2)}
                                </span>
                                <div className="text-xs text-gray-400">(Close - Entry) × Qty</div>
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                ₹{pair.total_charges.toFixed(2)}
                                <div className="text-xs text-gray-400">(Buy + Sell)</div>
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                <span className={getPnLColor(pair.net_pnl)}>
                                  ₹{pair.net_pnl.toFixed(2)}
                                </span>
                                <div className="text-xs text-gray-400">(Gross - Charges)</div>
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                <span className="text-xs text-gray-600">
                                  {pair.duration_days} days
                                </span>
                                {pair.trade_direction && (
                                  <div className="text-xs text-blue-600 mt-1">
                                    {pair.trade_direction}
                                  </div>
                                )}
                              </td>
                            </tr>
                          ))
                        ) : (
                          // Fallback to individual trades if no pairs available
                          trades.map((trade) => (
                            <tr key={trade.trade_id} className="hover:bg-gray-50">
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                {format(new Date(trade.trade_date), 'dd MMM HH:mm')}
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                                {trade.symbol}
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                <span className={`inline-flex items-center space-x-1 ${getOptionTypeColor(trade.option_type)}`}>
                                  {getOptionTypeIcon(trade.option_type)}
                                  <span>{trade.option_type}</span>
                                </span>
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                ₹{parseFloat(trade.strike_price).toFixed(2)}
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                <span className={`px-2 py-1 text-xs rounded-full ${
                                  trade.trade_type === 'BUY' 
                                    ? 'bg-green-100 text-green-800' 
                                    : 'bg-red-100 text-red-800'
                                }`}>
                                  {trade.trade_type}
                                </span>
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                {trade.quantity}
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                ₹{parseFloat(trade.trade_price).toFixed(2)}
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                -
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                ₹{parseFloat(trade.trade_value).toFixed(2)}
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                -
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                -
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                ₹{parseFloat(trade.total_charges).toFixed(2)}
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                ₹{parseFloat(trade.net_amount).toFixed(2)}
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                -
                              </td>
                            </tr>
                          ))
                        )}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}

            {/* Options Selling P&L Analysis */}
            {activeTab === 'history' && tradePairs.length > 0 && tradePairs.some(pair => pair.options_pnl_info && Object.keys(pair.options_pnl_info).length > 0) && (
              <div className="space-y-4">
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                  <h4 className="text-lg font-semibold text-blue-900 mb-4">📊 Options Selling P&L Analysis</h4>
                  <div className="space-y-4">
                    {tradePairs
                      .filter(pair => pair.options_pnl_info && Object.keys(pair.options_pnl_info).length > 0)
                      .map((pair) => (
                        <div key={pair.pair_id} className="bg-white rounded-lg p-4 border border-blue-200">
                          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div>
                              <h5 className="font-semibold text-gray-900 mb-2">
                                {pair.symbol} {pair.option_type} @ ₹{pair.strike_price.toFixed(2)}
                              </h5>
                              <div className="space-y-2 text-sm">
                                <div className="flex justify-between">
                                  <span className="text-gray-600">Premium Received:</span>
                                  <span className="font-medium">₹{pair.options_pnl_info.premium_received.toFixed(2)}</span>
                                </div>
                                <div className="flex justify-between">
                                  <span className="text-gray-600">Current Spot:</span>
                                  <span className="font-medium">₹{pair.options_pnl_info.current_spot.toFixed(2)}</span>
                                </div>
                                <div className="flex justify-between">
                                  <span className="text-gray-600">Intrinsic Value:</span>
                                  <span className="font-medium">₹{pair.options_pnl_info.intrinsic_value.toFixed(2)}</span>
                                </div>
                                <div className="flex justify-between">
                                  <span className="text-gray-600">Break-even Spot:</span>
                                  <span className="font-medium">₹{pair.options_pnl_info.break_even_spot.toFixed(2)}</span>
                                </div>
                              </div>
                            </div>
                            <div>
                              <h6 className="font-semibold text-gray-900 mb-2">P&L Breakdown</h6>
                              <div className="space-y-2 text-sm">
                                <div className="flex justify-between">
                                  <span className="text-gray-600">Gross P&L per Unit:</span>
                                  <span className={`font-medium ${getPnLColor(pair.options_pnl_info.gross_pnl_per_unit)}`}>
                                    ₹{pair.options_pnl_info.gross_pnl_per_unit.toFixed(2)}
                                  </span>
                                </div>
                                <div className="flex justify-between">
                                  <span className="text-gray-600">Total Gross P&L:</span>
                                  <span className={`font-medium ${getPnLColor(pair.options_pnl_info.total_gross_pnl)}`}>
                                    ₹{pair.options_pnl_info.total_gross_pnl.toFixed(2)}
                                  </span>
                                </div>
                                <div className="flex justify-between">
                                  <span className="text-gray-600">Max Profit Potential:</span>
                                  <span className="font-medium text-green-600">
                                    ₹{pair.options_pnl_info.max_profit.toFixed(2)}
                                  </span>
                                </div>
                                <div className="flex justify-between">
                                  <span className="text-gray-600">Status:</span>
                                  <span className={`px-2 py-1 text-xs rounded-full ${
                                    pair.options_pnl_info.status === 'PROFIT' ? 'bg-green-100 text-green-800' :
                                    pair.options_pnl_info.status === 'LOSS' ? 'bg-red-100 text-red-800' :
                                    'bg-yellow-100 text-yellow-800'
                                  }`}>
                                    {pair.options_pnl_info.status}
                                  </span>
                                </div>
                              </div>
                            </div>
                          </div>
                        </div>
                      ))}
                  </div>
                </div>
              </div>
            )}

            {/* Analysis Tab */}
            {activeTab === 'analysis' && (
              <div className="space-y-6">
                {/* Header with Refresh Button */}
                <div className="flex items-center justify-between">
                  <h3 className="text-lg font-semibold text-gray-900">Trading Analysis</h3>
                  <button
                    onClick={fetchAnalysisData}
                    disabled={analysisLoading}
                    className="flex items-center space-x-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
                  >
                    <RefreshCw className={`w-4 h-4 ${analysisLoading ? 'animate-spin' : ''}`} />
                    <span>Refresh Analysis</span>
                  </button>
                </div>

                {analysisLoading ? (
                  <div className="text-center py-12">
                    <RefreshCw className="w-12 h-12 text-gray-400 mx-auto mb-4 animate-spin" />
                    <p className="text-gray-500">Loading analysis data...</p>
                  </div>
                ) : analysisData ? (
                  <>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                      {/* Performance Metrics */}
                      <div className="bg-white rounded-lg shadow-sm p-6">
                        <h3 className="text-lg font-semibold text-gray-900 mb-4">Performance Metrics</h3>
                        <div className="space-y-3">
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Total Trades:</span>
                            <span className="font-semibold">{analysisData.performance.total_trades}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Winning Trades:</span>
                            <span className="font-semibold text-green-600">{analysisData.performance.winning_trades}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Losing Trades:</span>
                            <span className="font-semibold text-red-600">{analysisData.performance.losing_trades}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Win Rate:</span>
                            <span className="font-semibold">{analysisData.performance.win_rate.toFixed(1)}%</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Profit Factor:</span>
                            <span className="font-semibold">{analysisData.performance.profit_factor.toFixed(2)}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Sharpe Ratio:</span>
                            <span className="font-semibold">{analysisData.performance.sharpe_ratio.toFixed(2)}</span>
                          </div>
                        </div>
                      </div>

                      {/* Risk Analysis */}
                      <div className="bg-white rounded-lg shadow-sm p-6">
                        <h3 className="text-lg font-semibold text-gray-900 mb-4">Risk Analysis</h3>
                        <div className="space-y-3">
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Total Positions:</span>
                            <span className="font-semibold">{analysisData.risk.total_positions}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Total Exposure:</span>
                            <span className="font-semibold">₹{analysisData.risk.total_exposure.toFixed(2)}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Max Loss Potential:</span>
                            <span className="font-semibold text-red-600">₹{analysisData.risk.max_loss_potential.toFixed(2)}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Portfolio Concentration:</span>
                            <span className="font-semibold">{analysisData.risk.portfolio_concentration.toFixed(1)}%</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Risk Level:</span>
                            <span className={`font-semibold px-2 py-1 rounded text-xs ${
                              analysisData.risk.risk_level === 'HIGH' ? 'bg-red-100 text-red-800' :
                              analysisData.risk.risk_level === 'MEDIUM' ? 'bg-yellow-100 text-yellow-800' :
                              'bg-green-100 text-green-800'
                            }`}>
                              {analysisData.risk.risk_level}
                            </span>
                          </div>
                        </div>
                      </div>

                      {/* Margin Utilization */}
                      <div className="bg-white rounded-lg shadow-sm p-6">
                        <h3 className="text-lg font-semibold text-gray-900 mb-4">Margin Utilization</h3>
                        <div className="space-y-3">
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Total Invested:</span>
                            <span className="font-semibold">₹{analysisData.margin.total_invested.toFixed(2)}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Margin Utilized:</span>
                            <span className="font-semibold">₹{analysisData.margin.total_margin_utilized.toFixed(2)}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Max Margin:</span>
                            <span className="font-semibold">₹{analysisData.margin.max_margin_allowed.toFixed(2)}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Utilization:</span>
                            <span className="font-semibold">{analysisData.margin.margin_utilization_percentage.toFixed(1)}%</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Available Margin:</span>
                            <span className="font-semibold text-green-600">₹{analysisData.margin.available_margin.toFixed(2)}</span>
                          </div>
                        </div>
                      </div>
                    </div>

                    {/* Advanced Metrics */}
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                      {/* P&L Analysis */}
                      <div className="bg-white rounded-lg shadow-sm p-6">
                        <h3 className="text-lg font-semibold text-gray-900 mb-4">P&L Analysis</h3>
                        <div className="space-y-3">
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Total P&L:</span>
                            <span className={`font-semibold ${getPnLColor(analysisData.performance.total_pnl)}`}>
                              ₹{analysisData.performance.total_pnl.toFixed(2)}
                            </span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Average Win:</span>
                            <span className="font-semibold text-green-600">₹{analysisData.performance.average_win.toFixed(2)}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Average Loss:</span>
                            <span className="font-semibold text-red-600">₹{analysisData.performance.average_loss.toFixed(2)}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Largest Win:</span>
                            <span className="font-semibold text-green-600">₹{analysisData.performance.largest_win.toFixed(2)}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Largest Loss:</span>
                            <span className="font-semibold text-red-600">₹{analysisData.performance.largest_loss.toFixed(2)}</span>
                          </div>
                        </div>
                      </div>

                      {/* Position Details */}
                      <div className="bg-white rounded-lg shadow-sm p-6">
                        <h3 className="text-lg font-semibold text-gray-900 mb-4">Position Details</h3>
                        {analysisData.risk.positions && analysisData.risk.positions.length > 0 ? (
                          <div className="space-y-2 max-h-48 overflow-y-auto">
                            {analysisData.risk.positions.map((pos: any, index: number) => (
                              <div key={index} className="flex justify-between items-center p-2 bg-gray-50 rounded">
                                <div className="flex items-center space-x-2">
                                  <span className="text-sm font-medium">{pos.symbol}</span>
                                  <span className={`text-xs px-2 py-1 rounded ${
                                    pos.option_type === 'CE' ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                                  }`}>
                                    {pos.option_type}
                                  </span>
                                  <span className="text-xs text-gray-600">₹{pos.strike_price}</span>
                                </div>
                                <div className="text-right">
                                  <div className="text-sm font-medium">{pos.quantity}</div>
                                  <div className="text-xs text-gray-600">₹{pos.total_invested.toFixed(2)}</div>
                                </div>
                              </div>
                            ))}
                          </div>
                        ) : (
                          <div className="text-center py-4 text-gray-500">
                            <p>No open positions</p>
                          </div>
                        )}
                      </div>
                    </div>

                    {/* P&L Chart Placeholder */}
                    <div className="bg-white rounded-lg shadow-sm p-6">
                      <h3 className="text-lg font-semibold text-gray-900 mb-4">P&L Over Time</h3>
                      <div className="h-64 bg-gray-50 rounded border-2 border-dashed border-gray-300 flex items-center justify-center">
                        <div className="text-center">
                          <BarChart3 className="w-12 h-12 text-gray-400 mx-auto mb-2" />
                          <p className="text-gray-500">P&L Chart will be displayed here</p>
                          <p className="text-xs text-gray-400">Advanced charting coming soon</p>
                        </div>
                      </div>
                    </div>
                  </>
                ) : (
                  <div className="text-center py-12">
                    <BarChart3 className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                    <p className="text-gray-500">No analysis data available</p>
                    <button
                      onClick={fetchAnalysisData}
                      className="mt-4 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
                    >
                      Load Analysis Data
                    </button>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default PaperTradingPage;
