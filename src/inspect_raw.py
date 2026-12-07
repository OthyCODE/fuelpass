"""Check the structure of every downloaded MIMIT archive without extracting it.

For each quarter and dataset it reports: number of daily files, missing days,
separator, distinct headers, number of rows with a wrong number of fields,
date format of dtComu and (for prices) the most frequent fuel names.
The report is written to outputs/qa/inspect_raw.md.

Usage: python src/inspect_raw.py
"""

import html
import re
import tarfile
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
# Real HTML entities only (e.g. &#039;). Text like "BAR&C;" is NOT an entity:
# there the ';' is a real separator.
ENTITY = re.compile(r"&#\d+;|&#x[0-9a-fA-F]+;|&(?:amp|quot|apos|lt|gt|nbsp);")
OUT = ROOT / "outputs" / "qa" / "inspect_raw.md"


def iter_members(archive: Path):
    """Yield (file name, text) for every CSV inside a .tar.gz archive."""
    with tarfile.open(archive, "r:gz") as tar:
        for member in tar:
            if member.isfile() and member.name.endswith(".csv"):
                raw = tar.extractfile(member).read()
                try:
                    text = raw.decode("utf-8")
                except UnicodeDecodeError:
                    text = raw.decode("latin-1")
                yield Path(member.name).name, text


def fix_entities(line: str, sep: str) -> str:
    """Decode HTML entities; a decoded separator becomes a space."""
    def repl(m: re.Match) -> str:
        char = html.unescape(m.group(0))
        return " " if char == sep else char
    return ENTITY.sub(repl, line)


def quarter_days(name: str) -> list[date]:
    """All calendar days of a quarter called like '2022_1_tr'."""
    year, q = int(name[:4]), int(name[5])
    start = date(year, 3 * q - 2, 1)
    end = date(year + (q == 4), 1 if q == 4 else 3 * q + 1, 1)
    return [start + timedelta(d) for d in range((end - start).days)]


def inspect(archive: Path) -> dict:
    seps, headers, bad_rows, rows, fuels, dt_formats = (
        Counter(), Counter(), 0, 0, Counter(), Counter())
    days, odd_header, names = set(), [], Counter()
    for fname, text in iter_members(archive):
        names[fname] += 1
        m = re.search(r"(\d{8})\.csv$", fname)
        if m:
            days.add(date(int(m[1][:4]), int(m[1][4:6]), int(m[1][6:])))
        lines = text.splitlines()
        h = next(i for i, line in enumerate(lines[:5]) if line.startswith("idImpianto"))
        if h != 1:
            odd_header.append(fname)
        header = lines[h]
        sep = "|" if header.count("|") > header.count(";") else ";"
        seps[sep] += 1
        headers[header] += 1
        n_fields = header.count(sep) + 1
        for line in lines[h + 1:]:
            if not line:
                continue
            rows += 1
            # HTML entities such as &#039; contain ';' and must not count as separators
            clean = fix_entities(line, sep)
            parts = clean.split(sep)
            if len(parts) != n_fields:
                bad_rows += 1
                continue
            if "descCarburante" in header:
                fuels[parts[1]] += 1
                dt = parts[4]
                dt_formats[re.sub(r"\d", "9", dt)] += 1
    expected = set(quarter_days(archive.name[:9]))
    return dict(files=len(days), missing=sorted(expected - days), seps=seps,
                headers=headers, bad_rows=bad_rows, rows=rows, fuels=fuels,
                dt_formats=dt_formats, odd_header=odd_header,
                repeated_files=[n for n, c in names.items() if c > 1])


def main() -> None:
    lines = ["# Raw archive inspection", ""]
    for kind in ["prezzi", "anagrafica"]:
        for archive in sorted((RAW_DIR / kind).glob("*_tr.tar.gz")):
            r = inspect(archive)
            print(f"{kind} {archive.name}: {r['files']} files, {r['rows']:,} rows, "
                  f"{r['bad_rows']} bad, seps {dict(r['seps'])}")
            lines += [f"## {kind} {archive.name}", "",
                      f"- files: {r['files']}, rows: {r['rows']:,}, "
                      f"rows with wrong field count: {r['bad_rows']}",
                      f"- missing days: {[d.isoformat() for d in r['missing']]}",
                      f"- separators: {dict(r['seps'])}",
                      f"- files where the header is not on line 2: {r['odd_header']}",
                      f"- files present more than once: {r['repeated_files']}"]
            for h, n in r["headers"].items():
                lines.append(f"- header ({n} files): `{h}`")
            if r["fuels"]:
                top = ", ".join(f"{k} {v:,}" for k, v in r["fuels"].most_common(12))
                lines.append(f"- top fuels: {top}")
                lines.append(f"- dtComu formats: {dict(r['dt_formats'].most_common(3))}")
            lines.append("")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Report written to {OUT}")


if __name__ == "__main__":
    main()
