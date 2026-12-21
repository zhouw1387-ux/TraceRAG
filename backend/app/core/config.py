import os
import re

from dotenv import load_dotenv

env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.env"))
load_dotenv(dotenv_path=env_path, override=True)

class MineruConfig:
    mineru_token = os.getenv("MINERU_TOKEN")

class PdfToMdConfig:
    max_attempt_time = 120
    sleep_time = 2

class MdImageConfig:
    image_extensions = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}
    len_of_context = 200
    @classmethod
    def get_pattern(cls,image_name):
        pattern = re.compile(r"!\[.*?\]\(.*?" + re.escape(image_name) + r"\)")
        return pattern

class LLMConfig:
    openai_api_key = os.getenv('OPENAI_API_KEY')
    openai_api_base = os.getenv('OPENAI_API_BASE')
    llm_default_model = os.getenv('LLM_DEFAULT_MODEL')
    llm_default_temperature = float(os.getenv('LLM_DEFAULT_TEMPERATURE'))
    vl_model = os.getenv('VL_MODEL')
    item_model = os.getenv('ITEM_MODEL')

class MinioConfig:
    minio_endpoint = os.getenv('MINIO_ENDPOINT') # 服务端地址
    minio_access_key = os.getenv('MINIO_ACCESS_KEY')
    minio_secret_key = os.getenv('MINIO_SECRET_KEY')
    minio_bucket_name = os.getenv('MINIO_BUCKET_NAME')
    minio_img_dir = os.getenv('MINIO_IMG_DIR')

class BGEM3Config:
    bge_m3_path = os.getenv('BGE_M3_PATH')
    bge_m3 = os.getenv('BGE_M3')
    bge_device = os.getenv('BGE_DEVICE')
    bge_fp16 = os.getenv('BGE_FP16') in ["True","true","1","on"]

class MilvusConfig:
    milvus_url = os.getenv("MILVUS_URL")
    # 知识库切片集合名
    chunks_collection = os.getenv("CHUNKS_COLLECTION")
    # 商品名称集合名
    item_name_collection =os.getenv("ITEM_NAME_COLLECTION")

class RecognizeConfig:
    chunk_num = 10
    max_length = 10000

class MongoConfig:
    mongo_url = os.getenv('MONGO_URL')
    mongo_db_name = os.getenv('MONGO_DB_NAME')
