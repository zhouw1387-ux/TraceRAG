from typing import TypedDict

class ImportGraphState(TypedDict):
    """
    图的状态定义，包含所有节点产生和消费的数据字段
    """
    task_id: str

    is_md_read_enabled: bool
    is_pdf_read_enabled: bool

    local_dir: str
    local_file_path: str
    file_title: str
    pdf_path: str
    md_path: str

    md_content: str
    chunks: list
    item_name:str

    embeddings_content: list