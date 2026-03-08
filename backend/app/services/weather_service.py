"""
Weather Service - Open-Meteo API Integration

Fetches real-time and historical weather data from Open-Meteo API
https://open-meteo.com/

Features:
- Current weather conditions
- Historical weather data
- Weather forecasts (7-16 days)
- No API key required (free tier)
"""

import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import httpx
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class WeatherData:
    """Weather data for a location"""
    date: str
    temperature_max: float  # °C
    temperature_min: float  # °C
    temperature_avg: float  # °C
    rainfall: float  # mm
    windspeed: float  # m/s
    humidity: Optional[float] = None  # %
    solar_radiation: Optional[float] = None  # MJ/m²


class WeatherService:
    """
    Service to fetch weather data from Open-Meteo API
    
    Open-Meteo provides free weather data without API keys:
    - Historical data: 1940-present
    - Forecast: 16 days
    - Hourly and daily aggregates
    """
    
    BASE_URL = "https://archive-api.open-meteo.com/v1/archive"
    FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
    
    # District coordinates (latitude, longitude) for major districts
    DISTRICT_COORDS = {
        # Andhra Pradesh
        'CHITTOOR': (13.2172, 79.1003),
        'EAST GODAVARI': (17.0005, 81.8040),
        'GUNTUR': (16.3067, 80.4365),
        'KADAPA YSR': (14.4674, 78.8241),
        'KRISHNA': (16.5193, 80.6305),
        'KURNOOL': (15.8281, 78.0373),
        'SRIKAKULAM': (18.2949, 83.8938),
        'VISAKHAPATNAM': (17.6868, 83.2185),
        'WEST GODAVARI': (16.7150, 81.1094),
        
        # Karnataka
        'BELGAUM': (15.8497, 74.4977),
        'BELLARY': (15.1394, 76.9214),
        'BIDAR': (17.9104, 77.5199),
        'CHITRADURGA': (14.2226, 76.3980),
        'DAKSHINA KANNADA': (12.9141, 74.8560),
        'DHARWAD': (15.4589, 75.0078),
        'HASSAN': (13.0033, 76.0977),
        'KOLAR': (13.1358, 78.1298),
        'MANDYA': (12.5244, 76.8958),
        'MYSORE': (12.2958, 76.6394),
        'RAICHUR': (16.2120, 77.3439),
        'TUMKUR': (13.3392, 77.1006),
        'UTTARA KANNADA': (14.7937, 74.6869),
    }
    
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()
    
    def get_coordinates(self, district: str) -> Optional[Tuple[float, float]]:
        """Get coordinates for a district"""
        district_upper = district.upper().strip()
        return self.DISTRICT_COORDS.get(district_upper)
    
    async def get_historical_weather(
        self,
        district: str,
        start_date: str,
        end_date: str
    ) -> List[WeatherData]:
        """
        Get historical weather data for a district
        
        Args:
            district: District name
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            
        Returns:
            List of WeatherData objects
        """
        coords = self.get_coordinates(district)
        if not coords:
            logger.error(f"Coordinates not found for district: {district}")
            raise ValueError(f"Unknown district: {district}")
        
        latitude, longitude = coords
        
        params = {
            'latitude': latitude,
            'longitude': longitude,
            'start_date': start_date,
            'end_date': end_date,
            'daily': [
                'temperature_2m_max',
                'temperature_2m_min',
                'temperature_2m_mean',
                'precipitation_sum',
                'windspeed_10m_max',
                'relative_humidity_2m_mean',
                'shortwave_radiation_sum'
            ],
            'timezone': 'Asia/Kolkata'
        }
        
        try:
            response = await self.client.get(self.BASE_URL, params=params)
            response.raise_for_status()
            data = response.json()
            
            return self._parse_weather_response(data)
        
        except httpx.HTTPError as e:
            logger.error(f"Error fetching weather data: {e}")
            raise
    
    async def get_current_season_weather(
        self,
        district: str,
        season: str,
        year: int
    ) -> Dict[str, float]:
        """
        Get aggregated weather data for a season
        
        Args:
            district: District name
            season: 'KHARIF' or 'RABI'
            year: Year
            
        Returns:
            Aggregated weather metrics
        """
        # Define season date ranges
        if season.upper() == 'KHARIF':
            # June to October
            start_date = f"{year}-06-01"
            end_date = f"{year}-10-31"
        else:  # RABI
            # November to March (next year)
            start_date = f"{year}-11-01"
            end_date = f"{year + 1}-03-31"
        
        weather_data = await self.get_historical_weather(district, start_date, end_date)
        
        # Aggregate
        total_rainfall = sum(w.rainfall for w in weather_data)
        avg_temp_max = sum(w.temperature_max for w in weather_data) / len(weather_data)
        avg_temp_min = sum(w.temperature_min for w in weather_data) / len(weather_data)
        avg_temp = sum(w.temperature_avg for w in weather_data) / len(weather_data)
        avg_windspeed = sum(w.windspeed for w in weather_data) / len(weather_data)
        
        # Calculate rainfall variability (CV)
        rainfall_values = [w.rainfall for w in weather_data if w.rainfall > 0]
        if rainfall_values:
            rainfall_mean = sum(rainfall_values) / len(rainfall_values)
            rainfall_std = (sum((x - rainfall_mean) ** 2 for x in rainfall_values) / len(rainfall_values)) ** 0.5
            rainfall_cv = (rainfall_std / rainfall_mean) if rainfall_mean > 0 else 0
        else:
            rainfall_cv = 0
        
        return {
            'rainfall_mm': total_rainfall,
            'temp_max_c': avg_temp_max,
            'temp_min_c': avg_temp_min,
            'avg_temperature_c': avg_temp,
            'wind_speed_ms': avg_windspeed,
            'rainfall_cv': rainfall_cv,
            'season_days': len(weather_data)
        }
    
    async def get_weather_forecast(
        self,
        district: str,
        days: int = 7
    ) -> List[WeatherData]:
        """
        Get weather forecast for upcoming days
        
        Args:
            district: District name
            days: Number of days to forecast (max 16)
            
        Returns:
            List of WeatherData objects
        """
        coords = self.get_coordinates(district)
        if not coords:
            raise ValueError(f"Unknown district: {district}")
        
        latitude, longitude = coords
        
        params = {
            'latitude': latitude,
            'longitude': longitude,
            'daily': [
                'temperature_2m_max',
                'temperature_2m_min',
                'temperature_2m_mean',
                'precipitation_sum',
                'windspeed_10m_max',
                'relative_humidity_2m_mean',
                'shortwave_radiation_sum'
            ],
            'forecast_days': min(days, 16),
            'timezone': 'Asia/Kolkata'
        }
        
        try:
            response = await self.client.get(self.FORECAST_URL, params=params)
            response.raise_for_status()
            data = response.json()
            
            return self._parse_weather_response(data)
        
        except httpx.HTTPError as e:
            logger.error(f"Error fetching weather forecast: {e}")
            raise
    
    def _parse_weather_response(self, data: Dict) -> List[WeatherData]:
        """Parse Open-Meteo API response"""
        daily = data.get('daily', {})
        
        dates = daily.get('time', [])
        temp_max = daily.get('temperature_2m_max', [])
        temp_min = daily.get('temperature_2m_min', [])
        temp_mean = daily.get('temperature_2m_mean', [])
        precipitation = daily.get('precipitation_sum', [])
        windspeed = daily.get('windspeed_10m_max', [])
        humidity = daily.get('relative_humidity_2m_mean', [])
        radiation = daily.get('shortwave_radiation_sum', [])
        
        weather_list = []
        for i in range(len(dates)):
            # Convert radiation from Wh/m² to MJ/m² (1 Wh = 0.0036 MJ)
            solar_rad = radiation[i] * 0.0036 if i < len(radiation) and radiation[i] else None
            
            weather = WeatherData(
                date=dates[i],
                temperature_max=temp_max[i] if i < len(temp_max) else 0,
                temperature_min=temp_min[i] if i < len(temp_min) else 0,
                temperature_avg=temp_mean[i] if i < len(temp_mean) else 0,
                rainfall=precipitation[i] if i < len(precipitation) else 0,
                windspeed=windspeed[i] if i < len(windspeed) else 0,
                humidity=humidity[i] if i < len(humidity) else None,
                solar_radiation=solar_rad
            )
            weather_list.append(weather)
        
        return weather_list
    
    async def get_weather_for_prediction(
        self,
        district: str,
        season: str,
        year: Optional[int] = None
    ) -> Dict[str, float]:
        """
        Get weather data formatted for ML model prediction
        
        Args:
            district: District name
            season: 'KHARIF' or 'RABI'
            year: Year (defaults to current year)
            
        Returns:
            Weather features for ML model
        """
        if year is None:
            year = datetime.now().year
        
        # For current/future seasons, use forecast + historical average
        current_date = datetime.now()
        season_start = datetime(year, 6, 1) if season.upper() == 'KHARIF' else datetime(year, 11, 1)
        
        if current_date < season_start:
            # Future season - use historical average from previous years
            logger.info(f"Using historical average for future season {season} {year}")
            # Get last 3 years average
            weather_data = []
            for past_year in range(year - 3, year):
                try:
                    data = await self.get_current_season_weather(district, season, past_year)
                    weather_data.append(data)
                except:
                    continue
            
            if weather_data:
                # Average the historical data
                return {
                    'rainfall_mm': sum(d['rainfall_mm'] for d in weather_data) / len(weather_data),
                    'temp_max_c': sum(d['temp_max_c'] for d in weather_data) / len(weather_data),
                    'temp_min_c': sum(d['temp_min_c'] for d in weather_data) / len(weather_data),
                    'avg_temperature_c': sum(d['avg_temperature_c'] for d in weather_data) / len(weather_data),
                    'wind_speed_ms': sum(d['wind_speed_ms'] for d in weather_data) / len(weather_data),
                    'rainfall_cv': sum(d['rainfall_cv'] for d in weather_data) / len(weather_data),
                }
            else:
                raise ValueError(f"No historical weather data available for {district}")
        else:
            # Current or past season - use actual data
            return await self.get_current_season_weather(district, season, year)


# Example usage
async def main():
    """Example usage of WeatherService"""
    service = WeatherService()
    
    try:
        # Get historical weather
        print("Fetching historical weather for Guntur...")
        weather = await service.get_historical_weather('GUNTUR', '2024-01-01', '2024-01-31')
        print(f"Retrieved {len(weather)} days of weather data")
        print(f"Sample: {weather[0]}")
        
        # Get season weather
        print("\nFetching Kharif 2023 weather...")
        season_weather = await service.get_current_season_weather('GUNTUR', 'KHARIF', 2023)
        print(f"Season weather: {season_weather}")
        
        # Get forecast
        print("\nFetching 7-day forecast...")
        forecast = await service.get_weather_forecast('GUNTUR', days=7)
        print(f"Forecast: {len(forecast)} days")
        
    finally:
        await service.close()


if __name__ == '__main__':
    import asyncio
    asyncio.run(main())
