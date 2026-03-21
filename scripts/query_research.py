"""
Unified query interface for research reports in Chroma.

This is the primary interface agents use to search the knowledge base.
"""

from typing import List, Dict, Any, Optional
from scripts.chroma_manager import ChromaManager


def query_research(
    query: str,
    sector: str = None,
    tickers: List[str] = None,
    report_types: List[str] = None,
    date_range: tuple = None,
    language: str = None,
    n_results: int = 10,
    chroma_path: str = ".chroma",
) -> List[Dict[str, Any]]:
    """
    Search research reports via semantic similarity with metadata filtering.

    Args:
        query: Search query text
        sector: Filter by sector (also determines collection)
        tickers: Filter by ticker(s)
        report_types: Filter by report type(s) ["sellside", "industry", "filing", "our_report", "earnings"]
        date_range: Filter by date range (start, end) as strings
        language: Filter by language ("zh" or "en")
        n_results: Max results to return
        chroma_path: Path to Chroma database

    Returns:
        List of dicts with: id, text, metadata, score, collection
    """
    cm = ChromaManager(chroma_path=chroma_path)

    # Determine which collections to search
    if sector:
        collection_names = [f"research_{sector}"]
    else:
        # Search all research collections
        all_collections = cm.list_collections()
        collection_names = [c for c in all_collections if c.startswith("research_")]

    # Build Chroma where clause
    where = _build_where_clause(tickers, report_types, language)

    all_results = []

    for coll_name in collection_names:
        try:
            results = cm.query(
                collection_name=coll_name,
                query_text=query,
                filters=where,
                n_results=n_results,
            )
        except Exception:
            continue

        for i, doc_id in enumerate(results["ids"]):
            all_results.append({
                "id": doc_id,
                "text": results["documents"][i],
                "metadata": results["metadatas"][i],
                "score": 1.0 - results["distances"][i],  # Convert distance to similarity
                "collection": coll_name,
            })

    # Sort by score descending, take top n
    all_results.sort(key=lambda x: x["score"], reverse=True)
    return all_results[:n_results]


def _build_where_clause(
    tickers: List[str] = None,
    report_types: List[str] = None,
    language: str = None,
) -> Optional[Dict[str, Any]]:
    """Build Chroma where clause from filters."""
    conditions = []

    if tickers and len(tickers) == 1:
        conditions.append({"ticker": tickers[0]})
    elif tickers and len(tickers) > 1:
        conditions.append({"ticker": {"$in": tickers}})

    if report_types and len(report_types) == 1:
        conditions.append({"report_type": report_types[0]})
    elif report_types and len(report_types) > 1:
        conditions.append({"report_type": {"$in": report_types}})

    if language:
        conditions.append({"language": language})

    if not conditions:
        return None
    elif len(conditions) == 1:
        return conditions[0]
    else:
        return {"$and": conditions}
