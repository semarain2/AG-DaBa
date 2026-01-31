"""Check production plan data"""
import json

data = json.load(open('dashboard/data/production_plan.json', encoding='utf-8'))

print("Summary:")
print(f"  Items: {data['summary']['totals']['items_analyzed']}")
print(f"  Need production: {data['summary']['totals']['items_need_production']}")
print(f"  Total to produce: {data['summary']['totals']['total_to_produce']}")

print("\nTop 10 items needing production:")
for i in data['items'][:10]:
    if i['to_produce'] > 0:
        print(f"  {i['name'][:45]:45} | Free: {i['stock_free']:4.0f} | Daily: {i['daily_sales']:4.1f} | Need: {i['to_produce']:4.0f}")
