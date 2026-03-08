"""Initial schema with TimescaleDB hypertables

Revision ID: 001
Revises: 
Create Date: 2024-01-15 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Enable TimescaleDB extension
    op.execute("CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;")
    
    # Create enum types
    op.execute("CREATE TYPE user_role AS ENUM ('farmer', 'panchayat_member', 'extension_officer', 'admin');")
    op.execute("CREATE TYPE scenario_status AS ENUM ('draft', 'pending_approval', 'approved', 'rejected');")
    op.execute("CREATE TYPE season AS ENUM ('kharif', 'rabi');")
    
    # Create villages table
    op.create_table(
        'villages',
        sa.Column('id', sa.String(50), primary_key=True),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('state', sa.String(100), nullable=False),
        sa.Column('district', sa.String(100), nullable=False),
        sa.Column('block', sa.String(100)),
        sa.Column('latitude', sa.Float(), nullable=False),
        sa.Column('longitude', sa.Float(), nullable=False),
        sa.Column('total_area_hectares', sa.Float(), nullable=False),
        sa.Column('cultivated_area_hectares', sa.Float(), nullable=False),
        sa.Column('soil_properties', postgresql.JSON()),
        sa.Column('total_households', sa.Integer()),
        sa.Column('marginal_farmers_count', sa.Integer()),
        sa.Column('landless_laborers_count', sa.Integer()),
        sa.Column('large_farmers_count', sa.Integer()),
        sa.Column('current_groundwater_depth_m', sa.Float()),
        sa.Column('groundwater_last_measured', sa.String(50)),
        sa.Column('language_preference', sa.String(5), nullable=False, server_default='en'),
        sa.Column('preferred_units', postgresql.JSON()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    
    # Create spatial index for villages
    op.execute("CREATE INDEX idx_villages_location ON villages USING gist (ll_to_earth(latitude, longitude));")
    
    # Create users table
    op.create_table(
        'users',
        sa.Column('id', sa.String(50), primary_key=True),
        sa.Column('cognito_sub', sa.String(100), unique=True, nullable=False),
        sa.Column('phone_number', sa.String(20), unique=True, nullable=False),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('email', sa.String(200), unique=True),
        sa.Column('role', postgresql.ENUM('farmer', 'panchayat_member', 'extension_officer', 'admin', name='user_role'), nullable=False),
        sa.Column('village_id', sa.String(50), sa.ForeignKey('villages.id', ondelete='CASCADE'), nullable=False),
        sa.Column('language_preference', sa.String(5), nullable=False, server_default='en'),
        sa.Column('data_collection_consent', sa.Boolean(), default=False),
        sa.Column('data_usage_consent', sa.Boolean(), default=False),
        sa.Column('consent_timestamp', sa.String(50)),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('idx_users_village', 'users', ['village_id'])
    op.create_index('idx_users_role', 'users', ['role'])
    
    # Create scenarios table
    op.create_table(
        'scenarios',
        sa.Column('id', sa.String(50), primary_key=True),
        sa.Column('village_id', sa.String(50), sa.ForeignKey('villages.id', ondelete='CASCADE'), nullable=False),
        sa.Column('creator_id', sa.String(50), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.String(200)),
        sa.Column('description', sa.Text()),
        sa.Column('season', postgresql.ENUM('kharif', 'rabi', name='season'), nullable=False),
        sa.Column('year', sa.Integer(), nullable=False),
        sa.Column('status', postgresql.ENUM('draft', 'pending_approval', 'approved', 'rejected', name='scenario_status'), nullable=False, server_default='draft'),
        sa.Column('total_water_consumption_ml', sa.Float()),
        sa.Column('water_budget_ml', sa.Float()),
        sa.Column('water_sustainability_score', sa.Float()),
        sa.Column('is_water_warning', sa.Boolean(), default=False),
        sa.Column('water_warning_message', sa.Text()),
        sa.Column('expected_yields', postgresql.JSON()),
        sa.Column('projected_village_income_lakhs', sa.Float(), default=0.0),
        sa.Column('end_season_groundwater_depth_m', sa.Float()),
        sa.Column('livelihood_impacts', postgresql.JSON()),
        sa.Column('community_resilience_score', sa.Float()),
        sa.Column('crop_diversity_index', sa.Float()),
        sa.Column('gini_coefficient', sa.Float()),
        sa.Column('environmental_sustainability_score', sa.Float()),
        sa.Column('confidence_scores', postgresql.JSON()),
        sa.Column('data_sources', postgresql.JSON()),
        sa.Column('model_versions', postgresql.JSON()),
        sa.Column('explanation_text', sa.Text()),
        sa.Column('top_factors', postgresql.JSON()),
        sa.Column('badges', postgresql.JSON()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('idx_scenarios_village_status', 'scenarios', ['village_id', 'status'])
    op.create_index('idx_scenarios_creator_created', 'scenarios', ['creator_id', 'created_at'])
    
    # Create crop_allocations table
    op.create_table(
        'crop_allocations',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('scenario_id', sa.String(50), sa.ForeignKey('scenarios.id', ondelete='CASCADE'), nullable=False),
        sa.Column('crop_id', sa.String(50), nullable=False),
        sa.Column('crop_name', sa.String(100), nullable=False),
        sa.Column('area_hectares', sa.Float(), nullable=False),
        sa.Column('predicted_yield_tons', sa.Float(), default=0.0),
        sa.Column('predicted_water_consumption_ml', sa.Float(), default=0.0),
        sa.Column('predicted_income_lakhs', sa.Float(), default=0.0),
        sa.Column('labor_person_days', sa.Float(), default=0.0),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('idx_crop_allocations_scenario', 'crop_allocations', ['scenario_id'])
    
    # Create approvals table
    op.create_table(
        'approvals',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('scenario_id', sa.String(50), sa.ForeignKey('scenarios.id', ondelete='CASCADE'), nullable=False),
        sa.Column('approver_id', sa.String(50), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('action', sa.String(20), nullable=False),
        sa.Column('notes', sa.Text()),
        sa.Column('rejection_reason', sa.Text()),
        sa.Column('timestamp', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('idx_approvals_scenario', 'approvals', ['scenario_id'])
    op.create_index('idx_approvals_approver', 'approvals', ['approver_id'])
    
    # Create notifications table
    op.create_table(
        'notifications',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.String(50), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('type', sa.String(50), nullable=False),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('related_entity_type', sa.String(50)),
        sa.Column('related_entity_id', sa.String(50)),
        sa.Column('is_read', sa.Boolean(), default=False, nullable=False),
        sa.Column('read_at', sa.DateTime(timezone=True)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('idx_notifications_user_created', 'notifications', ['user_id', 'created_at'])
    
    # Create weather_data table (TimescaleDB hypertable)
    op.create_table(
        'weather_data',
        sa.Column('village_id', sa.String(50), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('rainfall_mm', sa.Float()),
        sa.Column('min_temperature_c', sa.Float()),
        sa.Column('max_temperature_c', sa.Float()),
        sa.Column('avg_temperature_c', sa.Float()),
        sa.Column('humidity_pct', sa.Float()),
        sa.Column('wind_speed_kmh', sa.Float()),
        sa.Column('solar_radiation', sa.Float()),
        sa.Column('source', sa.String(50), nullable=False),
        sa.Column('station_id', sa.String(50)),
        sa.Column('distance_km', sa.Float()),
        sa.Column('quality_flag', sa.String(20), server_default='good'),
        sa.Column('raw_data', postgresql.JSON()),
        sa.PrimaryKeyConstraint('village_id', 'date'),
    )
    
    # Convert weather_data to TimescaleDB hypertable
    op.execute("SELECT create_hypertable('weather_data', 'date', if_not_exists => TRUE);")
    op.create_index('idx_weather_village_date', 'weather_data', ['village_id', 'date'])
    
    # Create price_data table (TimescaleDB hypertable)
    op.create_table(
        'price_data',
        sa.Column('village_id', sa.String(50), nullable=False),
        sa.Column('crop_id', sa.String(50), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('price_inr_per_quintal', sa.Float(), nullable=False),
        sa.Column('price_7day_avg', sa.Float()),
        sa.Column('price_30day_avg', sa.Float()),
        sa.Column('mandi_name', sa.String(200), nullable=False),
        sa.Column('mandi_id', sa.String(50)),
        sa.Column('distance_km', sa.Float()),
        sa.Column('source', sa.String(50), nullable=False),
        sa.Column('quality_flag', sa.String(20), server_default='good'),
        sa.Column('raw_data', postgresql.JSON()),
        sa.PrimaryKeyConstraint('village_id', 'crop_id', 'date'),
    )
    
    # Convert price_data to TimescaleDB hypertable
    op.execute("SELECT create_hypertable('price_data', 'date', if_not_exists => TRUE);")
    op.create_index('idx_price_village_crop_date', 'price_data', ['village_id', 'crop_id', 'date'])
    op.create_index('idx_price_crop_date', 'price_data', ['crop_id', 'date'])
    
    # Create groundwater_data table (TimescaleDB hypertable)
    op.create_table(
        'groundwater_data',
        sa.Column('village_id', sa.String(50), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('depth_meters', sa.Float(), nullable=False),
        sa.Column('water_table_elevation_m', sa.Float()),
        sa.Column('measurement_method', sa.String(50), nullable=False),
        sa.Column('well_id', sa.String(50)),
        sa.Column('well_type', sa.String(50)),
        sa.Column('source', sa.String(50), nullable=False),
        sa.Column('measured_by', sa.String(200)),
        sa.Column('quality_flag', sa.String(20), server_default='good'),
        sa.Column('notes', sa.String(500)),
        sa.Column('raw_data', postgresql.JSON()),
        sa.PrimaryKeyConstraint('village_id', 'date'),
    )
    
    # Convert groundwater_data to TimescaleDB hypertable
    op.execute("SELECT create_hypertable('groundwater_data', 'date', if_not_exists => TRUE);")
    op.create_index('idx_groundwater_village_date', 'groundwater_data', ['village_id', 'date'])


def downgrade() -> None:
    # Drop tables in reverse order
    op.drop_table('groundwater_data')
    op.drop_table('price_data')
    op.drop_table('weather_data')
    op.drop_table('notifications')
    op.drop_table('approvals')
    op.drop_table('crop_allocations')
    op.drop_table('scenarios')
    op.drop_table('users')
    op.drop_table('villages')
    
    # Drop enum types
    op.execute("DROP TYPE IF EXISTS season;")
    op.execute("DROP TYPE IF EXISTS scenario_status;")
    op.execute("DROP TYPE IF EXISTS user_role;")
    
    # Drop TimescaleDB extension (optional, may affect other databases)
    # op.execute("DROP EXTENSION IF EXISTS timescaledb CASCADE;")
