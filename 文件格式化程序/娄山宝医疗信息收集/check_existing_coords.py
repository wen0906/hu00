import pandas as pd
import re

# 读取Excel文件，将第2行作为列名
df = pd.read_excel('桐梓县卫生院与卫生室简介清单2.6收到(1).xls', header=1)

# 重新命名列名，使其更清晰
column_names = ['序号', '卫生室名称', '详细地址', '经纬度', '卫生室简介', '营业时间', '值班联系电话', 
                '负责人及联系电话', '医资力量', '医保资质', '门头图片', '空列1', '空列2', '空列3']
df.columns = column_names

# 清理数据
df = df.dropna(subset=['序号'])
df = df[df['序号'].notna()]
df = df.reset_index(drop=True)

# 跳过标题行
df = df.iloc[1:].reset_index(drop=True)

# 提取经纬度的函数
def extract_lat_lng(coord_text):
    if pd.isna(coord_text) or coord_text == '经纬度' or coord_text == '':
        return None, None
    
    coord_str = str(coord_text).strip().replace('，', ',').replace('：', ':')
    
    # 匹配经度和纬度的多种格式
    lng_pattern = r'经度[:：\s]*([0-9.]+)'
    lat_pattern = r'纬度[:：\s]*([0-9.]+)'
    
    lng_match = re.search(lng_pattern, coord_str)
    lat_match = re.search(lat_pattern, coord_str)
    
    # 处理可能的格式问题
    def safe_float(value):
        if value:
            value = value.rstrip('.')
            try:
                return float(value)
            except ValueError:
                return None
        return None
    
    lng = safe_float(lng_match.group(1) if lng_match else None)
    lat = safe_float(lat_match.group(1) if lat_match else None)
    
    return lat, lng

# 检查经纬度列
print('检查经纬度列内容:')
valid_coords = 0
total = len(df)

for idx, row in df.iterrows():
    lat, lng = extract_lat_lng(row['经纬度'])
    if lat and lng:
        valid_coords += 1
        if idx < 10:  # 显示前10个有效的经纬度
            print(f'{idx+1}. {row["卫生室名称"]}: 纬度={lat}, 经度={lng}')

print(f'\n经纬度统计:')
print(f'总记录数: {total}')
print(f'有效经纬度数: {valid_coords}')
print(f'有效率: {valid_coords/total*100:.2f}%')

# 保存包含经纬度的结果
results = []
for idx, row in df.iterrows():
    lat, lng = extract_lat_lng(row['经纬度'])
    results.append({
        'name': row['卫生室名称'] if pd.notna(row['卫生室名称']) else '',
        'address': row['详细地址'] if pd.notna(row['详细地址']) else '',
        'latitude': lat,
        'longitude': lng,
        'confidence': 90 if lat and lng else 0  # 假设现有经纬度的可信度为90
    })

# 保存结果
import json
with open('existing_coords.json', 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print('\n结果已保存到 existing_coords.json 文件')
