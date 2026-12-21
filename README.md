# KPCSTL 주일 애찬

[연간 섬김표](https://dohyoungkims.github.io/KPCSTL_Meal-Prep/calendar.html)와 [월별 순서표](https://dohyoungkims.github.io/KPCSTL_Meal-Prep/)는 같은 공개 일정 파일을 읽습니다. 순 이름을 누르면 담당 날짜를 볼 수 있습니다. 두 화면 모두 조회 전용입니다.

## 일정을 수정할 때

1. 교내봉사부 구글 시트의 **데이터(편집)** 탭에서 날짜와 담당 순, 순장 정보를 수정합니다.
2. 상단 **🍚 애찬 → 디자인 새로고침 (데이터 탭 기준)** 을 선택하면 시트 안의 연간 일정과 순별 일정에도 변경 사항이 반영됩니다.
3. GitHub Actions는 15분마다 원본을 확인하도록 설정되어 있습니다. 실행이 지연될 수 있습니다. 바로 게시하려면 **Actions → Publish meal planner → Run workflow** 를 선택하세요.

## 공개 범위와 검증

저장소의 MEAL_SHEET_ID 시크릿에 원본 시트 ID를 보관합니다. 빌드에서 데이터 탭의 A1:F53만 읽어 2027년 주일 52개와 담당 순, 순장, 담당 부서를 검증합니다. 등록된 이름과 미리 정한 안내 문구만 게시됩니다. 원본 파일과 내부 메모는 게시하지 않습니다.

새로운 순이나 담당자를 등록하면 관리자가 scripts/export_schedule.py의 공개 목록을 먼저 갱신해야 합니다. 검증이나 원본 조회에 실패하면 이전 공개 일정이 유지됩니다. 저장소에 포함된 site/schedule.json은 로컬 테스트용 사본입니다. 배포 시마다 시트에서 새로 만듭니다.

로컬 검증은 저장소 루트에서 실행합니다.

```sh
python3 scripts/export_schedule.py --check site/schedule.json
python3 -m http.server 8000 --directory site
```
