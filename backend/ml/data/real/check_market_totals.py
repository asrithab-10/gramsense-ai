"""
Check if TOTAL MARKETS is the sum of PRINCIPLE + SUB markets
"""
import pandas as pd

df = pd.read_csv('backend/ml/data/processed/market_filtered.csv')

print('Sample market data:')
print(df[['Dist Name', 'Year', 'PRINCIPLE MARKETS NUMBER (Number)', 
          'SUB MARKETS NUMBER (Number)', 'TOTAL MARKETS NUMBER (Number)']].head(10))

print('\nVerifying if TOTAL = PRINCIPLE + SUB:')
df['calculated_total'] = (df['PRINCIPLE MARKETS NUMBER (Number)'] + 
                          df['SUB MARKETS NUMBER (Number)'])
df['matches'] = df['calculated_total'] == df['TOTAL MARKETS NUMBER (Number)']

matches = df['matches'].sum()
total = len(df)
pct = df['matches'].mean() * 100

print(f'Matches: {matches} / {total} ({pct:.1f}%)')

print('\nSample where they match:')
print(df[df['matches']][['Dist Name', 'Year', 'PRINCIPLE MARKETS NUMBER (Number)', 
                          'SUB MARKETS NUMBER (Number)', 'TOTAL MARKETS NUMBER (Number)', 
                          'calculated_total']].head(5))

if not df['matches'].all():
    print('\nSample where they DO NOT match:')
    print(df[~df['matches']][['Dist Name', 'Year', 'PRINCIPLE MARKETS NUMBER (Number)', 
                               'SUB MARKETS NUMBER (Number)', 'TOTAL MARKETS NUMBER (Number)', 
                               'calculated_total']].head(5))
