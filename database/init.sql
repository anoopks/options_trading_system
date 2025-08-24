-- Options Trading System Database Schema
-- This script creates all necessary tables and indexes for the options trading system

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Symbols configuration table
CREATE TABLE IF NOT EXISTS symbols (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    exchange VARCHAR(10) DEFAULT 'NSE',
    is_active BOOLEAN DEFAULT true,
    data_source VARCHAR(20) DEFAULT 'NSE',
    refresh_interval INTEGER DEFAULT 5,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Expiry dates table
CREATE TABLE IF NOT EXISTS expiries (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    expiry_date DATE NOT NULL,
    expiry_type VARCHAR(10) DEFAULT 'WEEKLY',
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(symbol, expiry_date),
    FOREIGN KEY (symbol) REFERENCES symbols(symbol) ON DELETE CASCADE
);

-- Strike prices table
CREATE TABLE IF NOT EXISTS strikes (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    expiry_date DATE NOT NULL,
    strike_price DECIMAL(10,2) NOT NULL,
    strike_type VARCHAR(10) NOT NULL,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(symbol, expiry_date, strike_price, strike_type),
    FOREIGN KEY (symbol) REFERENCES symbols(symbol) ON DELETE CASCADE,
    FOREIGN KEY (expiry_date) REFERENCES expiries(expiry_date) ON DELETE CASCADE
);

-- Real-time options chain data
CREATE TABLE IF NOT EXISTS options_chains (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    expiry_date DATE NOT NULL,
    strike_price DECIMAL(10,2) NOT NULL,
    strike_type VARCHAR(10) NOT NULL,
    last_price DECIMAL(10,2),
    bid_price DECIMAL(10,2),
    ask_price DECIMAL(10,2),
    volume INTEGER,
    open_interest INTEGER,
    implied_volatility DECIMAL(5,4),
    delta DECIMAL(6,5),
    gamma DECIMAL(6,5),
    theta DECIMAL(6,5),
    vega DECIMAL(6,5),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    data_source VARCHAR(20) DEFAULT 'NSE',
    FOREIGN KEY (symbol) REFERENCES symbols(symbol) ON DELETE CASCADE,
    FOREIGN KEY (expiry_date) REFERENCES expiries(expiry_date) ON DELETE CASCADE
);

-- Historical options data
CREATE TABLE IF NOT EXISTS options_historical (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    expiry_date DATE NOT NULL,
    strike_price DECIMAL(10,2) NOT NULL,
    strike_type VARCHAR(10) NOT NULL,
    date DATE NOT NULL,
    open_price DECIMAL(10,2),
    high_price DECIMAL(10,2),
    low_price DECIMAL(10,2),
    close_price DECIMAL(10,2),
    volume INTEGER,
    open_interest INTEGER,
    implied_volatility DECIMAL(5,4),
    delta DECIMAL(6,5),
    gamma DECIMAL(6,5),
    theta DECIMAL(6,5),
    vega DECIMAL(6,5),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    data_source VARCHAR(20) DEFAULT 'NSE',
    FOREIGN KEY (symbol) REFERENCES symbols(symbol) ON DELETE CASCADE,
    FOREIGN KEY (expiry_date) REFERENCES expiries(expiry_date) ON DELETE CASCADE
);

-- Data download logs
CREATE TABLE IF NOT EXISTS download_logs (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    data_type VARCHAR(20) NOT NULL,
    status VARCHAR(20) NOT NULL,
    records_downloaded INTEGER DEFAULT 0,
    error_message TEXT,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    data_source VARCHAR(20) DEFAULT 'NSE',
    FOREIGN KEY (symbol) REFERENCES symbols(symbol) ON DELETE CASCADE
);

-- Create indexes for optimal performance
CREATE INDEX IF NOT EXISTS idx_symbols_symbol ON symbols(symbol);
CREATE INDEX IF NOT EXISTS idx_symbols_active ON symbols(is_active);
CREATE INDEX IF NOT EXISTS idx_expiries_symbol ON expiries(symbol);
CREATE INDEX IF NOT EXISTS idx_expiries_date ON expiries(expiry_date);
CREATE INDEX IF NOT EXISTS idx_strikes_symbol_expiry ON strikes(symbol, expiry_date);
CREATE INDEX IF NOT EXISTS idx_options_chains_symbol_expiry ON options_chains(symbol, expiry_date);
CREATE INDEX IF NOT EXISTS idx_options_chains_timestamp ON options_chains(timestamp);
CREATE INDEX IF NOT EXISTS idx_options_historical_symbol_expiry ON options_historical(symbol, expiry_date);
CREATE INDEX IF NOT EXISTS idx_options_historical_date ON options_historical(date);

-- Insert sample data
INSERT INTO symbols (symbol, name, exchange, data_source) VALUES
('NIFTY', 'NIFTY 50', 'NSE', 'NSE'),
('BANKNIFTY', 'BANK NIFTY', 'NSE', 'NSE'),
('RELIANCE', 'Reliance Industries', 'NSE', 'NSE'),
('TCS', 'Tata Consultancy Services', 'NSE', 'NSE'),
('AAPL', 'Apple Inc.', 'NASDAQ', 'YFINANCE'),
('TSLA', 'Tesla Inc.', 'NASDAQ', 'YFINANCE')
ON CONFLICT (symbol) DO NOTHING;

-- Enhanced Models Tables for Paper Trading

-- Users table
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    balance DECIMAL(15,2) DEFAULT 1000000.0,
    margin_used DECIMAL(15,2) DEFAULT 0.0,
    max_position_size DECIMAL(15,2) DEFAULT 100000.0,
    daily_loss_limit DECIMAL(15,2) DEFAULT 50000.0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Instruments table
CREATE TABLE IF NOT EXISTS instruments (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    strike_price DECIMAL(10,2) NOT NULL,
    expiry_date DATE NOT NULL,
    option_type VARCHAR(2) NOT NULL,
    lot_size INTEGER DEFAULT 50,
    last_traded_price DECIMAL(10,2),
    bid_price DECIMAL(10,2),
    ask_price DECIMAL(10,2),
    volume INTEGER,
    open_interest INTEGER,
    delta DECIMAL(6,5),
    gamma DECIMAL(6,5),
    theta DECIMAL(6,5),
    vega DECIMAL(6,5),
    implied_volatility DECIMAL(5,4),
    historical_volatility DECIMAL(5,4),
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(symbol, strike_price, expiry_date, option_type)
);

-- Orders table
CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    order_id VARCHAR(50) UNIQUE NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id),
    action VARCHAR(4) NOT NULL,
    order_type VARCHAR(10) DEFAULT 'MARKET',
    price DECIMAL(10,2) NOT NULL,
    quantity INTEGER NOT NULL,
    status VARCHAR(20) DEFAULT 'PENDING',
    symbol VARCHAR(20) NOT NULL,
    option_type VARCHAR(2) NOT NULL,
    strike_price DECIMAL(10,2) NOT NULL,
    expiry_date VARCHAR(20) NOT NULL,
    margin_required DECIMAL(15,2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Enhanced Positions table
CREATE TABLE IF NOT EXISTS enhanced_positions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    instrument_id INTEGER REFERENCES instruments(id),
    symbol VARCHAR(20) NOT NULL,
    option_type VARCHAR(2) NOT NULL,
    strike_price DECIMAL(10,2) NOT NULL,
    expiry_date DATE NOT NULL,
    quantity INTEGER NOT NULL,
    avg_price DECIMAL(10,2) NOT NULL,
    current_price DECIMAL(10,2),
    unrealized_pnl DECIMAL(15,2) DEFAULT 0.0,
    realized_pnl DECIMAL(15,2) DEFAULT 0.0,
    total_pnl DECIMAL(15,2) DEFAULT 0.0,
    margin_used DECIMAL(15,2) DEFAULT 0.0,
    delta_exposure DECIMAL(10,5) DEFAULT 0.0,
    gamma_exposure DECIMAL(10,5) DEFAULT 0.0,
    status VARCHAR(20) DEFAULT 'OPEN',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Enhanced Paper Trades table
CREATE TABLE IF NOT EXISTS enhanced_paper_trades (
    id SERIAL PRIMARY KEY,
    trade_id VARCHAR(50) UNIQUE NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id),
    order_id INTEGER NOT NULL REFERENCES orders(id),
    symbol VARCHAR(20) NOT NULL,
    option_type VARCHAR(2) NOT NULL,
    strike_price DECIMAL(10,2) NOT NULL,
    expiry_date DATE NOT NULL,
    trade_type VARCHAR(4) NOT NULL,
    quantity INTEGER NOT NULL,
    trade_price DECIMAL(10,2) NOT NULL,
    trade_value DECIMAL(15,2) NOT NULL,
    margin_required DECIMAL(15,2) NOT NULL,
    brokerage_charges DECIMAL(10,2) DEFAULT 0.0,
    stt_charges DECIMAL(10,2) DEFAULT 0.0,
    exchange_transaction_charges DECIMAL(10,2) DEFAULT 0.0,
    gst_charges DECIMAL(10,2) DEFAULT 0.0,
    sebi_charges DECIMAL(10,2) DEFAULT 0.0,
    total_charges DECIMAL(10,2) DEFAULT 0.0,
    net_amount DECIMAL(15,2) NOT NULL,
    current_spot_price DECIMAL(10,2),
    implied_volatility DECIMAL(5,4),
    trade_status VARCHAR(20) DEFAULT 'OPEN',
    trade_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for enhanced models
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_instruments_symbol_strike_expiry_type ON instruments(symbol, strike_price, expiry_date, option_type);
CREATE INDEX IF NOT EXISTS idx_orders_user_id ON orders(user_id);
CREATE INDEX IF NOT EXISTS idx_orders_order_id ON orders(order_id);
CREATE INDEX IF NOT EXISTS idx_orders_symbol ON orders(symbol);
CREATE INDEX IF NOT EXISTS idx_enhanced_positions_user_id ON enhanced_positions(user_id);
CREATE INDEX IF NOT EXISTS idx_enhanced_positions_symbol ON enhanced_positions(symbol);
CREATE INDEX IF NOT EXISTS idx_enhanced_positions_status ON enhanced_positions(status);
CREATE INDEX IF NOT EXISTS idx_enhanced_paper_trades_user_id ON enhanced_paper_trades(user_id);
CREATE INDEX IF NOT EXISTS idx_enhanced_paper_trades_order_id ON enhanced_paper_trades(order_id);

-- Insert default user
INSERT INTO users (username, email, balance, margin_used, max_position_size, daily_loss_limit) VALUES
('default_user', 'default@options.com', 1000000.0, 0.0, 100000.0, 50000.0)
ON CONFLICT (username) DO NOTHING;

-- Grant permissions
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO postgres;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO postgres;
