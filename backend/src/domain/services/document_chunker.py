import html
import json
import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional


@dataclass
class ChunkDraft:
    """A chunk before it receives a database ID or embedding."""

    index: int
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    parent_index: Optional[int] = None


@dataclass
class ParentChildChunkPlan:
    parents: List[ChunkDraft]
    children: List[ChunkDraft]


@dataclass
class _AtomicBlock:
    """Smallest structure that should not be split when possible."""

    text: str
    block_type: str
    page: Optional[int] = None
    y: float = 0.0


class LightweightDocumentChunker:
    """Layout-aware parent-child chunker inspired by DeepDoc's strategy."""

    def __init__(
        self,
        parent_target_chars: int = 900,
        parent_max_chars: int = 1300,
        child_target_chars: int = 220,
        child_max_chars: int = 360,
        child_overlap_units: int = 1,
    ):
        if not 0 < parent_target_chars <= parent_max_chars:
            raise ValueError("Invalid parent chunk limits")
        if not 0 < child_target_chars <= child_max_chars:
            raise ValueError("Invalid child chunk limits")
        if child_overlap_units < 0:
            raise ValueError("Child overlap cannot be negative")

        self.parent_target_chars = parent_target_chars
        self.parent_max_chars = parent_max_chars
        self.child_target_chars = child_target_chars
        self.child_max_chars = child_max_chars
        self.child_overlap_units = child_overlap_units

    def chunk(
        self,
        raw_text: str,
        structured_data: Optional[Dict[str, Any]] = None,
        regions: Optional[List[Dict[str, Any]]] = None,
        filename: str = "",
        document_type: str = "",
    ) -> ParentChildChunkPlan:
        """Build parent context chunks and smaller retrieval children."""
        atoms = []
        atoms.extend(self._structured_atoms(structured_data or {}))
        if regions:
            atoms.extend(self._region_atoms(regions))
        else:
            atoms.extend(self._plain_text_atoms(raw_text))

        atoms = self._remove_consecutive_duplicates(atoms)
        if not atoms:
            return ParentChildChunkPlan(parents=[], children=[])

        parent_groups = self._group_parent_atoms(atoms)
        prefix = self._context_prefix(filename, document_type)

        parents = []
        children = []
        child_index = 0

        for parent_index, group in enumerate(parent_groups):
            parent_body = "\n".join(atom.text for atom in group).strip()
            parent_content = f"{prefix}{parent_body}".strip()
            pages = sorted({atom.page for atom in group if atom.page is not None})
            block_types = sorted({atom.block_type for atom in group})

            parents.append(
                ChunkDraft(
                    index=parent_index,
                    content=parent_content,
                    metadata={
                        "pages": pages,
                        "block_types": block_types,
                        "filename": filename,
                        "document_type": document_type,
                    },
                )
            )

            for child_body in self._split_parent_into_children(parent_body):
                children.append(
                    ChunkDraft(
                        index=child_index,
                        parent_index=parent_index,
                        content=f"{prefix}{child_body}".strip(),
                        metadata={
                            "pages": pages,
                            "filename": filename,
                            "document_type": document_type,
                        },
                    )
                )
                child_index += 1

        return ParentChildChunkPlan(parents=parents, children=children)

    def _structured_atoms(self, data: Dict[str, Any]) -> List[_AtomicBlock]:
        if not data:
            return []
        atoms = [_AtomicBlock("[审核后结构化字段]", "title")]
        for key, value in self._flatten_fields(data):
            atoms.append(_AtomicBlock(f"{key}: {value}", "field"))
        return atoms

    def _region_atoms(
        self,
        regions: List[Dict[str, Any]],
    ) -> List[_AtomicBlock]:
        sorted_regions = sorted(
            regions,
            key=lambda region: (
                int(region.get("page", 0)),
                float((region.get("bbox") or {}).get("y", 0.0)),
                float((region.get("bbox") or {}).get("x", 0.0)),
            ),
        )
        atoms = []
        for region in sorted_regions:
            block_type = str(region.get("type", "text")).lower()
            if block_type == "figure":
                continue
            content = str(region.get("content", ""))
            if block_type == "table":
                content = self._html_table_to_lines(content)
            content = self._normalize_text(content)
            if not content:
                continue
            page = int(region.get("page", 0))
            y = float((region.get("bbox") or {}).get("y", 0.0))
            for part in self._split_oversized_text(content, self.parent_max_chars):
                atoms.append(_AtomicBlock(part, block_type, page=page, y=y))
        return atoms

    def _plain_text_atoms(self, raw_text: str) -> List[_AtomicBlock]:
        text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
        atoms = []
        for page_index, page_text in enumerate(text.split("\f")):
            for line in page_text.splitlines():
                line = self._normalize_text(line)
                if not line:
                    continue
                block_type = "title" if self._looks_like_title(line) else "text"
                if self._looks_like_key_value(line):
                    block_type = "field"
                for part in self._split_oversized_text(line, self.parent_max_chars):
                    atoms.append(
                        _AtomicBlock(part, block_type, page=page_index)
                    )
        return atoms

    def _group_parent_atoms(
        self,
        atoms: List[_AtomicBlock],
    ) -> List[List[_AtomicBlock]]:
        groups: List[List[_AtomicBlock]] = []
        current: List[_AtomicBlock] = []
        current_chars = 0

        for atom in atoms:
            atom_chars = len(atom.text) + 1
            page_changed = bool(
                current
                and atom.page is not None
                and current[-1].page is not None
                and atom.page != current[-1].page
            )
            title_boundary = atom.block_type == "title" and current_chars >= 120
            table_boundary = atom.block_type == "table" and current_chars >= 180
            size_boundary = current_chars + atom_chars > self.parent_max_chars

            if current and (page_changed or title_boundary or table_boundary or size_boundary):
                groups.append(current)
                current = []
                current_chars = 0

            current.append(atom)
            current_chars += atom_chars

            if current_chars >= self.parent_target_chars:
                groups.append(current)
                current = []
                current_chars = 0

        if current:
            groups.append(current)

        return self._merge_tiny_parent_groups(groups)

    def _merge_tiny_parent_groups(
        self,
        groups: List[List[_AtomicBlock]],
    ) -> List[List[_AtomicBlock]]:
        merged: List[List[_AtomicBlock]] = []
        for group in groups:
            group_chars = sum(len(atom.text) + 1 for atom in group)
            if merged and group_chars < 120:
                previous_chars = sum(len(atom.text) + 1 for atom in merged[-1])
                if previous_chars + group_chars <= self.parent_max_chars:
                    merged[-1].extend(group)
                    continue
            merged.append(group)
        return merged

    def _split_parent_into_children(self, parent_body: str) -> List[str]:
        units = [line.strip() for line in parent_body.splitlines() if line.strip()]
        children: List[str] = []
        current: List[str] = []
        current_chars = 0

        for unit in units:
            for part in self._split_oversized_text(unit, self.child_max_chars):
                part_chars = len(part) + 1
                if current and current_chars + part_chars > self.child_max_chars:
                    children.append("\n".join(current))
                    current = current[-self.child_overlap_units:] if self.child_overlap_units else []
                    current_chars = sum(len(item) + 1 for item in current)

                current.append(part)
                current_chars += part_chars

                if current_chars >= self.child_target_chars:
                    children.append("\n".join(current))
                    current = current[-self.child_overlap_units:] if self.child_overlap_units else []
                    current_chars = sum(len(item) + 1 for item in current)

        if current:
            candidate = "\n".join(current)
            if not children or candidate != children[-1]:
                children.append(candidate)
        return children

    @staticmethod
    def _flatten_fields(
        data: Dict[str, Any],
        prefix: str = "",
    ) -> Iterable[tuple[str, str]]:
        for key, value in data.items():
            field_name = f"{prefix}.{key}" if prefix else str(key)
            if isinstance(value, dict):
                yield from LightweightDocumentChunker._flatten_fields(
                    value,
                    field_name,
                )
            elif isinstance(value, list):
                yield field_name, json.dumps(value, ensure_ascii=False)
            elif value is not None and str(value).strip():
                yield field_name, str(value).strip()

    @staticmethod
    def _remove_consecutive_duplicates(
        atoms: List[_AtomicBlock],
    ) -> List[_AtomicBlock]:
        result = []
        previous = None
        for atom in atoms:
            fingerprint = re.sub(r"\s+", "", atom.text).lower()
            if fingerprint and fingerprint != previous:
                result.append(atom)
            previous = fingerprint
        return result

    @staticmethod
    def _split_oversized_text(text: str, max_chars: int) -> List[str]:
        if len(text) <= max_chars:
            return [text]
        parts = []
        remaining = text
        punctuation = re.compile(r"[。！？；;.!?]\s*")
        while len(remaining) > max_chars:
            split_at = max(
                (match.end() for match in punctuation.finditer(remaining[:max_chars])),
                default=max_chars,
            )
            parts.append(remaining[:split_at].strip())
            remaining = remaining[split_at:].strip()
        if remaining:
            parts.append(remaining)
        return parts

    @staticmethod
    def _html_table_to_lines(value: str) -> str:
        if "<" not in value:
            return value
        text = re.sub(r"</(td|th)>", " | ", value, flags=re.IGNORECASE)
        text = re.sub(r"</tr>", "\n", text, flags=re.IGNORECASE)
        text = re.sub(r"<[^>]+>", "", text)
        return html.unescape(text)

    @staticmethod
    def _normalize_text(value: str) -> str:
        lines = []
        for line in value.splitlines():
            cleaned = re.sub(r"[ \t]+", " ", line).strip(" |\t")
            if cleaned:
                lines.append(cleaned)
        return "\n".join(lines)

    @staticmethod
    def _looks_like_key_value(line: str) -> bool:
        return bool(re.match(r"^.{1,30}[：:]\s*\S+", line))

    @staticmethod
    def _looks_like_title(line: str) -> bool:
        if len(line) > 40:
            return False
        return bool(
            re.match(r"^(第?[一二三四五六七八九十\d]+[章节.]|[A-Z][A-Z\s]{3,})", line)
            or line.endswith(("单", "表", "清单", "发票", "提单"))
        )

    @staticmethod
    def _context_prefix(filename: str, document_type: str) -> str:
        lines = []
        if filename:
            lines.append(f"文件: {filename}")
        if document_type:
            lines.append(f"单据类型: {document_type}")
        return "\n".join(lines) + ("\n" if lines else "")
