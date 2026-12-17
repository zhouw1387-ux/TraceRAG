import shutil
import time
import zipfile
from pathlib import Path


import requests

from app.core.config import MineruConfig, PdfToMdConfig
from app.core.logger import logger
from app.processors.import_process.base import NodeBase
from app.processors.import_process.state import ImportGraphState


class NodePDFToMD(NodeBase):
    """
    PDF 转 Markdown 节点：PDF结构化解析
    """

    name = "node_pdf_to_md"

    def process(self, state: ImportGraphState):
        pdf_path = state.get("pdf_path")
        local_dir = state.get("local_dir")
        local_dir_obj, pdf_path_obj = self.check_pdf_path(pdf_path,local_dir)
        batch_id = self.get_batch_id(pdf_path, pdf_path_obj)
        url = self.get_md_zip_url(batch_id)
        md_content, new_md_path_obj = self.handle_zip_to_md(url,local_dir_obj,pdf_path_obj)
        return {
            "md_path": str(new_md_path_obj),
            "md_content": md_content
        }


    def check_pdf_path(self,pdf_path,local_dir):
        if not pdf_path:
            logger.error("路径必须存在")
            raise ValueError("路径必须存在")
        pdf_path_obj = Path(pdf_path)
        if not pdf_path_obj.exists():
            logger.error("pdf文件必须存在")
            raise ValueError("pdf文件必须存在")
        if not local_dir:
            logger.error("工作路径必须存在")
            raise ValueError("工作路径必须存在")
        local_dir_obj = Path(local_dir)
        local_dir_obj.mkdir(parents=True,exist_ok=True)
        return local_dir_obj, pdf_path_obj

    def get_batch_id(self,pdf_path, pdf_path_obj):
        token = MineruConfig.mineru_token
        url = "https://mineru.net/api/v4/file-urls/batch"
        header = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}"
        }
        data = {
            "files": [
                {"name": f"{pdf_path_obj.name}", "data_id": "abcd"}
            ],
            "model_version": "vlm"
        }
        file_path = [pdf_path]
        try:
            response = requests.post(url, headers=header, json=data)
            if response.status_code != 200:
                logger.error("请求发送失败")
                raise ValueError("请求发送失败")
            result = response.json()
            if result["code"] != 0:
                logger.error("获取数据失败")
                raise ValueError("获取数据失败")
            batch_id = result["data"]["batch_id"]
            urls = result["data"]["file_urls"]
            print('batch_id:{},urls:{}'.format(batch_id, urls))
            for i in range(0, len(urls)):
                with open(file_path[i], 'rb') as f:
                    res_upload = requests.put(urls[i], data=f)
                    if res_upload.status_code == 200:
                        print(f"{urls[i]} upload success")
                    else:
                        print(f"{urls[i]} upload failed")
            return batch_id
        except:
            raise ValueError

    def get_md_zip_url(self,batch_id):
        import requests

        token = MineruConfig.mineru_token
        batch_id = batch_id
        url = f"https://mineru.net/api/v4/extract-results/batch/{batch_id}"
        header = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}"
        }
        total_time = PdfToMdConfig.max_attempt_time
        current_time = 0
        while True:
            start_time = time.time()
            try:
                res = requests.get(url, headers=header)
                if res.status_code != 200:
                    logger.error("请求发送失败")
                    raise ValueError("请求发送失败")
                result = res.json()
                if result["code"] != 0:
                    logger.error("获取数据失败")
                    raise ValueError("获取数据失败")
                data = result.get("data").get("extract_result")[0]
                if data.get("state") != "done":
                    logger.error("结果不对")
                    raise ValueError("结果不对")
                url = data.get("full_zip_url")
                print(url)
                break
            except Exception as e:
                end_time = time.time()
                time.sleep(PdfToMdConfig.sleep_time)
                current_time += (end_time-start_time)
                if current_time > total_time:
                    logger.error("轮询获取超时")
                    raise e
                continue
        return url

    def handle_zip_to_md(self,url,local_dir_obj,pdf_path_obj):
        res = requests.get(url)
        if res.status_code != 200:
            logger.error("下载请求失败")
            raise ValueError("下载请求失败")
        content = res.content
        zip_file_path_obj = local_dir_obj/f"{pdf_path_obj.stem}.zip"
        with open(zip_file_path_obj,"wb") as f:
            f.write(content)
        unzip_file_dir_obj = local_dir_obj/f"{pdf_path_obj.stem}"
        # 幂等处理
        if unzip_file_dir_obj.exists():
            shutil.rmtree(unzip_file_dir_obj)
        unzip_file_dir_obj.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(zip_file_path_obj) as zip_file:
            zip_file.extractall(unzip_file_dir_obj)
        old_md_path_obj = unzip_file_dir_obj / "full.md"
        new_md_path_obj = old_md_path_obj.with_name(f"{pdf_path_obj.stem}.md")
        old_md_path_obj.rename(new_md_path_obj)

        with open(new_md_path_obj,"r",encoding="utf-8") as f:
            md_content = f.read()
        return md_content,new_md_path_obj







if __name__ == '__main__':
    node = NodePDFToMD()
    init_state = {
        "pdf_path": r"D:\output\万用表RS-12的使用.pdf",  # pdf文件地址
        "local_dir": r"D:\output"  # 当前工作文档目录
    }
    result = node(init_state)
    logger.info(result)