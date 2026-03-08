"""Test scenario endpoints."""

import sys
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy import select

# Add parent directory to path
sys.path.insert(0, 'C:/Users/DELL/OneDrive/Desktop/GramSense/backend')

from app.models.base import Base
from app.models.village import Village
from app.models.user import User
from app.models.scenario import Scenario, ScenarioStatus, Season
from app.models.crop_allocation import CropAllocation
from app.api.v1.schemas.scenario import ScenarioCreate, CropAllocationInput


async def test_scenario_endpoints():
    """Test scenario creation and retrieval."""
    
    # Create in-memory database for testing
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    print("=" * 60)
    print("Testing Scenario Endpoints")
    print("=" * 60)
    
    async with AsyncSessionLocal() as db:
        # Create test village
        village = Village(
            id="vil_test001",
            name="Test Village",
            state="Maharashtra",
            district="Pune",
            total_area_hectares=100.0,
            cultivated_area_hectares=100.0,
            latitude=18.5204,
            longitude=73.8567,
            soil_properties={
                "ph": 7.5,
                "organic_carbon_pct": 0.8,
                "texture": "Black Soil"
            },
        )
        db.add(village)
        
        # Create test user
        user = User(
            id="usr_test001",
            cognito_sub="test-cognito-sub-001",
            phone_number="+919876543210",
            name="Test Farmer",
            role="farmer",
            village_id="vil_test001",
        )
        db.add(user)
        
        await db.commit()
        
        print("\n✓ Test data created")
        
        # Test 1: Create scenario
        print("\n" + "=" * 60)
        print("TEST 1: Create Scenario")
        print("=" * 60)
        
        scenario_data = ScenarioCreate(
            village_id="vil_test001",
            creator_id="usr_test001",
            name="Test Scenario - Rice and Wheat",
            description="Testing scenario creation",
            season=Season.KHARIF,
            year=2024,
            crop_allocations=[
                CropAllocationInput(
                    crop_id="crop_rice",
                    crop_name="Rice",
                    area_hectares=60.0
                ),
                CropAllocationInput(
                    crop_id="crop_wheat",
                    crop_name="Wheat",
                    area_hectares=40.0
                )
            ]
        )
        
        # Simulate endpoint logic
        import uuid
        scenario_id = f"scn_{uuid.uuid4().hex[:12]}"
        scenario = Scenario(
            id=scenario_id,
            village_id=scenario_data.village_id,
            creator_id=scenario_data.creator_id,
            name=scenario_data.name,
            description=scenario_data.description,
            season=scenario_data.season,
            year=scenario_data.year,
            status=ScenarioStatus.DRAFT,
            projected_village_income_lakhs=0.0,
            is_water_warning=False,
        )
        db.add(scenario)
        
        for alloc_data in scenario_data.crop_allocations:
            allocation = CropAllocation(
                scenario_id=scenario_id,
                crop_id=alloc_data.crop_id,
                crop_name=alloc_data.crop_name,
                area_hectares=alloc_data.area_hectares,
                predicted_yield_tons=0.0,
                predicted_water_consumption_ml=0.0,
                predicted_income_lakhs=0.0,
                labor_person_days=0.0,
            )
            db.add(allocation)
        
        await db.commit()
        await db.refresh(scenario)
        
        print(f"\n✓ Scenario created: {scenario.id}")
        print(f"  Name: {scenario.name}")
        print(f"  Village: {scenario.village_id}")
        print(f"  Season: {scenario.season.value}")
        print(f"  Year: {scenario.year}")
        print(f"  Status: {scenario.status.value}")
        
        # Test 2: Retrieve scenario
        print("\n" + "=" * 60)
        print("TEST 2: Retrieve Scenario")
        print("=" * 60)
        
        from sqlalchemy.orm import selectinload
        
        result = await db.execute(
            select(Scenario)
            .where(Scenario.id == scenario_id)
            .options(selectinload(Scenario.crop_allocations))
        )
        retrieved_scenario = result.scalar_one_or_none()
        
        if retrieved_scenario:
            print(f"\n✓ Scenario retrieved: {retrieved_scenario.id}")
            print(f"  Name: {retrieved_scenario.name}")
            print(f"  Crop allocations: {len(retrieved_scenario.crop_allocations)}")
            
            for alloc in retrieved_scenario.crop_allocations:
                print(f"    - {alloc.crop_name}: {alloc.area_hectares} ha")
        else:
            print("\n✗ Failed to retrieve scenario")
            return False
        
        # Test 3: Validate area constraint
        print("\n" + "=" * 60)
        print("TEST 3: Validate Area Constraint")
        print("=" * 60)
        
        total_area = sum(alloc.area_hectares for alloc in retrieved_scenario.crop_allocations)
        village_area = village.total_area_hectares
        
        if abs(total_area - village_area) < 0.01:
            print(f"\n✓ Area validation passed")
            print(f"  Total crop area: {total_area} ha")
            print(f"  Village area: {village_area} ha")
        else:
            print(f"\n✗ Area validation failed")
            print(f"  Total crop area: {total_area} ha")
            print(f"  Village area: {village_area} ha")
            return False
        
        # Test 4: Update scenario
        print("\n" + "=" * 60)
        print("TEST 4: Update Scenario")
        print("=" * 60)
        
        retrieved_scenario.name = "Updated Test Scenario"
        retrieved_scenario.description = "Updated description"
        
        await db.commit()
        await db.refresh(retrieved_scenario)
        
        print(f"\n✓ Scenario updated")
        print(f"  New name: {retrieved_scenario.name}")
        print(f"  New description: {retrieved_scenario.description}")
        
        print("\n" + "=" * 60)
        print("✓ ALL TESTS PASSED")
        print("=" * 60)
        
        return True


if __name__ == "__main__":
    success = asyncio.run(test_scenario_endpoints())
    sys.exit(0 if success else 1)
