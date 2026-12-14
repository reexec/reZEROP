# 분석 문서 색인

원본 디스크와 실행 파일에서 확인한 사실(**확인됨**), 가설(**추정**), 미해결 질문(**미확정**)을 주제별로 둔다. 문서를 추가하거나 이름을 바꾸면 같은 작업에서 이 색인을 갱신한다.

| 문서 | 내용 |
|---|---|
| [disc-image.md](disc-image.md) | ULKS-46146 원본 UMD의 신원(redump #4015와 일치), `PARAM.SFO`, 파일 구성 |
| [executable.md](executable.md) | 원본 실행 파일(`BOOT.BIN`, PRX `PZero`) 구조, 세그먼트, lift 커버리지(90.5%), import 라이브러리 및 `lift_audit.py` 결과 |
| [boot.md](boot.md) | 부팅 진행 측정(첫 동영상·세이브 대화상자 통과, 자동 저장 반복에서 정지, OpenGL 렌더러 멈춤), ISO 파일 읽기, 정적 import 커버리지(131/205), 진행 이력 |

---

# Analysis index

Findings from the original disc and executable, by topic, marked **confirmed**, **inferred** or **unresolved**. Update this index in the same task whenever a document is added or renamed.

| Document | Contents |
|---|---|
| [disc-image.md](disc-image.md) | Identity (matches redump #4015), `PARAM.SFO` and file layout of the original ULKS-46146 UMD |
| [executable.md](executable.md) | Structure of `BOOT.BIN` (PRX `PZero`), segments, lift coverage (90.5%), imported libraries, and the `lift_audit.py` summary |
| [boot.md](boot.md) | Boot progress (past the first video and the save dialog, stops in a repeating autosave; OpenGL renderer hang), ISO file reads, static import coverage (131/205), history |
