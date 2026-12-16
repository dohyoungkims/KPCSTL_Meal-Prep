"""Publish a limited, validated view of the church's 2027 meal workbook."""

import argparse
from datetime import date, datetime, timedelta
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile
from unicodedata import normalize
from zipfile import ZipFile


YEAR = 2027
MAX_FILE_SIZE = 8 * 1024 * 1024
KINDS = {"순", "청년부", "절기"}
# Only display labels approved for the public planner belong here.
TEAMS = {
    "샬롬", "코너스톤", "산돌", "새창조", "코이노니아", "임마누엘", "오직영광",
    "엘리에셀·로고스", "엘리에셀", "로고스", "디모데", "EM", "청년부",
    "브릿지",
}
LEADERS = {"박철재", "안상남", "장지호", "안성배", "오규복", "양희진", "서진극",
           "김선중·노근형", "김선중", "노근형", "기영재", "김인호", "김미아"}
YOUTH_UNIT = re.compile(r"(?:청년부\s*)?([1-9]|[A-D])\s*(조|팀|그룹)")
# 청년부 serving groups named by their 순, e.g. "태영순 · 가영순"
YOUTH_GROUPS = re.compile(r"[가-힣]{1,6}순(?: · [가-힣]{1,6}순){0,3}")
# Bridge serves as two different 가네 together (or one), shown where a 순장 name would be
BRIDGE_PAIR = re.compile(r"(김가네|심가네|조가네|이가네)(?: · (?!\1)(김가네|심가네|조가네|이가네))?")
SCHEDULE_HEADERS = {1: "주일", 2: "구분", 3: "담당 순 / 부서", 4: "순장명¹", 13: "청년부 내부 담당"}


class InvalidSource(ValueError):
    """A source issue that is safe to report without logging any workbook values."""


def label(value):
    return normalize("NFC", value.strip()) if isinstance(value, str) else ""


def public_note(day, kind, team):
    if day == date(YEAR, 3, 28) and kind == "절기" and team == "청년부":
        return "부활절 특별 애찬입니다. 순마다 메뉴를 한 가지씩 준비하고(청년부 · 브릿지 · EM 제외), 음식이 주방에 도착하면 청년부가 상차림 · 배식 · 주방 정리를, EM이 테이블 세팅 · 물과 컵 · 쓰레기를 맡습니다."
    if day == date(YEAR, 11, 21) and kind == "절기" and team == "브릿지":
        return "추수감사 특별 애찬입니다. 순마다 메뉴를 한 가지씩 준비하고(청년부 · 브릿지 · EM 제외), 음식이 주방에 도착하면 브릿지(김가네 · 조가네)가 상차림 · 배식 · 주방 정리를, EM이 테이블 세팅 · 물과 컵 · 쓰레기를 맡습니다."
    if kind == "청년부":
        return "청년부에서 학기별로 내부 담당을 정합니다."
    return ""


def read_days(sheet):
    rows = sheet.iter_rows(min_row=8, max_row=60, min_col=2, max_col=14, values_only=True)
    headers = next(rows)
    if any(label(headers[i - 1]) != value for i, value in SCHEDULE_HEADERS.items()):
        raise InvalidSource("The schedule header layout changed. Review the export mapping.")

    days = []
    for row_number, row in enumerate(rows, 9):
        day = row[0].date() if isinstance(row[0], datetime) else row[0]
        kind, team, leader = map(label, row[1:4])
        if not isinstance(day, date) or kind not in KINDS or team not in TEAMS:
            raise InvalidSource(f"Review the date, category or public team label in schedule row {row_number}.")
        youth = label(row[12]) if kind == "청년부" else ""
        unit = YOUTH_UNIT.fullmatch(youth)
        days.append({
            "date": day.isoformat(),
            "kind": kind,
            "team": team,
            "leader": leader if leader in LEADERS or (team == "브릿지" and BRIDGE_PAIR.fullmatch(leader)) else "",
            "note": public_note(day, kind, team),
            "contact": "",
            "youthTeam": "".join(unit.groups()) if unit else (youth if YOUTH_GROUPS.fullmatch(youth) else ""),
            "volunteers": None,
        })
    days.sort(key=lambda entry: entry["date"])
    return days


