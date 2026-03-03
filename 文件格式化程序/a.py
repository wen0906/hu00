import pandas as pd
import numpy as np
import re

# 读取Excel文件
file_path = r'C:\Users\Administrator\Desktop\测试脚本\桐梓县卫生院与卫生室简介清单2.6收到(1).xls'
df = pd.read_excel(file_path)

# 重新读取数据，从第2行开始作为列名（跳过说明行）
df_clean = pd.read_excel(file_path, header=1)

# 重新命名列名，使其更清晰
column_names = ['序号', '卫生室名称', '详细地址', '经纬度', '卫生室简介', '营业时间', '值班联系电话', 
                '负责人及联系电话', '医资力量', '医保资质', '门头图片', '空列1', '空列2', '空列3']
df_clean.columns = column_names

# 删除完全空的行和序号为空的行
df_clean = df_clean.dropna(subset=['序号'])
df_clean = df_clean[df_clean['序号'].notna()]

# 重置索引
df_clean = df_clean.reset_index(drop=True)

def extract_lat_lng(coord_text):
    """
    从经纬度文本中提取纬度和经度
    """
    if pd.isna(coord_text) or coord_text == '经纬度' or coord_text == '':
        return None, None
    
    coord_str = str(coord_text).strip().replace('，', ',').replace('：', ':')
    
    # 匹配经度和纬度的多种格式
    lng_pattern = r'经度[:：\s]*([0-9.]+)'
    lat_pattern = r'纬度[:：\s]*([0-9.]+)'
    
    lng_match = re.search(lng_pattern, coord_str)
    lat_match = re.search(lat_pattern, coord_str)
    
    # 处理可能的格式问题，如末尾有多余的点号
    def safe_float(value):
        if value:
            # 移除末尾可能的点号
            value = value.rstrip('.')
            try:
                return float(value)
            except ValueError:
                return None
        return None
    
    lng = safe_float(lng_match.group(1) if lng_match else None)
    lat = safe_float(lat_match.group(1) if lat_match else None)
    
    return lat, lng

def format_phone(phone):
    """
    格式化电话号码
    """
    if pd.isna(phone) or phone == '' or str(phone).strip() == '':
        return ""
    
    phone_str = str(phone).strip()
    # 移除非数字字符
    phone_str = re.sub(r'[^\d]', '', phone_str)
    
    # 如果电话号码长度为11位（手机号），保持原样
    if len(phone_str) == 11:
        return phone_str
    # 如果是空字符串或其他格式，返回空
    return phone_str if phone_str else ""

def format_detail(intro, medical_staff, business_hours, medical_insurance):
    """
    格式化详细介绍信息
    """
    details = []
    
    # 添加简介
    if pd.notna(intro) and intro != '' and str(intro).strip() != '':
        details.append(str(intro).strip().rstrip('\n').rstrip('。') + '。')
    
    # 添加医资力量
    if pd.notna(medical_staff) and medical_staff != '' and str(medical_staff).strip() != '':
        details.append(f"医资力量：{str(medical_staff).strip()}。")
    
    # 添加营业时间
    if pd.notna(business_hours) and business_hours != '' and str(business_hours).strip() != '':
        details.append(f"营业时间：{str(business_hours).strip()}。")
    
    # 添加医保资质
    if pd.notna(medical_insurance) and medical_insurance != '' and str(medical_insurance).strip() != '':
        details.append(f"医保资质：{str(medical_insurance).strip()}。")
    
    return ''.join(details) if details else ""

# 重新提取特色科室，确保格式正确
def get_features(row):
    """
    获取特色科室列表
    """
    if pd.isna(row['卫生室名称']):
        return '["卫生室"]'
    
    name = str(row['卫生室名称']).lower()
    
    if "中心卫生室" in name:
        return '["基本医疗", "公共卫生", "计划生育技术服务"]'
    elif "卫生室" in name:
        return '["基本医疗", "公共卫生", "计划生育技术服务"]'
    else:
        return '["卫生室"]'

# 处理数据，跳过第一行标题行
df_final = df_clean.iloc[1:].copy()  # 跳过重复的标题行
df_final = df_final.reset_index(drop=True)

# 提取经纬度
df_final[['lat', 'lng']] = df_final.apply(
    lambda row: pd.Series(extract_lat_lng(row['经纬度'])), axis=1
)

# 查看处理后的数据样例
print("处理后的数据样例（前5个）：")
sample_fields = ['卫生室名称', '详细地址', '值班联系电话', 'lat', 'lng']
for i in range(min(5, len(df_final))):
    row = df_final.iloc[i]
    print(f"\n{i+1}. 名称: {row['卫生室名称']}")
    print(f"   地址: {row['详细地址']}")
    print(f"   电话: {row['值班联系电话']}")
    print(f"   经纬度: {row['lat']}, {row['lng']}")

