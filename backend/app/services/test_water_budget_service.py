"""Unit tests for water budget service."""

import pytest
from datetime import date, timedelta
from unittest.mock import AsyncMock, MagicMock
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.water_budget_service import (
    WaterBudgetService,
    RUNOFF_COEFFICIENT,
    RESERVE_THRESHOLD_ML_PER_HA,
    CRITICAL_GROUNDWATER_DEPTH_M
)
from app.models.village import Village
from app.models.weather_data import WeatherData
from app.models.groundwater_data import GroundwaterData


@pytest.fixture
def water_budget_service():
    """Create water budget service instance."""
    return WaterBudgetService()


@pytest.fixture
def mock_db():
    """Create mock database session."""
    return AsyncMock(spec=AsyncSession)


@pytest.fixture
def sample_village():
    """Create sample village data."""
    village = Village(
        id="TEST_VILLAGE_001",
        name="Test Village",
        state="Maharashtra",
        district="Pune",
        latitude=18.5204,
        longitude=73.8567,
        total_area_hectares=500.0,
        cultivated_area_hectares=400.0
    )
    return village


@pytest.fixture
def sample_weather_data():
    """Create sample weather data."""
    today = date.today()
    return {
        'total_rainfall': 800.0,
        'last_date': today - timedelta(days=5),
        'record_count': 90,
        'source': 'IMD'
    }


@pytest.fixture
def sample_groundwater_data():
    """Create sample groundwater data."""
    today = date.today()
    groundwater = GroundwaterData(
        village_id="TEST_VILLAGE_001",
        date=today - timedelta(days=10),
        depth_meters=12.5,
        measurement_method="manual_survey",
        source="extension_officer"
    )
    return groundwater


class TestWaterBudgetCalculation:
    """Test water budget calculation logic."""
    
    @pytest.mark.asyncio
    async def test_calculate_water_budget_success(
        self,
        water_budget_service,
        mock_db,
        sample_village,
        sample_weather_data,
        sample_groundwater_data
    ):
        """Test successful water budget calculation."""
        # Mock database queries
        mock_db.execute = AsyncMock()
        
        # Mock village query
        village_result = MagicMock()
        village_result.scalar_one_or_none.return_value = sample_village
        
        # Mock rainfall query
        rainfall_result = MagicMock()
        rainfall_result.first.return_value = MagicMock(**sample_weather_data)
        
        # Mock groundwater query
        groundwater_result = MagicMock()
        groundwater_result.scalar_one_or_none.return_value = sample_groundwater_data
        
        mock_db.execute.side_effect = [
            village_result,
            rainfall_result,
            groundwater_result
        ]
        
        # Calculate water budget
        result = await water_budget_service.calculate_water_budget(
            db=mock_db,
            village_id="TEST_VILLAGE_001",
            season="kharif"
        )
        
        # Verify result structure
        assert result['village_id'] == "TEST_VILLAGE_001"
        assert result['village_name'] == "Test Village"
        assert 'available_water_budget_ml' in result
        assert 'rainfall_contribution_ml' in result
        assert 'groundwater_storage_ml' in result
        assert 'reserve_threshold_ml' in result
        
        # Verify calculations
        assert result['available_water_budget_ml'] > 0
        assert result['data_quality'] in ['good', 'stale']
        assert isinstance(result['warnings'], list)
    
    @pytest.mark.asyncio
    async def test_calculate_water_budget_with_stale_data(
        self,
        water_budget_service,
        mock_db,
        sample_village
    ):
        """Test water budget calculation with stale data generates warnings."""
        # Mock database queries with old data
        mock_db.execute = AsyncMock()
        
        village_result = MagicMock()
        village_result.scalar_one_or_none.return_value = sample_village
        
        # Old rainfall data (40 days old)
        old_date = date.today() - timedelta(days=40)
        rainfall_result = MagicMock()
        rainfall_result.first.return_value = MagicMock(
            total_rainfall=800.0,
            last_date=old_date,
            record_count=90,
            source='IMD'
        )
        
        # Old groundwater data (35 days old)
        old_groundwater = GroundwaterData(
            village_id="TEST_VILLAGE_001",
            date=old_date,
            depth_meters=12.5,
            measurement_method="manual_survey",
            source="extension_officer"
        )
        groundwater_result = MagicMock()
        groundwater_result.scalar_one_or_none.return_value = old_groundwater
        
        mock_db.execute.side_effect = [
            village_result,
            rainfall_result,
            groundwater_result
        ]
        
        # Calculate water budget
        result = await water_budget_service.calculate_water_budget(
            db=mock_db,
            village_id="TEST_VILLAGE_001"
        )
        
        # Verify warnings are generated
        assert result['data_quality'] == 'stale'
        assert len(result['warnings']) >= 2
        
        # Check for data freshness warnings
        warning_types = [w['type'] for w in result['warnings']]
        assert 'data_freshness' in warning_types
    
    @pytest.mark.asyncio
    async def test_calculate_water_budget_critical_groundwater(
        self,
        water_budget_service,
        mock_db,
        sample_village,
        sample_weather_data
    ):
        """Test water budget calculation with critical groundwater depth."""
        # Mock database queries
        mock_db.execute = AsyncMock()
        
        village_result = MagicMock()
        village_result.scalar_one_or_none.return_value = sample_village
        
        rainfall_result = MagicMock()
        rainfall_result.first.return_value = MagicMock(**sample_weather_data)
        
        # Critical groundwater depth (> 20m)
        critical_groundwater = GroundwaterData(
            village_id="TEST_VILLAGE_001",
            date=date.today() - timedelta(days=5),
            depth_meters=25.0,  # Critical depth
            measurement_method="manual_survey",
            source="extension_officer"
        )
        groundwater_result = MagicMock()
        groundwater_result.scalar_one_or_none.return_value = critical_groundwater
        
        mock_db.execute.side_effect = [
            village_result,
            rainfall_result,
            groundwater_result
        ]
        
        # Calculate water budget
        result = await water_budget_service.calculate_water_budget(
            db=mock_db,
            village_id="TEST_VILLAGE_001"
        )
        
        # Verify critical groundwater warning
        critical_warnings = [w for w in result['warnings'] if w['type'] == 'critical_groundwater']
        assert len(critical_warnings) > 0
        assert critical_warnings[0]['severity'] == 'critical'


