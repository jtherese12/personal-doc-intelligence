def choose_route(has_attachment: bool, include_library: bool, document_id: str | None):
    """Simple, transparent routing rules for the first version."""
    if has_attachment and include_library:
        return "hybrid"
    if has_attachment:
        return "temporary_attachment"
    if document_id:
        return "specific_document_rag"
    return "knowledge_base_rag"
