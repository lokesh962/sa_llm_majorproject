from rag import rag_pipeline, retriever, rerank, llm
agent_prompt = """
You are a routing agent.

Decide the task type:
- rag → general question answering
- summarize → user wants summary
- compare → user compares things
- explain → conceptual explanation

Return only one word:
rag / summarize / compare / explain

Query: {query}
"""

def route_query(query):
    decision = llm.invoke(
        agent_prompt.format(query=query)
    ).content.strip().lower()

    return decision

def summarize_docs(docs):

    context = "\n\n".join([d.page_content for d in docs])

    prompt = f"""
    Summarize the following context clearly:

    {context}
    """

    response = llm.invoke(prompt)

    return response.content

def compare_docs(docs):

    context = "\n\n".join([d.page_content for d in docs])

    prompt = f"""
    Compare the following information and highlight differences:

    {context}
    """

    response = llm.invoke(prompt)

    return response.content


def agent_pipeline(query):

    task = route_query(query)

    docs = retriever.invoke(query)
    docs = rerank(query, docs)

    if task == "summarize":
        return summarize_docs(docs), docs

    elif task == "compare":
        return compare_docs(docs), docs

    else:
        return rag_pipeline(query)