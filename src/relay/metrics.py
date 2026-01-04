#!/usr/bin/env python3
"""
Metrics and monitoring module for JDownloader WebSocket Relay

Provides connection statistics, performance metrics, and monitoring endpoints.
"""
import time
from typing import Dict, List
from datetime import datetime, timedelta
from collections import defaultdict


class MetricsCollector:
    """Collect and aggregate relay metrics"""
    
    def __init__(self):
        self.start_time = time.time()
        self.connection_count = 0
        self.disconnection_count = 0
        self.message_count = 0
        self.error_count = 0
        
        # Per-controller metrics
        self.controller_metrics: Dict[str, dict] = defaultdict(lambda: {
            "connections": 0,
            "disconnections": 0,
            "messages": 0,
            "errors": 0,
            "last_seen": None
        })
        
        # Time-series data (last hour, per minute)
        self.timeseries_messages = []
        self.timeseries_connections = []
        self.current_minute = int(time.time() / 60)
    
    def record_connection(self, controller_id: str = None):
        """Record a new connection"""
        self.connection_count += 1
        
        if controller_id:
            self.controller_metrics[controller_id]["connections"] += 1
            self.controller_metrics[controller_id]["last_seen"] = datetime.now()
        
        self._update_timeseries_connections()
    
    def record_disconnection(self, controller_id: str = None):
        """Record a disconnection"""
        self.disconnection_count += 1
        
        if controller_id:
            self.controller_metrics[controller_id]["disconnections"] += 1
    
    def record_message(self, controller_id: str = None):
        """Record a message"""
        self.message_count += 1
        
        if controller_id:
            self.controller_metrics[controller_id]["messages"] += 1
            self.controller_metrics[controller_id]["last_seen"] = datetime.now()
        
        self._update_timeseries_messages()
    
    def record_error(self, controller_id: str = None):
        """Record an error"""
        self.error_count += 1
        
        if controller_id:
            self.controller_metrics[controller_id]["errors"] += 1
    
    def _update_timeseries_messages(self):
        """Update message timeseries"""
        current_minute = int(time.time() / 60)
        
        if current_minute != self.current_minute:
            self.current_minute = current_minute
            self.timeseries_messages.append({
                "timestamp": current_minute * 60,
                "count": 1
            })
            
            # Keep only last hour (60 minutes)
            if len(self.timeseries_messages) > 60:
                self.timeseries_messages.pop(0)
        else:
            if self.timeseries_messages:
                self.timeseries_messages[-1]["count"] += 1
            else:
                self.timeseries_messages.append({
                    "timestamp": current_minute * 60,
                    "count": 1
                })
    
    def _update_timeseries_connections(self):
        """Update connection timeseries"""
        current_minute = int(time.time() / 60)
        
        if current_minute != self.current_minute:
            self.timeseries_connections.append({
                "timestamp": current_minute * 60,
                "count": 1
            })
            
            if len(self.timeseries_connections) > 60:
                self.timeseries_connections.pop(0)
        else:
            if self.timeseries_connections:
                self.timeseries_connections[-1]["count"] += 1
            else:
                self.timeseries_connections.append({
                    "timestamp": current_minute * 60,
                    "count": 1
                })
    
    def get_uptime(self) -> float:
        """Get server uptime in seconds"""
        return time.time() - self.start_time
    
    def get_messages_per_second(self) -> float:
        """Calculate average messages per second"""
        uptime = self.get_uptime()
        if uptime > 0:
            return self.message_count / uptime
        return 0.0
    
    def get_summary(self) -> dict:
        """Get metrics summary"""
        uptime = self.get_uptime()
        
        return {
            "uptime_seconds": uptime,
            "uptime_formatted": self._format_duration(uptime),
            "total_connections": self.connection_count,
            "total_disconnections": self.disconnection_count,
            "total_messages": self.message_count,
            "total_errors": self.error_count,
            "messages_per_second": self.get_messages_per_second(),
            "error_rate": (self.error_count / self.message_count * 100) if self.message_count > 0 else 0.0
        }
    
    def get_controller_metrics(self) -> dict:
        """Get per-controller metrics"""
        metrics = {}
        
        for controller_id, data in self.controller_metrics.items():
            metrics[controller_id] = {
                **data,
                "last_seen": data["last_seen"].isoformat() if data["last_seen"] else None,
                "messages_per_connection": data["messages"] / data["connections"] if data["connections"] > 0 else 0,
                "error_rate": (data["errors"] / data["messages"] * 100) if data["messages"] > 0 else 0.0
            }
        
        return metrics
    
    def get_timeseries(self) -> dict:
        """Get time-series data"""
        return {
            "messages": self.timeseries_messages,
            "connections": self.timeseries_connections
        }
    
    def _format_duration(self, seconds: float) -> str:
        """Format duration in human-readable format"""
        if seconds < 60:
            return f"{int(seconds)}s"
        elif seconds < 3600:
            return f"{int(seconds / 60)}m {int(seconds % 60)}s"
        elif seconds < 86400:
            hours = int(seconds / 3600)
            minutes = int((seconds % 3600) / 60)
            return f"{hours}h {minutes}m"
        else:
            days = int(seconds / 86400)
            hours = int((seconds % 86400) / 3600)
            return f"{days}d {hours}h"


# Global metrics collector instance
metrics_collector = MetricsCollector()


def get_metrics_summary() -> dict:
    """Get complete metrics summary"""
    return {
        "summary": metrics_collector.get_summary(),
        "controllers": metrics_collector.get_controller_metrics(),
        "timeseries": metrics_collector.get_timeseries(),
        "timestamp": datetime.now().isoformat()
    }