def validate(document):
    if type(document) is not dict or set(document) != {"year", "days"}:
        raise InvalidSource("Unexpected public document fields.")
    if type(document["year"]) is not int or document["year"] != YEAR:
        raise InvalidSource("Incorrect public calendar year.")
    days = document["days"]
    if type(days) is not list or len(days) != 52:
        raise InvalidSource("The public calendar must contain all 52 Sundays.")
    january = date(YEAR, 1, 1)
    first_sunday = january + timedelta(days=(6 - january.weekday()) % 7)
    fields = {"date", "kind", "team", "leader", "note", "contact", "youthTeam", "volunteers"}
    for index, entry in enumerate(days):
        if type(entry) is not dict or set(entry) != fields:
            raise InvalidSource(f"Unexpected public fields in week {index + 1}.")
        day = first_sunday + timedelta(weeks=index)
        kind, team = entry["kind"], entry["team"]
        if (any(type(entry[key]) is not str for key in fields - {"volunteers"})
                or entry["date"] != day.isoformat() or kind not in KINDS or team not in TEAMS
                or not (entry["leader"] in LEADERS | {""} or (team == "브릿지" and BRIDGE_PAIR.fullmatch(entry["leader"])))
                or entry["contact"] != "" or entry["volunteers"] is not None):
            raise InvalidSource(f"Invalid public value in week {index + 1}.")
        unit = entry["youthTeam"]
        if unit and (kind != "청년부" or not (re.fullmatch(r"[1-9A-D](조|팀|그룹)", unit) or YOUTH_GROUPS.fullmatch(unit))):
            raise InvalidSource(f"Invalid public youth unit in week {index + 1}.")
        if entry["note"] != public_note(day, kind, team):
            raise InvalidSource(f"Use the approved public note in week {index + 1}.")


def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise InvalidSource("Duplicate keys in the public calendar.")
    return result


def export(path):
    from openpyxl import load_workbook

    with path.open("rb") as source:
        content = source.read(MAX_FILE_SIZE + 1)
    if len(content) > MAX_FILE_SIZE:
        raise InvalidSource("The source exceeds the expected workbook size.")
    stream = BytesIO(content)
    with ZipFile(stream) as archive:
        if sum(part.file_size for part in archive.infolist()) > 64 * 1024 * 1024:
            raise InvalidSource("The expanded workbook exceeds the permitted size.")
    book = load_workbook(stream, read_only=True, data_only=True, keep_links=False)
    try:
        return {"year": YEAR, "days": read_days(book["연간 순서"])}
    finally:
        book.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--workbook", type=Path, help="Export from a local, privately downloaded XLSX file.")
    mode.add_argument("--check", type=Path, help="Validate the public JSON without accessing any workbook.")
    parser.add_argument("--output", type=Path, help="Destination for a local export (default: site/schedule.json).")
    args = parser.parse_args()
    if args.check and args.output:
        parser.error("--output is only valid with --workbook.")
    try:
        if args.check:
            if args.check.stat().st_size > 100_000:
                raise InvalidSource("Unexpected public calendar size.")
            document = json.loads(args.check.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
            validate(document)
            print("Validated all 52 public Sunday records.")
            return
        target = args.output or Path("site/schedule.json")
        if target.suffix.lower() != ".json" or target.resolve() == args.workbook.resolve():
            raise InvalidSource("Choose a separate JSON destination for the export.")
        document = export(args.workbook)
        validate(document)
        serialized = json.dumps(document, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent, delete=False) as tmp:
            tmp.write(serialized)
        os.chmod(tmp.name, 0o644)
        os.replace(tmp.name, target)
    except InvalidSource as error:
        sys.exit(str(error))
    except Exception as error:
        # I/O and parser errors can embed private file contents.
        sys.exit(f"Schedule processing failed ({type(error).__name__}). No schedule was published.")
    print(f"Validated {len(document['days'])} Sundays.")


if __name__ == "__main__":
    main()
