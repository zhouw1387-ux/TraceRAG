import json

from langchain.chat_models import init_chat_model

from app.core.config import LLMConfig, MilvusConfig
from app.core.logger import logger
from app.processors.query_process.base import NodeBase
from app.processors.query_process.state import QueryGraphState
from app.prompts.item_name_confirm_prompt import ITEM_NAME_EXTRACT_SYSTEM_PROMPT, ITEM_NAME_EXTRACT_TEMPLATE
from app.utils.get_bgem3_model import get_bgem3_embedding
from app.utils.json_format import json_format
from app.utils.llm_client import get_llm_client_recognize
from app.utils.milvus_client import get_reqs, hybrid_search
from app.utils.mongo_utils import get_recent_messages, save_chat_message


class NodeItemNameConfirm(NodeBase):
    """
    节点功能：确认用户问题中的核心商品名称。
    """

    # 覆盖基类的 name 属性，标识节点名称
    name: str = "node_item_name_confirm"

    def process(self, state: QueryGraphState):
        #1、拿到用户的原始问题和用户相关会话的最近10条历史记录
        session_id = state.get("session_id")
        original_query = state.get("original_query")
        if not session_id:
            logger.error("session_id不能为空")
            raise ValueError("session_id不能为空")

        if not original_query:
            logger.error("original_query不能为空")
            raise ValueError("original_query不能为空")

        #获取历史记录
        history_list = get_recent_messages(session_id)

        #把用户当前问的问题也要保存历史记录
        message_id = save_chat_message(session_id,"user",original_query)

        # 2、把历史记录和问题全部变成字符串交给大模型去识别商品名字，可能是多个
        history_context = ""
        for history in history_list:
            role = history.get("role")
            text = history.get("text")
            history_str = f"{role}:{text}\n"
            history_context += history_str

        print(history_context)
        llm  = get_llm_client_recognize()

        messages = [
            {"role":"system","content":ITEM_NAME_EXTRACT_SYSTEM_PROMPT},
            {"role":"user","content":ITEM_NAME_EXTRACT_TEMPLATE.format(history_text=history_context,original_query=original_query)}
        ]

        res = llm.invoke(input=messages)
        # print(res.content,type(res.content))


        res_dict = json.loads(res.content)
        item_names = res_dict.get("item_names",[]) #识别的商品名
        rewritten_query = res_dict.get("rewritten_query",original_query)#重写的问题
        print(item_names)
        print(rewritten_query)



        #3、拿模型识别的商品名，向量化从milvus的item_name表当中检索相似度高的商品名
        #   注意：要遍历模型识别的商品名，一个一个找
        #   每个模型识别的商品名，从milvus找到的也是多个商品名
        search_item_name_list = [] #从milvus当中检索到的所有商品名
        embeddings = get_bgem3_embedding(item_names)
        for idx,item_name in enumerate(item_names):
            dense_data = embeddings.get("dense")[idx]
            sparse_data = embeddings.get("sparse")[idx]

            #混合检索
            reqs = get_reqs(
                dense_data=[dense_data],
                sparse_data=[sparse_data],
                dense_anns_field="dense_vector",
                sparse_anns_field="sparse_vector",
            )

            res = hybrid_search(
                collection_name=MilvusConfig.item_name_collection,
                reqs=reqs,
                output_fields=["file_title","item_name"],
                ranker=(0.8,0.2)
            )

            print(json_format(res))
            if res:
                for item in res[0]:
                    search_item_name_list.append({
                        "score":item.get("distance"),
                        "search_item_name":item.get("entity").get("item_name"),
                        "oringin_item_name":item_name
                    })
        print(json_format(search_item_name_list))


















        #4、名称对齐 设置分数阈值，
        # 超过0.85代表就是确认的名字，
        # 0.85到0.6代表是可能的名字需要用户再次确认，
        # 0.6以下噪声不管需要用户重新提问

        #5、善后处理：处理历史记录 该保存保存，该修改修改

        return state


if __name__ == "__main__":

    # 模拟会话历史
    session_id = "test_001"
    save_chat_message(session_id, "user", "咨询下万用表。")
    save_chat_message(session_id, "assistant", "您好。请问是哪个型号")
    save_chat_message(session_id, "user", "rs-12")
    save_chat_message(session_id, "assistant", "具体有什么问题呢？")

    # 初始化图状态
    init_state = {
        "session_id": "test_001",
        "original_query": "咋用"
    }

    # 创建节点对象
    node_item_name_confirm = NodeItemNameConfirm()
    # 执行节点的单元测试
    result = node_item_name_confirm(init_state)
    # 将返回的图状态进行json序列化
    logger.info(json_format(result))
