from langchain_community.document_loaders import (
    PyPDFLoader, Docx2txtLoader, CSVLoader, TextLoader
)
import os
import shutil

try:
    import openpyxl
except ImportError:
    openpyxl = None

try:
    import pandas as pd
except ImportError:
    pd = None

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
VECTOR_DIR = os.path.join(BASE_DIR, "vector")


# -------------------------------
# Document Loader
# -------------------------------
def load_documents(file_path):

    lower_path = file_path.lower()

    if lower_path.endswith(".pdf"):
        loader = PyPDFLoader(file_path)

    elif lower_path.endswith(".docx"):
        loader = Docx2txtLoader(file_path)

    elif lower_path.endswith(".csv"):
        loader = CSVLoader(file_path)

    elif lower_path.endswith(".txt"):
        loader = TextLoader(file_path)

    elif lower_path.endswith(".xlsx") or lower_path.endswith(".xls"):
        if openpyxl is None and pd is None:
            return []

        docs = []
        from langchain.schema import Document

        if lower_path.endswith(".xlsx") and openpyxl is not None:
            try:
                workbook = openpyxl.load_workbook(file_path, data_only=True)
            except Exception:
                workbook = None

            if workbook is not None:
                for sheet_name in workbook.sheetnames:
                    sheet = workbook[sheet_name]
                    rows = []
                    for row in sheet.iter_rows(values_only=True):
                        row_text = " | ".join([str(cell) if cell is not None else "" for cell in row])
                        rows.append(row_text)
                    text = "\n".join(rows)
                    docs.append(Document(page_content=text, metadata={"source": file_path, "sheet": sheet_name}))
                return docs

        if pd is not None:
            try:
                sheets = pd.read_excel(file_path, sheet_name=None)
            except Exception:
                sheets = None

            if sheets:
                for sheet_name, df in sheets.items():
                    text = df.astype(str).fillna("").apply(lambda row: " | ".join(row), axis=1).str.cat(sep="\n")
                    docs.append(Document(page_content=text, metadata={"source": file_path, "sheet": sheet_name}))
                return docs

        return []

    docs = loader.load()

    for d in docs:
        d.metadata["source"] = file_path

    return docs


# -------------------------------
# Load all documents
# -------------------------------

def get_latest_document_path():
    try:
        from database import SessionLocal
        from model import Document

        db = SessionLocal()
        latest_doc = db.query(Document).order_by(Document.upload_time.desc()).first()
        db.close()
        if latest_doc:
            path = os.path.join(DATA_DIR, latest_doc.filename)
            if os.path.exists(path):
                return path
    except Exception as e:
        print("Failed to load latest document from DB:", e)

    if not os.path.exists(DATA_DIR):
        return None

    files = [os.path.join(DATA_DIR, f) for f in os.listdir(DATA_DIR)]
    files = [f for f in files if os.path.isfile(f)]
    if not files:
        return None
    return max(files, key=os.path.getmtime)


def get_document_path(filename):
    if not filename:
        return None
    filename = os.path.basename(filename)
    path = os.path.join(DATA_DIR, filename)
    return path if os.path.exists(path) else None


def load_all_documents(latest_only=False, source_file=None):

    documents = []

    if not os.path.exists(DATA_DIR):
        return documents

    if source_file:
        document_path = get_document_path(source_file)
        if document_path:
            documents.extend(load_documents(document_path))
        return documents

    if latest_only:
        latest_file = get_latest_document_path()
        if latest_file:
            documents.extend(load_documents(latest_file))
        return documents

    for file in os.listdir(DATA_DIR):
        path = os.path.join(DATA_DIR, file)
        documents.extend(load_documents(path))

    return documents


# -------------------------------
# Chunking
# -------------------------------
from langchain_text_splitters import RecursiveCharacterTextSplitter

splitter = RecursiveCharacterTextSplitter(
    chunk_size=800,
    chunk_overlap=200,
    add_start_index=True
)


# -------------------------------
# Embeddings
# -------------------------------
from langchain_community.vectorstores import Chroma

embed = None
try:
    from langchain_ollama import OllamaEmbeddings
    embed = OllamaEmbeddings(model="nomic-embed-text")
except Exception as e:
    print("Ollama embeddings unavailable:", e)


# -------------------------------
# Build / Rebuild Vector
# -------------------------------
def load_vector():
    # Don't load from persistence to avoid stale data
    return None


def clear_vector_store():
    global vector
    print("[RAG] Clearing vector store...")
    if vector is not None:
        try:
            if hasattr(vector, 'delete_collection'):
                vector.delete_collection()
            if hasattr(vector, '_client'):
                vector._client.close()
            print("[RAG] Closed existing vector client")
        except Exception as e:
            print('clear_vector_store: failed to close client/collection', e)
        vector = None

    # Remove any persistent dir remnants
    if os.path.exists(VECTOR_DIR):
        try:
            shutil.rmtree(VECTOR_DIR)
            print("[RAG] Removed VECTOR_DIR")
        except Exception as e:
            print('clear_vector_store: rmtree failed, manual cleanup', e)
            for root, dirs, files in os.walk(VECTOR_DIR, topdown=False):
                for file in files:
                    try:
                        os.remove(os.path.join(root, file))
                    except:
                        pass
                for dir in dirs:
                    try:
                        os.rmdir(os.path.join(root, dir))
                    except:
                        pass
            try:
                os.rmdir(VECTOR_DIR)
            except:
                pass


