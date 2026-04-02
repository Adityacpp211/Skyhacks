
import time
import math
import numpy as np
from collections import deque
from typing import Dict, Any, Optional, List


class SectorTemporalState:

    def __init__(self, sector_id: str, max_history: int = 60) -> None:
        self.sector_id = sector_id
        self.history: deque = deque(maxlen=max_history)
        self.last_update: float = 0.0

    def record(self, severity: float, features: Dict[str, Any]) -> None:
        now = time.time()
        self.history.append({
            'timestamp': now,
            'severity': severity,
            'traffic_count': features.get('traffic_count', 0),
            'capacity_pct': features.get('capacity_pct', 0),
            'weather_severity': features.get('weather_severity', 0),
            'disruptions': features.get('recent_disruptions', 0),
            'wind_speed': features.get('wind_speed', 0),
            'heading_entropy': features.get('heading_entropy', 0),
        })
        self.last_update = now

    def _get_recent(self, window_minutes: float) -> List[Dict]:
        if not self.history:
            return []
        now = time.time()
        cutoff = now - (window_minutes * 60.0)
        return [h for h in self.history if h['timestamp'] >= cutoff]

    def get_trend(self, window_minutes: float) -> float:
        recent = self._get_recent(window_minutes)
        if len(recent) < 2:
            return 0.0

        first_severity = recent[0]['severity']
        last_severity = recent[-1]['severity']
        time_span_min = (recent[-1]['timestamp'] - recent[0]['timestamp']) / 60.0

        if time_span_min < 0.1:
            return 0.0

        return round((last_severity - first_severity) / time_span_min, 4)

    def get_rolling_avg(self, window_minutes: float) -> float:
        recent = self._get_recent(window_minutes)
        if not recent:
            if self.history:
                return self.history[-1]['severity']
            return 0.0
        severities = [h['severity'] for h in recent]
        return round(float(np.mean(severities)), 4)

    def get_peak_severity(self, window_minutes: float) -> float:
        recent = self._get_recent(window_minutes)
        if not recent:
            if self.history:
                return self.history[-1]['severity']
            return 0.0
        severities = [h['severity'] for h in recent]
        return round(float(max(severities)), 4)

    def get_volatility(self, window_minutes: float) -> float:
        recent = self._get_recent(window_minutes)
        if len(recent) < 3:
            return 0.0
        severities = [h['severity'] for h in recent]
        return round(float(np.std(severities)), 4)

    def get_congestion_wave_phase(self) -> str:
        trend_5m = self.get_trend(5.0)
        trend_15m = self.get_trend(15.0)
        avg = self.get_rolling_avg(15.0)

        if avg < 1.0 and abs(trend_5m) < 0.05:
            return 'clear'
        elif trend_5m > 0.05 and trend_15m > 0.02:
            return 'building'
        elif avg > 2.5 and abs(trend_5m) < 0.05:
            return 'peak'
        elif trend_5m < -0.05:
            return 'dissipating'
        elif avg >= 1.0:
            return 'elevated'
        else:
            return 'clear'

    def get_acceleration(self) -> float:
        trend_5m = self.get_trend(5.0)
        trend_15m = self.get_trend(15.0)
        if abs(trend_15m) < 0.001:
            return 0.0
        return round(trend_5m - trend_15m, 4)

    def get_state(self) -> Dict[str, Any]:
        trend_5m = self.get_trend(5.0)
        trend_15m = self.get_trend(15.0)
        return {
            'trend_5m': trend_5m,
            'trend_15m': trend_15m,
            'trend_30m': self.get_trend(30.0),
            'rolling_avg_5m': self.get_rolling_avg(5.0),
            'rolling_avg_15m': self.get_rolling_avg(15.0),
            'rolling_avg_30m': self.get_rolling_avg(30.0),
            'peak_severity_1h': self.get_peak_severity(60.0),
            'volatility_15m': self.get_volatility(15.0),
            'acceleration': self.get_acceleration(),
            'congestion_wave_phase': self.get_congestion_wave_phase(),
            'trend_direction': self._trend_label(trend_5m),
            'history_length': len(self.history),
            'last_update': self.last_update,
        }

    @staticmethod
    def _trend_label(trend: float) -> str:
        if trend > 0.1:
            return 'rising_fast'
        if trend > 0.03:
            return 'rising'
        if trend < -0.1:
            return 'falling_fast'
        if trend < -0.03:
            return 'falling'
        return 'stable'

    def get_history_series(self, window_minutes: float = 60.0) -> List[Dict[str, Any]]:
        if not self.history:
            return []

        now = time.time()
        cutoff = now - (window_minutes * 60.0)
        return [
            {
                'timestamp': h['timestamp'],
                'age_seconds': round(now - h['timestamp'], 1),
                'severity': h['severity'],
                'traffic_count': h['traffic_count'],
                'capacity_pct': h['capacity_pct'],
            }
            for h in self.history if h['timestamp'] >= cutoff
        ]


class TemporalStateManager:

    def __init__(self, max_history_per_sector: int = 60) -> None:
        self._sectors: Dict[str, SectorTemporalState] = {}
        self._max_history = max_history_per_sector

    def get_sector_state(self, sector_id: str) -> SectorTemporalState:
        if sector_id not in self._sectors:
            self._sectors[sector_id] = SectorTemporalState(
                sector_id, self._max_history
            )
        return self._sectors[sector_id]

    def record_prediction(self, sector_id: str, severity: float,
                          features: Dict[str, Any]) -> None:
        state = self.get_sector_state(sector_id)
        state.record(severity, features)

    def get_temporal_features(self, sector_id: str) -> Dict[str, Any]:
        state = self.get_sector_state(sector_id)
        return state.get_state()

    def get_all_histories(self, window_minutes: float = 60.0) -> Dict[str, Any]:
        result = {}
        for sector_id, state in self._sectors.items():
            result[sector_id] = {
                'state': state.get_state(),
                'history': state.get_history_series(window_minutes),
            }
        return result

    def get_sector_history(self, sector_id: str,
                           window_minutes: float = 60.0) -> Dict[str, Any]:
        state = self.get_sector_state(sector_id)
        return {
            'sector_id': sector_id,
            'state': state.get_state(),
            'history': state.get_history_series(window_minutes),
        }
