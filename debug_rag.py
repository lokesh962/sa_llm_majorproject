import os, sys
sys.path.insert(0, os.getcwd())
import rag
print('DATA_DIR', rag.DATA_DIR)
print('VECTOR_DIR', rag.VECTOR_DIR)
print('embed available', rag.embed is not None)
print('DATA exists', os.path.exists(rag.DATA_DIR))
files = [f for f in os.listdir(rag.DATA_DIR) if os.path.isfile(os.path.join(rag.DATA_DIR, f))]
print('files', files)
docs = rag.load_all_documents(latest_only=True)
print('latest docs count', len(docs))
for d in docs[:3]:
    print('doc source=', d.metadata.get('source'))
    print('doc len=', len(d.page_content))
    print('doc preview=', repr(d.page_content[:200]))
ret = rag.get_retriever(latest_only=True)
print('retriever', ret is not None)
if ret:
    q = 'student marks'
    gd = ret.get_relevant_documents(q)
    print('retrieved count', len(gd))
    for d in gd[:3]:
        print('retrieved source=', d.metadata.get('source'))
        print('retrieved len=', len(d.page_content))
        print('retrieved preview=', repr(d.page_content[:200]))
