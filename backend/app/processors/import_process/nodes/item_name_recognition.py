import json

from pymilvus import DataType

from app.core.config import RecognizeConfig, MilvusConfig
from app.core.logger import logger
from app.processors.import_process.base import NodeBase
from app.processors.import_process.state import ImportGraphState
from app.prompts.import_prompt import ITEM_NAME_SYSTEM_PROMPT, ITEM_NAME_USER_PROMPT_TEMPLATE
from app.utils.get_bgem3_model import get_bgem3_embedding
from app.utils.json_format import json_format
from app.utils.llm_client import get_llm_client_recognize
from app.utils.milvus_client import get_milvus_client


class NodeItemNameRecognition(NodeBase):
    """
    主体识别节点：主体识别与标签提取
    """

    name = "node_item_name_recognition"

    def process(self, state: ImportGraphState):
        chunk_k_str, chunks, file_title = self.get_chunk_k_str(state)
        item_name = self.get_item_name(chunk_k_str, file_title)
        self.insert_item_name(item_name,file_title)

        with open(r"D:\output\万用表RS-12的使用\item_name_chunks2.json", "w", encoding="utf-8") as f:
            json.dump(chunks, f, ensure_ascii=False, indent=4)
        return {
            "chunks": chunks,
        }

    def get_chunk_k_str(self,state):
        chunks = state.get("chunks")
        file_title = state.get("file_title")
        if not chunks:
            logger.error("chunks不能为空")
            raise Exception("chunks不能为空")
        chunk_k_list = chunks[:RecognizeConfig.chunk_num]
        chunk_k_str = ''
        max_length = RecognizeConfig.max_length
        for idx,chunk in enumerate(chunk_k_list):
            title = chunk.get("title")
            content = chunk.get("content")
            chunk_str = f"[切片:{idx}]\n[文件名:{file_title}]\n[标题:{title}]\n[内容:{content}]\n"
            chunk_k_str += chunk_str
            if len(chunk_k_str) > max_length:
                chunk_k_str = chunk_k_str[:max_length]
                break
        return chunk_k_str,chunks,file_title

    def get_item_name(self, chunk_k_str, file_title):
        llm = get_llm_client_recognize()
        message = [
            {"role":"system","content":ITEM_NAME_SYSTEM_PROMPT},
            {"role":"user","content":ITEM_NAME_USER_PROMPT_TEMPLATE.format(file_title=file_title, context=chunk_k_str)},
        ]
        res = llm.invoke(message)
        item_name = res.content.replace("\n", "").replace("\t", "").replace(" ", "")
        if not item_name:
            item_name = file_title
        return item_name

    def insert_item_name(self, item_name,file_title):
        milvus_client = get_milvus_client()
        collection_name = MilvusConfig.item_name_collection
        if not milvus_client.has_collection(collection_name):
            schema = milvus_client.create_schema(
                auto_id=True,
            )
            schema.add_field(
                field_name="id",
                datatype=DataType.INT64,
                is_primary=True
            ).add_field(
                field_name="item_name",
                datatype=DataType.VARCHAR,
                max_length=500
            ).add_field(
                field_name="file_title",
                datatype=DataType.VARCHAR,
                max_length=500
            ).add_field(
                field_name="dense_vector",
                datatype=DataType.FLOAT_VECTOR,
                dim=1024
            ).add_field(
                field_name="sparse_vector",
                datatype=DataType.SPARSE_FLOAT_VECTOR,
            )
            index_params = milvus_client.prepare_index_params()
            index_params.add_index(
                index_name="dense_vector_index",
                index_type="IVF_FLAT",  # 索引类型,不同类型索引查找效率不同
                field_name="dense_vector",
                metric_type="COSINE",  # 相似度算法
                params={
                    "nlist": 128,  # 把数据分成桶的数量
                    "nprobe": 10,  # 根据问题的向量中心点,找离他近的多少个桶
                }
            )
            index_params.add_index(
                index_name="sparse_vector_index",
                index_type="SPARSE_INVERTED_INDEX",
                field_name="sparse_vector",
                metric_type="IP"
            )
            milvus_client.create_collection(
                collection_name=collection_name,
                schema=schema,
                index_params=index_params
            )
        embeddings = get_bgem3_embedding([item_name])
        milvus_client.load_collection(collection_name)
        file_title = file_title.replace("\\", "\\\\").replace("\'", "\\'").replace('\"', '\\"')
        filter = f"file_title == '{file_title}'"
        milvus_client.delete(
            collection_name=collection_name,
            filter=filter
        )
        data = {
            "item_name": item_name,
            "file_title": file_title,
            "dense_vector": embeddings.get("dense")[0],
            "sparse_vector": embeddings.get("sparse")[0]
        }
        milvus_client.insert(
            collection_name=collection_name,
            data=data
        )








if __name__ == '__main__':
    node = NodeItemNameRecognition()
    with open(r"D:\output\万用表RS-12的使用\split_chunks.json","r",encoding="utf-8") as f:
        chunks = json.load(f)
        # 将json文件直接转为python的数据类型

    init_state = {
        "chunks": chunks,
        "file_title":"万用表RS-12的使用"
    }
    result = node(init_state)
    logger.info(json_format(result))



