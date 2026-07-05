import pytest
from backend.rag.chunker import chunk_text
from backend.rag.vector_store import vector_store

def test_chunk_text():
    sample_text = "Line 1\nLine 2\nLine 3\n" * 50
    chunks = chunk_text(sample_text, chunk_size=200, chunk_overlap=30)
    assert len(chunks) > 1
    assert all(len(c) > 0 for c in chunks)

def test_vector_store_add_and_search():
    vector_store.clear()
    chunks = [
        "Python is a high-level programming language used in machine learning.",
        "PostgreSQL is a powerful relational database system.",
        "Docker allows developers to package applications into containers."
    ]
    vector_store.add_chunks(chunks, file_path="/fake/test.txt", mtime=12345.0)
    
    results = vector_store.search("Which system handles relational databases?", top_k=1)
    assert len(results) == 1
    assert "PostgreSQL" in results[0]["chunk_text"]
