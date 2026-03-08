"""
Final comprehensive test of price service with both states
"""
import asyncio
from price_service import PriceService

API_KEY = "579b464db66ec23bdd000001afd069eccc7b42f458f8705724d41cf0"

async def main():
    service = PriceService(api_key=API_KEY)
    
    try:
        print("="*80)
        print("COMPREHENSIVE PRICE SERVICE TEST")
        print("="*80)
        
        # Test Andhra Pradesh
        print("\n" + "="*80)
        print("ANDHRA PRADESH PRICES")
        print("="*80)
        
        ap_crops = ['RICE', 'WHEAT', 'MAIZE', 'COTTON', 'GROUNDNUT']
        for crop in ap_crops:
            try:
                price = await service.get_current_price(crop, 'Andhra Pradesh')
                print(f"\n{crop}:")
                print(f"  Price: ₹{price.price_inr_per_quintal:.2f}/quintal")
                print(f"  Range: ₹{price.min_price:.2f} - ₹{price.max_price:.2f}")
                print(f"  Date: {price.date}")
                print(f"  Market: {price.market}")
                print(f"  Source: {price.source}")
            except Exception as e:
                print(f"\n{crop}: ❌ {e}")
        
        # Test Karnataka
        print("\n" + "="*80)
        print("KARNATAKA PRICES")
        print("="*80)
        
        ka_crops = ['RICE', 'WHEAT', 'MAIZE', 'COTTON', 'GROUNDNUT', 'SORGHUM']
        for crop in ka_crops:
            try:
                price = await service.get_current_price(crop, 'Karnataka')
                print(f"\n{crop}:")
                print(f"  Price: ₹{price.price_inr_per_quintal:.2f}/quintal")
                print(f"  Range: ₹{price.min_price:.2f} - ₹{price.max_price:.2f}")
                print(f"  Date: {price.date}")
                print(f"  Market: {price.market}")
                print(f"  Source: {price.source}")
            except Exception as e:
                print(f"\n{crop}: ❌ {e}")
        
        print("\n" + "="*80)
        print("TEST COMPLETE!")
        print("="*80)
        
    finally:
        await service.close()

if __name__ == '__main__':
    asyncio.run(main())
