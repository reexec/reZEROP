# 작업 지시: 부팅 경로 진행 (issue #3)

설계: [20261215-i003-boot-to-first-frame.md](../design/20261215-i003-boot-to-first-frame.md). 브랜치: `i003-boot-to-first-frame`(main `ef006f6`에서). 커밋 제목 끝에 `(#3)`.

1. `third_party/repsp`를 `1f4b1b7`(v0.0.40)로 옮긴다. `third_party` 안의 파일은 고치지 않는다.
2. Win64 Debug/Release 빌드와 생성 코드 포함 CTest.
3. 측정(설계 §3): 헤드리스 600·1800 vblank, 창 모드, `import_coverage.py`.
4. 문서: `docs/analysis/boot.md` 재작성, `THIRD_PARTY_NOTICES.md` 고정점, `EXECUTABLE_DESIGN` 정적 대조 수치, 분석 색인(필요하면), 작업 로그 `docs/work-logs/20261215-i003-boot-to-first-frame.md`.
5. 후속 제안을 `boot.md` §후속과 작업 로그에 적는다(repsp issue로 보낼 것과 이 저장소에서 할 것을 나눈다).

지킬 것: 게임 데이터·생성 코드·세이브·로그는 커밋하지 않는다. push·PR·merge·tag는 사용자 요청 시에만.

---

# Work order: boot-path progress (issue #3)

Design: [20261215-i003-boot-to-first-frame.md](../design/20261215-i003-boot-to-first-frame.md). Branch: `i003-boot-to-first-frame` (from main `ef006f6`). Commit titles end in `(#3)`.

1. Move `third_party/repsp` to `1f4b1b7` (v0.0.40). No file inside `third_party` is changed.
2. Win64 Debug/Release builds and the full CTest with generated code.
3. Measure (design §3): headless for 600 and 1,800 vblanks, windowed, and `import_coverage.py`.
4. Documents:
   * rewrite `docs/analysis/boot.md`;
   * the pin in `THIRD_PARTY_NOTICES.md`;
   * the static coverage numbers in `EXECUTABLE_DESIGN`;
   * the analysis index, if needed;
   * the work log `docs/work-logs/20261215-i003-boot-to-first-frame.md`.
5. Record follow-ups in `boot.md`'s follow-up section and in the work log, split between what goes to repsp issues and what is done here.

Must hold: no game data, generated code, saves or logs are committed; push, pull request, merge and tag only on the user's request.
