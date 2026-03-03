import pandas as pd
import numpy as np

# 读取Excel文件
file_path = r'C:\Users\Administrator\Desktop\测试脚本\桐梓县卫生院与卫生室简介清单2.6收到(1).xls'
df = pd.read_excel(file_path)

# 查看文件结构和内容
print("文件列名：")
print(df.columns.tolist())
print("\n文件形状：", df.shape)
print("\n前5行数据：")
print(df.head())
print("\n数据类型：")
print(df.dtypes)
print("\n缺失值统计：")
print(df.isnull().sum())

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

print("清理后的数据形状：", df_clean.shape)
print("\n前10行数据预览：")
print(df_clean[['序号', '卫生室名称', '详细地址', '经纬度', '值班联系电话']].head(10))

# 检查经纬度格式
print("\n经纬度格式示例（前5个）：")
for i in range(min(5, len(df_clean))):
    if pd.notna(df_clean.iloc[i]['经纬度']):
        print(f"{i+1}: {df_clean.iloc[i]['经纬度']}")

# 统计有效数据数量
valid_data = df_clean[df_clean['卫生室名称'].notna() & (df_clean['卫生室名称'] != '')]
print(f"\n有效卫生室数量：{len(valid_data)}")

# 查看一些关键字段的缺失情况
print("\n关键字段缺失情况：")
key_fields = ['卫生室名称', '详细地址', '经纬度', '值班联系电话', '卫生室简介']
for field in key_fields:
    missing = df_clean[field].isna().sum()
    print(f"{field}: {missing}个缺失值")