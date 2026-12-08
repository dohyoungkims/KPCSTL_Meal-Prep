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
STATUSES = {"확인 전", "확인 요청", "일정 확인", "교환 협의"}
# Only display labels approved for the public planner belong here.
TEAMS = {
    "샬롬", "코너스톤", "산돌", "새창조", "코이노니아", "임마누엘", "오직영광",
    "엘리에셀·로고스", "엘리에셀", "로고스", "디모데", "EM", "청년부",
    "브릿지 A그룹", "브릿지 B그룹", "봉사순 조율 중", "추수감사주일", "부활절",
}
LEADERS = {"박철재", "안상남", "장지호", "안성배", "오규복", "양희진", "서진극",
           "김선중·노근형", "김선중", "노근형", "기영재", "김인호", "김미아"}
YOUTH_UNIT = re.compile(r"(?:청년부\s*)?([1-9]|[A-D])\s*(조|팀|그룹)")
SCHEDULE_HEADERS = {1: "주일", 2: "구분", 3: "담당 순 / 부서", 4: "순장명¹",
                    5: "회신 상태", 13: "청년부 내부 담당"}


class InvalidSource(ValueError):
    """A source issue that is safe to report without logging any workbook values."""


def label(value):
    return normalize("NFC", value.strip()) if isinstance(value, str) else ""


def public_note(day, kind, team, status):
    if day == date(YEAR, 3, 28):
        role = "부활절에는 담당 순이 주일 아침 음식 준비를 마무리하고 식탁 세팅과 뒷정리를 맡습니다."
        return ("함께 섬길 인원이 많은 순을 조율하고 있습니다. " + role
                if team == "봉사순 조율 중" else role)
    if day in (date(YEAR, 12, 19), date(YEAR, 12, 26)):
        return "성탄 애찬일 후보입니다. 교회 일정이 정해지면 해당 주일의 순이 음식 마무리와 식탁 세팅, 뒷정리를 맡습니다."
    if kind == "절기" and team == "추수감사주일":
        return "추수감사 애찬을 준비하는 주일입니다."
    if kind == "청년부":
        if status == "일정 확인":
            return "청년부에서 학기별로 내부 담당을 정합니다."
        if day.month < 7:
            return "봄 학기 청년부 요청 4회에 포함된 후보일입니다. 내부 담당은 청년부에서 정합니다."
        return "가을 학기 청년부 후보일입니다. 횟수와 내부 담당은 청년부와 조율합니다."
    return ""


def read_days(sheet):
    rows = sheet.iter_rows(min_row=8, max_row=60, min_col=2, max_col=14, values_only=True)
    headers = next(rows)
    if any(label(headers[i - 1]) != value for i, value in SCHEDULE_HEADERS.items()):
        raise InvalidSource("The schedule header layout changed. Review the export mapping.")

    days = []
    for row_number, row in enumerate(rows, 9):
        day = row[0].date() if isinstance(row[0], datetime) else row[0]
        kind, team, leader, status = map(label, row[1:5])
        if not isinstance(day, date) or kind not in KINDS or status not in STATUSES or team not in TEAMS:
            raise InvalidSource(f"Review the date, category, public team label or status in schedule row {row_number}.")
        unit = YOUTH_UNIT.fullmatch(label(row[12])) if kind == "청년부" else None
        days.append({
            "date": day.isoformat(),
            "kind": kind,
            "team": team,
            "leader": leader if leader in LEADERS else "",
            "status": status,
            "note": public_note(day, kind, team, status),
            "contact": "",
            "youthTeam": "".join(unit.groups()) if unit else "",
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
    fields = {"date", "kind", "team", "leader", "status", "note", "contact", "youthTeam", "volunteers"}
    for index, entry in enumerate(days):
        if type(entry) is not dict or set(entry) != fields:
            raise InvalidSource(f"Unexpected public fields in week {index + 1}.")
        day = first_sunday + timedelta(weeks=index)
        kind, team, status = entry["kind"], entry["team"], entry["status"]
        if (any(type(entry[key]) is not str for key in fields - {"volunteers"})
                or entry["date"] != day.isoformat() or kind not in KINDS or team not in TEAMS or status not in STATUSES
                or entry["leader"] not in LEADERS | {""} or entry["contact"] != "" or entry["volunteers"] is not None):
            raise InvalidSource(f"Invalid public value in week {index + 1}.")
        unit = entry["youthTeam"]
        if unit and (kind != "청년부" or not re.fullmatch(r"[1-9A-D](조|팀|그룹)", unit)):
            raise InvalidSource(f"Invalid public youth unit in week {index + 1}.")
        if entry["note"] != public_note(day, kind, team, status):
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
