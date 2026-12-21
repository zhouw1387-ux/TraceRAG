from typing import List

from pymilvus.model.hybrid import BGEM3EmbeddingFunction

from app.core.config import BGEM3Config

bgem3_model = None
def get_bgem3_model():
    global bgem3_model
    if not bgem3_model:
        bgem3_model = BGEM3EmbeddingFunction(
            model_name = BGEM3Config.bge_m3_path,
            device = BGEM3Config.bge_device,
            use_fp16 = BGEM3Config.bge_fp16
        )
    return bgem3_model

def get_bgem3_embedding(text_list:List):
    model = get_bgem3_model()
    result = model.encode_documents(text_list)
    return {
        "dense": [item.tolist() for item in result.get("dense")],
        "sparse": [dict(zip(item.indices.tolist(), item.data.tolist())) for item in result.get("sparse")]  # 整理好的字典列表
    }


if __name__ == '__main__':
    text_list = ['我是帅哥','我是美女']
    result = get_bgem3_embedding(text_list)
    print(result)

