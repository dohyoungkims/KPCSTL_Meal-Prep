"""Publish a limited, validated view of the church's 2027 meal workbook."""

import argparse
import csv
from datetime import date, datetime, timedelta
from io import BytesIO, StringIO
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
# Only approved labels can reach the public site. Shared names are ordered pairs.
LEADERS = {
    "샬롬": "박철재", "코너스톤": "안상남", "엘리에셀": "김선중", "임마누엘": "양희진",
    "산돌": "장지호", "오직영광": "서진극", "새창조": "안성배", "코이노니아": "오규복",
    "디모데": "기영재", "로고스": "노근형",
}
for pair in ("코너스톤 · 로고스", "임마누엘 · 로고스", "엘리에셀 · 로고스", "임마누엘 · 새창조"):
    LEADERS[pair] = " · ".join(LEADERS[team] for team in pair.split(" · "))
CONTACTS = {"청년부": "박진아", "EM": "조수안"}
YOUTH_TEAM = "태영순 · 가영순"
YOUTH_UNIT = re.compile(r"(?:청년부\s*)?([1-9]|[A-D])\s*(조|팀|그룹)")
BRIDGE_PAIR = re.compile(r"(김가네|심가네|조가네|이가네) · (?!\1)(김가네|심가네|조가네|이가네)")
BRIDGE_ALL = "브릿지 전체"
SHEET_HEADERS = ("날짜", "구분", "담당 순 · 부서", "순장 · 연락", "특별 주일", "안내 · 비고")
FEASTS = {"2027-03-28": ("부활절", "청년부"), "2027-11-21": ("추수감사주일", "브릿지")}
HOLIDAYS = {
    "2027-05-30": "메모리얼 데이 연휴",
    "2027-07-04": "미국 독립기념일 · 참석 인원 확인",
    "2027-09-05": "노동절 연휴",
    "2027-11-28": "추수감사 연휴 · 참석 인원 확인",
}
EM_TENTATIVE = "EM 섬김 날짜는 조율 중입니다."
RETREAT = "사경회(예정) · 다과는 교내봉사부에서 준비합니다. 점심 운영 방식은 미정입니다."
SCHEDULE_HEADERS = {1: "주일", 2: "구분", 3: "담당 순 / 부서", 4: "순장명¹", 13: "청년부 내부 담당"}


class InvalidSource(ValueError):
    """A source issue that is safe to report without logging any workbook values."""


def label(value):
    return normalize("NFC", value.strip()) if isinstance(value, str) else ""


def public_note(day, kind, team):
    if day == date(YEAR, 3, 28) and kind == "절기" and team == "청년부":
        return "부활절 특별 애찬입니다. 순마다 메뉴를 한 가지씩 준비하고(청년부 · 브릿지 · EM 제외), 음식이 주방에 도착하면 청년부가 상차림 · 배식 · 주방 정리를, EM이 테이블 세팅 · 물과 컵 · 쓰레기를 맡습니다."
    if day == date(YEAR, 11, 21) and kind == "절기" and team == "브릿지":
        return "추수감사 특별 애찬입니다. 순마다 메뉴를 한 가지씩 준비하고(청년부 · 브릿지 · EM 제외), 음식이 주방에 도착하면 브릿지 네 순이 함께 상차림 · 배식 · 주방 정리를, EM이 테이블 세팅 · 물과 컵 · 쓰레기를 맡습니다."

    return HOLIDAYS.get(day.isoformat(), "")


def optional_note(day, team):
    if day == "2027-09-26":
        return RETREAT
    if day in {"2027-06-13", "2027-10-31"} and team == "EM":
        return EM_TENTATIVE
    return ""


def split_label(value):
    return re.sub(r"\s*·\s*", " · ", label(value))


def read_sheet(rows):
    if tuple(map(label, next(rows, ()))) != SHEET_HEADERS:
        raise InvalidSource("Unexpected Google Sheet header. Export the six-column schedule tab.")
    days = []
    for number, row in enumerate(rows, 2):
        if all(v is None or isinstance(v, str) and not v.strip() for v in row):
            continue
        error = InvalidSource(f"Review the public date, team or assignment in schedule row {number}.")
        if len(row) != 6 or len(days) >= 52:
            raise error
        stamp = row[0].date() if isinstance(row[0], datetime) else row[0]
        if isinstance(stamp, date):
            stamp = stamp.isoformat()
        if not isinstance(stamp, str) or not re.fullmatch(r"2027-\d{2}-\d{2}", stamp):
            raise error
        try:
            day = date.fromisoformat(stamp)
        except ValueError:
            raise error from None
        category, team, person, event, memo = map(label, row[1:])
        team, person = split_label(team), split_label(person)
        if not person or category != (team if team in ("청년부", "브릿지", "EM") else "순"):
            raise error
        kind = "청년부" if team == "청년부" else "순"
        if stamp in FEASTS:
            if (event, team) != FEASTS[stamp]:
                raise error
            kind = "절기"
        leader = contact = youth = ""
        if team == "청년부" and person == YOUTH_TEAM:
            youth = person
        elif team in CONTACTS:
            if person != CONTACTS[team]:
                raise error
            contact = person
        else:
            leader = person
        # Never copy free-text notes. Only recognized flags select fixed public copy.
        note = public_note(day, kind, team)
        if (event == "사경회(예정)" and stamp == "2027-09-26") or (team == "EM" and memo == "날짜 미정"):
            note = optional_note(stamp, team)
        days.append({"date": stamp, "kind": kind, "team": team, "leader": leader,
                     "note": note, "contact": contact, "youthTeam": youth, "volunteers": None})
    days.sort(key=lambda entry: entry["date"])
    return days