def rebuild_vector(delete_source_filename=None, latest_only=False, source_file=None):
    global vector
    print(f"[RAG] Rebuilding vector (delete_source={delete_source_filename}, latest={latest_only}, source_file={source_file})")

    if embed is None:
        print("[RAG] Embed unavailable")
        return False

    # First clear any existing
    clear_vector_store()

    # Load docs (excludes deleted file since not in data/)
    documents = load_all_documents(latest_only=latest_only, source_file=source_file)
    print(f"[RAG] Loaded {len(documents)} documents")
    doc_sources = list(set(d.metadata.get('source', 'unknown') for d in documents))
    print(f"[RAG] Sources: {doc_sources}")

    if not documents:
        vector = None
        print("[RAG] No documents, vector=None")
        return False

    chunks = splitter.split_documents(documents)
    print(f"[RAG] Created {len(chunks)} chunks")

    try:
        # Fresh in-memory Chroma
        vector = Chroma.from_documents(
            chunks,
            embed,
            persist_directory=None,
            collection_name="enterprise_docs"  # Consistent name
        )
        num_ids = vector._collection.count()
        print(f"[RAG] SUCCESS: Fresh vector created with {num_ids} chunks from {len(doc_sources)} sources")
        return True
    except Exception as e:
        print(f"[RAG] FAILED Chroma.from_documents: {e}")
        import traceback
        traceback.print_exc()
        vector = None
        return False


# Initial vector - don't preload to avoid staleness
vector = None


# -------------------------------
# Retriever
# -------------------------------
def get_retriever(latest_only=False, source_file=None, delete_source_filename=None):
    global vector

    success = rebuild_vector(delete_source_filename=delete_source_filename, latest_only=latest_only, source_file=source_file)
    if not success:
        print("[RAG] get_retriever: rebuild failed, no retriever")
        return None

    return vector.as_retriever(
        search_type="similarity",
        search_kwargs={"k": 5}
    )


# -------------------------------
# Cosien Similarity
# -------------------------------
import numpy as np

def rerank(query, docs):

    if embed is None:
        return docs

    query_embedding = embed.embed_query(query)

    scored = []

    for doc in docs:
        doc_embedding = embed.embed_query(doc.page_content)

        score = np.dot(query_embedding, doc_embedding) / (
            np.linalg.norm(query_embedding) *
            np.linalg.norm(doc_embedding)
        )

        scored.append((score, doc))

    ranked = sorted(scored, key=lambda x: x[0], reverse=True)

    return [doc for _, doc in ranked[:3]]


# -------------------------------
# Prompt
# -------------------------------
prompt = """
You are an enterprise assistant.

Use ONLY the provided context.
If answer is not in context, say:
"I don't have enough information from documents."

Context:
{context}

Question:
{question}

Answer:
"""


# -------------------------------
# LLM
# -------------------------------
from dotenv import load_dotenv
load_dotenv()

llm = None
try:
    from langchain_ollama import OllamaLLM
    llm = OllamaLLM(
        model="llama3.2",  # or whatever model user has
        temperature=0
    )
except Exception as e:
    print("LLM unavailable:", e)


# -------------------------------
# RAG Pipeline
# -------------------------------
import re

# -------------------------
# Conversation Memory
# -------------------------
chat_history = []


def clean_response(text):
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


def rag_pipeline(query, latest_only=False, source_file=None):

    global chat_history

    SYSTEM_PROMPT = """
You are an enterprise knowledge assistant.
Answer concisely and professionally.
Use ONLY the provided context from documents.
Do NOT use conversation history for document queries.
Do NOT show reasoning.
Do NOT output <think> tags.
Return only the final answer.
"""

    # For document queries, don't use chat history to avoid stale information
    # Chat history is only used for conversational follow-ups
    history_text = ""

    retriever = get_retriever(latest_only=latest_only, source_file=source_file)

    # -------------------------
    # helper for fallback
    # -------------------------
    def no_model_response():
        return (
            "The AI model is currently unavailable. "
            "Please ensure Ollama is installed and running."
        )

    def llm_fallback():
        if llm is None:
            return no_model_response()

        response = llm.invoke(
            f"""
{SYSTEM_PROMPT}

Conversation History:
{history_text}

User: {query}
"""
        )

        return clean_response(response.content)

    # -------------------------
    # no retriever / no docs
    # -------------------------
    if retriever is None:
        answer = "I don't have enough information from documents."
        chat_history.append({"role": "user", "content": query})
        chat_history.append({"role": "assistant", "content": answer})
        chat_history[:] = chat_history[-10:]
        return answer, []

    docs = retriever.get_relevant_documents(query)

    if not docs:
        answer = "I don't have enough information from documents."
        chat_history.append({"role": "user", "content": query})
        chat_history.append({"role": "assistant", "content": answer})
        chat_history[:] = chat_history[-10:]
        return answer, []

    # -------------------------
    # RAG
    # -------------------------
    docs = rerank(query, docs)

    context = "\n\n".join([d.page_content for d in docs])

    def _extract_llm_text(result):
        if isinstance(result, str):
            return result
        if hasattr(result, "content"):
            return result.content
        if hasattr(result, "text"):
            return result.text
        if hasattr(result, "result"):
            return result.result
        return str(result)

    if llm is None:
        answer = (
            "The AI model is currently unavailable. "
            "Please ensure Ollama is installed and running."
        )
    else:
        try:
            response = llm.invoke(
                f"""
{SYSTEM_PROMPT}

Conversation History:
{history_text}

Use the following context to answer.

Context:
{context}

Question:
{query}
"""
            )
            answer = clean_response(_extract_llm_text(response))
        except Exception as e:
            print("LLM invocation failed:", e)
            answer = (
                "The AI model is currently unavailable. "
                "Please ensure Ollama is installed and running."
            )

    chat_history.append({"role": "user", "content": query})
    chat_history.append({"role": "assistant", "content": answer})

    chat_history[:] = chat_history[-10:]

    sources = [
        {
            "source": d.metadata.get("source"),
            "content": d.page_content[:200]
        }
        for d in docs
    ]

    return answer, sources