from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import pandas as pd
import requests
from bs4 import BeautifulSoup

from .config import AppConfig
from .utils import build_folder_name, normalize_text, scientific_binomial, slugify_vietnamese, split_aliases


LABEL_MAP_COLUMNS = [
    "class_id",
    "folder_name",
    "ten_viet",
    "ten_khac",
    "ten_khoa_hoc",
    "ho_thuc_vat",
    "source_part",
    "source_url",
    "query_viet",
    "query_latin",
    "ten_english",
    "query_english",
    "ten_trung_gian_the",
    "ten_trung_phon_the",
    "pinyin",
    "need_chinese_name_review",
    "needs_review",
    "note",
]


@dataclass(slots=True)
class SourceRecord:
    class_id: str
    ten_viet: str
    ten_khac: str
    ten_khoa_hoc: str
    ho_thuc_vat: str
    cong_dung: str
    source_part: str
    source_url: str


def _strip_html(value: str) -> str:
    return normalize_text(BeautifulSoup(value, "html.parser").get_text(" ", strip=True))


def _normalize_key(value: str) -> str:
    lowered = slugify_vietnamese(value).lower().replace("_", " ")
    lowered = lowered.replace("ten thuong goi", "ten tieng viet")
    lowered = lowered.replace("cong nang chu tri", "cong dung")
    return lowered


def _extract_value(li) -> tuple[str, str]:
    strong = li.find("strong")
    full_text = normalize_text(li.get_text(" ", strip=True))
    if strong:
        key = _normalize_key(strong.get_text(" ", strip=True).rstrip(":"))
        strong_text = normalize_text(strong.get_text(" ", strip=True))
        value = normalize_text(re.sub(r"^[\s:]+", "", full_text.replace(strong_text, "", 1)))
    else:
        key = ""
        value = full_text
    if key == "ten khoa hoc":
        em = li.find("em")
        if em:
            em_text = normalize_text(em.get_text(" ", strip=True))
            value = normalize_text(re.sub(r"^[\s:]+", "", li.get_text(" ", strip=True).replace(strong_text if strong else "", "", 1)))
            value = value or em_text
            if em_text and em_text not in value:
                value = normalize_text(f"{em_text} {value}")
    return key, value


def _split_vietnamese_name(section_title: str, source_name_field: str) -> tuple[str, str]:
    aliases = split_aliases(source_name_field)
    canonical = normalize_text(section_title)
    remaining = []
    canonical_slug = slugify_vietnamese(canonical).lower()
    for alias in aliases:
        if slugify_vietnamese(alias).lower() == canonical_slug:
            continue
        remaining.append(alias)
    return canonical, "; ".join(dict.fromkeys(remaining))


