import React, { useState, useEffect, useCallback } from 'react';
import { 
  TrendingUp, 
  BarChart3, 
  Shield, 
  Plus, 
  X, 
  RefreshCw,
  PieChart
} from 'lucide-react';
import toast from 'react-hot-toast';
import { Line, AreaChart, Area, BarChart, Bar, PieChart as RechartsPieChart, Pie, Cell, Tooltip, XAxis, YAxis, CartesianGrid, ResponsiveContainer } from 'recharts';

// Error Boundary Wrapper Component
const ErrorBoundaryWrapper: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [hasError, setHasError] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  useEffect(() => {
    const handleError = (error: ErrorEvent) => {
      console.error('🚨 Tab Error:', error);
      setHasError(true);
      setError(new Error(error.message));
    };

    window.addEventListener('error', handleError);
    return () => window.removeEventListener('error', handleError);
  }, []);

  if (hasError) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-6">
        <h3 className="text-lg font-semibold text-red-800 mb-2">Something went wrong in this tab</h3>
        <p className="text-red-600 mb-4">{error?.message || 'An error occurred'}</p>
        <button
          onClick={() => window.location.reload()}
          className="bg-red-600 text-white px-4 py-2 rounded-lg hover:bg-red-700"
        >
          Reload Page
        </button>
      </div>
    );
  }

  return <>{children}</>;
};

const EnhancedPaperTradingPage: React.FC = () => {
  const [activeTab, setActiveTab] = useState('positions');
  const [showCreateUser, setShowCreateUser] = useState(false);
  const [newUser, setNewUser] = useState({
    username: '',
    email: '',
    initial_balance: 1000000
  });
  const [users, setUsers] = useState<any[]>([]);
  const [loadingUsers, setLoadingUsers] = useState(false);
  const [selectedUserId, setSelectedUserId] = useState<number>(1);

  const fetchUsers = async () => {
    setLoadingUsers(true);
    try {
      const response = await fetch('/api/enhanced-paper-trading/users');
      if (response.ok) {
        const usersData = await response.json();
        setUsers(usersData);
        
        // Try to find a user with positions, or default to user ID 1
        let targetUserId = 1; // Default to user ID 1 which has positions
        
        // Check if current selected user has positions
        if (selectedUserId) {
          try {
            const positionsResponse = await fetch(`/api/enhanced-paper-trading/positions/${selectedUserId}`);
            if (positionsResponse.ok) {
              const positions = await positionsResponse.json();
              if (positions && positions.length > 0) {
                targetUserId = selectedUserId; // Keep current selection if it has positions
                console.log(`✅ User ${selectedUserId} has ${positions.length} positions, keeping selection`);
              } else {
                console.log(`⚠️ User ${selectedUserId} has no positions, switching to user ID 1`);
              }
            }
          } catch (error) {
            console.log('Could not check positions for current user, defaulting to user ID 1');
          }
        }
        
        console.log(`🎯 Setting selected user to ID: ${targetUserId}`);
        setSelectedUserId(targetUserId);
      }
    } catch (error) {
      console.error('Error fetching users:', error);
    }
    setLoadingUsers(false);
  };

  const createUser = async () => {
    try {
      const response = await fetch('/api/enhanced-paper-trading/users', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(newUser)
      });
      if (response.ok) {
        setShowCreateUser(false);
        setNewUser({ username: '', email: '', initial_balance: 1000000 });
        // Refresh users list after creating a new user
        fetchUsers();
      }
    } catch (error) {
      console.error('Error creating user:', error);
    }
  };

  // Add error boundary state
  const [hasError, setHasError] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');

  // Error boundary effect
  useEffect(() => {
    const handleError = (error: ErrorEvent) => {
      console.error('🚨 Component Error:', error);
      setHasError(true);
      setErrorMessage(error.message || 'An error occurred');
    };

    window.addEventListener('error', handleError);
    return () => window.removeEventListener('error', handleError);
  }, []);

  // Fetch users on component mount
  useEffect(() => {
    fetchUsers();
  }, []);

  // Show error state if there's an error
  if (hasError) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="bg-white p-8 rounded-lg shadow-lg max-w-md">
          <h1 className="text-2xl font-bold text-red-600 mb-4">Something went wrong</h1>
          <p className="text-gray-600 mb-4">{errorMessage}</p>
          <button
            onClick={() => window.location.reload()}
            className="w-full bg-blue-600 text-white py-2 px-4 rounded-lg hover:bg-blue-700"
          >
            Reload Page
          </button>
        </div>
      </div>
    );
  }

  // Add a safety check to prevent rendering issues
  try {
    // Main component render
    return (
      <div className="min-h-screen bg-gray-50">
        {/* Header */}
        <div className="bg-white shadow-sm border-b">
          <div className="max-w-8xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex justify-between items-center py-6">
              <div>
                <h1 className="text-3xl font-bold text-gray-900">Paper Trading</h1>
                <p className="text-gray-600">Practice options trading with virtual money</p>
              </div>
              <button
                onClick={() => setShowCreateUser(true)}
                className="flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
              >
                <Plus className="w-4 h-4 mr-2" />
                Create User
              </button>
            </div>
          </div>
        </div>

        {/* Navigation Tabs */}
        <div className="max-w-8xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="border-b border-gray-200">
            <nav className="-mb-px flex space-x-8">
              {[
                { id: 'positions', name: 'Positions', icon: TrendingUp },
                { id: 'trade-history', name: 'Trade History', icon: TrendingUp },
                { id: 'analytics', name: 'Analytics', icon: BarChart3 },
                { id: 'risk-management', name: 'Risk Management', icon: Shield }
              ].map((tab) => {
                const Icon = tab.icon;
                return (
                  <button
                    key={tab.id}
                    onClick={() => setActiveTab(tab.id)}
                    className={`py-2 px-1 border-b-2 font-medium text-sm flex items-center ${
                      activeTab === tab.id
                        ? 'border-blue-500 text-blue-600'
                        : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                    }`}
                  >
                    <Icon className="w-4 h-4 mr-2" />
                    {tab.name}
                  </button>
                );
              })}
            </nav>
          </div>
        </div>

        {/* Main Content */}
        <div className="max-w-8xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          {loadingUsers ? (
            <div className="text-center py-8">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
              <p className="mt-2 text-gray-600">Loading users...</p>
            </div>
          ) : users.length === 0 ? (
            <div className="text-center py-8">
              <p className="text-gray-500">No users found. Please create a user first.</p>
            </div>
          ) : (
            <>
              {activeTab === 'positions' && (
                <ErrorBoundaryWrapper>
                  <PositionsTab users={users} selectedUserId={selectedUserId} setSelectedUserId={setSelectedUserId} />
                </ErrorBoundaryWrapper>
              )}
              {activeTab === 'trade-history' && (
                <ErrorBoundaryWrapper>
                  <TradeHistoryTab users={users} selectedUserId={selectedUserId} setSelectedUserId={setSelectedUserId} />
                </ErrorBoundaryWrapper>
              )}
              {activeTab === 'analytics' && (
                <ErrorBoundaryWrapper>
                  <AnalyticsTab users={users} selectedUserId={selectedUserId} setSelectedUserId={setSelectedUserId} />
                </ErrorBoundaryWrapper>
              )}
              {activeTab === 'risk-management' && (
                <ErrorBoundaryWrapper>
                  <RiskManagementTab users={users} selectedUserId={selectedUserId} setSelectedUserId={setSelectedUserId} />
                </ErrorBoundaryWrapper>
              )}
            </>
          )}
        </div>

        {/* Create User Modal */}
        {showCreateUser && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div className="bg-white rounded-lg p-6 w-96">
              <div className="flex justify-between items-center mb-4">
                <h3 className="text-lg font-semibold">Create New User</h3>
                <button onClick={() => setShowCreateUser(false)}>
                  <X className="w-5 h-5" />
                </button>
              </div>
              <div className="space-y-4">
                <input
                  type="text"
                  placeholder="Username"
                  value={newUser.username}
                  onChange={(e) => setNewUser({...newUser, username: e.target.value})}
                  className="w-full px-3 py-2 border rounded-lg"
                />
                <input
                  type="email"
                  placeholder="Email"
                  value={newUser.email}
                  onChange={(e) => setNewUser({...newUser, email: e.target.value})}
                  className="w-full px-3 py-2 border rounded-lg"
                />
                <input
                  type="number"
                  placeholder="Initial Balance"
                  value={newUser.initial_balance}
                  onChange={(e) => setNewUser({...newUser, initial_balance: Number(e.target.value)})}
                  className="w-full px-3 py-2 border rounded-lg"
                />
                <button
                  onClick={createUser}
                  className="w-full bg-blue-600 text-white py-2 rounded-lg hover:bg-blue-700"
                >
                  Create User
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    );
  } catch (error) {
    console.error('Error rendering EnhancedPaperTradingPage:', error);
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="bg-white p-8 rounded-lg shadow-lg max-w-md">
          <h1 className="text-2xl font-bold text-red-600 mb-4">Something went wrong</h1>
          <p className="text-gray-600 mb-4">{errorMessage}</p>
          <button
            onClick={() => window.location.reload()}
            className="w-full bg-blue-600 text-white py-2 px-4 rounded-lg hover:bg-blue-700"
          >
            Reload Page
          </button>
        </div>
      </div>
    );
  }







  
};

