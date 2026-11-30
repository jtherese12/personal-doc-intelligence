import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="Personal Document Intelligence", page_icon="📄", layout="wide")
st.title("Personal Document Intelligence")
st.caption("A local-first assistant for agreements and personal documents.")

with st.sidebar:
    st.subheader("Backend connection")
    try:
        health = requests.get(f"{API_URL}/health", timeout=3)
        st.success("FastAPI connected" if health.ok else "Backend unavailable")
    except requests.RequestException:
        st.error("Cannot reach FastAPI. Start the backend first.")
    st.caption("API docs: http://127.0.0.1:8000/docs")

try:
    response = requests.get(f"{API_URL}/documents", timeout=10)
    response.raise_for_status()
    documents = response.json().get("documents", [])
except requests.RequestException:
    documents = []

tab_docs, tab_chat = st.tabs(["My Documents", "Chat Assistant"])

with tab_docs:
    st.header("Permanent knowledge base")
    st.write("Upload agreements and policies to index them in your local Qdrant database.")
    uploaded = st.file_uploader("Choose a PDF or DOCX", type=["pdf", "docx"], key="persistent_upload")

    if st.button("Index document", type="primary", disabled=uploaded is None):
        try:
            with st.spinner("Extracting text, chunking and generating local embeddings..."):
                result = requests.post(
                    f"{API_URL}/documents/upload",
                    files={"file": (uploaded.name, uploaded.getvalue(), uploaded.type or "application/octet-stream")},
                    timeout=300,
                )
                result.raise_for_status()
            st.success(
                f"Indexed {result.json()['filename']} "
                f"({result.json()['chunk_count']} chunks)."
            )
            st.rerun()
        except requests.RequestException as exc:
            detail = exc.response.text if exc.response is not None else str(exc)
            st.error(f"Indexing failed: {detail}")

    st.divider()
    st.subheader("Indexed documents")
    if not documents:
        st.info("No documents indexed yet.")
    for doc in documents:
        c1, c2, c3, c4 = st.columns([4, 1, 2, 1])
        c1.write(f"**{doc['filename']}**")
        c2.write(f"{doc['chunk_count']} chunks")
        c3.caption(doc["created_at"][:19].replace("T", " "))
        if c4.button("Delete", key=f"delete_{doc['document_id']}"):
            try:
                deleted = requests.delete(f"{API_URL}/documents/{doc['document_id']}", timeout=30)
                deleted.raise_for_status()
                st.success("Document and vectors deleted.")
                st.rerun()
            except requests.RequestException as exc:
                st.error(f"Delete failed: {exc}")

with tab_chat:
    st.header("Chat with your documents")
    st.write("Ask about saved documents or attach a one-off file for temporary Q&A.")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message.get("sources"):
                with st.expander("Sources"):
                    for source in message["sources"]:
                        page = source["page_number"] or "N/A"
                        st.write(f"- **{source['filename']}**, page {page} ({source['source_type']})")

    scope_labels = {"": "All saved documents"}
    for doc in documents:
        scope_labels[doc["document_id"]] = (
            f"{doc['filename']} ({doc['chunk_count']} chunks)"
        )
    scope_options = [doc["document_id"] for doc in documents] + [""]
    selected_document_id = st.selectbox(
        "Saved-document search scope",
        scope_options,
        index=0,
        format_func=lambda document_id: scope_labels[document_id],
    )
    if documents:
        st.caption(
            "Defaults to the most recently indexed document to keep answers focused. "
            "Choose “All saved documents” to search across your library."
        )
    else:
        st.caption("Index a document or attach a temporary file to get started.")

    attachment = st.file_uploader(
        "Optional temporary attachment (PDF/DOCX)",
        type=["pdf", "docx"],
        key="chat_attachment",
    )
    include_library = False
    if attachment is not None:
        include_library = st.checkbox(
            "Also search my saved documents (compare with knowledge base)"
        )

    question = st.chat_input("Ask a question...")
    if question:
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        try:
            form_data = {
                "question": question,
                "document_id": selected_document_id,
                "include_library": str(include_library).lower(),
            }
            files = None
            if attachment is not None:
                files = {"attachment": (
                    attachment.name, attachment.getvalue(),
                    attachment.type or "application/octet-stream"
                )}

            with st.chat_message("assistant"):
                with st.spinner("Retrieving document context and generating answer..."):
                    response = requests.post(
                        f"{API_URL}/chat", data=form_data, files=files, timeout=180
                    )
                    response.raise_for_status()
                    result = response.json()
                st.markdown(result["answer"])
                if result["route"] == "conversation":
                    st.caption("No documents searched.")
                elif result["sources"]:
                    st.caption(f"Used {len(result['sources'])} document source(s).")
                else:
                    st.caption("No relevant document excerpts were found.")
                if result["sources"]:
                    with st.expander("Sources"):
                        for source in result["sources"]:
                            page = source["page_number"] or "N/A"
                            st.write(f"- **{source['filename']}**, page {page} ({source['source_type']})")

            st.session_state.messages.append({
                "role": "assistant",
                "content": result["answer"],
                "sources": result["sources"],
            })
        except requests.RequestException as exc:
            detail = exc.response.text if exc.response is not None else str(exc)
            st.error(f"Chat request failed: {detail}")
            st.session_state.messages.append({
                "role": "assistant", "content": f"Request failed: {detail}"
            })
