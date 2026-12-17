"""Preview changes against the previous top tens, optionally applying the release."""
import argparse
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import pandas as pd

from process_all_events import rankings, save


def compare(data):
    changes = defaultdict(list)
    entrants = {}
    records = []
    for event, sheets in data.items():
        previous = pd.read_excel(Path("EndResult") / f"{event}.xlsx", sheet_name=None)
        for sheet, rows in sheets.items():
            old = previous[sheet].set_index("Name")
            top = rows.head(10).set_index("Name")
            label = f"{event} / {sheet}"
            if len(top) and (old.empty or top.iloc[0].Poeng > old.iloc[0].Poeng):
                records.append(f"- {label} – {top.index[0]} ({top.iloc[0].Tid})")
            for rank, (name, row) in enumerate(top.iterrows(), 1):
                if name not in old.index:
                    category = "ADDED"
                    entrants[name] = row.Gender
                    points = str(row.Poeng)
                elif row.Poeng > old.loc[name].Poeng:
                    category = "IMPROVED"
                    points = f"{old.loc[name].Poeng} → {row.Poeng}"
                elif row.Poeng < old.loc[name].Poeng:
                    raise ValueError(f"Lost best result for {name} in {label}")
                else:
                    continue
                changes[category].append(
                    f"- **{name}** – {label}, #{rank}, {points} points ({row.Tid}) – {row.Dato}")
            for name in old.index.difference(top.index):
                changes["REMOVED"].append(f"- **{name}** – {label} ({old.loc[name].Tid})")
    return changes, entrants, records


def report(data, date):
    changes, entrants, records = compare(data)
    lines = [f"# TSLK top-ten update – {date}", "",
             f"{len(records)} new club records, {len(changes['IMPROVED'])} improved entries, "
             f"{len(changes['ADDED'])} additions by {len(entrants)} swimmers "
             f"and {len(changes['REMOVED'])} displaced entries.", "",
             "## Swimmers entering event lists", ""]
    lines.extend(f"- {name} ({gender})" for name, gender in sorted(entrants.items()))
    if records:
        lines.extend(["", "## Club records", "", *records])
    for section in ("IMPROVED", "ADDED", "REMOVED"):
        lines.extend(["", f"## {section}", "", *changes[section]])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Save results after reviewing the preview")
    args = parser.parse_args()
    data = rankings()
    date = datetime.now().strftime("%d.%m.%Y")
    summary = report(data, date)
    print(summary)
    if args.apply:
        save(data)
        Path("NEW_RECORDS_SUMMARY.md").write_text(summary, encoding="utf8")
        Path("results_date.txt").write_text(date + "\n", encoding="utf8")
