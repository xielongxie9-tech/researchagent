def format_parent_path(parent_path: str) ->str:
    file_path = parent_path.strip().replace("\\", "/")
    file_path = file_path.replace("//", "/")
    file_path = file_path.lower()
    file_path = file_path.replace(".", "_")
    return file_path


# def make_chunk_id() ->tuple[str, str]:
