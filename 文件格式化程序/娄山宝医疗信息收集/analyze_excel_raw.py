import pandas as pd

# 读取Excel文件，不指定header
df = pd.read_excel('桐梓县卫生院与卫生室简介清单2.6收到(1).xls')

# 打印文件信息
print('列名:', df.columns.tolist())
print('数据形状:', df.shape)
print('\n前10行数据:')
print(df.head(10))
