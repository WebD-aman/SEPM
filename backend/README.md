# Backend Notes\n\nThe canonical installation, configuration, execution and testing instructions are in `../README.md`. This file is retained as a brief backend-specific architecture note; follow the package-level README for the current submission workflow.\n

## Backend hardening notes
- Blocking model, vector database, OCR and external API work is offloaded from async request handlers.
- CORS is restricted to `CORS_ORIGINS`; add the deployed frontend origin as a comma-separated value in the backend environment.
- Uploads are limited by `MAX_UPLOAD_MB` (10 MB by default). Extracted RAG documents are also bounded by `MAX_DOCUMENT_CHARS`.
- Image OCR runs locally through Tesseract; install the Tesseract executable and ensure it is available on `PATH`.
- Groq credentials are required only by AI endpoints; Pinecone credentials are required only for document RAG.
- Configure `GROQ_MODEL` explicitly if your Groq account uses a different supported model.