# 统计经纬度提取情况
valid_coords = df_final[(df_final['lat'].notna()) & (df_final['lng'].notna())]
print(f"\n成功提取经纬度的卫生室数量: {len(valid_coords)}/{len(df_final)}")

# 检查电话格式
print(f"\n电话格式检查（前5个）：")
for i in range(min(5, len(df_final))):
    phone = df_final.iloc[i]['值班联系电话']
    if pd.notna(phone) and phone != '':
        print(f"   {df_final.iloc[i]['卫生室名称']}: {phone}")
    else:
        print(f"   {df_final.iloc[i]['卫生室名称']}: 无电话号码")

# 生成JavaScript格式的数据
def generate_hospital_info_js(df):
    js_content = "export const hospitalInfo = [\n"
    count = 0
    
    for idx, row in df.iterrows():
        # 跳过空的卫生室名称
        if pd.isna(row['卫生室名称']) or row['卫生室名称'] == '' or str(row['卫生室名称']).strip() == '':
            continue
        
        count += 1
        # 提取基本信息
        name = str(row['卫生室名称']).strip().replace('"', '\\"')  # 处理双引号转义
        address = str(row['详细地址']).strip().replace('"', '\\"') if pd.notna(row['详细地址']) else ""
        phone = format_phone(row['值班联系电话'])
        
        # 经纬度处理
        lat = row['lat'] if pd.notna(row['lat']) else 0.0
        lng = row['lng'] if pd.notna(row['lng']) else 0.0
        
        # 特色科室（直接生成JavaScript数组字符串）
        features = get_features(row)
        
        # 详细介绍（处理双引号转义）
        detail = format_detail(
            row['卫生室简介'], 
            row['医资力量'], 
            row['营业时间'], 
            row['医保资质']
        ).replace('"', '\\"')
        
        # 生成单个医院/卫生室的JSON对象
        js_object = f"  {{\n"
        js_object += f'    name: "{name}",\n'
        js_object += f'    url: "",\n'
        js_object += f'    url_type: "",\n'
        js_object += f'    level: "卫生室",\n'
        js_object += f'    address: "{address}",\n'
        js_object += f'    phone: "{phone}",\n'
        js_object += f"    lat: {lat:.6f},\n" if lat != 0.0 else f"    lat: 0.0,\n"
        js_object += f"    lng: {lng:.6f},\n" if lng != 0.0 else f"    lng: 0.0,\n"
        js_object += f"    features: {features},\n"
        js_object += f'    detail: "{detail}",\n'
        js_object += f'    avatar: "",\n'
        js_object += f"    imgList: [],\n"
        js_object += f"  }},\n"
        
        js_content += js_object
    
    # 关闭数组和导出（移除最后一个逗号）
    if js_content.endswith(',\n'):
        js_content = js_content[:-2] + "\n"
    js_content += "];\n"
    
    return js_content, count

# 生成JavaScript内容
js_output, hospital_count = generate_hospital_info_js(df_final)

# 保存到文件
output_file = '桐梓县卫生室信息.js'
with open(output_file, 'w', encoding='utf-8') as f:
    f.write(js_output)

print(f"✅ 数据转换完成！")
print(f"📊 共生成 {hospital_count} 个卫生室的信息")
print(f"💾 文件已保存到: {output_file}")

# 显示前2个卫生室的完整信息作为示例
print("\n📋 前2个卫生室信息示例：")
# 找到前两个卫生室的位置
lines = js_output.split('\n')
sample_lines = []
found_count = 0
in_object = False

for line in lines:
    if '{' in line and found_count < 2:
        in_object = True
        found_count += 1
        sample_lines.append(line)
    elif in_object and found_count <= 2:
        sample_lines.append(line)
        if '},' in line or '}' in line:
            in_object = False
            if found_count >= 2:
                break

print('\n'.join(sample_lines))

# 统计数据完整性
print(f"\n📈 数据完整性统计：")
valid_lat_lng = sum(1 for _, row in df_final.iterrows() if pd.notna(row['lat']) and pd.notna(row['lng']) and row['lat'] != 0.0)
valid_phone = sum(1 for _, row in df_final.iterrows() if pd.notna(row['值班联系电话']) and str(row['值班联系电话']).strip() != '')
valid_address = sum(1 for _, row in df_final.iterrows() if pd.notna(row['详细地址']) and str(row['详细地址']).strip() != '')

print(f"• 经纬度完整：{valid_lat_lng}/{hospital_count}")
print(f"• 电话号码完整：{valid_phone}/{hospital_count}")
print(f"• 地址完整：{valid_address}/{hospital_count}")