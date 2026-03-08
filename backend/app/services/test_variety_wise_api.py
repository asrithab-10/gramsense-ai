"""
Test the variety-wise daily market prices API
"""
import httpx
import asyncio
import json

API_KEY = "579b464db66ec23bdd000001afd069eccc7b42f458f8705724d41cf0"

# New API endpoint from the link
ENDPOINT = "https://api.data.gov.in/resource/35985678-0d79-46b4-9ed6-6f13308a1d24"

async def test_variety_api():
    """Test variety-wise API"""
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        
        print("="*80)
        print("Testing Variety-Wise Daily Market Prices API")
        print("="*80)
        
        # Test 1: Get API metadata
        print("\nTest 1: Getting API metadata...")
        params = {
            'api-key': API_KEY,
            'format': 'json',
            'limit': 5
        }
        
        response = await client.get(ENDPOINT, params=params)
        
        if response.status_code == 200:
            data = response.json()
            print(f"\n✅ API is accessible")
            print(f"Total records: {data.get('total', 'unknown')}")
            
            if 'field' in data:
                print("\nAvailable fields:")
                for field in data['field']:
                    print(f"  - {field['name']} ({field['id']})")
            
            if 'records' in data and len(data['records']) > 0:
                print(f"\nSample records ({len(data['records'])}):")
                for i, record in enumerate(data['records'][:3], 1):
                    print(f"\n{i}. {json.dumps(record, indent=2)}")
        else:
            print(f"❌ Error: {response.status_code}")
            print(response.text)
        
        # Test 2: Check Karnataka data
        print("\n" + "="*80)
        print("Test 2: Checking Karnataka data")
        print("="*80)
        
        params = {
            'api-key': API_KEY,
            'format': 'json',
            'filters[state]': 'Karnataka',
            'limit': 10
        }
        
        response = await client.get(ENDPOINT, params=params)
        
        if response.status_code == 200:
            data = response.json()
            if 'records' in data and len(data['records']) > 0:
                print(f"\n✅ Found {data.get('total', len(data['records']))} Karnataka records")
                print("\nSample Karnataka data:")
                for i, record in enumerate(data['records'][:5], 1):
                    print(f"\n{i}. {record}")
            else:
                print("\n❌ No Karnataka records found")
        
        # Test 3: Check specific crop in Karnataka
        print("\n" + "="*80)
        print("Test 3: Checking Rice in Karnataka")
        print("="*80)
        
        params = {
            'api-key': API_KEY,
            'format': 'json',
            'filters[state]': 'Karnataka',
            'filters[commodity]': 'Rice',
            'limit': 10
        }
        
        response = await client.get(ENDPOINT, params=params)
        
        if response.status_code == 200:
            data = response.json()
            if 'records' in data and len(data['records']) > 0:
                print(f"\n✅ Found {len(data['records'])} Rice records in Karnataka")
                for record in data['records'][:3]:
                    print(f"\n  District: {record.get('district', 'N/A')}")
                    print(f"  Market: {record.get('market', 'N/A')}")
                    print(f"  Variety: {record.get('variety', 'N/A')}")
                    print(f"  Price: ₹{record.get('modal_price', 'N/A')}/quintal")
                    print(f"  Date: {record.get('arrival_date', 'N/A')}")
            else:
                print("\n❌ No Rice records found in Karnataka")

if __name__ == '__main__':
    asyncio.run(test_variety_api())
