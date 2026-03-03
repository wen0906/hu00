import pandas as pd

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

# 提取地址和名称信息
addresses = []
for idx, row in df.iterrows():
    name = row['卫生室名称'] if pd.notna(row['卫生室名称']) else ''
    address = row['详细地址'] if pd.notna(row['详细地址']) else ''
    if address:
        addresses.append({
            'name': name,
            'address': address
        })

# 打印地址信息
print(f'共提取到 {len(addresses)} 个地址')
print('前10个地址:')
for i, addr in enumerate(addresses[:10]):
    print(f'{i+1}. {addr["name"]}: {addr["address"]}')

# 保存地址信息到文件
with open('addresses.txt', 'w', encoding='utf-8') as f:
    for addr in addresses:
        f.write(f'{addr["name"]},{addr["address"]}\n')

print('\n地址信息已保存到 addresses.txt 文件')
