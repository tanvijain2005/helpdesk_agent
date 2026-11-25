"""Pytest configuration and environment setup."""

# Pre-import faiss before other libraries load OpenMP / ONNX runtimes on Windows
import faiss  # noqa: F401

