"""
Seed endpoint for initializing database with test data
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.models.village import Village
from app.models.user import User, UserRole
from typing import Dict

router = APIRouter()


@router.post("/migrate", response_model=Dict)
async def run_migrations(db: AsyncSession = Depends(get_db)):
    """
    Create all database tables
    
    This endpoint runs the equivalent of 'alembic upgrade head'
    """
    from app.models.base import Base
    from app.core.database import engine
    
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        
        return {
            "status": "success",
            "message": "Database tables created successfully"
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Migration failed: {str(e)}"
        }


@router.post("/create-test-user", response_model=Dict)
async def create_test_user(db: AsyncSession = Depends(get_db)):
    """
    Create a test user for scenario creation
    """
    from sqlalchemy import select
    
    # Check if user already exists
    result = await db.execute(select(User).where(User.id == "user_farmer1"))
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        return {
            "status": "already_exists",
            "message": "Test user already exists",
            "user": {
                "id": existing_user.id,
                "name": existing_user.name,
                "role": existing_user.role.value,
                "village_id": existing_user.village_id
            }
        }
    
    # Create test user
    test_user = User(
        id="user_farmer1",
        cognito_sub="test-cognito-sub-12345",
        phone_number="+919876543210",
        name="Test Farmer",
        email="test@example.com",
        role=UserRole.FARMER,
        village_id="vil_chittoor",
        language_preference="en",
        data_collection_consent=True,
        data_usage_consent=True,
        is_active=True
    )
    
    db.add(test_user)
    await db.commit()
    
    return {
        "status": "success",
        "message": "Test user created successfully",
        "user": {
            "id": test_user.id,
            "name": test_user.name,
            "role": test_user.role.value,
            "village_id": test_user.village_id
        }
    }


@router.post("/seed", response_model=Dict)
async def seed_database(db: AsyncSession = Depends(get_db)):
    """
    Seed the database with 22 villages and test users
    
    WARNING: This will create duplicate data if run multiple times!
    """
    
    # Check if already seeded
    from sqlalchemy import select
    result = await db.execute(select(Village))
    existing_villages = result.scalars().all()
    
    if len(existing_villages) > 0:
        return {
            "status": "already_seeded",
            "message": f"Database already has {len(existing_villages)} villages",
            "villages": [{"name": v.name, "district": v.district} for v in existing_villages[:5]]
        }
    
    # Village data for all 23 districts
    villages_data = [
        # Andhra Pradesh (9)
        {"id": "vil_chittoor", "name": "Chittoor", "state": "Andhra Pradesh", "district": "Chittoor", "latitude": 13.2172, "longitude": 79.1003, "total_area_hectares": 250.0, "cultivated_area_hectares": 220.0, "total_households": 180, "marginal_farmers_count": 90, "landless_laborers_count": 50, "large_farmers_count": 40, "current_groundwater_depth_m": 18.5},
        {"id": "vil_east_godavari", "name": "Rajahmundry", "state": "Andhra Pradesh", "district": "East Godavari", "latitude": 17.0005, "longitude": 81.8040, "total_area_hectares": 280.0, "cultivated_area_hectares": 260.0, "total_households": 200, "marginal_farmers_count": 100, "landless_laborers_count": 60, "large_farmers_count": 40, "current_groundwater_depth_m": 12.0},
        {"id": "vil_guntur", "name": "Pedakakani", "state": "Andhra Pradesh", "district": "Guntur", "latitude": 16.3067, "longitude": 80.4365, "total_area_hectares": 250.0, "cultivated_area_hectares": 220.0, "total_households": 180, "marginal_farmers_count": 90, "landless_laborers_count": 50, "large_farmers_count": 40, "current_groundwater_depth_m": 18.5},
        {"id": "vil_kadapa", "name": "Kadapa", "state": "Andhra Pradesh", "district": "Kadapa YSR", "latitude": 14.4674, "longitude": 78.8241, "total_area_hectares": 220.0, "cultivated_area_hectares": 200.0, "total_households": 150, "marginal_farmers_count": 75, "landless_laborers_count": 45, "large_farmers_count": 30, "current_groundwater_depth_m": 25.0},
        {"id": "vil_krishna", "name": "Vuyyuru", "state": "Andhra Pradesh", "district": "Krishna", "latitude": 16.5193, "longitude": 80.6305, "total_area_hectares": 180.0, "cultivated_area_hectares": 165.0, "total_households": 120, "marginal_farmers_count": 60, "landless_laborers_count": 35, "large_farmers_count": 25, "current_groundwater_depth_m": 22.0},
        {"id": "vil_kurnool", "name": "Kurnool", "state": "Andhra Pradesh", "district": "Kurnool", "latitude": 15.8281, "longitude": 78.0373, "total_area_hectares": 240.0, "cultivated_area_hectares": 210.0, "total_households": 160, "marginal_farmers_count": 80, "landless_laborers_count": 50, "large_farmers_count": 30, "current_groundwater_depth_m": 28.0},
        {"id": "vil_srikakulam", "name": "Srikakulam", "state": "Andhra Pradesh", "district": "Srikakulam", "latitude": 18.2949, "longitude": 83.8938, "total_area_hectares": 200.0, "cultivated_area_hectares": 180.0, "total_households": 140, "marginal_farmers_count": 70, "landless_laborers_count": 40, "large_farmers_count": 30, "current_groundwater_depth_m": 15.0},
        {"id": "vil_visakhapatnam", "name": "Visakhapatnam", "state": "Andhra Pradesh", "district": "Visakhapatnam", "latitude": 17.6868, "longitude": 83.2185, "total_area_hectares": 190.0, "cultivated_area_hectares": 170.0, "total_households": 130, "marginal_farmers_count": 65, "landless_laborers_count": 40, "large_farmers_count": 25, "current_groundwater_depth_m": 14.0},
        {"id": "vil_west_godavari", "name": "Eluru", "state": "Andhra Pradesh", "district": "West Godavari", "latitude": 16.7150, "longitude": 81.1094, "total_area_hectares": 270.0, "cultivated_area_hectares": 250.0, "total_households": 190, "marginal_farmers_count": 95, "landless_laborers_count": 55, "large_farmers_count": 40, "current_groundwater_depth_m": 10.0},
        # Karnataka (13)
        {"id": "vil_belgaum", "name": "Belgaum", "state": "Karnataka", "district": "Belgaum", "latitude": 15.8497, "longitude": 74.4977, "total_area_hectares": 260.0, "cultivated_area_hectares": 240.0, "total_households": 170, "marginal_farmers_count": 85, "landless_laborers_count": 50, "large_farmers_count": 35, "current_groundwater_depth_m": 16.0},
        {"id": "vil_bellary", "name": "Bellary", "state": "Karnataka", "district": "Bellary", "latitude": 15.1394, "longitude": 76.9214, "total_area_hectares": 230.0, "cultivated_area_hectares": 200.0, "total_households": 150, "marginal_farmers_count": 75, "landless_laborers_count": 45, "large_farmers_count": 30, "current_groundwater_depth_m": 24.0},
        {"id": "vil_bidar", "name": "Bidar", "state": "Karnataka", "district": "Bidar", "latitude": 17.9104, "longitude": 77.5199, "total_area_hectares": 210.0, "cultivated_area_hectares": 190.0, "total_households": 140, "marginal_farmers_count": 70, "landless_laborers_count": 40, "large_farmers_count": 30, "current_groundwater_depth_m": 20.0},
        {"id": "vil_chitradurga", "name": "Chitradurga", "state": "Karnataka", "district": "Chitradurga", "latitude": 14.2226, "longitude": 76.3980, "total_area_hectares": 220.0, "cultivated_area_hectares": 195.0, "total_households": 145, "marginal_farmers_count": 72, "landless_laborers_count": 43, "large_farmers_count": 30, "current_groundwater_depth_m": 26.0},
        {"id": "vil_dakshina_kannada", "name": "Mangalore", "state": "Karnataka", "district": "Dakshina Kannada", "latitude": 12.9141, "longitude": 74.8560, "total_area_hectares": 180.0, "cultivated_area_hectares": 160.0, "total_households": 120, "marginal_farmers_count": 60, "landless_laborers_count": 35, "large_farmers_count": 25, "current_groundwater_depth_m": 8.0},
        {"id": "vil_dharwad", "name": "Dharwad", "state": "Karnataka", "district": "Dharwad", "latitude": 15.4589, "longitude": 75.0078, "total_area_hectares": 240.0, "cultivated_area_hectares": 220.0, "total_households": 160, "marginal_farmers_count": 80, "landless_laborers_count": 48, "large_farmers_count": 32, "current_groundwater_depth_m": 18.0},
        {"id": "vil_hassan", "name": "Hassan", "state": "Karnataka", "district": "Hassan", "latitude": 13.0033, "longitude": 76.0977, "total_area_hectares": 250.0, "cultivated_area_hectares": 230.0, "total_households": 170, "marginal_farmers_count": 85, "landless_laborers_count": 50, "large_farmers_count": 35, "current_groundwater_depth_m": 14.0},
        {"id": "vil_kolar", "name": "Kolar", "state": "Karnataka", "district": "Kolar", "latitude": 13.1358, "longitude": 78.1298, "total_area_hectares": 200.0, "cultivated_area_hectares": 180.0, "total_households": 135, "marginal_farmers_count": 68, "landless_laborers_count": 40, "large_farmers_count": 27, "current_groundwater_depth_m": 22.0},
        {"id": "vil_mandya", "name": "Mandya", "state": "Karnataka", "district": "Mandya", "latitude": 12.5244, "longitude": 76.8958, "total_area_hectares": 280.0, "cultivated_area_hectares": 260.0, "total_households": 190, "marginal_farmers_count": 95, "landless_laborers_count": 55, "large_farmers_count": 40, "current_groundwater_depth_m": 12.0},
        {"id": "vil_mysore", "name": "Hunsur", "state": "Karnataka", "district": "Mysore", "latitude": 12.2958, "longitude": 76.6394, "total_area_hectares": 300.0, "cultivated_area_hectares": 280.0, "total_households": 200, "marginal_farmers_count": 100, "landless_laborers_count": 60, "large_farmers_count": 40, "current_groundwater_depth_m": 15.0},
        {"id": "vil_raichur", "name": "Raichur", "state": "Karnataka", "district": "Raichur", "latitude": 16.2120, "longitude": 77.3439, "total_area_hectares": 230.0, "cultivated_area_hectares": 205.0, "total_households": 155, "marginal_farmers_count": 78, "landless_laborers_count": 46, "large_farmers_count": 31, "current_groundwater_depth_m": 23.0},
        {"id": "vil_tumkur", "name": "Tumkur", "state": "Karnataka", "district": "Tumkur", "latitude": 13.3392, "longitude": 77.1006, "total_area_hectares": 240.0, "cultivated_area_hectares": 215.0, "total_households": 160, "marginal_farmers_count": 80, "landless_laborers_count": 48, "large_farmers_count": 32, "current_groundwater_depth_m": 19.0},
        {"id": "vil_uttara_kannada", "name": "Karwar", "state": "Karnataka", "district": "Uttara Kannada", "latitude": 14.7937, "longitude": 74.6869, "total_area_hectares": 190.0, "cultivated_area_hectares": 170.0, "total_households": 125, "marginal_farmers_count": 63, "landless_laborers_count": 37, "large_farmers_count": 25, "current_groundwater_depth_m": 10.0},
    ]
    
    # Create villages
    for village_data in villages_data:
        village = Village(**village_data)
        db.add(village)
    
    await db.commit()
    
    return {
        "status": "success",
        "message": f"Successfully seeded {len(villages_data)} villages",
        "villages_created": len(villages_data),
        "states": ["Andhra Pradesh (9 districts)", "Karnataka (13 districts)"]
    }
