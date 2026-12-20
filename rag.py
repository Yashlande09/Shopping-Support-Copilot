import os
import hashlib
import re
from pathlib import Path
from dotenv import load_dotenv
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_core.embeddings import Embeddings

# Load environment variables from .env file
load_dotenv()

DATA_PATH = Path(__file__).resolve().parent / "data" / "policies"



class HashEmbeddings(Embeddings):
    """Create deterministic, dependency-free embeddings for policy text."""

    def __init__(self, dimensions=384):
        self.dimensions = dimensions

    def _embed(self, text):
        vector = [0.0] * self.dimensions
        tokens = re.findall(r"[a-z0-9]+", text.lower())
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimensions
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[index] += sign

        norm = sum(value * value for value in vector) ** 0.5
        if norm:
            vector = [value / norm for value in vector]
        return vector

    def embed_documents(self, texts):
        return [self._embed(text) for text in texts]

    def embed_query(self, text):
        return self._embed(text)

    def __call__(self, text):
        return self.embed_query(text)

def create_vector_store():
    documents = []
    # 1. Load policy documents
    for file_path in DATA_PATH.glob("*.txt"):
        loader = TextLoader(str(file_path), encoding="utf-8")
        documents.extend(loader.load())

    # 2. Split documents into smaller chunks
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50
        )
    chunks = splitter.split_documents(documents)

    # 3. Create embeddings for the chunks
    embeddings = HashEmbeddings()

    # 4. Create a FAISS vector store from the embeddings
    vector_store = FAISS.from_documents(chunks, embeddings)

    return vector_store
    

def retrieve_documents(query, vector_store, top_k=5):
    # Retrieve the top k relevant documents based on the query
    relevant_docs = vector_store.similarity_search(query, k=top_k)
    return relevant_docs


# Testing code (uncomment to run)
# question = "What is the return policy for online purchases?"
# # Create the vector store
# vector_store = create_vector_store()
# # Retrieve relevant documents based on the question
# relevant_documents = retrieve_documents(question, vector_store)
# for result in relevant_documents:
#     print("Source Document:", result.metadata.get("source", "Unknown"))
#     print("Content:", result.page_content)


def get_context(vector_store, query, top_k=5):
    # Retrieve relevant documents based on the query
    relevant_docs = retrieve_documents(query, vector_store, top_k)
    context_parts = []
    sources = []
    for doc in relevant_docs:
        source = os.path.basename(doc.metadata.get("source", "Unknown"))
        context_parts.append(doc.page_content)
        sources.append(source)

    context = "\n\n".join(context_parts)
    unique_sources = list(dict.fromkeys(sources))
    return context, unique_sources