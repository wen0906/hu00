import requests
import json
import time

# 百度地图API密钥（测试用）
API_KEY = 'your_api_key_here'

# 读取地址文件
with open('addresses.txt', 'r', encoding='utf-8') as f:
    lines = f.readlines()

addresses = []
for line in lines:
    if line.strip():
        parts = line.strip().split(',', 1)
        if len(parts) == 2:
            addresses.append({
                'name': parts[0],
                'address': parts[1]
            })

print(f'共处理 {len(addresses)} 个地址')

# 地理编码函数
def geocode(address):
    url = f'https://api.map.baidu.com/geocoding/v3/?address={address}&output=json&ak={API_KEY}'
    try:
        response = requests.get(url, timeout=10)
        result = response.json()
        if result.get('status') == 0:
            location = result['result']['location']
            lat = location['lat']
            lng = location['lng']
            # 计算可信度（基于百度地图的置信度）
            confidence = result['result'].get('confidence', 0)
            return lat, lng, confidence
        else:
            return None, None, 0
    except Exception as e:
        print(f'地理编码失败: {e}')
        return None, None, 0

# 处理地址并保存结果
results = []
for i, addr in enumerate(addresses):
    print(f'处理第 {i+1} 个地址: {addr["name"]}')
    lat, lng, confidence = geocode(addr['address'])
    results.append({
        'name': addr['name'],
        'address': addr['address'],
        'latitude': lat,
        'longitude': lng,
        'confidence': confidence
    })
    # 避免请求过于频繁
    time.sleep(0.1)

# 保存结果到JSON文件
with open('geocoding_results.json', 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

# 保存结果到CSV文件
with open('geocoding_results.csv', 'w', encoding='utf-8') as f:
    f.write('名称,原始地址,纬度,经度,可信度\n')
    for result in results:
        f.write(f'{result["name"]},{result["address"]},{result["latitude"]},{result["longitude"]},{result["confidence"]}\n')

print('\n地理编码完成，结果已保存到 geocoding_results.json 和 geocoding_results.csv 文件')
