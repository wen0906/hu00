import pandas as pd
import re
import json
from collections import defaultdict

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
        return None, None, False
    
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
    
    # 验证经纬度范围
    is_valid = False
    if lat is not None and lng is not None:
        if -90 <= lat <= 90 and -180 <= lng <= 180:
            is_valid = True
    
    return lat, lng, is_valid

# 分析经纬度数据
print('=== 经纬度可信度验证 ===')

# 统计信息
total_records = len(df)
valid_coords = 0
invalid_coords = 0
missing_coords = 0

# 经纬度范围统计
lat_range = []
lng_range = []

# 精度统计
lat_precision = defaultdict(int)
lng_precision = defaultdict(int)

# 地址匹配验证
address_match_issues = []

for idx, row in df.iterrows():
    lat, lng, is_valid = extract_lat_lng(row['经纬度'])
    
    if lat is None or lng is None:
        missing_coords += 1
    elif not is_valid:
        invalid_coords += 1
        address_match_issues.append({
            'name': row['卫生室名称'] if pd.notna(row['卫生室名称']) else '',
            'address': row['详细地址'] if pd.notna(row['详细地址']) else '',
            'latitude': lat,
            'longitude': lng,
            'issue': '经纬度超出合理范围'
        })
    else:
        valid_coords += 1
        lat_range.append(lat)
        lng_range.append(lng)
        
        # 计算精度（小数位数）
        lat_str = str(lat)
        if '.' in lat_str:
            lat_precision[len(lat_str.split('.')[1])] += 1
        else:
            lat_precision[0] += 1
        
        lng_str = str(lng)
        if '.' in lng_str:
            lng_precision[len(lng_str.split('.')[1])] += 1
        else:
            lng_precision[0] += 1
        
        # 简单的地址匹配验证（检查地址中是否包含乡镇名称）
        address = row['详细地址'] if pd.notna(row['详细地址']) else ''
        name = row['卫生室名称'] if pd.notna(row['卫生室名称']) else ''
        # 确保address和name是字符串
        address_str = str(address) if address is not None else ''
        name_str = str(name) if name is not None else ''
        if address_str and name_str:
            # 提取乡镇名称
            town_pattern = r'([\u4e00-\u9fa5]+镇|乡|街道)'
            town_in_name = re.search(town_pattern, name_str)
            town_in_address = re.search(town_pattern, address_str)
            
            if town_in_name and town_in_address:
                if town_in_name.group(1) != town_in_address.group(1):
                    address_match_issues.append({
                        'name': name_str,
                        'address': address_str,
                        'latitude': lat,
                        'longitude': lng,
                        'issue': '地址与名称中的乡镇不匹配'
                    })

# 计算统计结果
print(f'总记录数: {total_records}')
print(f'有效经纬度: {valid_coords} ({valid_coords/total_records*100:.2f}%)')
print(f'无效经纬度: {invalid_coords} ({invalid_coords/total_records*100:.2f}%)')
print(f'缺失经纬度: {missing_coords} ({missing_coords/total_records*100:.2f}%)')

# 经纬度范围
if lat_range:
    print(f'\n经纬度范围:')
    print(f'纬度: {min(lat_range):.6f} - {max(lat_range):.6f}')
    print(f'经度: {min(lng_range):.6f} - {max(lng_range):.6f}')

# 精度分析
print('\n精度分析:')
print('纬度精度（小数位数）:')
for precision, count in sorted(lat_precision.items()):
    print(f'  {precision}位小数: {count}个 ({count/valid_coords*100:.2f}%)')

print('经度精度（小数位数）:')
for precision, count in sorted(lng_precision.items()):
    print(f'  {precision}位小数: {count}个 ({count/valid_coords*100:.2f}%)')

# 地址匹配问题
if address_match_issues:
    print(f'\n地址匹配问题 ({len(address_match_issues)}个):')
    for issue in address_match_issues[:5]:  # 显示前5个问题
        print(f'  {issue["name"]}: {issue["issue"]}')
    if len(address_match_issues) > 5:
        print(f'  ... 还有 {len(address_match_issues)-5} 个问题')
else:
    print('\n地址匹配验证: 未发现问题')

# 计算可信度评分
def calculate_confidence(lat, lng, address, name):
    confidence = 0
    
    # 经纬度有效性
    if lat is not None and lng is not None:
        if -90 <= lat <= 90 and -180 <= lng <= 180:
            confidence += 40
    
    # 精度评分
    if lat is not None and lng is not None:
        lat_str = str(lat)
        lng_str = str(lng)
        lat_decimals = len(lat_str.split('.')[1]) if '.' in lat_str else 0
        lng_decimals = len(lng_str.split('.')[1]) if '.' in lng_str else 0
        
        if lat_decimals >= 5 and lng_decimals >= 5:
            confidence += 30
        elif lat_decimals >= 3 and lng_decimals >= 3:
            confidence += 20
        else:
            confidence += 10
    else:
        confidence += 0
    
    # 地址匹配评分
    # 确保address和name是字符串
    address_str = str(address) if address is not None else ''
    name_str = str(name) if name is not None else ''
    
    if address_str and name_str:
        town_pattern = r'([\u4e00-\u9fa5]+镇|乡|街道)'
        town_in_name = re.search(town_pattern, name_str)
        town_in_address = re.search(town_pattern, address_str)
        
        if town_in_name and town_in_address:
            if town_in_name.group(1) == town_in_address.group(1):
                confidence += 20
            else:
                confidence += 5
        else:
            confidence += 10
    else:
        confidence += 5
    
    return min(confidence, 100)

# 重新计算可信度
results = []
for idx, row in df.iterrows():
    lat, lng, is_valid = extract_lat_lng(row['经纬度'])
    confidence = calculate_confidence(lat, lng, row['详细地址'], row['卫生室名称'])
    results.append({
        'name': row['卫生室名称'] if pd.notna(row['卫生室名称']) else '',
        'address': row['详细地址'] if pd.notna(row['详细地址']) else '',
        'latitude': lat,
        'longitude': lng,
        'confidence': confidence
    })

# 保存结果
with open('coords_confidence.json', 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

# 统计可信度分布
confidence_dist = defaultdict(int)
for result in results:
    confidence = result['confidence']
    if confidence >= 90:
        confidence_dist['90-100'] += 1
    elif confidence >= 80:
        confidence_dist['80-89'] += 1
    elif confidence >= 70:
        confidence_dist['70-79'] += 1
    elif confidence >= 60:
        confidence_dist['60-69'] += 1
    else:
        confidence_dist['<60'] += 1

print('\n可信度分布:')
for range_, count in sorted(confidence_dist.items()):
    print(f'  {range_}: {count}个 ({count/total_records*100:.2f}%)')

print('\n结果已保存到 coords_confidence.json 文件')
