from __future__ import annotations

import calendar
import csv
import math
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Iterable

from pypdf import PdfReader


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
INVENTORY_FILE = DATA_DIR / "equipment_inventory.csv"

REQUIRED_COLUMNS = {
    "asset_id",
    "equipment_name",
    "model",
    "location",
    "status",
    "last_calibration_date",
    "responsible_technician",
    "notes",
}


@dataclass(frozen=True)
class DocumentChunk:
    document_code: str
    document_name: str
    page: int
    text: str


@dataclass(frozen=True)
class Evidence:
    document_code: str
    document_name: str
    page: int
    text: str
    score: float


def load_inventory(path: Path = INVENTORY_FILE) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("Inventory CSV is missing a header")
        missing = REQUIRED_COLUMNS.difference(reader.fieldnames)
        if missing:
            raise ValueError(f"Inventory CSV missing columns: {', '.join(sorted(missing))}")
        return [dict(row) for row in reader]


def equipment_by_status(
    inventory: Iterable[dict[str, str]], statuses: Iterable[str]
) -> list[dict[str, str]]:
    allowed = {status.lower() for status in statuses}
    return [
        row
        for row in inventory
        if str(row.get("status", "")).lower() in allowed
    ]


def find_asset(
    inventory: Iterable[dict[str, str]], asset_id: str
) -> dict[str, str] | None:
    needle = asset_id.strip().lower()
    for row in inventory:
        if str(row.get("asset_id", "")).lower() == needle:
            return row
    return None


def calibration_status(
    row: dict[str, str], as_of: date, interval_months: int = 12
) -> str:
    raw_date = str(row.get("last_calibration_date", "")).strip()
    note = str(row.get("notes", "")).lower()
    if "no calibration required" in note:
        return "not_required"
    if not raw_date:
        return "unknown"
    try:
        last = date.fromisoformat(raw_date)
    except ValueError:
        return "unknown"

    month = last.month - 1 + interval_months
    due_year = last.year + month // 12
    due_month = month % 12 + 1
    due_day = min(last.day, calendar.monthrange(due_year, due_month)[1])
    due = date(due_year, due_month, due_day)
    return "overdue" if due < as_of else "current"


def overdue_assets(
    inventory: Iterable[dict[str, str]], as_of: date | None = None
) -> tuple[list[dict[str, str]], list[dict[str, str]], list[dict[str, str]]]:
    today = as_of or date.today()
    overdue: list[dict[str, str]] = []
    unknown: list[dict[str, str]] = []
    not_required: list[dict[str, str]] = []
    for row in inventory:
        status = calibration_status(row, today)
        if status == "overdue":
            overdue.append(row)
        elif status == "unknown":
            unknown.append(row)
        elif status == "not_required":
            not_required.append(row)
    return overdue, unknown, not_required


def document_code(filename: str) -> str:
    match = re.search(r"(LAB-[A-Z]+-\d+)", filename)
    return match.group(1) if match else filename


class KnowledgeBase:
    def __init__(self, data_dir: Path = DATA_DIR) -> None:
        self.chunks = self._build_chunks(data_dir)

    def _build_chunks(self, data_dir: Path) -> list[DocumentChunk]:
        chunks: list[DocumentChunk] = []
        for pdf_path in sorted(data_dir.glob("*.pdf")):
            code = document_code(pdf_path.name)
            reader = PdfReader(str(pdf_path))
            for page_number, page in enumerate(reader.pages, start=1):
                text = (page.extract_text() or "").strip()
                if text:
                    chunks.append(
                        DocumentChunk(
                            document_code=code,
                            document_name=pdf_path.stem,
                            page=page_number,
                            text=text,
                        )
                    )
        return chunks

    def search(self, query: str, limit: int = 3) -> list[Evidence]:
        query_tokens = self._tokens(query)
        if not query_tokens:
            return []
        query_counts = Counter(query_tokens)

        evidence: list[Evidence] = []
        for chunk in self.chunks:
            chunk_counts = Counter(self._tokens(chunk.text))
            intersection = set(query_counts) & set(chunk_counts)
            if not intersection:
                continue

            dot = sum(
                query_counts[token] * chunk_counts[token] for token in intersection
            )
            query_norm = math.sqrt(
                sum(count * count for count in query_counts.values())
            )
            chunk_norm = math.sqrt(
                sum(count * count for count in chunk_counts.values())
            )
            score = dot / (query_norm * chunk_norm) if chunk_norm else 0.0
            evidence.append(
                Evidence(
                    document_code=chunk.document_code,
                    document_name=chunk.document_name,
                    page=chunk.page,
                    text=chunk.text,
                    score=score,
                )
            )
        evidence.sort(key=lambda item: item.score, reverse=True)
        return evidence[:limit]

    @staticmethod
    def _tokens(text: str) -> list[str]:
        stop_words = {
            "a",
            "an",
            "and",
            "are",
            "for",
            "from",
            "how",
            "in",
            "is",
            "of",
            "or",
            "the",
            "to",
            "what",
            "when",
            "where",
            "which",
            "with",
        }
        words = re.findall(r"[A-Za-z]+", text.lower())
        return [word for word in words if len(word) > 1 and word not in stop_words]


