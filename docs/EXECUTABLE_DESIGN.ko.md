# 원본 실행 파일 설계 요약 (Pump It Up Zero Portable, `ULKS-46146` v1.04)

이 문서는 원본 실행 파일 분석을 통해 확인한 구조적 사실을 누적 정리한다. 세부 증거는 `docs/analysis/`의 주제별 문서를 참조한다.

---

## 1. 실행 파일 신원 (**확인됨**, 프로젝트 생성 시 `psp_disc.py inspect`로 측정)

* 대상 실행 파일: `PSP_GAME/SYSDIR/BOOT.BIN` (1,104,720 바이트, SHA-1 `46da609499ec053464803182d295000b9e6bb6b6`)
* 형식: plain ELF, PRX (relocatable, e_type 0xFFA0)
* `e_entry`: `0x0005C6B8`
* lift 기준 주소(`lift.json` `base`): `0x08804000`

## 2. 코드 규모 및 정적 재컴파일 현황 (**미확정**)

* 부트스트랩 단계 B에서 `regenerate.py`와 `tools/lift_audit.py` 결과(함수 수, 내부 진입점, `.text` 커버리지, 점프 테이블, VFPU·invalid 워드)로 채운다.

## 3. 펌웨어 인터페이스 및 자산 구조 (**미확정**)

* 부트스트랩 단계 C에서 `tools/import_coverage.py` 결과(라이브러리·NID 수, repsp 구현/미구현)와 첫 부팅 측정으로 채운다.
* 자산 구성(`USRDIR`)은 `docs/analysis/disc-image.md`를 근거로 정리한다.
