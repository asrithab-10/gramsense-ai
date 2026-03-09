"""
Groundwater CSV Service

Reads groundwater data from CSV files for the 22 districts.
Filters data by latest timestamp (31-12-2025) and provides groundwater depth.
"""

import logging
import pandas as pd
from typing import Dict, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class GroundwaterCSVService:
    """Service to read groundwater data from CSV files"""
    
    # CSV file paths
    AP_CSV_PATH = Path(__file__).parent.parent.parent / "ml" / "data" / "raw" / "AP_ground_water.csv"
    KARNATAKA_CSV_PATH = Path(__file__).parent.parent.parent / "ml" / "data" / "raw" / "Karnataka_Ground_Water.csv"
    
    # District mapping (normalize district names)
    DISTRICT_MAPPING = {
        # Andhra Pradesh (9 districts)
        'CHITTOOR': 'CHITTOOR',
        'EAST GODAVARI': 'EAST GODAVARI',
        'GUNTUR': 'GUNTUR',
        'KADAPA': 'KADAPA',
        'KADAPA YSR': 'KADAPA',  # Database uses "Kadapa YSR"
        'Y.S.R.': 'KADAPA',
        'YSR': 'KADAPA',
        'KRISHNA': 'KRISHNA',
        'KURNOOL': 'KURNOOL',
        'SRIKAKULAM': 'SRIKAKULAM',
        'VISAKHAPATNAM': 'VISAKHAPATNAM',
        'WEST GODAVARI': 'WEST GODAVARI',
        
        # Karnataka (13 districts)
        'BELGAUM': 'BELGAUM',
        'BELLARY': 'BELLARY',
        'BIDAR': 'BIDAR',
        'CHITRADURGA': 'CHITRADURGA',
        'DAKSHINA KANNADA': 'DAKSHINA KANNADA',
        'DAKSHIN KANNADA': 'DAKSHINA KANNADA',
        'DHARWAD': 'DHARWAD',
        'HASSAN': 'HASSAN',
        'KOLAR': 'KOLAR',
        'MANDYA': 'MANDYA',
        'MYSORE': 'MYSORE',
        'RAICHUR': 'RAICHUR',
        'TUMKUR': 'TUMKUR',
        'UTTARA KANNADA': 'UTTARA KANNADA',
    }
    
    def __init__(self):
        self._cache: Dict[str, float] = {}
        self._cache_loaded = False
    
    def _load_groundwater_data(self) -> None:
        """Load and cache groundwater data from CSV files"""
        if self._cache_loaded:
            return
        
        logger.info("Loading groundwater data from CSV files...")
        
        try:
            # Load AP groundwater data
            if self.AP_CSV_PATH.exists():
                logger.info(f"Reading AP groundwater data from {self.AP_CSV_PATH}")
                ap_df = pd.read_csv(self.AP_CSV_PATH)
                
                # Filter for latest timestamp (31-12-2025)
                if 'Data Acquisition Time' in ap_df.columns:
                    ap_df = ap_df[ap_df['Data Acquisition Time'].str.startswith('31-12-2025', na=False)]
                
                # Extract district and depth
                if 'District' in ap_df.columns and 'Groundwater Level Telemetry 6 Hourly (meter)' in ap_df.columns:
                    for _, row in ap_df.iterrows():
                        district = str(row['District']).upper().strip()
                        depth = row['Groundwater Level Telemetry 6 Hourly (meter)']
                        
                        # Convert negative depth to positive (depth below ground level)
                        if pd.notna(depth):
                            depth_positive = abs(float(depth))
                            if district in self.DISTRICT_MAPPING:
                                normalized_district = self.DISTRICT_MAPPING[district]
                                # Use average if multiple readings
                                if normalized_district in self._cache:
                                    self._cache[normalized_district] = (self._cache[normalized_district] + depth_positive) / 2
                                else:
                                    self._cache[normalized_district] = depth_positive
                
                logger.info(f"Loaded {len(self._cache)} districts from AP groundwater data")
            
            # Load Karnataka groundwater data
            if self.KARNATAKA_CSV_PATH.exists():
                logger.info(f"Reading Karnataka groundwater data from {self.KARNATAKA_CSV_PATH}")
                ka_df = pd.read_csv(self.KARNATAKA_CSV_PATH)
                
                # Filter for latest timestamp (31-12-2025)
                if 'Data Acquisition Time' in ka_df.columns:
                    ka_df = ka_df[ka_df['Data Acquisition Time'].str.startswith('31-12-2025', na=False)]
                
                # Extract district and depth
                if 'District' in ka_df.columns and 'Groundwater Level Telemetry 6 Hourly (meter)' in ka_df.columns:
                    for _, row in ka_df.iterrows():
                        district = str(row['District']).upper().strip()
                        depth = row['Groundwater Level Telemetry 6 Hourly (meter)']
                        
                        # Convert negative depth to positive (depth below ground level)
                        if pd.notna(depth):
                            depth_positive = abs(float(depth))
                            if district in self.DISTRICT_MAPPING:
                                normalized_district = self.DISTRICT_MAPPING[district]
                                # Use average if multiple readings
                                if normalized_district in self._cache:
                                    self._cache[normalized_district] = (self._cache[normalized_district] + depth_positive) / 2
                                else:
                                    self._cache[normalized_district] = depth_positive
                
                logger.info(f"Total {len(self._cache)} districts loaded from both states")
            
            self._cache_loaded = True
            logger.info(f"Groundwater data loaded successfully for {len(self._cache)} districts")
            
        except Exception as e:
            logger.error(f"Error loading groundwater data: {e}")
            # Set cache as loaded to avoid repeated failures
            self._cache_loaded = True
    
    def get_groundwater_depth(self, district: str) -> Optional[float]:
        """
        Get groundwater depth for a district
        
        Args:
            district: District name (case-insensitive)
        
        Returns:
            Groundwater depth in meters below ground level, or None if not found
        """
        # Load data if not already loaded
        if not self._cache_loaded:
            self._load_groundwater_data()
        
        # Normalize district name
        district_upper = district.upper().strip()
        normalized_district = self.DISTRICT_MAPPING.get(district_upper)
        
        if normalized_district and normalized_district in self._cache:
            depth = self._cache[normalized_district]
            logger.info(f"Groundwater depth for {district}: {depth:.2f} m")
            return depth
        
        logger.warning(f"No groundwater data found for district: {district}")
        return None
    
    def get_all_districts(self) -> Dict[str, float]:
        """
        Get groundwater depth for all available districts
        
        Returns:
            Dictionary mapping district names to groundwater depths
        """
        if not self._cache_loaded:
            self._load_groundwater_data()
        
        return self._cache.copy()
    
    def reload_data(self) -> None:
        """Force reload of groundwater data from CSV files"""
        self._cache.clear()
        self._cache_loaded = False
        self._load_groundwater_data()


# Singleton instance
_groundwater_service = None


def get_groundwater_service() -> GroundwaterCSVService:
    """Get singleton instance of GroundwaterCSVService"""
    global _groundwater_service
    if _groundwater_service is None:
        _groundwater_service = GroundwaterCSVService()
    return _groundwater_service
