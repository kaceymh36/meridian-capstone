"""Pull California county estimates from the 2020-2024 ACS 5-year release.

Uses only the Python standard library. The year is the release's ending year.
The .env file is read internally; credentials and response bodies are never logged.
"""

import csv
import json
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "workshop-03/data/census_counties.csv"
FIELDS = ["NAME", "B01003_001E", "B19013_001E"]
# Latest available ACS 5-year release verified on 2026-12-16:
# https://www.census.gov/programs-surveys/acs/data/data-via-api.html
YEAR = 2024


def fetch_json(url):
    # Never print exceptions or response bodies: they may contain the key.
    try:
        with urlopen(url, timeout=30) as response:
            body = response.read()
        if not body.strip():
            raise RuntimeError("The API returned nothing; no CSV was saved.")
        return json.loads(body)
    except HTTPError as error:
        raise RuntimeError(f"Census request failed (HTTP {error.code}).") from None
    except URLError:
        raise RuntimeError("Census connection failed; check network access.") from None
    except (TimeoutError, OSError):
        raise RuntimeError("Census connection failed or timed out.") from None
    except (ValueError, UnicodeError):
        raise RuntimeError("Census returned invalid JSON; no CSV was saved.") from None


def load_key():
    # Supports KEY=value and single/double quoted values; no interpolation.
    env_path = ROOT / ".env"
    if not env_path.is_file():
        raise RuntimeError("The repo-root .env file is missing.")
    for line in env_path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line.startswith("export "):
            line = line[7:].strip()
        name, separator, value = line.partition("=")
        if separator and name.strip() == "CENSUS_API_KEY":
            value = value.strip()
            if value.startswith(("'", '"')):
                quote = value[0]
                end = value.find(quote, 1)
                if end == -1:
                    raise RuntimeError("CENSUS_API_KEY has an unclosed quote.")
                value = value[1:end]
            else:
                value = value.split(" #", 1)[0].strip()
            if value:
                return value
    raise RuntimeError("CENSUS_API_KEY is missing or empty in .env.")


def main():
    year = YEAR
    base = f"https://api.census.gov/data/{year}/acs/acs5"

    # Verify the field definitions using the same API before pulling rows.
    variables = fetch_json(base + "/variables.json")["variables"]
    for field, expected in [("B01003_001E", "TOTAL POPULATION"),
                            ("B19013_001E", "MEDIAN HOUSEHOLD INCOME")]:
        if expected not in variables.get(field, {}).get("concept", "").upper():
            raise RuntimeError("The requested field definition could not be verified.")

    parameters = {"get": ",".join(FIELDS), "for": "county:*", "in": "state:06"}
    print("Request: " + base + "?" + "&".join(
        f"{name}={value}" for name, value in parameters.items()) + "&key=KEY")
    parameters["key"] = load_key()
    result = fetch_json(base + "?" + urlencode(parameters))
    if not isinstance(result, list) or len(result) < 2:
        raise RuntimeError("The API returned no county rows; no CSV was saved.")
    header, *rows = result
    if header != FIELDS + ["state", "county"]:
        raise RuntimeError("Unexpected API columns; no CSV was saved.")
    seen = set()
    for row in rows:
        if len(row) != len(header) or row[3] != "06" or row[4] in seen:
            raise RuntimeError("Invalid or duplicate county row; no CSV was saved.")
        seen.add(row[4])

    # Preserve values (including missing-value codes) exactly as returned.
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT.with_suffix(".csv.tmp")
    with temporary.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["year"] + header)
        writer.writerows([year] + row for row in rows)
    temporary.replace(OUTPUT)
    print(f"Saved {len(rows)} county rows for {year} to workshop-03/data/census_counties.csv")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
    except Exception:
        print("Pull stopped unexpectedly; error details suppressed to protect credentials.",
              file=sys.stderr)
        sys.exit(1)
