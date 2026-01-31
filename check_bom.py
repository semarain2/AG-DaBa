import json
d = json.load(open('production_dashboard/product_bom.json','r',encoding='utf-8'))
p = d['complete'][0]
print(f"Продукт: {p['product_name']}")
print(f"Цепочка: {len(p['chain'])} шагов")
print(f"Сырьё: {p['raw_materials']}")
print(f"Незавершённые: {p['incomplete_materials']}")
if p['chain']:
    print(f"\nПервый шаг: {p['chain'][0]}")
