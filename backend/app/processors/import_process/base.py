from abc import ABC, abstractmethod
from app.core.logger import logger

class NodeBase(ABC):
    name = "node_base"
    def __init__(self):
        if self.name == "node_base":
            raise ValueError(f"子类{self.__class__.__name__}必须重命名")

    def __call__(self,state):
        try:
            logger.info(f"{self.name}节点开始执行")
            result = self.process(state)
            logger.info(f"{self.name}节点结束执行")
            return result
        except Exception as e:
            logger.error(f"执行失败")
            raise e
    @abstractmethod
    def process(self,state):
        pass