def read_days(sheet):
    rows = sheet.iter_rows(min_row=8, max_row=60, min_col=2, max_col=14, values_only=True)
    headers = next(rows)
    if any(label(headers[i - 1]) != value for i, value in SCHEDULE_HEADERS.items()):
        raise InvalidSource("The schedule header layout changed. Review the export mapping.")

    days = []
    for row_number, row in enumerate(rows, 9):
        day = row[0].date() if isinstance(row[0], datetime) else row[0]
        kind, team, leader = map(label, row[1:4])
        team, leader = split_label(team), split_label(leader)
        if not isinstance(day, date):
            raise InvalidSource(f"Review the date, category or public team label in schedule row {row_number}.")
        youth = label(row[12]) if kind == "청년부" else ""
        unit = YOUTH_UNIT.fullmatch(youth)
        if team == "브릿지" and kind == "절기" and leader == "4가네 함께":
            leader = BRIDGE_ALL
        days.append({
            "date": day.isoformat(),
            "kind": kind,
            "team": team,
            "leader": "" if team in CONTACTS else leader,
            "note": public_note(day, kind, team),
            "contact": leader if team in CONTACTS and leader == CONTACTS[team] else "",
            "youthTeam": "".join(unit.groups()) if unit else (youth if youth == YOUTH_TEAM else ""),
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
                or entry["date"] != day.isoformat() or entry["volunteers"] is not None):
            raise InvalidSource(f"Invalid public value in week {index + 1}.")
        stamp, leader, contact, unit = entry["date"], entry["leader"], entry["contact"], entry["youthTeam"]
        feast = FEASTS.get(stamp)
        expected_kind = "절기" if feast else ("청년부" if team == "청년부" else "순")
        if kind != expected_kind or (feast and team != feast[1]):
            raise InvalidSource(f"Invalid public category in week {index + 1}.")
        if team == "브릿지":
            assigned = leader == BRIDGE_ALL if feast else BRIDGE_PAIR.fullmatch(leader)
        elif team in CONTACTS:
            assigned = not leader
        else:
            assigned = team in LEADERS and leader == LEADERS[team]
        if (not assigned or (contact and contact != CONTACTS.get(team))
                or (unit and (kind != "청년부" or not (unit == YOUTH_TEAM or re.fullmatch(r"[1-9A-D](조|팀|그룹)", unit))))):
            raise InvalidSource(f"Invalid public assignment in week {index + 1}.")
        if entry["note"] not in {public_note(day, kind, team), optional_note(stamp, team) or public_note(day, kind, team)}:
            raise InvalidSource(f"Use the approved public note in week {index + 1}.")


def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise InvalidSource("Duplicate keys in the public calendar.")
    return result


def export(path, from_csv=False):
    with path.open("rb") as source:
        content = source.read(MAX_FILE_SIZE + 1)
    if len(content) > MAX_FILE_SIZE:
        raise InvalidSource("The source exceeds the expected workbook size.")
    if from_csv:
        rows = csv.reader(StringIO(content.decode("utf-8-sig"), newline=""), strict=True)
        return {"year": YEAR, "days": read_sheet(rows)}
    from openpyxl import load_workbook

    stream = BytesIO(content)
    with ZipFile(stream) as archive:
        if sum(part.file_size for part in archive.infolist()) > 64 * 1024 * 1024:
            raise InvalidSource("The expanded workbook exceeds the permitted size.")
    book = load_workbook(stream, read_only=True, data_only=True, keep_links=False)
    try:
        if "데이터(편집)" in book.sheetnames:
            return {"year": YEAR, "days": read_sheet(book["데이터(편집)"].values)}
        return {"year": YEAR, "days": read_days(book["연간 순서"])}
    finally:
        book.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--csv", type=Path, help="Export the six-column data tab from a local UTF-8 CSV.")
    mode.add_argument("--workbook", type=Path, help="Export from a local, privately downloaded XLSX file.")
    mode.add_argument("--check", type=Path, help="Validate the public JSON without accessing any workbook.")
    parser.add_argument("--output", type=Path, help="Destination for a local export (default: site/schedule.json).")
    args = parser.parse_args()
    if args.check and args.output:
        parser.error("--output is only valid with --workbook or --csv.")
    try:
        if args.check:
            if args.check.stat().st_size > 100_000:
                raise InvalidSource("Unexpected public calendar size.")
            document = json.loads(args.check.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
            validate(document)
            print("Validated all 52 public Sunday records.")
            return
        target = args.output or Path("site/schedule.json")
        source = args.workbook or args.csv
        if target.suffix.lower() != ".json" or target.resolve() == source.resolve():
            raise InvalidSource("Choose a separate JSON destination for the export.")
        document = export(source, from_csv=args.csv is not None)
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
