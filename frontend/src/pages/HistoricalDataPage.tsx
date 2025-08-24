import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { BarChart3, Calendar, Download, TrendingUp, TrendingDown, Target, Activity, RefreshCw } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, BarChart, Bar } from 'recharts';
import DatePicker from 'react-datepicker';
import toast from 'react-hot-toast';
import { format, subDays } from 'date-fns';

interface HistoricalRecord {
  date: string;
  open_price: string;
  high_price: string;
  low_price: string;
  close_price: string;
  volume: number;
  implied_volatility: string;
}

interface HistoricalDataResponse {
  symbol: string;
  expiry_date: string;
  data: HistoricalRecord[];
}

const HistoricalDataPage: React.FC = () => {
  const { symbol } = useParams<{ symbol: string }>();
  const [selectedSymbol, setSelectedSymbol] = useState(symbol || 'NIFTY');
  const [selectedExpiry, setSelectedExpiry] = useState<string>('');
  const [startDate, setStartDate] = useState<Date>(subDays(new Date(), 30));
  const [endDate, setEndDate] = useState<Date>(new Date());
  const [historicalData, setHistoricalData] = useState<HistoricalDataResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [expiryDates, setExpiryDates] = useState<string[]>([]);
  const [expiryLoading, setExpiryLoading] = useState(false);

  // Fetch expiry dates from API
  const fetchExpiryDates = async () => {
    try {
      setExpiryLoading(true);
      const response = await fetch('/api/nifty/expiries?count=12');
      if (response.ok) {
        const data = await response.json();
        const dates = data.expiry_dates.map((expiry: any) => expiry.date);
        setExpiryDates(dates);
      } else {
        console.error('Failed to fetch expiry dates');
        // Fallback to some default dates if API fails
        setExpiryDates([
          '2025-08-28',
          '2025-09-02',
          '2025-09-09',
          '2025-09-16',
          '2025-09-23'
        ]);
      }
    } catch (error) {
      console.error('Error fetching expiry dates:', error);
      // Fallback to some default dates if API fails
      setExpiryDates([
        '2025-08-28',
        '2025-09-02',
        '2025-09-09',
        '2025-09-16',
        '2025-09-23'
      ]);
    } finally {
      setExpiryLoading(false);
    }
  };

  // Fetch expiry dates on component mount
  useEffect(() => {
    fetchExpiryDates();
  }, []);

  useEffect(() => {
    if (selectedSymbol && selectedExpiry && startDate && endDate) {
      fetchHistoricalData();
    }
  }, [selectedSymbol, selectedExpiry, startDate, endDate]);

  const fetchHistoricalData = async () => {
    if (!selectedSymbol || !selectedExpiry || !startDate || !endDate) return;
    
    setLoading(true);
    try {
      const response = await fetch(
        `/api/historical/${selectedSymbol}?expiry_date=${selectedExpiry}&start_date=${format(startDate, 'yyyy-MM-dd')}&end_date=${format(endDate, 'yyyy-MM-dd')}`
      );
      
      if (response.ok) {
        const data = await response.json();
        setHistoricalData(data);
      } else {
        toast.error('Failed to fetch historical data');
      }
    } catch (error) {
      toast.error('Error fetching historical data');
      console.error('Error:', error);
    } finally {
      setLoading(false);
    }
  };

  const downloadHistoricalData = async () => {
    if (!selectedSymbol || !selectedExpiry || !startDate || !endDate) {
      toast.error('Please select all required fields');
      return;
    }
    
    try {
      const response = await fetch(`/api/historical/${selectedSymbol}/download`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          start_date: format(startDate, 'yyyy-MM-dd'),
          end_date: format(endDate, 'yyyy-MM-dd'),
          expiry_date: selectedExpiry
        })
      });
      
      if (response.ok) {
        const result = await response.json();
        toast.success(result.message);
        fetchHistoricalData(); // Refresh data
      } else {
        toast.error('Failed to download historical data');
      }
    } catch (error) {
      toast.error('Error downloading historical data');
      console.error('Error:', error);
    }
  };

  const chartData = historicalData?.data.map(record => ({
    date: format(new Date(record.date), 'MMM dd'),
    open: record.open_price ? parseFloat(record.open_price) : null,
    high: record.high_price ? parseFloat(record.high_price) : null,
    low: record.low_price ? parseFloat(record.low_price) : null,
    close: record.close_price ? parseFloat(record.close_price) : null,
    volume: record.volume || 0,
    implied_volatility: record.implied_volatility ? parseFloat(record.implied_volatility) * 100 : null,
  })) || [];

  const stats = historicalData?.data.reduce((acc, record) => {
    const close = parseFloat(record.close_price || '0');
    const volume = record.volume || 0;
    
    if (close > 0) {
      acc.totalVolume += volume;
      acc.avgPrice += close;
      acc.priceCount++;
    }
    
    return acc;
  }, { totalVolume: 0, avgPrice: 0, priceCount: 0 }) || { totalVolume: 0, avgPrice: 0, priceCount: 0 };

  const avgPrice = stats.priceCount > 0 ? stats.avgPrice / stats.priceCount : 0;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white rounded-lg shadow p-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Historical Data</h1>
            <p className="text-gray-600">Historical options data analysis and charts</p>
          </div>
          <div className="flex items-center space-x-3">
            <button
              onClick={fetchHistoricalData}
              disabled={loading}
              className="inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500"
            >
              <RefreshCw className={`h-4 w-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
              Refresh
            </button>
            <button
              onClick={downloadHistoricalData}
              className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-primary-600 hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500"
            >
              <Download className="h-4 w-4 mr-2" />
              Download
            </button>
          </div>
        </div>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-lg shadow p-6">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Symbol</label>
            <select
              value={selectedSymbol}
              onChange={(e) => setSelectedSymbol(e.target.value)}
              className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
            >
              <option value="NIFTY">NIFTY</option>
              <option value="BANKNIFTY">BANKNIFTY</option>
              <option value="RELIANCE">RELIANCE</option>
              <option value="TCS">TCS</option>
              <option value="AAPL">AAPL</option>
              <option value="TSLA">TSLA</option>
            </select>
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Expiry Date</label>
            <select
              value={selectedExpiry}
              onChange={(e) => setSelectedExpiry(e.target.value)}
              className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
            >
              <option value="">Select Expiry Date</option>
              {expiryLoading ? (
                <option value="">Loading expiry dates...</option>
              ) : (
                expiryDates.map((date) => (
                  <option key={date} value={date}>
                    {format(new Date(date), 'MMM dd, yyyy')}
                  </option>
                ))
              )}
            </select>
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Start Date</label>
            <DatePicker
              selected={startDate}
              onChange={(date: Date) => setStartDate(date)}
              className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
              dateFormat="MMM dd, yyyy"
            />
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">End Date</label>
            <DatePicker
              selected={endDate}
              onChange={(date: Date) => setEndDate(date)}
              className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
              dateFormat="MMM dd, yyyy"
            />
          </div>
        </div>
      </div>

      {/* Statistics Cards */}
      {historicalData && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="bg-white rounded-lg shadow p-6">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <BarChart3 className="h-8 w-8 text-primary-600" />
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Total Records</p>
                <p className="text-2xl font-semibold text-gray-900">{historicalData.data.length}</p>
              </div>
            </div>
          </div>
          
          <div className="bg-white rounded-lg shadow p-6">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <TrendingUp className="h-8 w-8 text-green-600" />
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Average Price</p>
                <p className="text-2xl font-semibold text-gray-900">₹{avgPrice.toFixed(2)}</p>
              </div>
            </div>
          </div>
          
          <div className="bg-white rounded-lg shadow p-6">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <Activity className="h-8 w-8 text-blue-600" />
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Total Volume</p>
                <p className="text-2xl font-semibold text-gray-900">{stats.totalVolume.toLocaleString()}</p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Price Chart */}
      {chartData.length > 0 && (
        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Price Movement</h3>
          <ResponsiveContainer width="100%" height={400}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="open" stroke="#3b82f6" name="Open" strokeWidth={2}/>
              <Line type="monotone" dataKey="high" stroke="#10b981" name="High" strokeWidth={2}/>
              <Line type="monotone" dataKey="low" stroke="#ef4444" name="Low" strokeWidth={2}/>
              <Line type="monotone" dataKey="close" stroke="#8b5cf6" name="Close" strokeWidth={3}/>
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Volume Chart */}
      {chartData.length > 0 && (
        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Volume & Implied Volatility</h3>
          <ResponsiveContainer width="100%" height={400}>
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis yAxisId="left" />
              <YAxis yAxisId="right" orientation="right" />
              <Tooltip />
              <Legend />
              <Bar yAxisId="left" dataKey="volume" fill="#3b82f6" name="Volume" />
              <Line yAxisId="right" type="monotone" dataKey="implied_volatility" stroke="#ef4444" name="IV %" strokeWidth={2}/>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Data Table */}
      {historicalData && (
        <div className="bg-white rounded-lg shadow overflow-hidden">
          <div className="px-6 py-4 border-b border-gray-200">
            <h3 className="text-lg font-medium text-gray-900">Historical Data Table</h3>
          </div>
          
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Date</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Open</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">High</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Low</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Close</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Volume</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">IV %</th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {historicalData.data.map((record, index) => (
                  <tr key={index} className="hover:bg-gray-50">
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      {format(new Date(record.date), 'MMM dd, yyyy')}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      {record.open_price || '-'}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      {record.high_price || '-'}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      {record.low_price || '-'}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      {record.close_price || '-'}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      {record.volume || '-'}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      {record.implied_volatility ? `${(parseFloat(record.implied_volatility) * 100).toFixed(2)}%` : '-'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* No Data State */}
      {!historicalData && selectedExpiry && (
        <div className="bg-white rounded-lg shadow p-12 text-center">
          <Target className="mx-auto h-12 w-12 text-gray-400" />
          <h3 className="mt-2 text-sm font-medium text-gray-900">No historical data</h3>
          <p className="mt-1 text-sm text-gray-500">
            No historical data available for {selectedSymbol} on {selectedExpiry}.
          </p>
          <div className="mt-6">
            <button
              onClick={downloadHistoricalData}
              className="inline-flex items-center px-4 py-2 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-primary-600 hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500"
            >
              <Download className="h-4 w-4 mr-2" />
              Download Data
            </button>
          </div>
        </div>
      )}

      {/* Select Expiry Prompt */}
      {!selectedExpiry && (
        <div className="bg-white rounded-lg shadow p-12 text-center">
          <Calendar className="mx-auto h-12 w-12 text-gray-400" />
          <h3 className="mt-2 text-sm font-medium text-gray-900">Select Expiry Date</h3>
          <p className="mt-1 text-sm text-gray-500">
            Please select an expiry date to view historical data.
          </p>
        </div>
      )}
    </div>
  );
};

export default HistoricalDataPage;
