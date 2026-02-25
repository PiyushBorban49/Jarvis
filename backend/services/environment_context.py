"""
Environment Context Service
Gathers real-time environmental data (time, weather, system vitals) to ground Jarvis responses.
"""
import os
import time
import threading
import psutil
import requests
from datetime import datetime
from typing import Dict, Optional
from utils.logging_config import logger


class EnvironmentContext:
    """Provides real-time environmental awareness for Jarvis."""

    def __init__(self):
        self._weather_cache: Optional[Dict] = None
        self._weather_cache_time: float = 0
        self._weather_cache_ttl: int = 1800  # 30 minutes
        self._city: str = "auto"  # Auto-detect or set default
        self._api_key: str = os.getenv("OPENWEATHER_API_KEY", "")

    # ── Time Context ───────────────────────────────────────────────────
    def get_time_context(self) -> Dict:
        """Get current time-of-day context."""
        now = datetime.now()
        hour = now.hour

        if 5 <= hour < 12:
            period = "morning"
            greeting_style = "energetic, ready to start the day"
        elif 12 <= hour < 17:
            period = "afternoon"
            greeting_style = "focused, mid-day productivity"
        elif 17 <= hour < 21:
            period = "evening"
            greeting_style = "winding down, reflective"
        else:
            period = "night"
            greeting_style = "late-night, dedicated — acknowledge the late hour"

        return {
            "time": now.strftime("%I:%M %p"),
            "date": now.strftime("%A, %B %d, %Y"),
            "period": period,
            "greeting_style": greeting_style,
            "hour": hour
        }

    # ── System Vitals ──────────────────────────────────────────────────
    def get_system_vitals(self) -> Dict:
        """Get current system health metrics."""
        vitals = {
            "cpu_percent": psutil.cpu_percent(interval=None),
            "ram_percent": psutil.virtual_memory().percent,
            "ram_used_gb": round(psutil.virtual_memory().used / (1024 ** 3), 1),
            "ram_total_gb": round(psutil.virtual_memory().total / (1024 ** 3), 1),
            "battery": None,
            "power_plugged": None,
            "status": "nominal"
        }

        # Battery info
        if hasattr(psutil, "sensors_battery"):
            battery = psutil.sensors_battery()
            if battery:
                vitals["battery"] = battery.percent
                vitals["power_plugged"] = battery.power_plugged

        # Determine overall status
        if vitals["cpu_percent"] > 90:
            vitals["status"] = "critical — CPU under heavy load"
        elif vitals["ram_percent"] > 85:
            vitals["status"] = "warning — memory pressure detected"
        elif vitals["battery"] is not None and vitals["battery"] < 20 and not vitals["power_plugged"]:
            vitals["status"] = "warning — battery low"
        
        return vitals

    # ── Weather ────────────────────────────────────────────────────────
    def get_weather(self) -> Dict:
        """Fetch current weather from OpenWeatherMap (cached)."""
        now = time.time()

        # Return cache if fresh
        if self._weather_cache and (now - self._weather_cache_time) < self._weather_cache_ttl:
            return self._weather_cache

        if not self._api_key:
            return {"condition": "unknown", "note": "No weather API key configured"}

        try:
            # Use IP-based geolocation for city if auto
            city = self._city
            if city == "auto":
                try:
                    geo = requests.get("http://ip-api.com/json/?fields=city", timeout=3).json()
                    city = geo.get("city", "Mumbai")
                except Exception:
                    city = "Mumbai"

            url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={self._api_key}&units=metric"
            resp = requests.get(url, timeout=5)
            data = resp.json()

            if resp.status_code == 200:
                weather = {
                    "city": city,
                    "temp_c": round(data["main"]["temp"], 1),
                    "feels_like_c": round(data["main"]["feels_like"], 1),
                    "condition": data["weather"][0]["description"],
                    "humidity": data["main"]["humidity"],
                    "wind_kph": round(data["wind"]["speed"] * 3.6, 1),
                }
                self._weather_cache = weather
                self._weather_cache_time = now
                return weather
            else:
                logger.warning(f"Weather API error: {data.get('message', 'Unknown')}")
                return {"condition": "unavailable", "note": data.get("message", "")}

        except Exception as e:
            logger.error(f"Weather fetch error: {e}")
            return {"condition": "unavailable", "note": str(e)}

    # ── Formatted Context String ───────────────────────────────────────
    def get_context_string(self) -> str:
        """Get a formatted environment context string for LLM prompt injection."""
        time_ctx = self.get_time_context()
        vitals = self.get_system_vitals()
        weather = self.get_weather()

        lines = [
            f"Current Time: {time_ctx['time']} ({time_ctx['period']}) — {time_ctx['date']}",
            f"System Status: {vitals['status']} | CPU: {vitals['cpu_percent']}% | RAM: {vitals['ram_used_gb']}/{vitals['ram_total_gb']} GB ({vitals['ram_percent']}%)",
        ]

        if vitals["battery"] is not None:
            plug = "plugged in" if vitals["power_plugged"] else "on battery"
            lines.append(f"Battery: {vitals['battery']}% ({plug})")

        if weather.get("temp_c") is not None:
            lines.append(
                f"Weather ({weather.get('city', 'unknown')}): {weather['temp_c']}°C, "
                f"{weather['condition']}, humidity {weather.get('humidity', '?')}%, "
                f"wind {weather.get('wind_kph', '?')} km/h"
            )

        return "\n".join(lines)

    def get_context(self) -> Dict:
        """Get full context as a structured dict."""
        return {
            "time": self.get_time_context(),
            "vitals": self.get_system_vitals(),
            "weather": self.get_weather()
        }

    def start_cache_refresh(self, interval: int = 1800):
        """Start a background thread to refresh weather cache periodically."""
        def _refresh():
            while True:
                try:
                    self.get_weather()
                except Exception as e:
                    logger.error(f"Weather cache refresh error: {e}")
                time.sleep(interval)

        thread = threading.Thread(target=_refresh, daemon=True)
        thread.start()
        logger.info("Environment context weather cache started")


# Singleton
environment_context = EnvironmentContext()