def load_seed(seed_path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(seed_path, dtype=str).fillna("")
    df["class_id"] = df["class_id"].astype(str).str.zfill(3)
    for column in (
        "ten_english",
        "query_english",
        "ten_trung_gian_the",
        "ten_trung_phon_the",
        "pinyin",
    ):
        if column not in df.columns:
            df[column] = ""
    return df


def load_source_urls(path: str | Path) -> list[str]:
    urls = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            urls.append(stripped)
    return urls


def fetch_source_page(url: str, cache_path: Path, user_agent: str, timeout_seconds: int = 20) -> str:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    if cache_path.exists():
        return cache_path.read_text(encoding="utf-8")

    response = requests.get(
        url,
        headers={"User-Agent": user_agent},
        timeout=timeout_seconds,
    )
    response.raise_for_status()
    response.encoding = response.encoding or "utf-8"
    html = response.text
    cache_path.write_text(html, encoding="utf-8")
    return html


def parse_source_html(html: str, source_url: str, source_part: str) -> list[SourceRecord]:
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one("div.entry-content")
    if content is None:
        return []

    records: list[SourceRecord] = []
    for header in content.find_all("h2"):
        span = header.find("span")
        if not span:
            continue
        raw_title = normalize_text(span.get_text(" ", strip=True))
        match = re.match(r"(?P<idx>\d+)\.\s*(?P<title>.+)", raw_title)
        class_idx = span.get("id", "")
        if match:
            class_id = match.group("idx").zfill(3)
            section_title = normalize_text(match.group("title"))
        elif class_idx.isdigit():
            class_id = class_idx.zfill(3)
            section_title = normalize_text(re.sub(r"^\d+\.\s*", "", header.get_text(" ", strip=True)))
        else:
            continue

        next_node = header.find_next_sibling()
        section_ul = None
        while next_node is not None:
            if getattr(next_node, "name", None) == "h2":
                break
            if getattr(next_node, "name", None) == "ul":
                section_ul = next_node
                break
            next_node = next_node.find_next_sibling()
        if section_ul is None:
            continue

        fields: dict[str, str] = {}
        for li in section_ul.find_all("li", recursive=False):
            key, value = _extract_value(li)
            if not key:
                continue
            fields[key] = _strip_html(value)

        ten_viet, ten_khac = _split_vietnamese_name(
            section_title=section_title,
            source_name_field=fields.get("ten tieng viet", section_title),
        )
        records.append(
            SourceRecord(
                class_id=class_id,
                ten_viet=ten_viet,
                ten_khac=ten_khac,
                ten_khoa_hoc=normalize_text(fields.get("ten khoa hoc", "")),
                ho_thuc_vat=normalize_text(fields.get("ho", "")),
                cong_dung=normalize_text(fields.get("cong dung", "")),
                source_part=source_part,
                source_url=source_url,
            )
        )
    return records


def collect_source_records(config: AppConfig) -> pd.DataFrame:
    urls = load_source_urls(config.path("source_urls"))
    user_agent = config.section("crawl").get("user_agent", "70MedicinalPlantDatasetBuilder/1.0")
    timeout_seconds = int(config.section("crawl").get("timeout_seconds", 20))
    cache_dir = config.path("source_cache")
    records: list[SourceRecord] = []
    for index, url in enumerate(urls, start=1):
        cache_path = cache_dir / f"label_source_p{index}.html"
        try:
            html = fetch_source_page(url, cache_path=cache_path, user_agent=user_agent, timeout_seconds=timeout_seconds)
            records.extend(parse_source_html(html, source_url=url, source_part=f"P{index}"))
        except Exception:
            if cache_path.exists():
                html = cache_path.read_text(encoding="utf-8")
                records.extend(parse_source_html(html, source_url=url, source_part=f"P{index}"))
    if not records:
        return pd.DataFrame(
            columns=[
                "class_id",
                "ten_viet_source",
                "ten_khac_source",
                "ten_khoa_hoc_source",
                "ho_thuc_vat_source",
                "cong_dung_source",
                "source_part",
                "source_url",
            ]
        )
    return pd.DataFrame(
        [
            {
                "class_id": record.class_id,
                "ten_viet_source": record.ten_viet,
                "ten_khac_source": record.ten_khac,
                "ten_khoa_hoc_source": record.ten_khoa_hoc,
                "ho_thuc_vat_source": record.ho_thuc_vat,
                "cong_dung_source": record.cong_dung,
                "source_part": record.source_part,
                "source_url": record.source_url,
            }
            for record in records
        ]
    )


def _is_seed_suspicious(seed_row: pd.Series) -> bool:
    text = " ".join(
        [
            normalize_text(seed_row.get("ten_khoa_hoc", "")),
            normalize_text(seed_row.get("notes", "")),
        ]
    ).lower()
    return "needs_review" in text or "cần kiểm tra" in text or "có thể" in text or text == ""


def _choose_scientific_name(seed_name: str, source_name: str) -> tuple[str, bool, list[str]]:
    notes: list[str] = []
    seed_name = normalize_text(seed_name)
    source_name = normalize_text(source_name)
    if not seed_name:
        if source_name:
            notes.append("Seed thiếu tên khoa học, dùng từ source.")
        return source_name, True, notes
    if "NEEDS_REVIEW" in seed_name:
        notes.append("Seed đánh dấu NEEDS_REVIEW, ưu tiên source nếu có.")
        return source_name or seed_name, True, notes
    if source_name:
        seed_binomial = scientific_binomial(seed_name)
        source_binomial = scientific_binomial(source_name)
        if seed_binomial and source_binomial and seed_binomial != source_binomial:
            notes.append(f"Tên khoa học seed/source lệch: '{seed_name}' vs '{source_name}'.")
            return seed_name, True, notes
        if seed_name != source_name:
            notes.append("Seed và source khác chính tả/tác giả; giữ seed, cần review.")
            return seed_name, True, notes
    return seed_name, False, notes


def build_label_map(seed_df: pd.DataFrame, source_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    merged = seed_df.merge(source_df, on="class_id", how="left")

    label_rows: list[dict[str, str]] = []
    validation_rows: list[dict[str, str]] = []

    for _, row in merged.iterrows():
        class_id = str(row["class_id"]).zfill(3)
        ten_viet = normalize_text(row.get("ten_viet_source") or row.get("ten_viet", ""))
        ten_khac_seed = normalize_text(row.get("ten_khac", ""))
        ten_khac_source = normalize_text(row.get("ten_khac_source", ""))
        ten_khac_parts = split_aliases(ten_khac_seed) + [item for item in split_aliases(ten_khac_source) if item not in split_aliases(ten_khac_seed)]
        ten_khac = "; ".join(dict.fromkeys([item for item in ten_khac_parts if item]))
        ten_khoa_hoc, scientific_review, scientific_notes = _choose_scientific_name(
            seed_name=row.get("ten_khoa_hoc", ""),
            source_name=row.get("ten_khoa_hoc_source", ""),
        )
        ho_thuc_vat = normalize_text(row.get("ho_thuc_vat_source", ""))
        ten_english = normalize_text(row.get("ten_english", ""))
        query_english = normalize_text(row.get("query_english", ten_english))
        ten_trung_gian_the = normalize_text(row.get("ten_trung_gian_the", ""))
        ten_trung_phon_the = normalize_text(row.get("ten_trung_phon_the", ""))
        pinyin = normalize_text(row.get("pinyin", ""))
        need_chinese_name_review = not any([ten_trung_gian_the, ten_trung_phon_the, pinyin])
        needs_review = _is_seed_suspicious(row) or scientific_review or not ten_khoa_hoc
        notes = [normalize_text(row.get("notes", "")), *scientific_notes]

        if normalize_text(row.get("ten_viet", "")) and normalize_text(row.get("ten_viet", "")) != ten_viet:
            validation_rows.append(
                {
                    "class_id": class_id,
                    "field": "ten_viet",
                    "seed_value": normalize_text(row.get("ten_viet", "")),
                    "source_value": ten_viet,
                    "status": "warning",
                    "message": "Tên Việt seed/source khác nhau.",
                }
            )
            needs_review = True
        if row.get("ten_khoa_hoc_source") and normalize_text(row.get("ten_khoa_hoc_source", "")) != normalize_text(row.get("ten_khoa_hoc", "")):
            validation_rows.append(
                {
                    "class_id": class_id,
                    "field": "ten_khoa_hoc",
                    "seed_value": normalize_text(row.get("ten_khoa_hoc", "")),
                    "source_value": normalize_text(row.get("ten_khoa_hoc_source", "")),
                    "status": "warning",
                    "message": "Tên khoa học seed/source khác nhau.",
                }
            )
        if not ho_thuc_vat:
            validation_rows.append(
                {
                    "class_id": class_id,
                    "field": "ho_thuc_vat",
                    "seed_value": "",
                    "source_value": "",
                    "status": "info",
                    "message": "Thiếu họ thực vật từ source.",
                }
            )

        label_rows.append(
            {
                "class_id": class_id,
                "folder_name": build_folder_name(class_id, ten_viet),
                "ten_viet": ten_viet,
                "ten_khac": ten_khac,
                "ten_khoa_hoc": ten_khoa_hoc,
                "ho_thuc_vat": ho_thuc_vat,
                "source_part": normalize_text(row.get("source_part_y") or row.get("source_part_x", "") or row.get("source_part", "")),
                "source_url": normalize_text(row.get("source_url", "")),
                "query_viet": f"cây {ten_viet.lower()}",
                "query_latin": scientific_binomial(ten_khoa_hoc),
                "ten_english": ten_english,
                "query_english": query_english,
                "ten_trung_gian_the": ten_trung_gian_the,
                "ten_trung_phon_the": ten_trung_phon_the,
                "pinyin": pinyin,
                "need_chinese_name_review": "true" if need_chinese_name_review else "false",
                "needs_review": "true" if needs_review else "false",
                "note": "; ".join([note for note in notes if note]),
            }
        )

    label_map_df = pd.DataFrame(label_rows, columns=LABEL_MAP_COLUMNS)
    validation_df = pd.DataFrame(validation_rows)
    validation_df = pd.concat([validation_df, run_label_validations(label_map_df)], ignore_index=True)
    return label_map_df, validation_df


def run_label_validations(label_map_df: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, str]] = []
    class_ids = label_map_df["class_id"].tolist()
    expected = [f"{index:03d}" for index in range(1, 71)]
    if sorted(class_ids) != expected:
        rows.append(
            {
                "class_id": "*",
                "field": "class_id",
                "seed_value": ",".join(class_ids),
                "source_value": ",".join(expected),
                "status": "error",
                "message": "Danh sách class_id không khớp 001..070.",
            }
        )
    duplicated_class_ids = label_map_df[label_map_df["class_id"].duplicated()]["class_id"].tolist()
    for class_id in duplicated_class_ids:
        rows.append(
            {
                "class_id": class_id,
                "field": "class_id",
                "seed_value": class_id,
                "source_value": class_id,
                "status": "error",
                "message": "class_id bị trùng.",
            }
        )
    for _, row in label_map_df.iterrows():
        if not normalize_text(row.get("ten_viet", "")):
            rows.append(
                {
                    "class_id": row["class_id"],
                    "field": "ten_viet",
                    "seed_value": "",
                    "source_value": "",
                    "status": "error",
                    "message": "Thiếu tên Việt.",
                }
            )
        scientific = normalize_text(row.get("ten_khoa_hoc", ""))
        if not scientific:
            rows.append(
                {
                    "class_id": row["class_id"],
                    "field": "ten_khoa_hoc",
                    "seed_value": scientific,
                    "source_value": scientific,
                    "status": "warning",
                    "message": "Thiếu tên khoa học.",
                }
            )
        if "needs_review" in scientific.lower():
            rows.append(
                {
                    "class_id": row["class_id"],
                    "field": "ten_khoa_hoc",
                    "seed_value": scientific,
                    "source_value": scientific,
                    "status": "warning",
                    "message": "Tên khoa học chứa NEEDS_REVIEW.",
                }
            )
    duplicated_scientific = label_map_df["ten_khoa_hoc"].value_counts()
    for scientific_name, count in duplicated_scientific.items():
        if scientific_name and count > 1:
            affected = label_map_df[label_map_df["ten_khoa_hoc"] == scientific_name]["class_id"].tolist()
            rows.append(
                {
                    "class_id": ",".join(affected),
                    "field": "ten_khoa_hoc",
                    "seed_value": scientific_name,
                    "source_value": scientific_name,
                    "status": "warning",
                    "message": "Tên khoa học xuất hiện ở nhiều class.",
                }
            )
    return pd.DataFrame(rows)


def render_label_validation_markdown(label_map_df: pd.DataFrame, validation_df: pd.DataFrame) -> str:
    needs_review_df = label_map_df[label_map_df["needs_review"] == "true"]
    lines = [
        "# Label Validation Report",
        "",
        f"- Tổng số class: {len(label_map_df)}",
        f"- Số class cần review: {len(needs_review_df)}",
        f"- Tổng số cảnh báo/lỗi: {len(validation_df)}",
        "",
        "## Các class cần review",
        "",
    ]
    if needs_review_df.empty:
        lines.append("Không có class nào bị gắn `needs_review=true`.")
    else:
        for _, row in needs_review_df.iterrows():
            lines.append(
                f"- `{row['class_id']}` {row['ten_viet']} | {row['ten_khoa_hoc']} | {row['note']}"
            )
    if not validation_df.empty:
        lines.extend(["", "## Validation findings", ""])
        for _, row in validation_df.iterrows():
            lines.append(
                f"- [{row.get('status', 'info')}] class `{row.get('class_id', '')}` - {row.get('field', '')}: {row.get('message', '')}"
            )
    return "\n".join(lines) + "\n"


def save_label_outputs(
    config: AppConfig,
    label_map_df: pd.DataFrame,
    validation_df: pd.DataFrame,
) -> None:
    label_map_df.to_csv(config.path("label_map"), index=False, encoding="utf-8")
    report_csv = config.path("reports") / "label_validation_report.csv"
    report_md = config.path("reports") / "label_validation_report.md"
    validation_df.to_csv(report_csv, index=False, encoding="utf-8")
    report_md.write_text(render_label_validation_markdown(label_map_df, validation_df), encoding="utf-8")


def build_and_save_label_map(config: AppConfig, seed_path: Path | None = None, source_urls_path: Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    seed_df = load_seed(seed_path or config.path("label_seed"))
    if source_urls_path is not None:
        config.values["paths"]["source_urls"] = str(source_urls_path if source_urls_path.is_absolute() else source_urls_path.as_posix())
    source_df = collect_source_records(config)
    label_map_df, validation_df = build_label_map(seed_df, source_df)
    save_label_outputs(config, label_map_df, validation_df)
    return label_map_df, validation_df
