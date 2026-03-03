import pandas as pd

# 读取Excel文件
df = pd.read_excel('桐梓县卫生院与卫生室简介清单2.6收到(1).xls', header=1)

# 打印文件信息
print('列名:', df.columns.tolist())
print('数据形状:', df.shape)
print('\n前5行数据:')
print(df.head())

# 检查地址列的内容
print('\n地址列内容（前10个）:')
if '详细地址' in df.columns:
    print(df['详细地址'].head(10))
else:
    print('未找到地址列')

# 检查经纬度列的内容
print('\n经纬度列内容（前10个）:')
if '经纬度' in df.columns:
    print(df['经纬度'].head(10))
else:
    print('未找到经纬度列')
