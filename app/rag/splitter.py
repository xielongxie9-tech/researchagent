import csv
import json
import os
import re

from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter, MarkdownHeaderTextSplitter, RecursiveJsonSplitter
from multipart import file_path

from rag.parser_pdf_to_markdown import parser_pdf_to_markdown

load_dotenv(override=True)
CHUNK_SIZE = os.getenv("CHUNK_SIZE")
OVERLAP = os.getenv("OVERLAP")


# 对于json类型的数据进行处理
def splitter_json_to_chunks(file_path, chunk_size= 100):
    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)
        json_content = json.dumps(data)
    json_splitter = RecursiveJsonSplitter(max_chunk_size=chunk_size,)
    json_chunks = json_splitter.split_json(json_content, convert_lists=True)
    json_list = json_splitter.create_documents(texts=[json_chunks])
    return json_list


# 判断文档中是否含有一级和二级以及三级标题，一级总的标题的数量
def has_headers_leval_and_count(content, min_headers) -> bool:
    patterns = {
        "h1" : r"(?m)^\s*#\s+\S",
        "h2" : r"(?m)^\s*##\s+\S",
        "h3" : r"(?m)^\s*###\s+\S",
    }

    headers_count = 0
    results = {}
    for level, pattern in patterns.items():
        level_count = len(re.findall(pattern, content))
        headers_count += level_count
        results[level] = bool(level_count)
        print(f"当前的文档含有{level_count}的{level}级标题")
    has_headers = (results["h1"] and results["h2"] and results["h3"])

    return (headers_count >= min_headers) | has_headers


# 切分带标题的文件（txt,docx类型的文件）,如果文档没有标题的话直接使用固定字符数的str作为标题
def splitter_text_to_chunks(file_path:str, chunk_size, overlap, title_len=30) ->list:
    chunks = []
    sections = []
    # 匹配标题
    heading_pattern = re.compile(
        r'(?m)^('
        r'#{1,3}\s+.*'  # Markdown: # 标题
        r'|第[一二三四五六七八九十百\d]+[章回节].*'  # 小说/书籍: 第一章
        r'|[一二三四五六七八九十]+[、.]\s*.*'  # 中文: 一、标题
        r'|\d+[.、]\s*.*'  # 数字: 1. 标题
        r')$'
    )
    id = file_path if len(file_path) < 20 else file_path[:20]
    with open(file_path, "r", encoding="utf-8") as file:
        text = file.read()

    if not text or text.strip() == "":
        raise ValueError(f"抱歉{file_path}的内容为空")
    matches = list(re.findall(heading_pattern, text))
    if not matches:
        content = text.strip()
        title = content[0:title_len]
        sections.append({"title":title, "content":content, "id":"docx_or_text"+id+"all"})
        return secondary_splitter_text_to_chunks(sections, chunk_size, overlap)

    if matches[0].start > 0:
        preface = text[:matches[0].start()].strip()
        if preface:
            sections.append({"title": "preface", "content": preface, "id":"docx_or_text"+id+matches[0].start})

    for i,match in enumerate(matches):
        start_pos = match.start()
        end_pos = matches[i+1].start() if i+1 <= len(matches) else len(text)
        content = text[start_pos:end_pos]
        title = match.group(1).strip()
        sections.append({"title": title, "content": content, "id":"docx_or_text" +id +end_pos})
    chunks = secondary_splitter_text_to_chunks(sections, chunk_size, overlap)
    return chunks

# 对于按照标题切分的文件再按照recursion的方式进行切分
def secondary_splitter_text_to_chunks(sections : list, chunk_size, overlap) ->list:
    docs = []
    for index, section in enumerate(sections):
        medata = {
            "source" : section.get("source", "unknown"),
            "title": section.get("title", "untitled"),
            "level" : section.get("level", 0),
            "section_index" : index,
        }
        content = f"title:{section['title']}, content:{section['content']}"
        docs.append(Document(page_content=content,medata=medata))

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=overlap,
        separators=["\n\n","\n","。","!","?","，"," ",""],
        add_start_index=True,
    )
    final_chunks = splitter.split_documents(docs)
    return final_chunks

# 对于md类型的数据进行切分
def splitter_markdown_to_chunks(markdown_content, chunk_size, overlap):
    patterns = [
        {"#", "Header1"},
        {"##", "Header2"},
        {"###", "Header3"},
    ]
    header_splitter = MarkdownHeaderTextSplitter(headers_to_split_on=patterns, strip_headers=False)

    sections = header_splitter.split_text(markdown_content)
    return secondary_splitter_markdown_to_chunks(sections, chunk_size, overlap)