const PositionsTab: React.FC<{ users: any[], selectedUserId: number, setSelectedUserId: React.Dispatch<React.SetStateAction<number>> }> = ({ users, selectedUserId, setSelectedUserId }) => {
  const [positions, setPositions] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [squareOffLoading, setSquareOffLoading] = useState<number | null>(null); // Track which position is being squared off

  const loadPositions = useCallback(async () => {
    console.log(`🔄 Loading positions for user ID: ${selectedUserId}`);
    setLoading(true);
    try {
      const response = await fetch(`/api/enhanced-paper-trading/positions/${selectedUserId}`);
      console.log(`📡 Response status: ${response.status}`);
      if (response.ok) {
        const data = await response.json();
        console.log(`📊 Positions data received:`, data);
        console.log(`📊 Number of positions: ${Array.isArray(data) ? data.length : 'Not an array'}`);
        setPositions(data.positions || data);
      } else {
        console.error(`❌ Failed to load positions: ${response.status} ${response.statusText}`);
      }
    } catch (error) {
      console.error('❌ Error loading positions:', error);
    }
    setLoading(false);
  }, [selectedUserId]);

  useEffect(() => {
    loadPositions();
  }, [loadPositions]);

  // Reload positions when selected user changes
  useEffect(() => {
    if (selectedUserId) {
      loadPositions();
    }
  }, [selectedUserId, loadPositions]);

  const closePosition = async (positionId: number) => {
    try {
      const response = await fetch(`/api/enhanced-paper-trading/positions/${positionId}/close`, {
        method: 'POST'
      });
      if (response.ok) {
        loadPositions(); // Reload positions
      }
    } catch (error) {
      console.error('Error closing position:', error);
    }
  };

  const squareOffPosition = async (positionId: number, position: any) => {
    try {
      setSquareOffLoading(positionId);
      
      // First, get the current market price for the instrument
      let currentMarketPrice = position.current_price;
      
      try {
        // Get current price directly from NSE API for the specific instrument
        console.log(`🔄 Fetching current NSE price for ${position.symbol} ${position.strike_price} ${position.option_type} expiry ${position.expiry_date}...`);
        toast.loading(`Fetching current NSE price for ${position.symbol} ${position.strike_price} ${position.option_type}...`, { duration: 0 });
        
        // Use the OPTIMIZED endpoint for square off - only fetches specific expiry and strike
        const nseResponse = await fetch(`/api/nse/square-off-price?symbol=${position.symbol}&strike=${position.strike_price}&expiry_date=${position.expiry_date}&option_type=${position.option_type}`);
        
        if (nseResponse.ok) {
          const nseData = await nseResponse.json();
          
          // Use the most recent price available from NSE data
          currentMarketPrice = nseData.last_price || 
                              nseData.ask_price || 
                              nseData.bid_price || 
                              position.current_price;
          
          console.log(`✅ Fresh NSE price for ${position.symbol} ${position.strike_price} ${position.option_type}: ₹${currentMarketPrice}`);
          console.log('Price details:', {
            last_price: nseData.last_price,
            ask_price: nseData.ask_price,
            bid_price: nseData.bid_price,
            used_price: currentMarketPrice,
            expiry_date: nseData.expiry_date
          });
          
          toast.dismiss();
          toast.success(`Fresh NSE price fetched! Current price: ₹${currentMarketPrice}`);
        } else {
          console.warn('⚠️ Failed to fetch NSE data, using stored price');
          toast.dismiss();
          toast.error('Failed to fetch NSE data, using stored price');
        }
      } catch (priceError) {
        console.warn('⚠️ Could not fetch current market price, using stored price:', priceError);
        toast.dismiss();
        toast.error('Error fetching NSE data, using stored price');
        // Continue with stored price if market price fetch fails
      }

      // Now square off using the main endpoints that automatically fetches NSE price
      const response = await fetch(`/api/enhanced-paper-trading/positions/${positionId}/square-off`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({})  // No need to pass exit_price, it will fetch from NSE
      });
      
      if (response.ok) {
        const result = await response.json();
        const priceSource = currentMarketPrice === position.current_price ? 'stored price' : 'fresh NSE data';
        
        // Create detailed P&L summary
        let pnlSummary = `P&L: ₹${result.realized_pnl.toFixed(2)}`;
        
        // Add option-specific details if available
        if (result.option_type && result.strike_price) {
          pnlSummary += `\n${result.option_type} ${result.strike_price}`;
        }
        
        // Add position type
        if (result.position_type) {
          pnlSummary += ` (${result.position_type})`;
        }
        
        // Add break-even information
        if (result.break_even) {
          pnlSummary += `\nBreak-even: ₹${result.break_even.toFixed(2)}`;
        }
        
        // Add max profit/loss if available
        if (result.max_profit !== null && result.max_profit !== undefined) {
          if (result.max_profit === 'inf' || result.max_profit === Infinity) {
            pnlSummary += `\nMax Profit: Unlimited`;
          } else {
            pnlSummary += `\nMax Profit: ₹${result.max_profit.toFixed(2)}`;
          }
        }
        
        if (result.max_loss !== null && result.max_loss !== undefined) {
          if (result.max_loss === 'inf' || result.max_loss === Infinity) {
            pnlSummary += `\nMax Loss: Unlimited`;
          } else {
            pnlSummary += `\nMax Loss: ₹${result.max_loss.toFixed(2)}`;
          }
        }
        
        // Add ROI if available
        if (result.roi_percent !== null && result.roi_percent !== undefined) {
          pnlSummary += `\nROI: ${result.roi_percent.toFixed(2)}%`;
        }
        
        // Add payoff formula description if available
        if (result.payoff_formula) {
          pnlSummary += `\n\nFormula: ${result.payoff_formula}`;
        }
        
        toast.success(`Position squared off successfully at ₹${currentMarketPrice} (${priceSource})!\n\n${pnlSummary}`, { 
          duration: 8000,  // Show for 8 seconds to allow reading
          position: 'top-center'
        });
        
        loadPositions(); // Reload positions
      } else {
        const error = await response.json();
        toast.error(`Failed to square off position: ${error.detail}`);
      }
    } catch (error) {
      console.error('Error squaring off position:', error);
      toast.error('Error squaring off position');
    } finally {
      setSquareOffLoading(null);
    }
  };

  const getPnLColor = (pnl: number) => {
    if (pnl > 0) return 'text-green-600';
    if (pnl < 0) return 'text-red-600';
    return 'text-gray-600';
  };

  return (
    <div className="space-y-6">
      {/* User Selection */}
      <div className="bg-white rounded-lg shadow-sm p-6">
        <div className="flex items-center space-x-4">
          <label className="text-sm font-medium text-gray-700">Select User:</label>
          <select
            value={selectedUserId}
            onChange={(e) => setSelectedUserId(parseInt(e.target.value))}
            className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
          >
            {users.map((user) => (
              <option key={user.id} value={user.id}>{user.username}</option>
            ))}
          </select>
          <button
            onClick={loadPositions}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
          >
            Refresh
          </button>
        </div>
      </div>

      {/* Positions Table */}
      <div className="bg-white rounded-lg shadow-sm overflow-hidden">
        <div className="px-6 py-4 border-b border-gray-200">
          <h3 className="text-lg font-semibold text-gray-900">Open Positions</h3>
        </div>
        
        {loading ? (
          <div className="p-6 text-center">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
            <p className="mt-2 text-gray-600">Loading positions...</p>
          </div>
        ) : positions.length === 0 ? (
          <div className="p-6 text-center text-gray-500">
            No open positions found
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Symbol</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Type</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Strike</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Expiry</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Quantity</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Avg Price</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Current Price</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">P&L</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Actions</th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {positions.map((position) => (
                  <tr key={position.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                      {position.symbol}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                        position.option_type === 'CE' ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                      }`}>
                        {position.option_type}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      ₹{position.strike_price}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      {new Date(position.expiry_date).toLocaleDateString()}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      {position.quantity}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      ₹{position.avg_price}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      ₹{position.current_price}
                    </td>
                    <td className={`px-6 py-4 whitespace-nowrap text-sm font-medium ${getPnLColor(position.total_pnl)}`}>
                      ₹{position.total_pnl?.toFixed(2) || '0.00'}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
                      <div className="flex space-x-2">
                        <button
                          onClick={() => squareOffPosition(position.id, position)}
                          disabled={squareOffLoading === position.id}
                          className={`text-blue-600 hover:text-blue-900 text-xs px-2 py-1 border border-blue-300 rounded hover:bg-blue-50 disabled:opacity-50 disabled:cursor-not-allowed ${
                            squareOffLoading === position.id ? 'bg-blue-50' : ''
                          }`}
                          title="Square off position at current market price"
                        >
                          {squareOffLoading === position.id ? (
                            <div className="flex items-center">
                              <div className="animate-spin rounded-full h-3 w-3 border-b border-blue-600 mr-1"></div>
                              Squaring...
                            </div>
                          ) : (
                            'Square Off'
                          )}
                        </button>
                        <button
                          onClick={() => closePosition(position.id)}
                          className="text-red-600 hover:text-red-900 text-xs px-2 py-1 border border-red-300 rounded hover:bg-red-50"
                          title="Close position manually"
                        >
                          Close
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Position Summary */}
      {positions.length > 0 && (
        <div className="bg-white rounded-lg shadow-sm p-6">
          <h4 className="text-lg font-semibold text-gray-900 mb-4">Position Summary</h4>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="text-center">
              <p className="text-sm text-gray-600">Total Positions</p>
              <p className="text-2xl font-semibold text-gray-900">{positions.length}</p>
            </div>
            <div className="text-center">
              <p className="text-sm text-gray-600">Total P&L</p>
              <p className={`text-2xl font-semibold ${getPnLColor(
                positions.reduce((sum, pos) => sum + (pos.total_pnl || 0), 0)
              )}`}>
                ₹{positions.reduce((sum, pos) => sum + (pos.total_pnl || 0), 0).toFixed(2)}
              </p>
            </div>
            <div className="text-center">
              <p className="text-sm text-gray-600">Margin Used</p>
              <p className="text-2xl font-semibold text-gray-900">
                ₹{positions.reduce((sum, pos) => sum + (pos.margin_used || 0), 0).toFixed(2)}
              </p>
            </div>
            <div className="text-center">
              <p className="text-sm text-gray-600">Exposure</p>
              <p className="text-2xl font-semibold text-gray-900">
                ₹{positions.reduce((sum, pos) => sum + (pos.current_price * pos.quantity), 0).toFixed(2)}
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

// Analytics Tab Component
const AnalyticsTab: React.FC<{ users: any[], selectedUserId: number, setSelectedUserId: React.Dispatch<React.SetStateAction<number>> }> = ({ users, selectedUserId, setSelectedUserId }) => {
  const [analyticsData, setAnalyticsData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [dateRange, setDateRange] = useState<string>('30d');

  const loadAnalyticsData = useCallback(async () => {
    try {
      setLoading(true);
      console.log('🔄 Loading analytics data for user:', selectedUserId, 'date range:', dateRange);
      const response = await fetch(`/api/enhanced-paper-trading/analytics/${selectedUserId}?date_range=${dateRange}`);
      console.log('📡 Analytics API response status:', response.status);
      if (response.ok) {
        const data = await response.json();
        console.log('✅ Analytics data received:', data);
        setAnalyticsData(data);
      } else {
        console.error('❌ Failed to load analytics data, status:', response.status);
        const errorText = await response.text();
        console.error('❌ Error response:', errorText);
      }
    } catch (error) {
      console.error('💥 Error loading analytics data:', error);
    } finally {
      setLoading(false);
    }
  }, [selectedUserId, dateRange]);

  useEffect(() => {
    console.log('🔄 AnalyticsTab useEffect triggered, loadAnalyticsData:', loadAnalyticsData);
    loadAnalyticsData();
  }, [loadAnalyticsData]);

  // Debug: Log when analyticsData changes
  useEffect(() => {
    console.log('📊 Analytics data state updated:', analyticsData);
  }, [analyticsData]);

  const formatCurrency = (value: number) => `₹${value.toLocaleString()}`;
  const formatPercentage = (value: number) => `${value.toFixed(2)}%`;

  console.log('🎨 AnalyticsTab rendering, loading:', loading, 'data:', analyticsData);

  if (loading) {
    return (
      <div className="text-center py-8">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
        <p className="mt-2 text-gray-600">Loading analytics...</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white rounded-lg shadow-sm p-6">
        <div className="flex justify-between items-center mb-4">
          <h3 className="text-lg font-semibold text-gray-900">Trading Analytics</h3>
          <div className="flex items-center space-x-4">
            <select
              value={selectedUserId}
              onChange={(e) => setSelectedUserId(Number(e.target.value))}
              className="px-3 py-2 border border-gray-300 rounded-lg text-sm"
            >
              {users.map((user) => (
                <option key={user.id} value={user.id}>{user.username}</option>
              ))}
            </select>
            <select
              value={dateRange}
              onChange={(e) => setDateRange(e.target.value)}
              className="px-3 py-2 border border-gray-300 rounded-lg text-sm"
            >
              <option value="7d">Last 7 Days</option>
              <option value="30d">Last 30 Days</option>
              <option value="90d">Last 90 Days</option>
              <option value="1y">Last 1 Year</option>
              <option value="all">All Time</option>
            </select>
            <button
              onClick={loadAnalyticsData}
              className="flex items-center px-3 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 text-sm"
            >
              <RefreshCw className="w-4 h-4 mr-2" />
              Refresh
            </button>
          </div>
        </div>
      </div>

      {/* Performance Overview */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <div className="bg-white rounded-lg shadow-sm p-6">
          <div className="flex items-center">
            <div className="p-2 bg-green-100 rounded-lg">
              <TrendingUp className="w-6 h-6 text-green-600" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-600">Total P&L</p>
              <p className={`text-2xl font-semibold ${analyticsData?.total_pnl >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                {formatCurrency(analyticsData?.total_pnl || 0)}
              </p>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow-sm p-6">
          <div className="flex items-center">
            <div className="p-2 bg-blue-100 rounded-lg">
              <BarChart3 className="w-6 h-6 text-blue-600" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-600">Win Rate</p>
              <p className="text-2xl font-semibold text-gray-900">
                {formatPercentage(analyticsData?.win_rate || 0)}
              </p>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow-sm p-6">
          <div className="flex items-center">
            <div className="p-2 bg-purple-100 rounded-lg">
              <Shield className="w-6 h-6 text-purple-600" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-600">Profit Factor</p>
              <p className="text-2xl font-semibold text-gray-900">
                {analyticsData?.profit_factor?.toFixed(2) || '0.00'}
              </p>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow-sm p-6">
          <div className="flex items-center">
            <div className="p-2 bg-orange-100 rounded-lg">
              <TrendingUp className="w-6 h-6 text-orange-600" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-600">Total Trades</p>
              <p className="text-2xl font-semibold text-gray-900">
                {analyticsData?.total_trades || 0}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Charts Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* P&L Chart */}
        <div className="bg-white rounded-lg shadow-sm p-6">
          <h4 className="text-lg font-semibold text-gray-900 mb-4">P&L Over Time</h4>
          
          {/* Chart Summary */}
          {analyticsData?.pnl_over_time && analyticsData.pnl_over_time.length > 0 && (
            <div className="grid grid-cols-3 gap-4 mb-4">
              <div className="text-center p-3 bg-gray-50 rounded-lg">
                <p className="text-sm text-gray-600">Best Day</p>
                <p className="text-lg font-semibold text-green-600">
                  ₹{Math.max(...analyticsData.pnl_over_time.map((item: any) => item.trade_pnl)).toLocaleString()}
                </p>
              </div>
              <div className="text-center p-3 bg-gray-50 rounded-lg">
                <p className="text-sm text-gray-600">Worst Day</p>
                <p className="text-lg font-semibold text-red-600">
                  ₹{Math.min(...analyticsData.pnl_over_time.map((item: any) => item.trade_pnl)).toLocaleString()}
                </p>
              </div>
              <div className="text-center p-3 bg-gray-50 rounded-lg">
                <p className="text-sm text-gray-600">Current P&L</p>
                <p className={`text-lg font-semibold ${analyticsData.total_pnl >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                  ₹{analyticsData.total_pnl.toLocaleString()}
                </p>
              </div>
            </div>
          )}
          
          {/* Chart Controls */}
          <div className="flex items-center justify-between mb-4">
            <div className="flex space-x-2">
              <span className="text-sm text-gray-600">Chart Type:</span>
              <button className="px-3 py-1 text-xs bg-blue-600 text-white rounded-md">Area + Line</button>
            </div>
            <div className="text-xs text-gray-500">
              Hover over points to see trade details
            </div>
          </div>
          
          {analyticsData?.pnl_over_time && analyticsData.pnl_over_time.length > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={analyticsData.pnl_over_time}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                  <XAxis 
                    dataKey="date" 
                    stroke="#6b7280"
                    fontSize={12}
                    tickFormatter={(value) => new Date(value).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}
                  />
                  <YAxis 
                    stroke="#6b7280"
                    fontSize={12}
                    tickFormatter={(value) => `₹${value.toLocaleString()}`}
                  />
                  <Tooltip 
                    content={({ active, payload, label }) => {
                      if (active && payload && payload.length) {
                        const value = payload[0].value;
                        const isPositive = typeof value === 'number' && value >= 0;
                        const tradeData = analyticsData.pnl_over_time.find((item: any) => item.date === label);
                        return (
                          <div className="bg-white p-3 border border-gray-200 rounded-lg shadow-lg">
                            <p className="font-medium text-gray-900">
                              {new Date(label).toLocaleDateString('en-US', { 
                                weekday: 'long', 
                                year: 'numeric', 
                                month: 'long', 
                                day: 'numeric' 
                              })}
                            </p>
                            <p className={`text-sm font-semibold ${isPositive ? 'text-green-600' : 'text-red-600'}`}>
                              Cumulative P&L: ₹{typeof value === 'number' ? value.toLocaleString() : '0'}
                            </p>
                            {tradeData && (
                              <p className={`text-xs ${tradeData.trade_pnl >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                                Trade P&L: ₹{tradeData.trade_pnl.toLocaleString()} ({tradeData.strategy})
                              </p>
                            )}
                          </div>
                        );
                      }
                      return null;
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="cumulative_pnl"
                    stroke={analyticsData.total_pnl >= 0 ? "#10b981" : "#ef4444"}
                    fill={analyticsData.total_pnl >= 0 ? "#10b981" : "#ef4444"}
                    fillOpacity={0.1}
                    strokeWidth={2}
                  />
                  <Line
                    type="monotone"
                    dataKey="cumulative_pnl"
                    stroke={analyticsData.total_pnl >= 0 ? "#10b981" : "#ef4444"}
                    strokeWidth={2}
                    dot={{ fill: analyticsData.total_pnl >= 0 ? "#10b981" : "#ef4444", strokeWidth: 2, r: 4 }}
                    activeDot={{ r: 6, stroke: "#ffffff", strokeWidth: 2 }}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-64 bg-gray-50 rounded-lg flex items-center justify-center">
              <div className="text-center">
                <BarChart3 className="w-12 h-12 text-gray-400 mx-auto mb-2" />
                <p className="text-gray-500">No P&L data available</p>
                <p className="text-sm text-gray-400">Complete some trades to see your P&L progression</p>
              </div>
            </div>
          )}
        </div>

        {/* Strategy Performance */}
        <div className="bg-white rounded-lg shadow-sm p-6">
          <h4 className="text-lg font-semibold text-gray-900 mb-4">Strategy Performance</h4>
          
          {analyticsData?.strategy_performance && analyticsData.strategy_performance.length > 0 ? (
            <>
              {/* Strategy Summary Cards */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
                <div className="text-center p-3 bg-blue-50 rounded-lg">
                  <p className="text-sm text-blue-600">Total Strategies</p>
                  <p className="text-lg font-semibold text-blue-900">
                    {analyticsData.strategy_performance.length}
                  </p>
                </div>
                <div className="text-center p-3 bg-green-50 rounded-lg">
                  <p className="text-sm text-green-600">Best Strategy</p>
                  <p className="text-sm font-semibold text-green-900">
                    {analyticsData.strategy_performance.reduce((best: any, current: any) => 
                      (current.pnl > best.pnl ? current : best)
                    ).name}
                  </p>
                </div>
                <div className="text-center p-3 bg-purple-50 rounded-lg">
                  <p className="text-sm text-purple-600">Avg Win Rate</p>
                  <p className="text-lg font-semibold text-purple-900">
                    {formatPercentage(
                      analyticsData.strategy_performance.reduce((sum: number, strategy: any) => 
                        sum + strategy.win_rate, 0
                      ) / analyticsData.strategy_performance.length
                    )}
                  </p>
                </div>
                <div className="text-center p-3 bg-orange-50 rounded-lg">
                  <p className="text-sm text-orange-600">Total Trades</p>
                  <p className="text-lg font-semibold text-orange-900">
                    {analyticsData.strategy_performance.reduce((sum: number, strategy: any) => 
                      sum + strategy.total_trades, 0
                    )}
                  </p>
                </div>
              </div>

              {/* Performance Insights */}
              <div className="mb-6 p-4 bg-gradient-to-r from-blue-50 to-purple-50 rounded-lg border border-blue-200">
                <h5 className="text-sm font-semibold text-blue-900 mb-3">Performance Insights</h5>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6 text-sm">
                  <div className="flex items-center">
                    <div className="w-3 h-3 bg-red-500 rounded-full mr-3"></div>
                    <span className="text-gray-700">
                      {analyticsData.strategy_performance.filter((s: any) => s.pnl < 0).length} strategies losing money
                    </span>
                  </div>
                  <div className="flex items-center">
                    <div className="w-3 h-3 bg-yellow-500 rounded-full mr-3"></div>
                    <span className="text-gray-700">
                      {analyticsData.strategy_performance.filter((s: any) => s.win_rate < 50).length} strategies need improvement
                    </span>
                  </div>
                  <div className="flex items-center">
                    <div className="w-3 h-3 bg-green-500 rounded-full mr-3"></div>
                    <span className="text-gray-700">
                      Most active: {analyticsData.strategy_performance.reduce((max: any, current: any) => 
                        current.total_trades > max.total_trades ? current : max
                      ).name}
                    </span>
                  </div>
                </div>
              </div>

              {/* Strategy Performance Chart */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
                {/* Pie Chart - Trade Distribution */}
                <div className="h-80">
                  <div className="text-center mb-3">
                    <h5 className="text-sm font-medium text-gray-700">Trade Distribution by Strategy</h5>
                  </div>
                  <div className="h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <RechartsPieChart>
                        <Pie
                          data={analyticsData.strategy_performance}
                          cx="50%"
                          cy="50%"
                          labelLine={true}
                          label={({ name, percent }) => `${(percent * 100).toFixed(0)}%`}
                          outerRadius={50}
                          innerRadius={15}
                          fill="#8884d8"
                          dataKey="total_trades"
                          paddingAngle={3}
                        >
                          {analyticsData.strategy_performance.map((entry: any, index: number) => (
                            <Cell 
                              key={`cell-${index}`} 
                              fill={['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6'][index % 5]}
                              stroke="#ffffff"
                              strokeWidth={2}
                            />
                          ))}
                        </Pie>
                        <Tooltip 
                          content={({ active, payload }) => {
                            if (active && payload && payload.length) {
                              const data = payload[0].payload;
                              return (
                                <div className="bg-white p-3 border border-gray-200 rounded-lg shadow-lg">
                                  <p className="font-medium text-gray-900">{data.name}</p>
                                  <p className="text-sm text-gray-600">Trades: {data.total_trades}</p>
                                  <p className={`text-sm font-semibold ${data.pnl >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                                    P&L: ₹{data.pnl.toLocaleString()}
                                  </p>
                                </div>
                              );
                            }
                            return null;
                          }}
                        />
                      </RechartsPieChart>
                    </ResponsiveContainer>
                  </div>
                  
                  {/* Legend - Compact and contained */}
                  <div className="mt-3 flex flex-wrap justify-center gap-1.5">
                    {analyticsData.strategy_performance.map((strategy: any, index: number) => (
                      <div key={index} className="flex items-center bg-gray-50 px-2 py-1 rounded text-xs border">
                        <div 
                          className="w-2 h-2 rounded-full mr-1.5 flex-shrink-0" 
                          style={{ backgroundColor: ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6'][index % 5] }}
                        ></div>
                        <span className="text-gray-700 font-medium truncate max-w-[70px]">
                          {strategy.name.replace('_SQUARE_OFF', '')}
                        </span>
                        <span className="text-gray-500 ml-1">({strategy.total_trades})</span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Bar Chart - P&L Performance by Strategy */}
                <div className="h-80">
                  <div className="text-center mb-3">
                    <h5 className="text-sm font-medium text-gray-700">P&L Performance by Strategy</h5>
                  </div>
                  <div className="h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={analyticsData.strategy_performance} margin={{ bottom: 60 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                        <XAxis 
                          dataKey="name" 
                          stroke="#6b7280"
                          fontSize={10}
                          angle={-45}
                          textAnchor="end"
                          height={80}
                          interval={0}
                          tickFormatter={(value) => {
                            // Shorten strategy names for better display
                            if (value.includes('SQUARE_OFF')) {
                              return value.replace('_SQUARE_OFF', '');
                            }
                            return value;
                          }}
                        />
                        <YAxis 
                          stroke="#6b7280"
                          fontSize={12}
                          tickFormatter={(value) => `₹${value.toLocaleString()}`}
                        />
                        <Tooltip 
                          content={({ active, payload, label }) => {
                            if (active && payload && payload.length) {
                              const strategy = analyticsData.strategy_performance.find((s: any) => s.name === label);
                              return (
                                <div className="bg-white p-3 border border-gray-200 rounded-lg shadow-lg">
                                  <p className="font-medium text-gray-900">{strategy?.name}</p>
                                  <p className={`text-sm font-semibold ${strategy?.pnl >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                                    P&L: ₹{strategy?.pnl.toLocaleString()}
                                  </p>
                                  <p className="text-sm text-gray-600">
                                    Trades: {strategy?.total_trades} | Win Rate: {strategy?.win_rate.toFixed(1)}%
                                  </p>
                                </div>
                              );
                            }
                            return null;
                          }}
                        />
                        <Bar 
                          dataKey="pnl" 
                          fill="#3b82f6"
                          radius={[4, 4, 0, 0]}
                        />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>

              {/* Separator */}
              <div className="border-t border-gray-200 my-6"></div>

              {/* Strategy Details Table */}
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-gray-200">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider min-w-[200px]">
                        Strategy
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider min-w-[120px]">
                        P&L
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider min-w-[80px]">
                        Trades
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider min-w-[140px]">
                        Win Rate
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider min-w-[120px]">
                        Avg P&L
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider min-w-[140px]">
                        Performance
                      </th>
                    </tr>
                  </thead>
                  <tbody className="bg-white divide-y divide-gray-200">
                    {analyticsData.strategy_performance.map((strategy: any, index: number) => (
                      <tr key={index} className="hover:bg-gray-50">
                        <td className="px-4 py-3">
                          <div className="flex items-center">
                            <div className={`w-3 h-3 rounded-full mr-3 flex-shrink-0 ${
                              strategy.pnl >= 0 ? 'bg-green-500' : 'bg-red-500'
                            }`}></div>
                            <span className="text-sm font-medium text-gray-900 break-words">
                              {strategy.name}
                            </span>
                          </div>
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap">
                          <span className={`text-sm font-semibold ${strategy.pnl >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                            {formatCurrency(strategy.pnl)}
                          </span>
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-900">
                          {strategy.total_trades}
                        </td>
                        <td className="px-4 py-3">
                          <div className="flex items-center">
                            <span className="text-sm text-gray-900 mr-2 min-w-[40px]">{strategy.win_rate.toFixed(1)}%</span>
                            <div className="w-16 bg-gray-200 rounded-full h-2 flex-shrink-0">
                              <div 
                                className="bg-blue-600 h-2 rounded-full" 
                                style={{ width: `${strategy.win_rate}%` }}
                              ></div>
                            </div>
                          </div>
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap">
                          <span className={`text-sm font-medium ${strategy.pnl >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                            {formatCurrency(strategy.pnl / strategy.total_trades)}
                          </span>
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap">
                          <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                            strategy.win_rate >= 70 ? 'bg-green-100 text-green-800' :
                            strategy.win_rate >= 50 ? 'bg-yellow-100 text-yellow-800' :
                            'bg-red-100 text-red-800'
                          }`}>
                            {strategy.win_rate >= 70 ? 'Excellent' :
                             strategy.win_rate >= 50 ? 'Good' : 'Needs Improvement'}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          ) : (
            <div className="h-64 bg-gray-50 rounded-lg flex items-center justify-center">
              <div className="text-center">
                <PieChart className="w-12 h-12 text-gray-400 mx-auto mb-2" />
                <p className="text-gray-500">No strategy data available</p>
                <p className="text-sm text-gray-400">Complete trades with different strategies to see performance</p>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Detailed Analytics */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Monthly Performance */}
        <div className="bg-white rounded-lg shadow-sm p-6">
          <h4 className="text-lg font-semibold text-gray-900 mb-4">Monthly Performance</h4>
          <div className="space-y-3">
            {analyticsData?.monthly_performance?.map((month: any, index: number) => (
              <div key={index} className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
                <span className="font-medium text-gray-700">{month.month}</span>
                <div className="flex items-center space-x-4">
                  <span className={`text-sm ${month.pnl >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                    {formatCurrency(month.pnl)}
                  </span>
                  <span className="text-sm text-gray-500">
                    {month.trades} trades
                  </span>
                </div>
              </div>
            )) || (
              <div className="text-center py-8 text-gray-500">
                No monthly data available
              </div>
            )}
          </div>
        </div>

        {/* Top Performing Strategies */}
        <div className="bg-white rounded-lg shadow-sm p-6">
          <h4 className="text-lg font-semibold text-gray-900 mb-4">Top Performing Strategies</h4>
          <div className="space-y-3">
            {analyticsData?.strategy_performance?.map((strategy: any, index: number) => (
              <div key={index} className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
                <div>
                  <span className="font-medium text-gray-700">{strategy.name}</span>
                  <p className="text-sm text-gray-500">{strategy.total_trades} trades</p>
                </div>
                <div className="text-right">
                  <span className={`text-sm font-medium ${strategy.pnl >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                    {formatCurrency(strategy.pnl)}
                  </span>
                  <p className="text-sm text-gray-500">
                    {formatPercentage(strategy.win_rate)}
                  </p>
                </div>
              </div>
            )) || (
              <div className="text-center py-8 text-gray-500">
                No strategy data available
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Risk Metrics */}
      <div className="bg-white rounded-lg shadow-sm p-6">
        <h4 className="text-lg font-semibold text-gray-900 mb-4">Risk Metrics</h4>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="text-center">
            <div className="text-3xl font-bold text-blue-600 mb-2">
              {analyticsData?.max_drawdown?.toFixed(2) || '0.00'}%
            </div>
            <p className="text-sm text-gray-600">Max Drawdown</p>
          </div>
          <div className="text-center">
            <div className="text-3xl font-bold text-green-600 mb-2">
              {analyticsData?.sharpe_ratio?.toFixed(2) || '0.00'}
            </div>
            <p className="text-sm text-gray-600">Sharpe Ratio</p>
          </div>
          <div className="text-center">
            <div className="text-3xl font-bold text-purple-600 mb-2">
              {analyticsData?.avg_trade_duration?.toFixed(0) || '0'} days
            </div>
            <p className="text-sm text-gray-600">Avg Trade Duration</p>
          </div>
        </div>
      </div>
    </div>
  );
};

const RiskManagementTab: React.FC<{ users: any[], selectedUserId: number, setSelectedUserId: React.Dispatch<React.SetStateAction<number>> }> = ({ users, selectedUserId, setSelectedUserId }) => {
  const [riskData, setRiskData] = useState<any>(null);
  const [alerts, setAlerts] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [showRiskControls, setShowRiskControls] = useState(false);

  const loadRiskData = useCallback(async () => {
    setLoading(true);
    try {
      const response = await fetch(`/api/enhanced-paper-trading/risk-metrics/${selectedUserId}`);
      if (response.ok) {
        const data = await response.json();
        setRiskData(data);
      }
    } catch (error) {
      console.error('Error loading risk data:', error);
    }
    setLoading(false);
  }, [selectedUserId]);

  const loadAlerts = useCallback(async () => {
    try {
      // This would call the risk alerts endpoint
      // For now, we'll simulate some alerts
      const mockAlerts = [
        {
          id: 1,
          type: 'HIGH_MARGIN_UTILIZATION',
          severity: 'MEDIUM',
          message: 'Margin utilization is approaching limit',
          timestamp: new Date().toISOString(),
          data: { utilization: 75 }
        }
      ];
      setAlerts(mockAlerts);
    } catch (error) {
      console.error('Error loading alerts:', error);
    }
  }, []);

  useEffect(() => {
    loadRiskData();
    loadAlerts();
  }, [loadRiskData, loadAlerts]);



  const getRiskLevelColor = (level: string) => {
    switch (level) {
      case 'HIGH': return 'text-red-600 bg-red-100';
      case 'MEDIUM': return 'text-yellow-600 bg-yellow-100';
      case 'LOW': return 'text-green-600 bg-green-100';
      default: return 'text-gray-600 bg-gray-100';
    }
  };

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'CRITICAL': return 'bg-red-100 text-red-800 border-red-200';
      case 'HIGH': return 'bg-orange-100 text-orange-800 border-orange-200';
      case 'MEDIUM': return 'bg-yellow-100 text-yellow-800 border-yellow-200';
      case 'LOW': return 'bg-blue-100 text-blue-800 border-blue-200';
      default: return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  return (
    <div className="space-y-6">
      {/* User Selection */}
      <div className="bg-white rounded-lg shadow-sm p-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <label className="text-sm font-medium text-gray-700">Select User:</label>
            <select
              value={selectedUserId}
              onChange={(e) => setSelectedUserId(parseInt(e.target.value))}
              className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
            >
              {users.map((user) => (
                <option key={user.id} value={user.id}>{user.username}</option>
              ))}
            </select>
          </div>
          
          <button
            onClick={() => setShowRiskControls(!showRiskControls)}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
          >
            {showRiskControls ? 'Hide' : 'Show'} Risk Controls
          </button>
        </div>
      </div>

      {/* Risk Overview */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <div className="bg-white rounded-lg shadow-sm p-6">
          <div className="flex items-center">
            <div className="p-2 bg-blue-100 rounded-lg">
              <Shield className="w-6 h-6 text-blue-600" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-600">Risk Level</p>
              <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${getRiskLevelColor(riskData?.risk_level || 'LOW')}`}>
                {riskData?.risk_level || 'LOW'}
              </span>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow-sm p-6">
          <div className="flex items-center">
            <div className="p-2 bg-green-100 rounded-lg">
              <TrendingUp className="w-6 h-6 text-green-600" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-600">Margin Used</p>
              <p className="text-2xl font-semibold text-gray-900">
                ₹{riskData?.total_margin_used?.toLocaleString() || '0'}
              </p>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow-sm p-6">
          <div className="flex items-center">
            <div className="p-2 bg-yellow-100 rounded-lg">
              <TrendingUp className="w-6 h-6 text-yellow-600" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-600">Portfolio Concentration</p>
              <p className="text-2xl font-semibold text-gray-900">
                {riskData?.portfolio_concentration?.toFixed(2) || '0'}%
              </p>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow-sm p-6">
          <div className="flex items-center">
            <div className="p-2 bg-purple-100 rounded-lg">
              <BarChart3 className="w-6 h-6 text-purple-600" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-600">VaR (95%)</p>
              <p className="text-2xl font-semibold text-gray-900">
                ₹{riskData?.var_95?.toLocaleString() || '0'}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Risk Controls */}
      {showRiskControls && (
        <div className="bg-white rounded-lg shadow-sm p-6">
          <h4 className="text-lg font-semibold text-gray-900 mb-4">Risk Controls</h4>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="p-4 border border-gray-200 rounded-lg">
              <h5 className="font-medium text-gray-900 mb-2">Position Limits</h5>
              <p className="text-sm text-gray-600 mb-3">Set maximum position size limits</p>
              <button className="w-full px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700">
                Configure Limits
              </button>
            </div>
            
            <div className="p-4 border border-gray-200 rounded-lg">
              <h5 className="font-medium text-gray-900 mb-2">Daily Loss Limits</h5>
              <p className="text-sm text-gray-600 mb-3">Set maximum daily loss thresholds</p>
              <button className="w-full px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700">
                Set Thresholds
              </button>
            </div>
            
            <div className="p-4 border border-gray-200 rounded-lg">
              <h5 className="font-medium text-gray-900 mb-2">Margin Alerts</h5>
              <p className="text-sm text-gray-600 mb-3">Configure margin utilization alerts</p>
              <button className="w-full px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700">
                Setup Alerts
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Risk Alerts */}
      <div className="bg-white rounded-lg shadow-sm p-6">
        <h4 className="text-lg font-semibold text-gray-900 mb-4">Risk Alerts</h4>
        {alerts.length === 0 ? (
          <p className="text-gray-500 text-center">No active risk alerts</p>
        ) : (
          <div className="space-y-3">
            {alerts.map((alert) => (
              <div
                key={alert.id}
                className={`p-4 rounded-lg border ${getSeverityColor(alert.severity)}`}
              >
                <div className="flex items-center justify-between">
                  <div>
                    <p className="font-medium">{alert.message}</p>
                    <p className="text-sm opacity-75">
                      {new Date(alert.timestamp).toLocaleString()}
                    </p>
                  </div>
                  <span className={`px-2 py-1 text-xs font-semibold rounded-full ${
                    alert.severity === 'CRITICAL' ? 'bg-red-200 text-red-800' :
                    alert.severity === 'HIGH' ? 'bg-orange-200 text-orange-800' :
                    alert.severity === 'MEDIUM' ? 'bg-yellow-200 text-yellow-800' :
                    'bg-blue-200 text-blue-800'
                  }`}>
                    {alert.severity}
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Detailed Risk Metrics */}
      <div className="bg-white rounded-lg shadow-sm p-6">
        <h4 className="text-lg font-semibold text-gray-900 mb-4">Detailed Risk Metrics</h4>
        {loading ? (
          <div className="text-center">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
            <p className="mt-2 text-gray-600">Loading risk metrics...</p>
          </div>
        ) : riskData ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <h5 className="font-medium text-gray-900 mb-3">Portfolio Metrics</h5>
              <div className="space-y-2">
                <div className="flex justify-between">
                  <span className="text-gray-600">Total Exposure:</span>
                  <span className="font-medium">₹{riskData.total_exposure?.toLocaleString() || '0'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Available Margin:</span>
                  <span className="font-medium">₹{riskData.available_margin?.toLocaleString() || '0'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Max Loss Potential:</span>
                  <span className="font-medium text-red-600">₹{riskData.max_loss_potential?.toLocaleString() || '0'}</span>
                </div>
              </div>
            </div>
            
            <div>
              <h5 className="font-medium text-gray-900 mb-3">Risk Indicators</h5>
              <div className="space-y-2">
                <div className="flex justify-between">
                  <span className="text-gray-600">Portfolio Beta:</span>
                  <span className="font-medium">{riskData.beta?.toFixed(3) || '0.000'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Correlation:</span>
                  <span className="font-medium">{riskData.correlation?.toFixed(3) || '0.000'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Max Drawdown:</span>
                  <span className="font-medium text-red-600">₹{riskData.max_drawdown?.toLocaleString() || '0'}</span>
                </div>
              </div>
            </div>
          </div>
        ) : (
          <p className="text-gray-500 text-center">No risk data available</p>
        )}
      </div>
    </div>
  );
};

// Trade History Tab Component
const TradeHistoryTab: React.FC<{ users: any[], selectedUserId: number, setSelectedUserId: React.Dispatch<React.SetStateAction<number>> }> = ({ users, selectedUserId, setSelectedUserId }) => {
  const [tradeHistory, setTradeHistory] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [filters, setFilters] = useState({
    symbol: '',
    optionType: '',
    tradeType: '',
    strategy: '',
    dateRange: '30' // days
  });

  const loadTradeHistory = useCallback(async () => {
    setLoading(true);
    try {
      const response = await fetch(`/api/enhanced-paper-trading/trade-history/${selectedUserId}`);
      if (response.ok) {
        const data = await response.json();
        setTradeHistory(data);
      } else {
        console.error('Failed to load trade history');
      }
    } catch (error) {
      console.error('Error loading trade history:', error);
    }
    setLoading(false);
  }, [selectedUserId]);

  useEffect(() => {
    loadTradeHistory();
  }, [loadTradeHistory]);

  const formatDate = (dateString: string | null | undefined) => {
    if (!dateString) {
      return 'N/A';
    }
    
    try {
      // Parse the date string and treat it as UTC if it's in ISO format
      let date: Date;
      if (dateString.includes('T') && dateString.includes('Z')) {
        // ISO format with Z suffix - treat as UTC
        date = new Date(dateString);
      } else if (dateString.includes('T')) {
        // ISO format without Z - treat as local time
        date = new Date(dateString);
      } else {
        // Other format - try to parse normally
        date = new Date(dateString);
      }
      
      if (isNaN(date.getTime())) {
        return 'Invalid Date';
      }
      
      // Convert to local time and format
      return date.toLocaleDateString('en-IN', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        timeZoneName: 'short'
      });
    } catch (error) {
      console.error('Error formatting date:', dateString, error);
      return 'Invalid Date';
    }
  };

  const getPnLColor = (pnl: number) => {
    return pnl >= 0 ? 'text-green-600' : 'text-red-600';
  };

  const getTradeTypeColor = (tradeType: string | null | undefined) => {
    if (!tradeType) {
      return 'text-gray-600 bg-gray-100';
    }
    
    if (tradeType.includes('LONG')) return 'text-blue-600 bg-blue-100';
    if (tradeType.includes('SHORT')) return 'text-purple-600 bg-purple-100';
    return 'text-gray-600 bg-gray-100';
  };

  const filteredTradeHistory = tradeHistory.filter(trade => {
    if (filters.symbol && !trade.symbol.includes(filters.symbol.toUpperCase())) return false;
    if (filters.optionType && trade.option_type !== filters.optionType) return false;
    if (filters.tradeType && !trade.trade_type.includes(filters.tradeType.toUpperCase())) return false;
    if (filters.strategy && !trade.strategy.includes(filters.strategy.toUpperCase())) return false;
    return true;
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white rounded-lg shadow-sm p-6">
        <div className="flex justify-between items-center mb-4">
          <h3 className="text-lg font-semibold text-gray-900">Trade History</h3>
          <div className="flex items-center space-x-4">
            <select
              value={selectedUserId}
              onChange={(e) => setSelectedUserId(Number(e.target.value))}
              className="px-3 py-2 border border-gray-300 rounded-lg text-sm"
            >
              {users.map((user) => (
                <option key={user.id} value={user.id}>{user.username}</option>
              ))}
            </select>
            <button
              onClick={loadTradeHistory}
              className="flex items-center px-3 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 text-sm"
            >
              <RefreshCw className="w-4 h-4 mr-2" />
              Refresh
            </button>
          </div>
        </div>

        {/* Filters */}
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-6">
          <input
            type="text"
            placeholder="Symbol (e.g., NIFTY)"
            value={filters.symbol}
            onChange={(e) => setFilters({...filters, symbol: e.target.value})}
            className="px-3 py-2 border border-gray-300 rounded-lg text-sm"
          />
          <select
            value={filters.optionType}
            onChange={(e) => setFilters({...filters, optionType: e.target.value})}
            className="px-3 py-2 border border-gray-300 rounded-lg text-sm"
          >
            <option value="">All Types</option>
            <option value="CE">Call (CE)</option>
            <option value="PE">Put (PE)</option>
          </select>
          <select
            value={filters.tradeType}
            onChange={(e) => setFilters({...filters, tradeType: e.target.value})}
            className="px-3 py-2 border border-gray-300 rounded-lg text-sm"
          >
            <option value="">All Trades</option>
            <option value="LONG">Long</option>
            <option value="SHORT">Short</option>
          </select>
          <select
            value={filters.strategy}
            onChange={(e) => setFilters({...filters, strategy: e.target.value})}
            className="px-3 py-2 border border-gray-300 rounded-lg text-sm"
          >
            <option value="">All Strategies</option>
            <option value="LONG_CE">Long Call</option>
            <option value="LONG_PE">Long Put</option>
            <option value="SHORT_CE">Short Call</option>
            <option value="SHORT_PE">Short Put</option>
          </select>
          <select
            value={filters.dateRange}
            onChange={(e) => setFilters({...filters, dateRange: e.target.value})}
            className="px-3 py-2 border border-gray-300 rounded-lg text-sm"
          >
            <option value="7">Last 7 days</option>
            <option value="30">Last 30 days</option>
            <option value="90">Last 90 days</option>
            <option value="365">Last year</option>
          </select>
        </div>

        {/* Trade History Table */}
        {loading ? (
          <div className="text-center py-8">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
            <p className="mt-2 text-gray-600">Loading trade history...</p>
          </div>
        ) : filteredTradeHistory.length === 0 ? (
          <div className="text-center py-8">
            <p className="text-gray-500">No trade history found</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Trade Details
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Entry
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Exit
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    P&L
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Duration
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Strategy
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {filteredTradeHistory.map((trade) => (
                  <tr key={trade.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div>
                        <div className="text-sm font-medium text-gray-900">
                          {trade.symbol} {trade.strike_price} {trade.option_type}
                        </div>
                        <div className="text-sm text-gray-500">
                          {trade.trade_type} • Qty: {trade.quantity}
                        </div>
                        <div className="text-xs text-gray-400">
                          Expiry: {trade.expiry_date ? new Date(trade.expiry_date).toLocaleDateString() : 'N/A'}
                        </div>
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="text-sm text-gray-900">
                        ₹{parseFloat(trade.entry_price || 0).toFixed(2)}
                      </div>
                      <div className="text-sm text-gray-500">
                        {formatDate(trade.entry_time)}
                      </div>
                      <div className="text-xs text-gray-400">
                        Value: ₹{parseFloat(trade.entry_value || 0).toLocaleString()}
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      {trade.exit_price ? (
                        <>
                          <div className="text-sm text-gray-900">
                            ₹{parseFloat(trade.exit_price).toFixed(2)}
                          </div>
                          <div className="text-sm text-gray-500">
                            {formatDate(trade.exit_time)}
                          </div>
                          <div className="text-xs text-gray-400">
                            Value: ₹{parseFloat(trade.exit_value || 0).toLocaleString()}
                          </div>
                        </>
                      ) : (
                        <div className="text-gray-400">
                          <div className="text-sm">Open Position</div>
                          <div className="text-xs">No exit data</div>
                        </div>
                      )}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      {trade.net_pnl !== null && trade.net_pnl !== undefined ? (
                        <div>
                          <div className={`text-sm font-medium ${getPnLColor(parseFloat(trade.net_pnl))}`}>
                            ₹{parseFloat(trade.net_pnl).toFixed(2)}
                          </div>
                          <div className="text-xs text-gray-500">
                            Gross: ₹{parseFloat(trade.gross_pnl || 0).toFixed(2)}
                          </div>
                          <div className="text-xs text-gray-400">
                            Charges: ₹{parseFloat(trade.total_charges || 0).toFixed(2)}
                          </div>
                        </div>
                      ) : (
                        <span className="text-gray-400 text-sm">Calculating...</span>
                      )}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="text-sm text-gray-900">
                        {trade.duration_days !== null && trade.duration_days !== undefined ? `${trade.duration_days} days` : 'N/A'}
                      </div>
                      {trade.break_even_price && (
                        <div className="text-xs text-gray-500">
                          BEP: ₹{parseFloat(trade.break_even_price).toFixed(2)}
                        </div>
                      )}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${getTradeTypeColor(trade.strategy || 'UNKNOWN')}`}>
                        {trade.strategy || 'Unknown'}
                      </span>
                      {trade.exit_reason && (
                        <div className="text-xs text-gray-500 mt-1">
                          {trade.exit_reason}
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Summary Statistics */}
      {filteredTradeHistory.length > 0 && (
        <div className="bg-white rounded-lg shadow-sm p-6">
          <h4 className="text-lg font-semibold text-gray-900 mb-4">Summary Statistics</h4>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
            <div>
              <p className="text-sm font-medium text-gray-600">Total Trades</p>
              <p className="text-2xl font-bold text-gray-900">{filteredTradeHistory.length}</p>
            </div>
            <div>
              <p className="text-sm font-medium text-gray-600">Winning Trades</p>
              <p className="text-2xl font-bold text-green-600">
                {filteredTradeHistory.filter(t => parseFloat(t.net_pnl || 0) > 0).length}
              </p>
            </div>
            <div>
              <p className="text-sm font-medium text-gray-600">Total P&L</p>
              <p className={`text-2xl font-bold ${getPnLColor(
                filteredTradeHistory.reduce((sum, t) => sum + parseFloat(t.net_pnl || 0), 0)
              )}`}>
                ₹{filteredTradeHistory.reduce((sum, t) => sum + parseFloat(t.net_pnl || 0), 0).toFixed(2)}
              </p>
            </div>
            <div>
              <p className="text-sm font-medium text-gray-600">Win Rate</p>
              <p className="text-2xl font-bold text-gray-900">
                {filteredTradeHistory.length > 0 
                  ? ((filteredTradeHistory.filter(t => parseFloat(t.net_pnl || 0) > 0).length / filteredTradeHistory.length) * 100).toFixed(1)
                  : '0'
                }%
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default EnhancedPaperTradingPage;
