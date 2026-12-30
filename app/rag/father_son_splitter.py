
import os
import re
import uuid
from pathlib import Path
from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter, MarkdownHeaderTextSplitter, RecursiveJsonSplitter
from rag.chunk_id_woker import format_parent_path

load_dotenv(override=True)
CHUNK_SIZE = os.getenv("CHUNK_SIZE")
OVERLAP = os.getenv("OVERLAP")



# 对于按照标题切分的文件再按照recursion的方式进行切分
def secondary_splitter_text_to_chunks(sections: list, chunk_size, overlap) ->list:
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


# 对于markdown的类型的数据的父块的切割
# 对于父块进行切割
def father_splitter_markdown_to_chunks(file_path: str, max_chars:int=800, chunk_factor:float=1.25, overlap: int=50, encoding:str="utf-8") ->list:
    chunks = []
    patterns = [
        {"###":"Header1"},
        {"##":"Header2"},
        {"#":"Header3"},
    ]
    front_chunk = None
    splitter = MarkdownHeaderTextSplitter(patterns, strip_headers=False)
    with open(file_path, mode='r', encoding=encoding) as f:
        content = f.read()
    parent_chunks = splitter.split_text(content)
    suffix = Path(file_path).suffix
    format_file_path = format_parent_path(file_path)
    doc_id = uuid.uuid5(uuid.NAMESPACE_URL, f"{suffix}:{format_file_path}")
    union_chunk_counts = 0
    for index, chunk in enumerate(parent_chunks):
        curr_index = index - union_chunk_counts
        chunk.metadata["id"] = f"parent:{file_path}:{curr_index}"
        chunk.metadata["doc_id"] = doc_id
        if front_chunk is not None and (len(chunk.page_content) + len(front_chunk.page_content) <= max_chars * chunk_factor):
            union_chunk_counts += 1
            union_text = chunk.page_content.strip() + "\n" + front_chunk.page_content.strip()
            union_metadata = union_headers(front_chunk.metadata, chunk.metadata)
            union_metadata["id"] = front_chunk.metadata["id"]
            union_metadata["doc_id"] = doc_id
            chunks.append(Document(page_content=union_text, metadata=union_metadata))
            chunks.pop(curr_index-1)
            front_chunk = None
            continue
        chunks.append(chunk)
        if len(chunk.page_content) < max_chars:
            front_chunk = chunk
    return chunks


# 对于父块进行子块的切割
def son_splitter_markdown_to_chunks(chunks:list[Document], max_chars:int=800, overlap:int=50, encoding:str="utf-8") ->list[Document]:
    patterns = ["\n\n","\n","。","!","?",","," ",""]
    splitter = RecursiveCharacterTextSplitter(chunksize=max_chars, overlap=overlap, sperator=patterns, add_start_index=True,encoding=encoding)
    child_chunks = splitter.split_documents(chunks)
    for index, chunk in enumerate(child_chunks):
       parent_id = chunk.metadata["id"]
       chunk.metadata["parent_id"] = parent_id
       chunk.metadata["id"] = f"child:{parent_id[5:-1]}:{index}"
    return child_chunks


# 对于txt和docx类型的数据进行父块的切割
# 切分带标题的文件（txt,docx类型的文件）,如果文档没有标题的话直接使用固定字符数的str作为标题
def father_splitter_text_to_chunks(file_path:str, chunk_size:int=800, overlap:int=50, title_len=30) ->list:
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
    format_path = format_parent_path(file_path)
    suffix = Path(file_path).suffix
    doc_id = uuid.uuid5(uuid.NAMESPACE_URL, f"{suffix}:{format_path}")
    if not text or text.strip() == "":
        raise ValueError(f"抱歉{file_path}的内容为空")
    matches = list(re.findall(heading_pattern, text))
    if not matches:
        content = text.strip()
        title = content[0:title_len]
        document = Document(page_content=content, metadata={"id":f"parent:{format_path}:-1", "title": title, "doc_id": doc_id})
        return secondary_splitter_text_to_chunks(list(document), chunk_size, overlap)
    if matches[0].start > 0:
        preface = text[:matches[0].start()].strip()
        if preface:
            chunks.append(Document(page_content=preface, metadata={"title": "preface", "id":"parent:"+f"{format_path}"+":0"}))
    front_small_chunk = None
    union_chunk_count = 0
    for i,match in enumerate(matches):
        start_pos = match.start()
        end_pos = matches[i+1].start() if i+1 <= len(matches) else len(text)
        content = text[start_pos:end_pos]
        title = match.group(1).strip()
        curr_chunk = Document(page_content=content, metadata={"id":f"parent:{format_path}:{end_pos}", "title": title})
        if front_small_chunk is not None and (len(content) + len(front_small_chunk.page_content)) <= chunk_size:
            union_chunk_count += 1
            front_small_chunk.page_content = front_small_chunk.page_content + "\n" + content
            front_small_chunk.metadata = union_txt_headers(front_small_chunk.metadata, curr_chunk.metadata)
            chunks[i-union_chunk_count] = front_small_chunk
            front_small_chunk = None
            continue
        if len(content) < chunk_size:
            front_small_chunk = curr_chunk
        chunks.append(curr_chunk)
    return chunks

#切分txt类型的数据的父块
def splitter_son_txt_chunk(chunks, chunk_size:int=500, overlap:int=50) ->list:
    if chunks[0].metadata["title"] == "none":
        return chunks
    if chunk_size <=0 or overlap <= 0:
        raise ValueError("异常的chunk_size或者overlap的值")
    patterns = ["\n\n", "\n", "。", "!", "?", ",", " ", ""]
    splitter = RecursiveCharacterTextSplitter(chunksize=chunk_size, overlap=overlap, sperator=patterns,
                                              add_start_index=True, encoding="utf-8")
    child_chunks = splitter.split_documents(chunks)
    for index, chunk in enumerate(child_chunks):
        chunk.metadata["parent_id"] = chunk.metadata["id"]
        parent_id = chunk.metadata["id"]
        chunk.metadata["id"] = f"child:{parent_id[5:-1]}:{index}"
    return child_chunks

def union_headers(front_metadata: dict, metadata: dict) -> dict:
    header1 = metadata["Header1"]
    header2 = metadata["Header2"]
    header3 = metadata["Header3"]
    if header1 is not None or header1.strip() != "":
        front_metadata["header1"] = front_metadata["Header1"] + "|" + metadata["Header1"]
    if header2 is not None or header1.strip() != "":
        front_metadata["header2"] = front_metadata["Header2"] + "|" + metadata["Header2"]
    if header3 is not None or header3.strip() != "":
        front_metadata["header3"] = front_metadata["Header3"] + "|" + metadata["Header3"]
    return front_metadata

# 合并短的文本段metadata
def union_txt_headers(front_metadata: dict, metadata: dict) -> dict:
    front_metadata["title"] = front_metadata["title"] + "|" + metadata["title"]
    return front_metadata