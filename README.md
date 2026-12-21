# KPCSTL 주일 애찬

[2027 주일 애찬 순서표 열기](https://dohyoungkims.github.io/KPCSTL_Meal-Prep/)

세인트루이스 한인장로교회 교내봉사부의 공개 순서표입니다. 휴대폰과 컴퓨터에서 담당 주일을 월별 또는 순별로 확인할 수 있습니다. 공개 사이트는 조회 전용입니다.

## 관리자가 순서표를 게시하는 방법

팀장 권한으로 최신 운영대장을 내려받아 저장소 밖의 다운로드 폴더에 보관합니다. 처음 사용할 때 다음 명령으로 로컬 변환 도구를 설치합니다.

```sh
python3 -m venv "$HOME/.venvs/kpc-meals"
"$HOME/.venvs/kpc-meals/bin/python" -m pip install openpyxl==3.1.5 defusedxml==0.7.1
```

저장소 루트에서 아래 명령을 실행합니다. 첫 명령의 파일 경로는 내려받은 사본에 맞춰 조정합니다.

```sh
"$HOME/.venvs/kpc-meals/bin/python" scripts/export_schedule.py --workbook "$HOME/Downloads/2027 애찬 공동 운영.xlsx"
python3 scripts/export_schedule.py --check site/schedule.json
git diff -- site/schedule.json
```

변경된 날짜와 순이 승인 내용과 일치하면 공개 일정 파일만 커밋합니다.

```sh
git add -- site/schedule.json
git commit --only -m "승인된 애찬 순서 갱신" -- site/schedule.json
git push origin main
```

GitHub Actions가 공개 일정의 항목과 안내 문구를 검증한 뒤 게시합니다. **Actions → Publish meal planner → Run workflow**에서는 현재 저장소에 저장된 순서표를 다시 게시할 수 있습니다.

로컬 미리보기는 다음 명령을 실행한 뒤 브라우저에서 `http://localhost:8000`을 엽니다.

```sh
python3 -m http.server 8000 --directory site
```
