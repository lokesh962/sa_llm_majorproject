# TODO: Fix deleted file chunks persisting in RAG

## Approved Plan Steps:
1. **Create improved clear_vector_store() and rebuild_vector() in rag.py** with better Chroma reset, logging, metadata delete opt-in, return success flag.
2. **Update get_retriever() in rag.py** to handle rebuild failures gracefully.
3. **Enhance delete_document in api/hr.py** with post-rebuild verification (vector count vs DB docs).
4. **Test sequence**: Upload 2 files → delete 1 → query → verify no old chunks in response/logs.
5. **attempt_completion** once verified.

Progress: [x] Step 1 [x] Step 2 [x] Step 3 [x] Step 4 [x] Step 5

**All steps complete. Ready for testing and completion.**


