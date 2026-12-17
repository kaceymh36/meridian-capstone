"""Convert the saved Firecrawl HTML's first table to CSV; no network calls."""

import csv
from html.parser import HTMLParser
from pathlib import Path


class FirstTable(HTMLParser):
    def __init__(self):
        super().__init__()
        self.started = False
        self.finished = False
        self.rows = []
        self.row = None
        self.cell = None
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if self.finished:
            return
        if tag == "table":
            if self.started:
                raise ValueError("Nested table requires review.")
            self.started = True
        if not self.started:
            return
        if tag == "span":
            style = attrs.get("style", "").replace(" ", "").lower()
            if self.hidden or "display:none" in style:
                self.hidden += 1
        if tag == "tr":
            self.row = []
        elif tag in ("th", "td"):
            if any(attrs.get(key, "1") != "1" for key in ("rowspan", "colspan")):
                raise ValueError("Merged cells require review.")
            self.cell = []
        elif self.cell is not None and not self.hidden:
            if tag == "br":
                self.cell.append(" ")
            elif tag == "img":
                self.cell.append(attrs.get("alt", "") + " ")

    def handle_data(self, data):
        if self.cell is not None and not self.hidden:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if self.finished or not self.started:
            return
        if tag == "span" and self.hidden:
            self.hidden -= 1
        elif tag in ("th", "td") and self.cell is not None:
            # Collapse HTML layout whitespace; keep numbers as strings.
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            if self.row:
                self.rows.append(self.row)
            self.row = None
        elif tag == "table":
            self.finished = True


def main():
    data_dir = Path(__file__).resolve().parents[1] / "data"
    parser = FirstTable()
    parser.feed((data_dir / "largest_companies_firecrawl.html").read_text(encoding="utf-8"))
    rows = parser.rows
    if not parser.finished or len(rows) < 2:
        raise ValueError("No complete table with data was found.")
    if rows[0][:3] != ["Rank", "Name", "Industry"]:
        raise ValueError("The first table has unexpected headings.")
    if any(len(row) != len(rows[0]) for row in rows):
        raise ValueError("Table rows have inconsistent column counts.")
    output = data_dir / "largest_companies.csv"
    with output.open("w", newline="", encoding="utf-8") as stream:
        csv.writer(stream).writerows(rows)
    with output.open(newline="", encoding="utf-8") as stream:
        assert list(csv.reader(stream)) == rows
    print(f"Saved and verified {len(rows) - 1} rows, {len(rows[0])} columns.")


if __name__ == "__main__":
    main()
