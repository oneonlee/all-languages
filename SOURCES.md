# all-languages JSON sources

Generated files use the contract `{"all-languages": [[...], ...]}` and intentionally contain only source-provided names, not stable IDs.

## `all-languages-iso6393.json`

- Source: ISO 639-3 code tables published by SIL, the ISO 639 Set 3 Language Coding Agency.
- Input tables:
  - `https://iso639-3.sil.org/sites/iso639-3/files/downloads/iso-639-3.tab`
  - `https://iso639-3.sil.org/sites/iso639-3/files/downloads/iso-639-3_Name_Index.tab`
- Filter: `Language_Type == L` (living) and `Scope in {I, M}` (individual languages and macrolanguages).
- Names: `Ref_Name` plus source `Print_Name` aliases from the Language Names Index.
- Generated count: 7,084 language entries.

## `all-languages-ethnologue.json`

- Source: Ethnologue 29th edition / SIL Global 2026 language-code data, linked from Harvest Information Standards Registry of Languages (ROL) 2026 updates.
- Input table package: `https://hisregistries.org/wp-content/uploads/filebase/rol/Language_Code_Data_20260217.zip`
- Filter: `LangStatus == L` (living languages) from `LanguageCodes.tab`.
- Names: primary language name from `LanguageCodes.tab` plus language-level names from `LanguageIndex.tab` where `NameType in {L, LA, LP}`; dialect name rows are excluded.
- Generated count: 7,170 language entries.

## `all-languages-combined.json`

- Sources: the two generated source dictionaries above.
- Merge key: stable source language ID (`ISO 639-3 Id` / Ethnologue `LangID`), not raw alias overlap.
- Rationale: name-only overlap is too broad because unrelated languages can share short or ambiguous aliases; ID-based merging avoids transitive over-merge while still combining source-provided aliases for the same language.
- Generated count: 7,307 language entries.
- Total name/alias elements: 43,364.

## Regeneration

Run:

```sh
python3 scripts/generate_all_languages.py
```

Then validate:

```sh
python3 -m json.tool all-languages-iso6393.json >/dev/null
python3 -m json.tool all-languages-ethnologue.json >/dev/null
python3 - <<'PY'
import json
for path in ['all-languages-iso6393.json', 'all-languages-ethnologue.json', 'all-languages-combined.json']:
    data = json.load(open(path, encoding='utf-8'))
    assert list(data) == ['all-languages']
    assert len(data['all-languages']) >= 7000
    assert all(isinstance(x, list) and x and all(isinstance(s, str) and s for s in x) for x in data['all-languages'])
    print(path, len(data['all-languages']))
PY
```
