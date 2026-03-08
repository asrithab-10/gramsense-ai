"""
Test script to fetch actual price data
"""
import httpx
import asyncio
import json
from datetime import datetime, timedelta

API_KEY = "579b464db66ec23bdd000001afd069eccc7b42f458f8705724d41cf0"
ENDPOINT = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"

async def fetch_price_data():
    """Fetch actual price data"""
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        
        # Get recent data for Andhra Pradesh
        print("Fetching price data for Andhra Pradesh - Rice...")
        
        params = {
            'api-key': API_KEY,
            'format': 'json',
            'filters[state]': 'Andhra Pradesh',
            'filters[commodity]': 'Rice',
            'limit': 10
        }
        
        response = await client.get(ENDPOINT, params=params)
        
        if response.status_code == 200:
            data = response.json()
            print(f"\nAPI Response Structure:")
            print(json.dumps(data, indent=2))
            
            if 'records' in data:
                print(f"\n\nFound {len(data['records'])} records")
                print("\nSample records:")
                for i, record in enumerate(data['records'][:3], 1):
                    print(f"\n{i}. {record}")
        else:
            print(f"Error: {response.status_code}")
            print(response.text)

if __name__ == '__main__':
    asyncio.run(fetch_price_data())
