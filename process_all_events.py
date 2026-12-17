"""Rebuild TSLK rankings from exports, archived exports and manual exceptions."""
from collections import defaultdict
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZipFile

import pandas as pd
from openpyxl import load_workbook

RAW = Path("Rawdata")
SHEETS = ("Male_25m", "Male_50m", "Female_25m", "Female_50m")
COLUMNS = ["Name", "Tid", "Poeng", "Dato", "Sted", "Pool", "Gender"]


def display_name(value):
    name = value.removeprefix("Navn:").strip()
    if name == "Solum Ole Peder Uthus":
        return "Ole Peder Uthus Solum"
    if "," in name:
        last, first = name.split(",", 1)
        return f"{first.strip()} {last.strip()}"
    return name


def event_name(value):
    return re.sub("Individuell medley", "Medley", value.strip(), flags=re.I)


def exports():
    for folder in (RAW / "Org", RAW):
        for file in sorted(folder.glob("grdRanking*.xlsx")):
            yield file, file.parent == RAW
        for file in sorted(folder.glob("*.zip")):
            with ZipFile(file) as archive:
                for member in sorted(archive.namelist()):
                    if Path(member).match("grdRanking*.xlsx"):
                        yield BytesIO(archive.read(member)), False


def read_export(source):
    book = load_workbook(source, read_only=True, data_only=True)
    try:
        name = None
        for row in book.active.iter_rows(min_row=2, values_only=True):
            if str(row[0]).startswith("Navn:"):
                name = display_name(row[0])
                continue
            _, event, time, points, date, town, pool = row[:7]
            if not name or pool not in ("25m", "50m") or not isinstance(points, (int, float)):
                raise ValueError(f"Invalid result in {source}: {row}")
            yield event_name(event), (name, time, points, date, town, pool)
    finally:
        book.close()


def rankings():
    # Published results break points ties, including equal scores for the same swimmer.
    categories = {}
    previous = defaultdict(list)
    for file in sorted(Path("Statistics").glob("*_statistics.xlsx")):
        event = file.stem.removesuffix("_statistics")
        for sheet, frame in pd.read_excel(file, sheet_name=None).items():
            for row in frame[COLUMNS].itertuples(index=False, name=None):
                categories[row[0]] = row[-1]
                previous[event].append(row[:-1])
    roster = Path("swimmer_categories.json")
    if roster.exists():
        categories.update(json.loads(roster.read_text(encoding="utf8")))
    results = defaultdict(list)
    current = set()
    count = 0
    for source, active in exports():
        for event, row in read_export(source):
            results[event].append(row)
            if active:
                current.add(event)
                count += 1
    print(f"Current exports: {count} results across {len(current)} events")
    for row in pd.read_excel(RAW / "Exceptions.xlsx").itertuples(index=False):
        name = display_name(row.Name)
        if categories.setdefault(name, row.Gender) != row.Gender:
            raise ValueError(f"Conflicting exception category for {name}")
        results[event_name(row.Event)].append((name, row.Tid, row.Poeng, row.Dato, row.Sted, row.Pool))
    expected = {p.stem for p in Path("EndResult").glob("*.xlsx")}
    if not current or (expected and set(results) != expected):
        raise ValueError(f"Check event coverage: {expected ^ set(results)}")
    missing = {r[0] for rows in results.values() for r in rows
               if categories.get(r[0]) not in ("Male", "Female")}
    if missing:
        raise ValueError("Confirm categories before publishing:\n" + "\n".join(sorted(missing)))
    output = {}
    for event, rows in sorted(results.items()):
        df = pd.DataFrame(previous[event] + rows, columns=COLUMNS[:-1])
        df["Gender"] = df.Name.map(categories)
        # Keep July's points-based ranking. Preserve older results on equal points.
        df = df.sort_values("Poeng", ascending=False, kind="stable").drop_duplicates(["Name", "Pool"])
        output[event] = {}
        for sheet in SHEETS:
            gender, pool = sheet.split("_")
            output[event][sheet] = df[(df.Gender == gender) & (df.Pool == pool)].reset_index(drop=True)
    return output


def save(rankings):
    for event, sheets in rankings.items():
        for folder, suffix, limit in (("EndResult", "", 10), ("Statistics", "_statistics", None)):
            path = Path(folder) / f"{event}{suffix}.xlsx"
            path.parent.mkdir(exist_ok=True)
            if path.exists():
                saved = pd.read_excel(path, sheet_name=None)
                if saved.keys() == sheets.keys() and all(
                    rows.iloc[:limit].equals(saved[sheet]) for sheet, rows in sheets.items()
                ):
                    continue
            with pd.ExcelWriter(path, engine="openpyxl") as writer:
                for sheet, rows in sheets.items():
                    rows.iloc[:limit].to_excel(writer, sheet_name=sheet, index=False)


if __name__ == "__main__":
    save(rankings())
