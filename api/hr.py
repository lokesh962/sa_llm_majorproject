from fastapi import APIRouter, UploadFile, File, HTTPException
import os

from database import SessionLocal
from model import Document
from rag import rebuild_vector, vector

router = APIRouter()
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")

@router.post("/upload")
def upload(file: UploadFile = File(...)):
    os.makedirs(DATA_DIR, exist_ok=True)

    filename = os.path.basename(file.filename)
    file_path = os.path.join(DATA_DIR, filename)
    file.file.seek(0)
    contents = file.file.read()
    with open(file_path, "wb") as f:
        f.write(contents)

    db = SessionLocal()
    existing = db.query(Document).filter(Document.filename == file.filename).first()
    if not existing:
        db.add(
            Document(
                filename=file.filename,
                uploaded_by="hr"
            )
        )
        db.commit()
    db.close()

    try:
        import rag
        rag.vector = rebuild_vector()  # rebuild full index to avoid stale docs
    except Exception as e:
        print("Failed to rebuild vector after upload:", e)

    return {"message": "Uploaded successfully"}

@router.get("/documents")
def list_documents():
    db = SessionLocal()
    documents = db.query(Document).order_by(Document.upload_time.desc()).all()
    db.close()

    docs = []
    for doc in documents:
        file_path = os.path.join(DATA_DIR, os.path.basename(doc.filename))
        size = None
        if os.path.exists(file_path):
            size = os.path.getsize(file_path)
        docs.append({
            "filename": doc.filename,
            "uploaded_by": doc.uploaded_by,
            "upload_time": doc.upload_time.isoformat(),
            "size": size
        })

    return docs

@router.post("/rebuild")
def rebuild_index():
    try:
        import rag
        rag.vector = rebuild_vector()
        return {"message": "Index rebuilt successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/documents/{filename}")
def delete_document(filename: str):
    db = SessionLocal()
    document = db.query(Document).filter(Document.filename == filename).first()
    if not document:
        db.close()
        raise HTTPException(status_code=404, detail="Document not found")

    file_path = os.path.join(DATA_DIR, os.path.basename(document.filename))
    if os.path.exists(file_path):
        os.remove(file_path)

    db.delete(document)
    db.commit()
    db.close()

    try:
        import rag
        print(f"[HR] Deleting document '{filename}', triggering rebuild...")
        success = rag.rebuild_vector(delete_source_filename=filename)
        if success:
            print(f"[HR] SUCCESS: Vector rebuilt after deleting '{filename}'")
        else:
            print(f"[HR] WARNING: Vector rebuild FAILED after deleting '{filename}'")
            # Query remaining docs count for verification
            remaining_db_docs = db.query(Document).count()
            print(f"[HR] Remaining DB docs: {remaining_db_docs}")
            if rag.vector:
                vec_count = rag.vector._collection.count()
                print(f"[HR] Current vector chunk count: {vec_count}")
                if vec_count > remaining_db_docs * 10:  # rough estimate: ~10 chunks/doc
                    print(f"[HR] POTENTIAL ISSUE: Vector chunks ({vec_count}) >> DB docs ({remaining_db_docs})")
        return {"message": "Document deleted successfully", "rebuild_success": success}
    except Exception as e:
        print(f"[HR] ERROR rebuilding vector after delete '{filename}':", e)
        return {"message": "Document deleted but vector rebuild failed", "error": str(e)}
