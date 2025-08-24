"""
Simple in-memory storage service for orders and positions
This will be replaced with database storage in production
"""
from typing import Dict, List, Optional
from datetime import datetime
import uuid

class StorageService:
    def __init__(self):
        self.orders: Dict[str, dict] = {}
        self.positions: Dict[str, dict] = {}
        self._next_id = 1
    
    def create_order(self, order_data: dict) -> dict:
        """Create a new order"""
        order_id = f"ORD_{int(datetime.now().timestamp())}_{order_data.get('user_id', 1)}"
        
        order = {
            "id": self._next_id,
            "order_id": order_id,
            "user_id": order_data.get('user_id', 1),
            "action": order_data['action'],
            "order_type": order_data['order_type'],
            "price": order_data['price'],
            "quantity": order_data['quantity'],
            "symbol": order_data['symbol'],
            "option_type": order_data['option_type'],
            "strike_price": order_data['strike_price'],
            "expiry_date": order_data['expiry_date'],
            "margin_required": order_data.get('margin_required', 0),
            "status": "EXECUTED",  # For paper trading, assume immediate execution
            "created_at": datetime.now(),
            "executed_at": datetime.now()
        }
        
        self.orders[order_id] = order
        self._next_id += 1
        
        # Create or update position
        self._update_position_from_order(order)
        
        return order
    
    def _update_position_from_order(self, order: dict):
        """Update position based on order execution"""
        position_key = f"{order['user_id']}_{order['symbol']}_{order['option_type']}_{order['strike_price']}_{order['expiry_date']}"
        
        if position_key in self.positions:
            # Update existing position
            position = self.positions[position_key]
            if order['action'] == 'BUY':
                # Add to position
                total_quantity = position['quantity'] + order['quantity']
                total_value = (position['avg_price'] * position['quantity']) + (order['price'] * order['quantity'])
                position['avg_price'] = total_value / total_quantity
                position['quantity'] = total_quantity
                position['margin_used'] = position['margin_used'] + order['margin_required']
            else:  # SELL
                # Reduce position
                position['quantity'] = position['quantity'] - order['quantity']
                position['margin_used'] = position['margin_used'] - order['margin_required']
                
                # If position is closed, remove it
                if position['quantity'] <= 0:
                    del self.positions[position_key]
                    return
        else:
            # Create new position
            if order['action'] == 'BUY':
                position = {
                    "id": self._next_id,
                    "user_id": order['user_id'],
                    "symbol": order['symbol'],
                    "option_type": order['option_type'],
                    "strike_price": order['strike_price'],
                    "expiry_date": order['expiry_date'],
                    "quantity": order['quantity'],
                    "avg_price": order['price'],
                    "current_price": order['price'],  # Initial price
                    "unrealized_pnl": 0.0,
                    "margin_used": order['margin_required'],
                    "status": "OPEN",
                    "created_at": datetime.now(),
                    "last_updated": datetime.now()
                }
                self.positions[position_key] = position
                self._next_id += 1
    
    def get_orders(self, user_id: int = 1) -> List[dict]:
        """Get all orders for a user"""
        return [order for order in self.orders.values() if order['user_id'] == user_id]
    
    def get_positions(self, user_id: int = 1) -> List[dict]:
        """Get all positions for a user"""
        return [position for position in self.positions.values() if position['user_id'] == user_id]
    
    def get_order(self, order_id: str) -> Optional[dict]:
        """Get a specific order by ID"""
        return self.orders.get(order_id)
    
    def get_position(self, position_id: int) -> Optional[dict]:
        """Get a specific position by ID"""
        for position in self.positions.values():
            if position['id'] == position_id:
                return position
        return None

# Global instance
storage_service = StorageService()
