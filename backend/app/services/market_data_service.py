import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional
from fastapi import WebSocket
from sqlalchemy.orm import Session

from ..database.connection import get_db

logger = logging.getLogger(__name__)

class MarketDataService:
    """Service for managing real-time market data and WebSocket connections"""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.symbol_subscriptions: Dict[str, List[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, symbol: str):
        """Connect a new WebSocket client"""
        await websocket.accept()
        self.active_connections.append(websocket)
        
        if symbol not in self.symbol_subscriptions:
            self.symbol_subscriptions[symbol] = []
        self.symbol_subscriptions[symbol].append(websocket)
        
        logger.info(f"WebSocket connected for {symbol}. Total connections: {len(self.active_connections)}")
    
    def disconnect(self, websocket: WebSocket, symbol: str):
        """Disconnect a WebSocket client"""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        
        if symbol in self.symbol_subscriptions and websocket in self.symbol_subscriptions[symbol]:
            self.symbol_subscriptions[symbol].remove(websocket)
        
        logger.info(f"WebSocket disconnected for {symbol}. Total connections: {len(self.active_connections)}")
    
    async def broadcast_symbol_update(self, symbol: str, data: Dict):
        """Broadcast symbol update to all subscribed clients"""
        if symbol in self.symbol_subscriptions:
            disconnected = []
            for websocket in self.symbol_subscriptions[symbol]:
                try:
                    await websocket.send_text(json.dumps({
                        'type': 'symbol_update',
                        'symbol': symbol,
                        'data': data,
                        'timestamp': datetime.now().isoformat()
                    }))
                except Exception as e:
                    logger.error(f"Error sending to WebSocket: {e}")
                    disconnected.append(websocket)
            
            # Remove disconnected WebSockets
            for websocket in disconnected:
                self.disconnect(websocket, symbol)
    
    async def broadcast_portfolio_update(self, user_id: int, data: Dict):
        """Broadcast portfolio update to user's WebSocket connections"""
        message = {
            'type': 'portfolio_update',
            'user_id': user_id,
            'data': data,
            'timestamp': datetime.now().isoformat()
        }
        
        for websocket in self.active_connections:
            try:
                await websocket.send_text(json.dumps(message))
            except Exception as e:
                logger.error(f"Error sending portfolio update: {e}")
    
    async def broadcast_alert(self, user_id: int, alert_type: str, message: str, data: Dict = None):
        """Broadcast alert to user"""
        alert_message = {
            'type': 'alert',
            'user_id': user_id,
            'alert_type': alert_type,
            'message': message,
            'data': data,
            'timestamp': datetime.now().isoformat()
        }
        
        for websocket in self.active_connections:
            try:
                await websocket.send_text(json.dumps(alert_message))
            except Exception as e:
                logger.error(f"Error sending alert: {e}")
    
    async def update_symbol_data(self, symbol: str, market_data: Dict):
        """Update symbol data and broadcast to subscribers - DEPRECATED"""
        # This function is no longer needed as instruments table has been removed
        # The system now uses direct NSE integration
        logger.warning("update_symbol_data is deprecated. Use direct NSE integration instead.")
        
        # Still broadcast the update to WebSocket subscribers
        await self.broadcast_symbol_update(symbol, market_data)
    
    async def get_real_time_data(self, symbol: str) -> Dict:
        """Get real-time data for a symbol - DEPRECATED"""
        # This function is no longer needed as instruments table has been removed
        # The system now uses direct NSE integration
        logger.warning("get_real_time_data is deprecated. Use direct NSE integration instead.")
        return {
            'symbol': symbol,
            'message': 'Use direct NSE integration for real-time data',
            'timestamp': datetime.now().isoformat()
        }
    
    async def subscribe_to_symbol(self, websocket: WebSocket, symbol: str):
        """Subscribe to real-time updates for a specific symbol"""
        await self.connect(websocket, symbol)
        logger.info(f"Subscribed to {symbol} updates")
    
    async def unsubscribe_from_symbol(self, websocket: WebSocket, symbol: str):
        """Unsubscribe from real-time updates for a specific symbol"""
        self.disconnect(websocket, symbol)
        logger.info(f"Unsubscribed from {symbol} updates")
    
    def get_active_subscriptions(self) -> Dict[str, int]:
        """Get count of active subscriptions per symbol"""
        return {symbol: len(connections) for symbol, connections in self.symbol_subscriptions.items()}
    
    def get_total_connections(self) -> int:
        """Get total number of active WebSocket connections"""
        return len(self.active_connections)

# Global instance
market_data_service = MarketDataService()
