#!/usr/bin/env python3
"""Generate source-specific and combined all-languages JSON dictionaries.

Outputs follow the user contract:
    {"all-languages": [["English"], ["Castilian", "Spanish"], ...]}

The generated files intentionally keep only source-provided names because the
requested JSON contract does not include stable language identifiers. Internally
the combined file still uses source IDs as the merge key to avoid merging
unrelated languages that happen to share a short or ambiguous alias.
"""
from __future__ import annotations

import csv
import io
import json
import subprocess
import unicodedata
import zipfile
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ISO_639_3_TABLE_URL = "https://iso639-3.sil.org/sites/iso639-3/files/downloads/iso-639-3.tab"
ISO_639_3_NAME_INDEX_URL = "https://iso639-3.sil.org/sites/iso639-3/files/downloads/iso-639-3_Name_Index.tab"
ETHNOLOGUE_CODE_DATA_URL = "https://hisregistries.org/wp-content/uploads/filebase/rol/Language_Code_Data_20260217.zip"
ETHNOLOGUE_DIR = "Language_Code_Data_20260217"


def download(url: str) -> bytes:
    """Download source bytes using curl with default certificate validation."""
    return subprocess.check_output(["curl", "--fail", "--location", "--silent", "--show-error", url])


def clean_name(name: str) -> str:
    return unicodedata.normalize("NFC", name.strip())


def add_name(names: list[str], name: str) -> None:
    normalized = clean_name(name)
    if normalized and normalized not in names:
        names.append(normalized)


def sorted_entries(names_by_id: dict[str, list[str]]) -> list[list[str]]:
    return sorted(
        [names for names in names_by_id.values() if names],
        key=lambda names: (names[0].casefold(), names),
    )


def generate_iso6393_by_id(table_bytes: bytes, name_index_bytes: bytes) -> OrderedDict[str, list[str]]:
    """Return living ISO 639-3 code elements grouped with source aliases."""
    names_by_id: OrderedDict[str, list[str]] = OrderedDict()
    table = io.StringIO(table_bytes.decode("utf-8-sig"), newline="")
    for row in csv.DictReader(table, delimiter="\t"):
        if row["Language_Type"] == "L" and row["Scope"] in {"I", "M"}:
            names_by_id[row["Id"]] = []
            add_name(names_by_id[row["Id"]], row["Ref_Name"])

    name_index = io.StringIO(name_index_bytes.decode("utf-8-sig"), newline="")
    for row in csv.DictReader(name_index, delimiter="\t"):
        names = names_by_id.get(row["Id"])
        if names is not None:
            add_name(names, row["Print_Name"])

    return names_by_id


def generate_ethnologue_by_id(zip_bytes: bytes) -> OrderedDict[str, list[str]]:
    """Return living Ethnologue language IDs grouped with language-name variants."""
    names_by_id: OrderedDict[str, list[str]] = OrderedDict()
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
        with archive.open(f"{ETHNOLOGUE_DIR}/LanguageCodes.tab") as raw:
            table = io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")
            for row in csv.DictReader(table, delimiter="\t"):
                if row["LangStatus"] == "L":
                    names_by_id[row["LangID"]] = []
                    add_name(names_by_id[row["LangID"]], row["Name"])

        with archive.open(f"{ETHNOLOGUE_DIR}/LanguageIndex.tab") as raw:
            table = io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")
            for row in csv.DictReader(table, delimiter="\t"):
                names = names_by_id.get(row["LangID"])
                if names is not None and row["NameType"] in {"L", "LA", "LP"}:
                    add_name(names, row["Name"])

    return names_by_id


def combine_by_source_id(*sources: dict[str, list[str]]) -> OrderedDict[str, list[str]]:
    """Merge source records by stable language ID, not by alias overlap.

    A previous name-overlap merge collapsed thousands of unrelated languages
    through ambiguous aliases such as short ethnonyms. ISO 639-3 IDs and
    Ethnologue LangIDs share the same code space, so they are the safer identity
    boundary for combining these two sources.
    """
    combined: OrderedDict[str, list[str]] = OrderedDict()
    for source in sources:
        for language_id, names in source.items():
            combined.setdefault(language_id, [])
            for name in names:
                add_name(combined[language_id], name)
    return combined


def write_json(path: Path, entries: list[list[str]]) -> None:
    with path.open("w", encoding="utf-8") as output:
        json.dump({"all-languages": entries}, output, ensure_ascii=False, indent=2)
        output.write("\n")


def main() -> None:
    iso_by_id = generate_iso6393_by_id(download(ISO_639_3_TABLE_URL), download(ISO_639_3_NAME_INDEX_URL))
    ethnologue_by_id = generate_ethnologue_by_id(download(ETHNOLOGUE_CODE_DATA_URL))
    combined_by_id = combine_by_source_id(iso_by_id, ethnologue_by_id)

    outputs = {
        "all-languages-iso6393.json": sorted_entries(iso_by_id),
        "all-languages-ethnologue.json": sorted_entries(ethnologue_by_id),
        "all-languages-combined.json": sorted_entries(combined_by_id),
    }
    for filename, entries in outputs.items():
        if len(entries) < 7000:
            raise SystemExit(f"{filename}: expected at least 7000 entries, got {len(entries)}")
        write_json(ROOT / filename, entries)
        print(f"{filename}: {len(entries)} entries")


if __name__ == "__main__":
    main()
