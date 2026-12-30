import json
import os
from pathlib import Path

import pandas as pd
from docx import Document
from dotenv import load_dotenv

from rag.parser_pdf_to_markdown import parser_pdf_to_markdown
from rag.splitter import splitter_content_paragraph, fixed_chunk, splitter_json_to_chunks, splitter_pdf_to_chunk, \
    splitter_text_to_chunks, splitter_csv_to_chunks

load_dotenv(override=True)
path = os.getenv("KNOWLEDGE_STORE_FILE_PATH")

# 获取所有的文件然后对所的文件中的数据进行切分
def create_knowledge_store():
    # 获取到目录下的所有文件
    directory = Path(str(path))
    directory.mkdir(parents=True, exist_ok=True)
    chunks = []
    # 递归的获取指定的目录下的所有的文件的信息
    for file_path in directory.rglob("*"):
        if not file_path.is_file():
            continue
        suffix = file_path.suffix.lower()
        if suffix in [".txt", ".docx"]:
            chunks.extend(splitter_text_to_chunks(file_path=file_path))
        elif suffix is ".csv":
            chunks.extend(splitter_csv_to_chunks(file_path=file_path))
        elif suffix is ".json":
            chunks.extend(splitter_json_to_chunks(file_path))
        elif suffix is ".pdf":
            chunks.extend(splitter_pdf_to_chunk(file_path=file_path))
        else:
            raise TypeError("抱歉暂时不支持对于这种类型的数据进行切割！")

    return chunks



# 解析docx格式的文件
def read_docx(file_path):
    document = Document(file_path)
    content = []
    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            content.append(paragraph.text)
    return "\n\n".join(content)
