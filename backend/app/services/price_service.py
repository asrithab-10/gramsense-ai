"""
Price Service - Real-time Crop Price Integration

Fetches current crop prices from external API
Provides fallback to historical averages when API unavailable
"""

import logging
from typing import Dict, Optional
from datetime import datetime, timedelta
import httpx
from dataclasses import dataclass
import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class CropPrice:
    """Crop price data"""
    crop_type: str
    state: str
    price_inr_per_quintal: float
    date: str
    market: Optional[str] = None
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    source: str = "api"


class PriceService:
    """
    Service to fetch real-time crop prices
    
    Features:
    - Fetch current prices from external API
    - Fallback to historical averages
    - Cache prices for performance
    - State-wise and crop-wise prices
    """
    
    # Indian Government Open Data API - Variety-wise Daily Market Prices
    # This API has more comprehensive data including Karnataka
    API_BASE_URL = "https://api.data.gov.in/resource/35985678-0d79-46b4-9ed6-6f13308a1d24"
    
    # Fallback: Load historical prices
    HISTORICAL_PRICES_PATH = "backend/ml/data/processed/prices_2022_2025.csv"
    
    # Crop name mapping (standardize names)
    CROP_NAME_MAPPING = {
        'PADDY': 'RICE',
        'RICE': 'RICE',
        'WHEAT': 'WHEAT',
        'MAIZE': 'MAIZE',
        'SORGHUM': 'SORGHUM',
        'JOWAR': 'SORGHUM',
        'COTTON': 'COTTON',
        'GROUNDNUT': 'GROUNDNUT',
        'PEANUT': 'GROUNDNUT',
        'SOYBEAN': 'SOYBEAN',
        'SOYA': 'SOYBEAN',
        'PIGEON PEA': 'PIGEON PEA',
        'TUR': 'PIGEON PEA',
        'ARHAR': 'PIGEON PEA',
    }
    
    # State name mapping
    STATE_MAPPING = {
        'AP': 'Andhra Pradesh',
        'ANDHRA PRADESH': 'Andhra Pradesh',
        'KA': 'Karnataka',
        'KARNATAKA': 'Karnataka',
        'TELANGANA': 'Telangana',
        'TN': 'Tamil Nadu',
        'TAMIL NADU': 'Tamil Nadu',
    }
    
    # State fallback mapping (for states not in API)
    STATE_FALLBACK = {
        'Karnataka': 'Tamil Nadu',  # Neighboring state with similar crops
    }
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize price service
        
        Args:
            api_key: Optional API key for price API
        """
        self.api_key = api_key
        self.client = httpx.AsyncClient(timeout=10.0)
        self._price_cache = {}
        self._cache_timestamp = None
        self._cache_duration = timedelta(hours=6)  # Cache for 6 hours
        
        # Load historical prices as fallback
        try:
            self.historical_prices = pd.read_csv(self.HISTORICAL_PRICES_PATH)
            logger.info(f"Loaded {len(self.historical_prices)} historical price records")
        except Exception as e:
            logger.warning(f"Could not load historical prices: {e}")
            self.historical_prices = None
    
    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()
    
    def _standardize_crop_name(self, crop: str) -> str:
        """Standardize crop name"""
        crop_upper = crop.upper().strip()
        return self.CROP_NAME_MAPPING.get(crop_upper, crop_upper)
    
    def _standardize_state_name(self, state: str) -> str:
        """Standardize state name"""
        state_upper = state.upper().strip()
        return self.STATE_MAPPING.get(state_upper, state)
    
    def _is_cache_valid(self) -> bool:
        """Check if cache is still valid"""
        if self._cache_timestamp is None:
            return False
        return datetime.now() - self._cache_timestamp < self._cache_duration
    
    async def get_current_price(
        self,
        crop: str,
        state: str,
        use_cache: bool = True
    ) -> CropPrice:
        """
        Get current price for a crop in a state
        
        Args:
            crop: Crop name (e.g., 'RICE', 'WHEAT')
            state: State name (e.g., 'Andhra Pradesh', 'Karnataka')
            use_cache: Whether to use cached prices
            
        Returns:
            CropPrice object
        """
        crop_std = self._standardize_crop_name(crop)
        state_std = self._standardize_state_name(state)
        
        cache_key = f"{crop_std}_{state_std}"
        
        # Check cache
        if use_cache and self._is_cache_valid() and cache_key in self._price_cache:
            logger.info(f"Using cached price for {crop_std} in {state_std}")
            return self._price_cache[cache_key]
        
        # Try API first
        try:
            price = await self._fetch_from_api(crop_std, state_std)
            self._price_cache[cache_key] = price
            self._cache_timestamp = datetime.now()
            return price
        except Exception as e:
            logger.warning(f"API fetch failed for {state_std}: {e}")
            
            # Try fallback state if available
            if state_std in self.STATE_FALLBACK:
                fallback_state = self.STATE_FALLBACK[state_std]
                logger.info(f"Trying fallback state: {fallback_state}")
                try:
                    price = await self._fetch_from_api(crop_std, fallback_state)
                    # Update to reflect original state request
                    price.state = state_std
                    price.source = f'api_fallback_{fallback_state}'
                    self._price_cache[cache_key] = price
                    self._cache_timestamp = datetime.now()
                    return price
                except Exception as e2:
                    logger.warning(f"Fallback state {fallback_state} also failed: {e2}")
        
        # Final fallback to historical average
        logger.info(f"Using historical average for {crop_std} in {state_std}")
        return self._get_historical_price(crop_std, state_std)
    
    async def _fetch_from_api(self, crop: str, state: str) -> CropPrice:
        """
        Fetch price from Indian Government Open Data API (data.gov.in)
        
        API provides variety-wise daily mandi prices for various commodities
        """
        if not self.api_key:
            raise ValueError("API key not provided")
        
        # Map crop names to commodity names in API
        commodity_mapping = {
            'RICE': 'Rice',
            'WHEAT': 'Wheat',
            'MAIZE': 'Maize',
            'SORGHUM': 'Jowar(Sorghum)',
            'COTTON': 'Cotton',
            'GROUNDNUT': 'Groundnut',
            'SOYBEAN': 'Soyabean',
            'PIGEON PEA': 'Arhar (Tur/Red Gram)(Whole)',
        }
        
        commodity = commodity_mapping.get(crop, crop)
        
        params = {
            'api-key': self.api_key,
            'format': 'json',
            'filters[State]': state,  # Capitalized field name
            'filters[Commodity]': commodity,  # Capitalized field name
            'limit': 100,  # Get multiple markets
            'offset': 0,
            'sort[Arrival_Date]': 'desc'  # Get most recent first
        }
        
        try:
            response = await self.client.get(self.API_BASE_URL, params=params)
            response.raise_for_status()
            
            data = response.json()
            
            if 'records' not in data or len(data['records']) == 0:
                raise ValueError(f"No price data found for {crop} in {state}")
            
            records = data['records']
            
            # Parse prices (they're strings in this API)
            modal_prices = []
            min_prices = []
            max_prices = []
            
            for r in records:
                try:
                    if r.get('Modal_Price'):
                        modal_prices.append(float(r['Modal_Price']))
                    if r.get('Min_Price'):
                        min_prices.append(float(r['Min_Price']))
                    if r.get('Max_Price'):
                        max_prices.append(float(r['Max_Price']))
                except (ValueError, TypeError):
                    continue
            
            if not modal_prices:
                raise ValueError(f"No valid prices found for {crop} in {state}")
            
            avg_price = sum(modal_prices) / len(modal_prices)
            min_price = min(min_prices) if min_prices else None
            max_price = max(max_prices) if max_prices else None
            
            # Get most recent date
            latest_date = records[0].get('Arrival_Date', datetime.now().strftime('%d/%m/%Y'))
            
            # Get market name (use first market)
            market = records[0].get('Market', 'Multiple Markets')
            
            logger.info(f"Fetched price for {crop} in {state}: ₹{avg_price:.2f}/quintal from {len(records)} markets")
            
            return CropPrice(
                crop_type=crop,
                state=state,
                price_inr_per_quintal=avg_price,
                date=latest_date,
                market=market if len(records) == 1 else f"{len(records)} markets",
                min_price=min_price,
                max_price=max_price,
                source='api'
            )
        
        except httpx.HTTPError as e:
            logger.error(f"HTTP error fetching price: {e}")
            raise
        except Exception as e:
            logger.error(f"Error parsing price data: {e}")
            raise
    
    def _get_historical_price(self, crop: str, state: str) -> CropPrice:
        """
        Get historical average price as fallback
        
        Args:
            crop: Standardized crop name
            state: Standardized state name
            
        Returns:
            CropPrice with historical average
        """
        if self.historical_prices is None:
            raise ValueError("No historical price data available")
        
        # Filter by crop and state
        state_code = 'AP' if state == 'Andhra Pradesh' else 'Karnataka'
        
        filtered = self.historical_prices[
            (self.historical_prices['crop_type'] == crop) &
            (self.historical_prices['state'] == state_code)
        ]
        
        if filtered.empty:
            # Try without state filter
            filtered = self.historical_prices[
                self.historical_prices['crop_type'] == crop
            ]
        
        if filtered.empty:
            raise ValueError(f"No price data available for {crop} in {state}")
        
        # Calculate average price
        avg_price = filtered['avg_price'].mean()
        
        logger.info(f"Using historical average price for {crop} in {state}: ₹{avg_price:.2f}/quintal")
        
        return CropPrice(
            crop_type=crop,
            state=state,
            price_inr_per_quintal=avg_price,
            date=datetime.now().strftime('%Y-%m-%d'),
            source='historical_average'
        )
    
    async def get_prices_for_crops(
        self,
        crops: list[str],
        state: str
    ) -> Dict[str, CropPrice]:
        """
        Get prices for multiple crops
        
        Args:
            crops: List of crop names
            state: State name
            
        Returns:
            Dictionary mapping crop name to CropPrice
        """
        prices = {}
        
        for crop in crops:
            try:
                price = await self.get_current_price(crop, state)
                prices[crop] = price
            except Exception as e:
                logger.error(f"Error fetching price for {crop}: {e}")
                # Continue with other crops
        
        return prices
    
    def get_price_for_prediction(
        self,
        crop: str,
        state: str
    ) -> Dict[str, float]:
        """
        Get price data formatted for ML model prediction
        
        This is a synchronous wrapper for use in prediction pipeline
        
        Args:
            crop: Crop name
            state: State name
            
        Returns:
            Price features for ML model
        """
        import asyncio
        
        # Run async function in sync context
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        price = loop.run_until_complete(self.get_current_price(crop, state))
        
        return {
            'current_price_inr_per_quintal': price.price_inr_per_quintal,
            'price_source': price.source
        }
    
    def clear_cache(self):
        """Clear price cache"""
        self._price_cache = {}
        self._cache_timestamp = None
        logger.info("Price cache cleared")


# Example usage
async def main():
    """Example usage of PriceService"""
    # Use the Indian Government Open Data API key
    API_KEY = "579b464db66ec23bdd000001afd069eccc7b42f458f8705724d41cf0"
    service = PriceService(api_key=API_KEY)
    
    try:
        # Get single price
        print("Fetching price for Rice in Andhra Pradesh...")
        price = await service.get_current_price('RICE', 'Andhra Pradesh')
        print(f"Price: ₹{price.price_inr_per_quintal:.2f}/quintal (source: {price.source})")
        print(f"Date: {price.date}, Market: {price.market}")
        if price.min_price and price.max_price:
            print(f"Range: ₹{price.min_price:.2f} - ₹{price.max_price:.2f}")
        
        # Get multiple prices
        print("\nFetching prices for multiple crops...")
        crops = ['RICE', 'WHEAT', 'COTTON', 'GROUNDNUT']
        prices = await service.get_prices_for_crops(crops, 'Karnataka')
        
        for crop, price_data in prices.items():
            print(f"{crop}: ₹{price_data.price_inr_per_quintal:.2f}/quintal ({price_data.source})")
        
    finally:
        await service.close()


if __name__ == '__main__':
    import asyncio
    asyncio.run(main())
