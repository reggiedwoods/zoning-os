"""Downloads the embedding model at image build, so containers never fetch at runtime."""

from fastembed import TextEmbedding

TextEmbedding("BAAI/bge-small-en-v1.5")
