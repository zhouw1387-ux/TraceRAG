import json
import re
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.logger import logger
from app.processors.import_process.base import NodeBase
from app.processors.import_process.state import ImportGraphState
from app.utils.json_format import json_format


class NodeDocumentSplit(NodeBase):
    """
    文档切分节点：智能文档切片
    """

    name = "node_document_split"

    def process(self, state: ImportGraphState):
        # 第一大步 拿到文本内容和文件名
        file_title, md_content = self.get_md_content(state)
        # 第二大步 粗切
        section_list = self.get_section_list(file_title, md_content)
        # 细切
        final_chunk_list = self.get_final_chunk_list(file_title,section_list)
        with open(r"D:\output\万用表RS-12的使用\split_chunks.json", "w", encoding="utf-8") as f:
            json.dump(final_chunk_list, f, ensure_ascii=False, indent=4)
        return {
            "chunks": final_chunk_list,
        }

    def get_section_list(self, file_title: str, md_content: str):
        md_content = md_content.replace("\r\n", "\n").replace("\r", "\n")

        split_line_list = md_content.split("\n")

        is_in_block = False
        marker = None

        title_pattern = r'^\s*#{1,6}\s+.+'
        code_pattern = r"^(`{3,}|~{3,})"

        start_index = 0
        temp_section_list = []

        # 新增：标题栈
        heading_stack = []

        # 新增：当前 Section 的标题信息
        current_parent_titles = []
        current_heading_path = [file_title]

        for idx, split_line in enumerate(split_line_list):
            split_line = split_line.strip()

            match = re.match(code_pattern, split_line)

            if match:
                if not is_in_block:
                    is_in_block = True
                    marker = match.group(1)
                else:
                    if marker == match.group(1):
                        is_in_block = False
                        marker = None

            if not is_in_block and re.match(title_pattern, split_line):

                # 保存上一个 Section，同时保存它的标题层级信息
                temp_list = split_line_list[start_index:idx]

                temp_section_list.append({
                    "lines": temp_list,
                    "parent_titles": current_parent_titles.copy(),
                    "heading_path": current_heading_path.copy()
                })

                start_index = idx

                # 获取当前标题级别
                title_match = re.match(r'^\s*(#{1,6})\s+(.+)', split_line)

                level = len(title_match.group(1))
                current_title = split_line

                # 移除同级和下级标题
                while heading_stack and heading_stack[-1]["level"] >= level:
                    heading_stack.pop()

                # 获取父级标题
                current_parent_titles = [
                    item["title"] for item in heading_stack
                ]

                # 将当前标题加入标题栈
                heading_stack.append({
                    "level": level,
                    "title": current_title
                })

                # 生成完整标题路径
                current_heading_path = [
                    item["title"].lstrip("#").strip()
                    for item in heading_stack
                ]

        # 保存最后一个 Section
        temp_section_list.append({
            "lines": split_line_list[start_index:],
            "parent_titles": current_parent_titles.copy(),
            "heading_path": current_heading_path.copy()
        })

        section_list = []

        for temp_section in temp_section_list:
            lines = temp_section["lines"]
            content = '\n'.join(lines)

            title = lines[0] if content.startswith("#") else file_title

            section_list.append({
                "title": title,
                "content": content,
                "file_title": file_title,
                "parent_titles": temp_section["parent_titles"],
                "heading_path": temp_section["heading_path"]
            })

        return section_list

    def get_md_content(self, state: ImportGraphState) -> tuple[str, str]:
        md_path = state.get("md_path")
        file_title = state.get("file_title")
        if not md_path:
            logger.error("md_path不能为空")
            raise Exception("md_path不能为空")

        md_path_obj = Path(md_path)
        if not md_path_obj.exists():
            logger.error("md_path文件不存在")
            raise Exception("md_path文件不存在")

        if not file_title:
            logger.error("文件标题不能为空")
            raise Exception("文件标题不能为空")

        with open(md_path_obj, "r", encoding="utf-8") as f:
            md_content = f.read()

        if not md_content:
            logger.error("文件内容不能为空")
            raise Exception("文件内容不能为空")
        return file_title, md_content

    def get_final_chunk_list(self, file_title, section_list):
        spliter = RecursiveCharacterTextSplitter(
            separators=["\n\n", "\n", "。", "！", "？", "；", "!", "?", ";", " "],
            chunk_size=300,
            chunk_overlap=50,
        )
        final_chunk_list = []

        for section in section_list:
            title = section.get("title")
            content = section.get("content")

            # 获取父级标题信息
            parent_titles = section.get("parent_titles", [])
            heading_path = section.get("heading_path", [])

            # 把内容当中开始的标题去掉,拿到真正的内容
            real_content = content[len(title) + 2:] if content.startswith("#") else content

            # 判断长度和规定长度的大小
            if len(real_content) <= 300:
                final_chunk_list.append({
                    **section,
                    "part": 0
                })
                continue

            if "<table" in real_content:
                final_chunk_list.append({
                    **section,
                    "part": 0
                })
                continue

            # 对需要切分的内容进行长切短
            for idx, split_chunk_text in enumerate(spliter.split_text(real_content)):
                final_chunk_list.append({
                    "title": title,
                    "content": title + "\n\n" + split_chunk_text,
                    "file_title": file_title,
                    "parent_titles": parent_titles,
                    "heading_path": heading_path,
                    "part": idx + 1
                })

        return final_chunk_list


if __name__ == '__main__':
    node = NodeDocumentSplit()
    init_state = {
        "md_path":r"D:\output\万用表RS-12的使用\万用表RS-12的使用_new.md",
        "file_title":"万用表RS-12的使用"
    }
    result = node(init_state)
    logger.info(json_format(result))
