from docling.document_converter import DocumentConverter

# 使用docling将pdf类型的文件转换为markdown类型的str
def parser_pdf_to_markdown(file_path):
    # 初始化转换器
    converter = DocumentConverter()
    # 读取pdf文件
    result = converter.convert(file_path)
    # 转换为markdown类型的文件
    markdown_content = result.document.export_to_markdown()
    return markdown_content
