import time

from bson import ObjectId
from pymongo import MongoClient

from app.core.config import MongoConfig

mongo_client = None
#单例获取mongo的连接对象
def get_mongo_client():
    global mongo_client
    if mongo_client is None:
        mongo_client = MongoClient(MongoConfig.mongo_url)
    return mongo_client


mongo_tool = None
def get_mongo_tool():
    global mongo_tool
    if mongo_tool is None:
        mongo_client = get_mongo_client()
        db = mongo_client[MongoConfig.mongo_db_name]
        mongo_tool = db["   "]
        mongo_tool.create_index([("session_id",1),("ts",-1)])
        #1后期session_id为条件查找索引生效
        #2以session_id和ts为条件查找索引页生效
        #3单独以ts查找不生效，其余都不生效
    return mongo_tool #拿到表对象


#下面就得根据获取到的表对象，进行封装数据操作的工具函数  增删改查 都对应一个工具函数
# clear_history清空某个session_id的所有消息
def clear_history(session_id):
    mongo_tool = get_mongo_tool()
    mongo_tool.delete_many({"session_id": session_id})


# get_recent_messages 根据session_id获取最近的n条消息
def get_recent_messages(session_id,limit=10):
    mongo_tool = get_mongo_tool()
    result = mongo_tool.find({"session_id": session_id}).sort("ts", -1).limit(limit)
    print(result)
    return list(result) #result拿到的是一个游标对象cursor，如果想要获取到数据得自己手动强转


# save_chat_message保存历史记录（根据id决定是添加还是修改）
# 如果传递过来的参数当中有id,那么就是修改
# 如果传递过来的参数当中没有id,那么就是添加
# 全量添加和修改
def save_chat_message(session_id,role,text,rewritten_query=None,item_names=None,ts=None,message_id=None):
    mongo_tool = get_mongo_tool()
    if message_id:
        #修改
        result = mongo_tool.update_one(
            {"_id":message_id},
            {
                "$set":{
                    "session_id": session_id,
                    "role": role,
                    "text": text,
                    "rewritten_query": rewritten_query,
                    "item_names": item_names,
                    "ts": ts or time.time(),
                }
            }
        )
    else:
        #添加
        result = mongo_tool.insert_one(
            {
                "session_id": session_id,
                "role": role,
                "text": text,
                "rewritten_query": rewritten_query,
                "item_names": item_names,
                "ts": ts or time.time(),
            }
        )
        return result.inserted_id #返回入库自增的id,后期新增一条记录，我们需要把这条最新的记录id保存到state



if __name__ == '__main__':
    pass
    # session_id = "test_001"
    # save_chat_message(session_id, "user", "咨询下烫金机aaaa。",message_id= ObjectId('6b28c77d33bc5d86e23627ad'))

    # result = get_recent_messages(session_id)
    # print(result)

    # clear_history(session_id)












