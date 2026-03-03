import pandas as pd
import re
import json
from collections import defaultdict
import sys

class GeocodingTool:
    def __init__(self, file_path):
        self.file_path = file_path
        self.df = None
        self.results = []
    
    def load_excel(self, header_row=1):
        """加载Excel文件"""
        try:
            self.df = pd.read_excel(self.file_path, header=header_row)
            print(f'成功加载文件: {self.file_path}')
            print(f'数据形状: {self.df.shape}')
            print(f'列名: {self.df.columns.tolist()}')
            return True
        except Exception as e:
            print(f'加载文件失败: {e}')
            return False
    
    def detect_columns(self):
        """自动检测地址和经纬度列"""
        columns = self.df.columns.tolist()
        
        # 地址列检测
        address_columns = []
        address_keywords = ['地址', '详细地址', 'location', 'address']
        for col in columns:
            col_lower = str(col).lower()
            for keyword in address_keywords:
                if keyword in col_lower:
                    address_columns.append(col)
                    break
        
        # 经纬度列检测
        coord_columns = []
        coord_keywords = ['经纬度', '坐标', 'lat', 'lng', 'latitude', 'longitude']
        for col in columns:
            col_lower = str(col).lower()
            for keyword in coord_keywords:
                if keyword in col_lower:
                    coord_columns.append(col)
                    break
        
        # 如果没有检测到地址列，尝试使用默认列索引（适用于桐梓县的Excel格式）
        if not address_columns and len(columns) >= 3:
            # 假设第三列是地址列
            address_columns.append(columns[2])
            print('未检测到地址列，使用默认列索引 2 作为地址列')
        
        # 如果没有检测到经纬度列，尝试使用默认列索引（适用于桐梓县的Excel格式）
        if not coord_columns and len(columns) >= 4:
            # 假设第四列是经纬度列
            coord_columns.append(columns[3])
            print('未检测到经纬度列，使用默认列索引 3 作为经纬度列')
        
        return address_columns, coord_columns
    
    def extract_lat_lng(self, coord_text):
        """从经纬度文本中提取纬度和经度"""
        if pd.isna(coord_text) or str(coord_text).strip() in ['经纬度', '', 'nan']:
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
    
    def calculate_confidence(self, lat, lng, address, name):
        """计算经纬度可信度"""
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
    
    def process_file(self):
        """处理文件并提取地址和经纬度"""
        if self.df is None:
            print('请先加载Excel文件')
            return False
        
        # 检测列
        address_columns, coord_columns = self.detect_columns()
        
        if not address_columns:
            print('未检测到地址列')
            return False
        
        print(f'检测到地址列: {address_columns}')
        print(f'检测到经纬度列: {coord_columns}')
        
        # 清理数据
        df_clean = self.df.dropna(subset=self.df.columns[0], how='all')
        df_clean = df_clean.reset_index(drop=True)
        
        # 处理每一行
        total_records = len(df_clean)
        valid_coords = 0
        missing_coords = 0
        
        for idx, row in df_clean.iterrows():
            # 获取地址
            address = ''
            for addr_col in address_columns:
                if pd.notna(row[addr_col]):
                    address = row[addr_col]
                    break
            
            # 获取名称（如果有）
            name = ''
            name_columns = ['名称', '卫生室名称', '医院名称', '机构名称', 'name']
            for name_col in name_columns:
                if name_col in df_clean.columns and pd.notna(row[name_col]):
                    name = row[name_col]
                    break
            
            # 提取经纬度
            lat, lng, is_valid = None, None, False
            if coord_columns:
                for coord_col in coord_columns:
                    if pd.notna(row[coord_col]):
                        lat, lng, is_valid = self.extract_lat_lng(row[coord_col])
                        if is_valid:
                            valid_coords += 1
                        break
            
            if not is_valid:
                missing_coords += 1
            
            # 计算可信度
            confidence = self.calculate_confidence(lat, lng, address, name)
            
            # 保存结果
            self.results.append({
                'name': str(name) if name else '',
                'address': str(address) if address else '',
                'latitude': lat,
                'longitude': lng,
                'confidence': confidence
            })
        
        # 打印统计信息
        print(f'\n处理结果:')
        print(f'总记录数: {total_records}')
        print(f'有效经纬度: {valid_coords} ({valid_coords/total_records*100:.2f}%)')
        print(f'缺失经纬度: {missing_coords} ({missing_coords/total_records*100:.2f}%)')
        
        return True
    
    def save_results(self, output_prefix):
        """保存结果到文件"""
        if not self.results:
            print('没有结果可保存')
            return False
        
        # 保存为JSON
        json_file = f'{output_prefix}_results.json'
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, ensure_ascii=False, indent=2)
        print(f'结果已保存到: {json_file}')
        
        # 保存为CSV
        csv_file = f'{output_prefix}_results.csv'
        with open(csv_file, 'w', encoding='utf-8') as f:
            f.write('名称,原始地址,纬度,经度,可信度\n')
            for result in self.results:
                f.write(f'{result["name"]},{result["address"]},{result["latitude"]},{result["longitude"]},{result["confidence"]}\n')
        print(f'结果已保存到: {csv_file}')
        
        return True

if __name__ == '__main__':
    if len(sys.argv) != 2:
        print('用法: python general_geocoding_tool.py <Excel文件路径>')
        print('示例: python general_geocoding_tool.py 桐梓县卫生院与卫生室简介清单2.6收到(1).xls')
        sys.exit(1)
    
    file_path = sys.argv[1]
    tool = GeocodingTool(file_path)
    
    if tool.load_excel():
        if tool.process_file():
            # 使用文件名作为输出前缀
            import os
            output_prefix = os.path.splitext(os.path.basename(file_path))[0]
            tool.save_results(output_prefix)
        else:
            print('处理文件失败')
    else:
        print('加载文件失败')
