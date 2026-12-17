import base64
import os
import time
from collections import deque
from datetime import datetime
from pathlib import Path

from minio.deleteobjects import DeleteObject

from app.core.config import MdImageConfig, MinioConfig
from app.core.logger import logger
from app.processors.import_process.base import NodeBase
from app.processors.import_process.state import ImportGraphState
from app.prompts.import_prompt import image_prompt
from app.utils.json_format import json_format
from app.utils.llm_client import get_llm_client
from app.utils.minio_client import get_minio_client


class NodeMDImg(NodeBase):
    """
    MarkDown图片处理节点：多模态图片理解
    """

    name = "node_md_img"

    def process(self, state: ImportGraphState):
        md_content, md_path_obj = self.get_md_content(state)
        image_dir_obj = md_path_obj.parent / "images"
        if not image_dir_obj.exists():
            logger.error("md文件不存在")
            return {
                "md_content":md_content
            }
        image_name_list = os.listdir(image_dir_obj)
        if not image_name_list:
            logger.error("图片不存在")
            return {
                "md_content": md_content
            }
        image_with_content_list = self.get_image_with_content_list(image_name_list,md_content,image_dir_obj)
        image_with_summary_list = self.get_image_with_summary_list(image_with_content_list)
        image_with_summary_url_list = self.upload_image(md_path_obj,image_with_summary_list)
        md_content, new_md_path = self.replace_md_content(image_with_summary_url_list,md_path_obj,md_content)
        return {
            "md_content": md_content,
            "md_path": new_md_path
        }

    def get_md_content(self,state):
        md_path = state.get("md_path")
        if not md_path:
            logger.error("md路径不存在")
            raise Exception("md路径不存在")
        md_path_obj = Path(md_path)
        if not md_path_obj.exists():
            logger.error("md文件不存在")
            raise Exception("md文件不存在")
        with open(md_path,"r",encoding="utf-8") as f:
            md_content = f.read()
        return md_content,md_path_obj

    def get_image_with_content_list(self,image_name_list,md_content,image_dir_obj):
        image_extensions = MdImageConfig.image_extensions
        image_with_content_list = []
        for image_name in image_name_list:
            image_name_obj = Path(image_name)
            suffix = image_name_obj.suffix
            if suffix.lower() not in image_extensions:
                logger.warning(f"{image_name}不是合法的图片格式")
                continue
            pattern = MdImageConfig.get_pattern(image_name)
            match = pattern.search(md_content)
            if match is None:
                logger.warning(f"这张图{image_name}没有被内容引用")
                continue
            start,end = match.span()
            length = MdImageConfig.len_of_context
            pre_context = md_content[max(start-length,0):start]
            post_context = md_content[end:min(end+length,len(md_content))]
            image_with_content_list.append({
                "image_name": image_name,
                "image_path": str(image_dir_obj / image_name),
                "pre_text": pre_context,
                "post_text": post_context
            })
        return image_with_content_list

    def get_image_with_summary_list(self, image_with_context_list):
        dq = deque(maxlen=30)
        llm_client = get_llm_client()
        image_with_summary_list = []
        for image_with_context in image_with_context_list:
            current_time = time.time()
            while dq and current_time-dq[0] > 60:
                dq.popleft()
            while len(dq) == dq.maxlen:
                need_wait_time = 60-(current_time-dq[0])
                if need_wait_time > 0:
                    time.sleep(need_wait_time)
                current_time = time.time()
                while dq and current_time - dq[0] > 60:
                    dq.popleft()
            dq.append(current_time)

            with open(image_with_context.get("image_path"),"rb") as f:
                image_data = f.read()
                base64data = base64.b64encode(image_data).decode("utf-8")
            messages = image_prompt(base64data,image_with_context.get("pre_text"),image_with_context.get("post_text"))
            res = llm_client.invoke(input=messages)
            image_with_summary_list.append({
                "image_name": image_with_context.get("image_name"),
                "image_path": image_with_context.get("image_path"),
                "summary": res.content
            })
        return image_with_summary_list

    def upload_image(self,md_path_obj,image_with_summary_list):
        upload_dir = f"{MinioConfig.minio_img_dir}/{datetime.now().strftime('%Y%m%d')}/{md_path_obj.stem}"
        bucket_name = MinioConfig.minio_bucket_name
        minio_client = get_minio_client()
        old_image_generator = minio_client.list_objects(
            bucket_name = bucket_name,
            prefix = upload_dir,
            recursive = True,
        )
        delete_object_list = [DeleteObject(old_image.object_name) for old_image in old_image_generator]
        errors = minio_client.remove_objects(
            bucket_name = bucket_name,
            delete_object_list = delete_object_list,
        )
        for error in errors:
            logger.error(error)
        image_with_summary_url_list = []
        for image_with_summary in image_with_summary_list:
            minio_client.fput_object(
                bucket_name =bucket_name,
                object_name = upload_dir+ "/" + image_with_summary.get("image_name"),
                file_path = image_with_summary.get("image_path")
            )
            url = f"http://{MinioConfig.minio_endpoint}/{bucket_name}/{upload_dir}/{image_with_summary.get("image_name")}"

            image_with_summary_url_list.append({
                **image_with_summary,  # 解包这个字典
                "url": url
            })

        return image_with_summary_url_list

    def replace_md_content(self,image_with_summary_url_list,md_path_obj,md_content):
        for image_with_summary_url in image_with_summary_url_list:
            pattern = MdImageConfig.get_pattern(image_with_summary_url.get("image_name"))
            md_content = pattern.sub(lambda _:f"![{image_with_summary_url.get("summary")}]({image_with_summary_url.get("url")})",md_content)
        new_md_path =f"{md_path_obj.parent / md_path_obj.stem}_new.md"
        with open(new_md_path, "w", encoding="utf-8") as f:
            f.write(md_content)
        return md_content,new_md_path
















if __name__ == '__main__':
    node = NodeMDImg()
    init_state = {
        "md_path": r"D:\output\万用表RS-12的使用\万用表RS-12的使用.md"
    }
    result = node(init_state)
    logger.info(result)