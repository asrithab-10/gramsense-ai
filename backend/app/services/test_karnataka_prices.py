"""
Test script to check Karnataka price data availability
"""
import httpx
import asyncio
import json

API_KEY = "579b464db66ec23bdd000001afd069eccc7b42f458f8705724d41cf0"
ENDPOINT = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"

async def test_karnataka_data():
    """Test Karnataka price data"""
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        
        # Test 1: Check if Karnataka data exists
        print("="*80)
        print("TEST 1: Checking Karnataka data availability")
        print("="*80)
        
        params = {
            'api-key': API_KEY,
            'format': 'json',
            'filters[state]': 'Karnataka',
            'limit': 10
        }
        
        response = await client.get(ENDPOINT, params=params)
        data = response.json()
        
        if 'records' in data and len(data['records']) > 0:
            print(f"\n✅ Found {data['total']} total records for Karnataka")
            print(f"   Showing first {len(data['records'])} records:")
            for i, record in enumerate(data['records'][:5], 1):
                print(f"\n{i}. Commodity: {record['commodity']}")
                print(f"   District: {record['district']}")
                print(f"   Market: {record['market']}")
                print(f"   Price: ₹{record['modal_price']}/quintal")
                print(f"   Date: {record['arrival_date']}")
        else:
            print("\n❌ No records found for Karnataka")
        
        # Test 2: Check specific crops in Karnataka
        print("\n" + "="*80)
        print("TEST 2: Checking specific crops in Karnataka")
        print("="*80)
        
        crops = ['Rice', 'Wheat', 'Maize', 'Cotton', 'Groundnut', 'Jowar(Sorghum)']
        
        for crop in crops:
            params = {
                'api-key': API_KEY,
                'format': 'json',
                'filters[state]': 'Karnataka',
                'filters[commodity]': crop,
                'limit': 5
            }
            
            response = await client.get(ENDPOINT, params=params)
            data = response.json()
            
            if 'records' in data and len(data['records']) > 0:
                avg_price = sum(r['modal_price'] for r in data['records']) / len(data['records'])
                print(f"\n✅ {crop}: {len(data['records'])} markets, Avg: ₹{avg_price:.2f}/quintal")
                print(f"   Sample: {data['records'][0]['district']} - {data['records'][0]['market']}")
            else:
                print(f"\n❌ {crop}: No data found")
        
        # Test 3: List all available states
        print("\n" + "="*80)
        print("TEST 3: Checking all available states")
        print("="*80)
        
        params = {
            'api-key': API_KEY,
            'format': 'json',
            'limit': 1000
        }
        
        response = await client.get(ENDPOINT, params=params)
        data = response.json()
        
        if 'records' in data:
            states = set(r['state'] for r in data['records'])
            print(f"\nAvailable states ({len(states)}):")
            for state in sorted(states):
                print(f"  - {state}")

if __name__ == '__main__':
    asyncio.run(test_karnataka_data())
