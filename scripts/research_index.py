"""
Research report metadata registry.

Manages research_index.json — the central catalog of all indexed reports.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional


class ResearchIndex:
    """Manages the research_index.json metadata registry."""

    def __init__(self, index_path: str | Path = "research_index.json"):
        self.index_path = Path(index_path)
        if self.index_path.exists():
            data = json.loads(self.index_path.read_text(encoding="utf-8"))
            self._reports: List[Dict[str, Any]] = data.get("reports", [])
        else:
            self._reports = []

    def add_report(self, entry: Dict[str, Any]) -> str:
        """Add a report entry. Returns generated report_id."""
        report_id = f"rpt_{datetime.now().strftime('%Y%m%d')}_{len(self._reports):04d}"
        report = {
            "id": report_id,
            "file_path": entry.get("file_path", ""),
            "report_type": entry.get("report_type", ""),
            "sub_type": entry.get("sub_type", ""),
            "sector": entry.get("sector", ""),
            "tickers": entry.get("tickers", []),
            "broker": entry.get("broker", ""),
            "title_cn": entry.get("title_cn", ""),
            "title_en": entry.get("title_en", ""),
            "language": entry.get("language", "zh"),
            "date": entry.get("date", ""),
            "period": entry.get("period"),
            "tags": entry.get("tags", []),
            "indexed": False,
            "indexed_at": None,
            "chunk_count": 0,
        }
        self._reports.append(report)
        return report_id

    def get_report(self, report_id: str) -> Optional[Dict[str, Any]]:
        """Get a report by ID."""
        for r in self._reports:
            if r["id"] == report_id:
                return r
        return None

    def find(
        self,
        tickers: List[str] = None,
        report_types: List[str] = None,
        sector: str = None,
        date_range: tuple = None,
    ) -> List[Dict[str, Any]]:
        """Find reports matching filters."""
        results = self._reports
        if tickers:
            results = [r for r in results if any(t in r.get("tickers", []) for t in tickers)]
        if report_types:
            results = [r for r in results if r.get("report_type") in report_types]
        if sector:
            results = [r for r in results if r.get("sector") == sector]
        if date_range:
            start, end = date_range
            results = [r for r in results if start <= r.get("date", "") <= end]
        return results

    def mark_indexed(self, report_id: str, chunk_count: int):
        """Mark a report as indexed."""
        report = self.get_report(report_id)
        if report:
            report["indexed"] = True
            report["indexed_at"] = datetime.now().isoformat()
            report["chunk_count"] = chunk_count

    def save(self):
        """Persist index to disk."""
        data = {"version": "1.0", "reports": self._reports}
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        self.index_path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )
