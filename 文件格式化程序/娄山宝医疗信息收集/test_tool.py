from general_geocoding_tool import GeocodingTool

# 测试通用地理编码工具
file_path = '桐梓县卫生院与卫生室简介清单2.6收到(1).xls'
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