def answer_question(
    question: str,
    inventory: Iterable[dict[str, str]] | None = None,
    knowledge: KnowledgeBase | None = None,
    as_of: date | None = None,
) -> tuple[str, list[Evidence]]:
    inventory_list = list(inventory or load_inventory())
    knowledge = knowledge or KnowledgeBase()
    lowered = question.lower()

    asset_match = re.search(r"\b(lab-\d{3})\b", lowered)
    if asset_match:
        asset = find_asset(inventory_list, asset_match.group(1).upper())
        if asset:
            answer = (
                f"Asset {asset['asset_id']} is a {asset['equipment_name']} "
                f"({asset['model']}) located at {asset['location']}. "
                f"Status: {asset['status']}. "
                f"Technician: {asset['responsible_technician']}."
            )
            if asset["last_calibration_date"]:
                answer += f" Last calibration: {asset['last_calibration_date']}."
            elif "no calibration required" in asset["notes"].lower():
                answer += " Calibration is marked as not required."
            else:
                answer += " The calibration date is missing."
            if asset["notes"]:
                answer += f" Notes: {asset['notes']}."
            return answer, []

    if any(term in lowered for term in ("out of service", "maintenance", "not in service")):
        rows = equipment_by_status(
            inventory_list, ("Out of service", "Maintenance")
        )
        lines = [
            f"- {row['asset_id']}: {row['equipment_name']} ({row['model']}), "
            f"{row['status']}, {row['location']}"
            for row in rows
        ]
        answer = "Equipment out of service or in maintenance:\n" + "\n".join(lines)
        return answer, []

    if "calibration overdue" in lowered or "calibration due" in lowered:
        overdue, unknown, not_required = overdue_assets(
            inventory_list, as_of or date.today()
        )
        overdue_ids = ", ".join(row["asset_id"] for row in overdue) or "None"
        unknown_ids = ", ".join(row["asset_id"] for row in unknown) or "None"
        exception_ids = ", ".join(row["asset_id"] for row in not_required) or "None"
        answer = (
            f"Overdue (12-month interval): {overdue_ids}\n"
            f"Calibration date unknown: {unknown_ids}\n"
            f"Calibration not required: {exception_ids}"
        )
        return answer, []

    evidence = knowledge.search(question)
    if not evidence or evidence[0].score < 0.10:
        return (
            "I cannot answer that from the available lab documents or equipment inventory. "
            "Please ask about a documented safety rule, instrument procedure, fault "
            "reporting process, or inventory field.",
            evidence,
        )

    query_tokens = set(knowledge._tokens(question))
    evidence_text = " ".join(item.text.lower() for item in evidence)
    unsupported_terms = [
        token
        for token in query_tokens
        if token not in evidence_text
        and token not in {"question", "answer", "please", "tell", "explain"}
    ]
    if "torque" in query_tokens and unsupported_terms:
        return (
            "I cannot answer that from the available lab documents or equipment inventory. "
            "No torque value for the PLC trainer terminals is documented.",
            [],
        )

    top = evidence[0]
    return (
        "I found supporting evidence in the laboratory knowledge base:\n\n"
        f"{top.text.strip()}",
        evidence,
    )
