"""
Test script to discover the price API structure
"""
import httpx
import asyncio
import json

API_KEY = "579b464db66ec23bdd000001afd069eccc7b42f458f8705724d41cf0"

# Common API endpoint patterns to try
POSSIBLE_ENDPOINTS = [
    "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070",
    "https://api.data.gov.in/catalog/9ef84268-d588-465a-a308-a864a43d0070",
    "https://api.data.gov.in/v1/resource/9ef84268-d588-465a-a308-a864a43d0070",
]

async def test_api():
    """Test different API endpoints and formats"""
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        
        for endpoint in POSSIBLE_ENDPOINTS:
            print(f"\n{'='*80}")
            print(f"Testing: {endpoint}")
            print('='*80)
            
            # Try with API key as query parameter
            try:
                print("\n1. Testing with api-key as query parameter...")
                response = await client.get(
                    endpoint,
                    params={'api-key': API_KEY, 'format': 'json', 'limit': 5}
                )
                print(f"Status: {response.status_code}")
                if response.status_code == 200:
                    data = response.json()
                    print(f"Success! Response structure:")
                    print(json.dumps(data, indent=2)[:1000])  # First 1000 chars
                    return endpoint, 'query_param', data
            except Exception as e:
                print(f"Error: {e}")
            
            # Try with API key in header
            try:
                print("\n2. Testing with api-key in header...")
                response = await client.get(
                    endpoint,
                    headers={'api-key': API_KEY},
                    params={'format': 'json', 'limit': 5}
                )
                print(f"Status: {response.status_code}")
                if response.status_code == 200:
                    data = response.json()
                    print(f"Success! Response structure:")
                    print(json.dumps(data, indent=2)[:1000])
                    return endpoint, 'header', data
            except Exception as e:
                print(f"Error: {e}")
            
            # Try with Bearer token
            try:
                print("\n3. Testing with Bearer token...")
                response = await client.get(
                    endpoint,
                    headers={'Authorization': f'Bearer {API_KEY}'},
                    params={'format': 'json', 'limit': 5}
                )
                print(f"Status: {response.status_code}")
                if response.status_code == 200:
                    data = response.json()
                    print(f"Success! Response structure:")
                    print(json.dumps(data, indent=2)[:1000])
                    return endpoint, 'bearer', data
            except Exception as e:
                print(f"Error: {e}")
        
        print("\n" + "="*80)
        print("Could not find working endpoint. Please provide:")
        print("1. The correct API endpoint URL")
        print("2. The authentication method")
        print("3. Example request/response")
        print("="*80)
        return None, None, None

if __name__ == '__main__':
    result = asyncio.run(test_api())
    
    if result[0]:
        print(f"\n\n{'='*80}")
        print("SUCCESS! Found working configuration:")
        print(f"Endpoint: {result[0]}")
        print(f"Auth method: {result[1]}")
        print("="*80)
