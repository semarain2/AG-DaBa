"""Check December data in lost profit analysis"""
import json

data = json.load(open('dashboard/data/lost_profit_analysis.json', encoding='utf-8'))

# Check December daily data
dec_days = [d for d in data['daily'] if d['date'].startswith('2025-12')]
print(f"December 2025 days with lost profit: {len(dec_days)}")

if dec_days:
    print("\nFirst 5 December days:")
    for d in dec_days[:5]:
        details = d.get('details', [])
        print(f"  {d['date']}: {d['total_lost_profit']:.0f} lost, {len(details)} details")
        if details:
            for det in details[:3]:
                print(f"    - {det.get('model', 'N/A')}: {det.get('lost_profit', 0):.0f}")

# Check January
jan_days = [d for d in data['daily'] if d['date'].startswith('2026-01')]
print(f"\nJanuary 2026 days with lost profit: {len(jan_days)}")

if jan_days:
    print("\nFirst 5 January days:")
    for d in jan_days[:5]:
        details = d.get('details', [])
        print(f"  {d['date']}: {d['total_lost_profit']:.0f} lost, {len(details)} details")