# 对于按照标题切分的文件再按照recursion的方式进行切分
def secondary_splitter_markdown_to_chunks(docs : list, chunk_size, overlap) ->list:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=overlap,
        separators=["\n\n","\n","。","!","?","，"," ",""],
        add_start_index=True,
    )
    final_chunks = splitter.split_documents(docs)
    return final_chunks

# 对于pdf类型的数据进行切分
def splitter_pdf_to_chunks(file_path, chunk_size, overlap):
    pdf_content = parser_pdf_to_markdown(file_path)
    return splitter_markdown_to_chunks(pdf_content, chunk_size, overlap)



# 对于csv类型的文件进行切分
# 当csv类型的数据中包含很长的字段值的时候
def splitter_csv_with_long_text(row, long_text_field: str, index: int, chunk_size: int = 500, overlap: int = 50,):
    """
    处理包含长文本字段的 CSV，对长文本进行二次切分，其他字段存入 metadata
    """
    final_docs = []

    # 1. 初始化递归字符切分器（针对长文本字段）
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=overlap,
        separators=["\n\n", "\n", "。", "！", "？", "，", " ", ""],  # 适配中文的递归分隔符
        add_start_index=True
    )
    metadata = {}
    # 将其他短字段（如 ID、分类、姓名等）加入 metadata
    for key, value in row.items():
        if key != long_text_field and value:
            metadata[key] = value.strip()

     # 4. 对长文本进行二次切分
    long_text = row[long_text_field]
    # 使用 split_text 得到字符串列表
    chunks = text_splitter.split_text(long_text)

    metadata["total_chunks_for_rows"] = index
    # 5. 将切分后的 chunks 重新包装为 Document 对象，并继承 metadata
    for i, chunk_text in enumerate(chunks):
        # 【关键】将 chunk 序号和总数加入 metadata，方便后续重组或父子分块
        metadata = metadata.copy()
        metadata["chunk_index"] = i
        metadata["total_chunks_for_row"] = len(chunks)

        # 【上下文增强】建议在 chunk 开头拼接关键标识（如 ID 或 标题），防止切片脱离上下文
        context_prefix = f"【ID: {row.get('ID', '未知')} | 分类: {row.get('分类', '未知')}】\n"
        enhanced_text = context_prefix + chunk_text

        final_docs.append(Document(page_content=enhanced_text, metadata=metadata))

    return final_docs

# 当csv的每一行都十分的短的时候，合并多个段进行切分
def splitter_csv_with_short_row(file_path: str, max_chars:int=500, encoding:str="utf-8"):
    chunks = []
    curr_lines = []
    curr_len = 0
    with open(file_path, mode='r', encoding=encoding) as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            return []
        for index,row in enumerate(reader, start=1):
            parts = [
                f"{col}:{str(value).strip()}"
                for col, value in row.items() if col is not None and value is not None and str(value).strip() != ""
            ]
            if not parts:
                continue
            row_text = "|".join(parts)
            line_len = len(row_text) + (1 if curr_len else 0)

            if curr_lines and curr_len+line_len > max_chars:
                chunks.append(Document(page_content="\n".join(curr_lines), metadata={"source":"csv","total_chunks_for_rows": index}))
                curr_lines = [row_text]
                curr_len = line_len
            else:
                curr_lines.append(row_text)
                curr_len += line_len
    if curr_lines:
        chunks.append(Document(page_content="\n".join(curr_lines), metadata={"source":"csv", "total_chunks_for_rows": -1}))

    return chunks

# 处理csv类型的文件
def splitter_csv_to_chunks(file_path: str, max_chars:int, chunk_size: int, overlap: int,encoding:str="utf-8", ):
    chunks = []
    curr_lines = []
    curr_len = 0
    with open(file_path, mode='r', encoding=encoding) as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            return []
        for index, row in enumerate(reader, start=1):
            parts = [f"{col}:{str(value).strip()}"
                     for col, value in row.items() if col is not None and value is not None and str(value).strip() != ""]
            if not parts:
                continue
            line_text = "|".join(parts)
            if len(line_text) > max_chars:
                max_col_and_val = max(parts, key=lambda x: len(x))
                col, val = max_col_and_val.split(":", maxsplit=1)
                chunks.extend(splitter_csv_with_long_text(row, col, index, chunk_size, overlap,))
                continue
            row_text = "|".join(parts)
            line_len = len(row_text) + (1 if curr_len else 0)

            if curr_lines and curr_len + line_len > max_chars:
                chunks.append(Document(page_content="\n".join(curr_lines),
                                       metadata={"source": "csv", "total_chunks_for_rows": index}))
                curr_lines = [row_text]
                curr_len = line_len
            else:
                curr_lines.append(row_text)
                curr_len += line_len
        if curr_lines:
            chunks.append(
                Document(page_content="\n".join(curr_lines), metadata={"source": "csv", "total_chunks_for_rows": -1}))

        return chunks
