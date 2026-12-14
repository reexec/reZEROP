# 원본 실행 파일 설계 요약 (Pump It Up Zero Portable, `ULKS-46146` v1.04)

이 문서는 원본 실행 파일 분석을 통해 확인한 구조적 사실을 누적 정리한다. 세부 증거는 `docs/analysis/`의 주제별 문서를 참조한다.

---

## 1. 실행 파일 신원 (**확인됨**, 프로젝트 생성 시 `psp_disc.py inspect`로 측정)

* 대상 실행 파일: `PSP_GAME/SYSDIR/BOOT.BIN` (1,104,720 바이트, SHA-1 `46da609499ec053464803182d295000b9e6bb6b6`)
* 형식: plain ELF, PRX (relocatable, e_type 0xFFA0)
* `e_entry`: `0x0005C6B8`(재배치 후 `0x088606B8`)
* lift 기준 주소(`lift.json` `base`): `0x08804000`
* 모듈 이름 `PZero`. `PT_LOAD` 2개: 코드 887,304 바이트(`r-x`), 데이터 file 1,628 / mem 16,945,556 바이트(약 16.2 MiB, 대부분 BSS). 세부: [docs/analysis/executable.md](analysis/executable.md)

## 2. 코드 규모 및 정적 재컴파일 현황 (**확인됨**, issue #1 단계 B)

* `allegrexrecomp emit --base 0x08804000 --trampoline`(ISO에서 꺼낸 `BOOT.BIN`):
  * 함수 `5,019`개, 내부 진입점 `17,069`개, `.text` 커버리지 `90.5%`(`557,256 / 615,752` 바이트).
  * 점프 테이블 `40`개 → 타깃 `492`개, 미해결 computed jump `0`건.
  * VFPU 명령 `196`개(`0.14%`), invalid 워드 `93`개(`0.07%`).
* `lift_audit.py`: 데이터 오독 본문 `0`, 불일치 `2`건(하나는 이미지 밖 `jal 0x01888204`, **미확정**), 꼬리 호출 SCC `102`개.
* 생성 코드를 포함한 Win64 Debug/Release 빌드와 CTest 39/39 통과.

## 3. 펌웨어 인터페이스 및 자산 구조 (**확인됨** / **추정**)

* **확인됨**: 26개 라이브러리에서 205개 고유 NID를 임포트한다. repsp v0.0.38(`a218257`) 기준 103개(50.2%) 구현, 102개(49.8%) 미구현이다. 첫 부팅은 `module_start`(`0x088606B8`) 직후 HLE 8회 뒤 미구현 `sceImpose` `0x24FD7BCF`(`sceImposeGetLanguageMode`로 **추정**)에서 멈춘다. 파일 입출력과 첫 화면 전이다(세부: [docs/analysis/boot.md](analysis/boot.md)).
* **확인됨**: 디스크에 사용자 모드 PRX 3개(`LIBFONT.PRX`, `LIBPSMFPLAYER.PRX`, `PSMF.PRX`)가 있다. `scePsmfPlayer` 12개, 애드혹(`sceNet*` 36개), `sceWlanDrv`를 임포트한다.
* **확인됨**: 자산은 `USRDIR/AUDIO`(`.AT3` 241개), `BGA`(`.PMF` 약 1.45 GB), `TITLE`, `WALLPAPER`, `WAVE`(`.VAG`)와 한국어 `.PGF` 글꼴로 구성된다(세부: [docs/analysis/disc-image.md](analysis/disc-image.md)).
* **미확정**: 런타임 스레드 구성, ISO 파일 읽기 경로와 `sce_lbn` 사용, 자산 형식(부팅이 진행된 뒤 분석한다).