class TestWaterSustainability:
    """Test water sustainability checks."""
    
    @pytest.mark.asyncio
    async def test_check_water_sustainability_efficient(
        self,
        water_budget_service,
        mock_db,
        sample_village,
        sample_weather_data,
        sample_groundwater_data
    ):
        """Test water sustainability check for efficient water use."""
        # Mock database queries
        mock_db.execute = AsyncMock()
        
        village_result = MagicMock()
        village_result.scalar_one_or_none.return_value = sample_village
        
        rainfall_result = MagicMock()
        rainfall_result.first.return_value = MagicMock(**sample_weather_data)
        
        groundwater_result = MagicMock()
        groundwater_result.scalar_one_or_none.return_value = sample_groundwater_data
        
        mock_db.execute.side_effect = [
            village_result,
            rainfall_result,
            groundwater_result
        ]
        
        # Check sustainability with low consumption (50 ML)
        result = await water_budget_service.check_water_sustainability(
            db=mock_db,
            village_id="TEST_VILLAGE_001",
            water_consumption_ml=50.0
        )
        
        # Verify result
        assert result['is_sustainable'] is True
        assert result['is_water_efficient'] is True
        assert result['status'] == 'water_efficient'
        assert result['severity'] == 'success'
        assert result['consumption_percentage'] < 80
    
    @pytest.mark.asyncio
    async def test_check_water_sustainability_unsustainable(
        self,
        water_budget_service,
        mock_db,
        sample_village,
        sample_weather_data,
        sample_groundwater_data
    ):
        """Test water sustainability check for unsustainable water use."""
        # Mock database queries
        mock_db.execute = AsyncMock()
        
        village_result = MagicMock()
        village_result.scalar_one_or_none.return_value = sample_village
        
        rainfall_result = MagicMock()
        rainfall_result.first.return_value = MagicMock(**sample_weather_data)
        
        groundwater_result = MagicMock()
        groundwater_result.scalar_one_or_none.return_value = sample_groundwater_data
        
        mock_db.execute.side_effect = [
            village_result,
            rainfall_result,
            groundwater_result
        ]
        
        # Check sustainability with very high consumption (1000 ML)
        result = await water_budget_service.check_water_sustainability(
            db=mock_db,
            village_id="TEST_VILLAGE_001",
            water_consumption_ml=1000.0
        )
        
        # Verify result
        assert result['is_sustainable'] is False
        assert result['status'] == 'unsustainable'
        assert result['severity'] == 'critical'
        assert result['consumption_percentage'] > 110


class TestCalculationHelpers:
    """Test calculation helper methods."""
    
    def test_calculate_rainfall_contribution(self, water_budget_service):
        """Test rainfall contribution calculation."""
        # Test with 800mm rainfall on 400 hectares
        contribution = water_budget_service._calculate_rainfall_contribution(
            rainfall_mm=800.0,
            area_hectares=400.0
        )
        
        # Expected: 800 × 400 × 0.01 × 0.3 = 960 ML
        expected = 800.0 * 400.0 * 0.01 * RUNOFF_COEFFICIENT
        assert contribution == pytest.approx(expected, rel=0.01)
    
    def test_calculate_groundwater_storage_shallow(self, water_budget_service):
        """Test groundwater storage calculation for shallow water table."""
        # Shallow water table (< 10m)
        storage = water_budget_service._calculate_groundwater_storage(
            depth_meters=8.0,
            area_hectares=400.0
        )
        
        # Expected: 400 × 2.0 = 800 ML
        assert storage == 800.0
    
    def test_calculate_groundwater_storage_deep(self, water_budget_service):
        """Test groundwater storage calculation for deep water table."""
        # Deep water table (> 30m)
        storage = water_budget_service._calculate_groundwater_storage(
            depth_meters=35.0,
            area_hectares=400.0
        )
        
        # Expected: 400 × 0.5 = 200 ML
        assert storage == 200.0
    
    def test_calculate_reserve_threshold(self, water_budget_service):
        """Test reserve threshold calculation."""
        reserve = water_budget_service._calculate_reserve_threshold(
            area_hectares=400.0
        )
        
        # Expected: 400 × 0.5 = 200 ML
        expected = 400.0 * RESERVE_THRESHOLD_ML_PER_HA
        assert reserve == expected
    
    def test_get_current_season(self, water_budget_service):
        """Test current season determination."""
        season = water_budget_service._get_current_season()
        
        # Should return one of the valid seasons
        assert season in ['kharif', 'rabi', 'summer']
