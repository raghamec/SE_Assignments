from dotenv import load_dotenv
import os   
from pathlib import Path
from crewai.tools import tool
from langchain_community.document_loaders import TextLoader
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

TXT_FILE_PATH = Path("./data/support_docs.txt")
FAISS_INDEX_DIR = Path("./data/faiss_txt_index")

load_dotenv()  # Load environment variables from .env file

def load_faiss_index(txt_path: Path = TXT_FILE_PATH, force_rebuild: bool = False) -> FAISS:
    """Load a saved FAISS index from disk, or build one from the .txt file."""
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

    if FAISS_INDEX_DIR.exists() and not force_rebuild:
        return FAISS.load_local(
            str(FAISS_INDEX_DIR),
            embeddings,
            allow_dangerous_deserialization=True,
        )

    if not txt_path.exists():
        raise FileNotFoundError(f"Text file not found: {txt_path.resolve()}")

    loader = TextLoader(str(txt_path), encoding="utf-8")
    documents = loader.load()

    splitter = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=60)
    chunks = splitter.split_documents(documents)

    vectorstore = FAISS.from_documents(chunks, embeddings)
    vectorstore.save_local(str(FAISS_INDEX_DIR))
    return vectorstore


@tool("TXT Knowledge Base Search")
def rag_search_tool(query: str) -> str:
    """Search the customer support .txt knowledge base for relevant information."""
    vectorstore = load_faiss_index()
    docs = vectorstore.similarity_search(query, k=3)

    if not docs:
        return "No relevant information found in the text document."

    return "\n---\n".join(doc.page_content for doc in docs)

