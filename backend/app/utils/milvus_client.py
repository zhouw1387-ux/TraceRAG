from pymilvus import MilvusClient, AnnSearchRequest, WeightedRanker

from app.core.config import MilvusConfig

milvus_client = None
def get_milvus_client():
    global milvus_client
    if not milvus_client:
        milvus_client = MilvusClient(
            uri=MilvusConfig.milvus_url
        )
    return milvus_client

def get_reqs(
        dense_data,
        sparse_data,
        dense_anns_field,
        sparse_anns_field,
        limit=10,
        dense_params=None,
        sparse_params=None,
        expr=None
):
    if dense_params is None:
        dense_params = {
            "metric_type": "COSINE"
        }
    if sparse_params is None:
        sparse_params = {
            "metric_type": "IP"
        }
    dense_req = AnnSearchRequest(
        data=dense_data,  # 问题的稠密向量
        anns_field=dense_anns_field,  # 找的milvus表哪个字段
        limit=limit,  # 最后拿几条
        param=dense_params,  # 相似度算法
        expr=expr  # 搜索的时候可以根据这个条件做过滤筛选 一般是标量
    )
    sparse_req = AnnSearchRequest(
        data = sparse_data,
        anns_field=sparse_anns_field,
        limit=limit,
        param=sparse_params,
        expr=expr
    )
    return [dense_req, sparse_req]

def hybrid_search(collection_name,reqs,limit=10,output_fields=None,ranker=(0.5,0.5)):
    weighted_ranker = WeightedRanker(*ranker)
    milvus_client = get_milvus_client()
    res = milvus_client.hybrid_search(
        collection_name=collection_name,
        reqs=reqs,
        limit=limit,
        output_fields=output_fields,
        ranker=weighted_ranker
    )
    return res
