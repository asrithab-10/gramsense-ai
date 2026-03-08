"""Database utility functions."""

from typing import Optional, Dict, Any
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, date


async def check_timescaledb_extension(db: AsyncSession) -> bool:
    """
    Check if TimescaleDB extension is installed.
    
    Args:
        db: Database session
        
    Returns:
        True if TimescaleDB is installed, False otherwise
    """
    result = await db.execute(
        text("SELECT COUNT(*) FROM pg_extension WHERE extname = 'timescaledb'")
    )
    count = result.scalar()
    return count > 0


async def get_hypertable_info(db: AsyncSession, table_name: str) -> Optional[Dict[str, Any]]:
    """
    Get information about a TimescaleDB hypertable.
    
    Args:
        db: Database session
        table_name: Name of the hypertable
        
    Returns:
        Dictionary with hypertable information or None if not a hypertable
    """
    result = await db.execute(
        text("""
            SELECT 
                hypertable_schema,
                hypertable_name,
                num_dimensions,
                num_chunks,
                compression_enabled
            FROM timescaledb_information.hypertables
            WHERE hypertable_name = :table_name
        """),
        {"table_name": table_name}
    )
    row = result.fetchone()
    if row:
        return {
            "schema": row[0],
            "name": row[1],
            "dimensions": row[2],
            "chunks": row[3],
            "compression_enabled": row[4]
        }
    return None


async def get_database_size(db: AsyncSession) -> Dict[str, Any]:
    """
    Get database size information.
    
    Args:
        db: Database session
        
    Returns:
        Dictionary with database size information
    """
    result = await db.execute(
        text("""
            SELECT 
                pg_database_size(current_database()) as total_size,
                pg_size_pretty(pg_database_size(current_database())) as total_size_pretty
        """)
    )
    row = result.fetchone()
    return {
        "total_size_bytes": row[0],
        "total_size_pretty": row[1]
    }


async def get_table_sizes(db: AsyncSession) -> list[Dict[str, Any]]:
    """
    Get size information for all tables.
    
    Args:
        db: Database session
        
    Returns:
        List of dictionaries with table size information
    """
    result = await db.execute(
        text("""
            SELECT 
                schemaname,
                tablename,
                pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size
            FROM pg_tables
            WHERE schemaname NOT IN ('pg_catalog', 'information_schema', 'timescaledb_information')
            ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC
        """)
    )
    return [
        {
            "schema": row[0],
            "table": row[1],
            "size": row[2]
        }
        for row in result.fetchall()
    ]


async def vacuum_analyze_table(db: AsyncSession, table_name: str) -> None:
    """
    Run VACUUM ANALYZE on a specific table.
    
    Args:
        db: Database session
        table_name: Name of the table to vacuum
    """
    await db.execute(text(f"VACUUM ANALYZE {table_name}"))
    await db.commit()


async def get_connection_count(db: AsyncSession) -> Dict[str, Any]:
    """
    Get current database connection count.
    
    Args:
        db: Database session
        
    Returns:
        Dictionary with connection count information
    """
    result = await db.execute(
        text("""
            SELECT 
                COUNT(*) as total_connections,
                COUNT(*) FILTER (WHERE state = 'active') as active_connections,
                COUNT(*) FILTER (WHERE state = 'idle') as idle_connections
            FROM pg_stat_activity
            WHERE datname = current_database()
        """)
    )
    row = result.fetchone()
    return {
        "total": row[0],
        "active": row[1],
        "idle": row[2]
    }


def format_date_for_db(date_obj: date) -> str:
    """
    Format a date object for database insertion.
    
    Args:
        date_obj: Python date object
        
    Returns:
        ISO format date string
    """
    return date_obj.isoformat()


def format_datetime_for_db(datetime_obj: datetime) -> str:
    """
    Format a datetime object for database insertion.
    
    Args:
        datetime_obj: Python datetime object
        
    Returns:
        ISO format datetime string with timezone
    """
    return datetime_obj.isoformat()
