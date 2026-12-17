from langgraph.constants import END
from langgraph.graph import StateGraph

from app.core.logger import logger
from app.processors.import_process.nodes.document_split import NodeDocumentSplit
from app.processors.import_process.nodes.embedding import NodeBGEEmbedding
from app.processors.import_process.nodes.entry import NodeEntry
from app.processors.import_process.nodes.impory_milvus import NodeImportMilvus
from app.processors.import_process.nodes.item_name_recognition import NodeItemNameRecognition
from app.processors.import_process.nodes.md_image import NodeMDImg
from app.processors.import_process.nodes.others_to_md import NodePDFToMD

from app.processors.import_process.state import ImportGraphState





class MainGraphRunner:
    def __init__(self):
        self.builder = StateGraph(state_schema=ImportGraphState)
        self.add_nodes()
        self.add_edges()
        self.graph = None

    def add_nodes(self):
        self.builder.add_node(NodeEntry.name,NodeEntry())
        self.builder.add_node(NodePDFToMD.name,NodePDFToMD())
        self.builder.add_node(NodeMDImg.name,NodeMDImg())
        self.builder.add_node(NodeDocumentSplit.name,NodeDocumentSplit())
        self.builder.add_node(NodeItemNameRecognition.name,NodeItemNameRecognition())
        self.builder.add_node(NodeBGEEmbedding.name,NodeBGEEmbedding())
        self.builder.add_node(NodeImportMilvus.name,NodeImportMilvus())

    def add_edges(self):
        self.builder.set_entry_point(NodeEntry.name)
        self.builder.add_conditional_edges(NodeEntry.name, self.after_entry_router)
        self.builder.add_edge(NodePDFToMD.name, NodeMDImg.name)
        self.builder.add_edge(NodeMDImg.name, NodeDocumentSplit.name)
        self.builder.add_edge(NodeDocumentSplit.name, NodeItemNameRecognition.name)
        self.builder.add_edge(NodeItemNameRecognition.name, NodeBGEEmbedding.name)
        self.builder.add_edge(NodeBGEEmbedding.name, NodeImportMilvus.name)
        self.builder.add_edge(NodeImportMilvus.name, END)

    def after_entry_router(self,state):
        is_md_read_enabled = state.get("is_md_read_enabled")
        is_pdf_read_enabled = state.get("is_pdf_read_enabled")
        if is_md_read_enabled:
            return NodeMDImg.name
        elif is_pdf_read_enabled:
            return NodePDFToMD.name
        else:
            return END

    def run(self,state):
        if self.graph is None:
            self.graph = self.builder.compile()
        return self.graph.invoke(state)

    @classmethod
    def create_and_run(cls,state):
        return cls().run(state)

if __name__ == '__main__':
    init_state = {
        "local_file_path": r"D:\output\万用表RS-12的使用.pdf",
        "local_dir": r"D:\output"
    }
    result = MainGraphRunner.create_and_run(init_state)
    logger.info(result)
