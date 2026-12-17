from pathlib import Path


from app.core.logger import logger
from app.processors.import_process.base import NodeBase
from app.processors.import_process.state import ImportGraphState


class NodeEntry(NodeBase):
    """
    入口节点：任务分发

    """

    name = "node_entry"

    def process(self, state: ImportGraphState):
        local_file_path = state.get("local_file_path")
        #拿到数据之后要做防御性判断
        #判断路径字符串在不在
        if not local_file_path:
            logger.error("文件路径必须存在")
            raise ValueError("文件路径必须存在")

        #路径存在，但是文件有没有
        local_file_path_obj = Path(local_file_path)
        if not local_file_path_obj.exists():
            logger.error("文件必须存在")
            raise ValueError("文件必须存在")


        suffix = local_file_path_obj.suffix

        file_title = local_file_path_obj.stem

        if suffix.lower() == ".pdf":
            return {
                "pdf_path":local_file_path,
                "is_pdf_read_enabled":True,
                "file_title":file_title,
            }
        elif suffix.lower() == ".md":
            return {
                "md_path": local_file_path,
                "is_md_read_enabled": True,
                "file_title": file_title,
            }
        else:
            logger.error("文件类型不支持")
            raise ValueError("文件类型不支持")


if __name__ == '__main__':
    node = NodeEntry()
    init_state = {
        "local_file_path":r"D:\output\万用表RS-12的使用.pdf"
    }
    result = node(init_state)
    logger.info(result)



