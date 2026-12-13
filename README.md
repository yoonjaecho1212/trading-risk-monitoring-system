# Trading Risk Monitoring & Limit Management System

### [🚀 Launch Interactive Dashboard](https://trading-risk-monitoring-system-lmgtpwzvcc2rxrqpacfzff.streamlit.app/)

**Trading Risk Monitoring & Limit Management System**  
**YOONJAECHO SECURITIES | Risk Management Division**  
조윤제 개인 포트폴리오 · 가상의 증권사 · 전량 가상 데이터 기반 공개 데모

## 프로젝트 개요

증권사 리스크관리 부서의 일일 업무 흐름을 구현한 장 마감 기준(EOD) 리스크 모니터링 시스템입니다. Python, PostgreSQL, Excel, Streamlit을 활용하여 시장가격과 거래 원장을 처리하고, 포지션 대사, 익스포저 측정, 집중도 분석, 한도 모니터링 및 한도 초과 대응을 지원하는 보고서를 생성합니다.

**공개용 데이터는 독립적으로 생성한 가상 시장가격과 가상 거래로 구성됩니다. 실제 종목명은 예시이며, 공개용 데이터셋에는 실제 금융회사·고객 데이터 또는 Yahoo Finance 원본 가격이 포함되지 않도록 설계했습니다.**

## 대시보드 체험 및 보고서 다운로드

- **[웹 대시보드 바로가기](https://trading-risk-monitoring-system-lmgtpwzvcc2rxrqpacfzff.streamlit.app)** — 별도 설치 및 로그인 없이 이용할 수 있습니다.
- **[Excel 일일 리스크 보고서 다운로드](https://github.com/yoonjaecho1212/trading-risk-monitoring-system/raw/main/excel/Daily_Risk_Report.xlsx)** — 전체 분석 기간의 보고서 및 데이터 시트 13개.

Streamlit Community Cloud 배포 및 비로그인 접속을 확인했습니다. 공개 데모는 실시간 시세가 아닌 가상 데이터 기반의 장 마감 스냅샷입니다.

### 주요 화면

**Executive Overview — 전사 리스크 현황**

![Executive Overview](docs/images/executive-overview.png)

2026년 11월 30일 기준 NAV 약 4,647만 달러, 총 익스포저 약 3,493만 달러, 전사 한도 소진율 77.63%를 확인할 수 있습니다. 전체 45개 한도 중 주의 5개, 초과 0개입니다.

<details>
<summary>Limit Monitor — 한도 소진율 및 상태 조회</summary>

![Limit Monitor](docs/images/limit-monitor.png)

한도 유형, 상태 및 부서별 필터로 소진율과 잔여 한도를 확인합니다.

</details>

<details>
<summary>Breach Register — 한도 초과 사건 관리</summary>

![Breach Register](docs/images/breach-register.png)

전체 기간의 한도 초과 사건 87개와 일별 위반 기록 368건을 구분하여 표시합니다. 최종 보고일 기준 87개 사건 모두 수치상 해소되었으며, 이는 운영상 승인이나 조치 완료를 뜻하지 않습니다.

</details>

<details>
<summary>Stress Scenario — 스트레스 및 회복 시나리오</summary>

![Stress Scenario](docs/images/stress-scenario.png)

10월 5~9일의 의도적인 포지션 확대와 10월 13일의 축소 이후 주요 한도 소진율 변화를 확인합니다.

</details>

## 공개용 데모 구축 및 검증 결과

| 항목 | 결과 |
|---|---:|
| 분석 기간 | 2026-01-02 ~ 2026-11-30 |
| 거래일 | 229일 |
| 초기 배정 자본 | USD 50,000,000 |
| 거래 부서 / 트레이더 / 금융상품 | 4 / 12 / 30 |
| 가상 OHLCV 데이터 | 6,870행 |
| 가상 거래 | 20,131건 |
| 리스크 한도 정책 | 45개 |
| 일별 한도 평가 | 10,305건 |
| 한도 초과 사건 | 87건 |
| PostgreSQL 테이블 / 뷰 | 6 / 14 |
| 추출 CSV / 전체 데이터 행 | 7 / 20,468 |
| Python 회귀 테스트 | 18개 통과 |

위 수치는 로컬 공개용 데모 구축 결과이며 실제 시장 성과나 별도 비공개 연구용 데이터의 결과가 아닙니다. 한도 초과 사건은 연속된 위반 기록을 하나의 사건으로 묶은 단위로, 일별 위반 건수와 구분됩니다.

## 주요 기능

| 모듈 | 기능 |
|---|---|
| Executive Overview | 전사 NAV, 총 익스포저, 현금, 일일 가격 손익 및 종합 리스크 상태 |
| Desk Monitoring | 부서별 익스포저, 손익 및 한도 소진율 |
| Limit Monitor | 유효한 한도 정책, 소진율 및 상태 |
| Breach Register | 선택 보고일 기준 한도 초과 사건, 최대 심각도 및 해소 상태 |
| Concentration Risk | 종목별·섹터별 집중도, 상위 5개 종목 비중 및 HHI |
| Historical Trends | 리스크 지표 추이 및 상태 히트맵 |
| Stress Scenario | 2026년 10월 포지션 확대 및 축소 시나리오 |

10월 5~9일과 13일에 가상 포지션 확대·종목 집중 및 축소를 통해 한도 초과와 회복 과정을 시연합니다. 이는 한도 모니터링 시나리오이며, 가격 급락·금리 상승 등 시장가격 충격에 따른 손실 민감도 분석이나 전망은 아닙니다.

### 리스크 한도 정책

전사 익스포저 1개, 부서 익스포저 4개, 개별 종목 익스포저 30개, 섹터 익스포저 6개, 일일 손실 4개로 총 45개 정책을 구성했습니다.

| 소진율 | 상태 |
|---|---|
| 80% 미만 | NORMAL (정상) |
| 80% 이상 100% 이하 | WARNING (주의) |
| 100% 초과 | BREACH (한도 초과) |

상태는 반올림 전 수치로 판정하며 PostgreSQL 배타 제약조건(EXCLUDE)을 통해 동일 적용 대상의 한도 정책 유효기간 중복을 방지합니다.

## 시스템 아키텍처

```mermaid
flowchart TD
    A[기준정보 초기화] --> B[(PostgreSQL)]
    C[가상 OHLCV 생성] --> B
    B --> D[거래 시뮬레이터]
    D --> E[독립 거래 검증]
    E --> B
    B --> F[SQL 리스크 뷰 14개]
    F --> G[CSV 스냅샷 7개]
    G --> H[Excel 일일 리스크 보고서]
    G --> I[Streamlit 대시보드]
    C --> J[독립 회귀 테스트]
    E --> J
    G --> J
```

PostgreSQL에서 금융 지표 집계 및 한도 정책 평가를 수행합니다. CSV는 일관된 보고 시점의 스냅샷으로 추출되며, 보고 애플리케이션 실행 시 실시간 데이터베이스 연결이 필요하지 않습니다.

## 로컬 실행 방법

검증 환경은 macOS, Python 3.15.2, PostgreSQL 17입니다. 패키지 버전은 로컬 검증 환경을 기준으로 고정했으며, Streamlit Community Cloud에서 대시보드 배포와 비로그인 접속을 확인했으며, 다른 Python 버전의 전체 데이터 파이프라인 재구축은 별도로 검증하지 않았습니다.

저장소 최상위 폴더에서 실행합니다.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run risk_dashboard.py
```

브라우저에서 `http://localhost:8501`에 접속합니다. 빠른 실행에는 `data/processed/`의 가상 데이터 기반 CSV 7개가 필요하며, Excel 다운로드에는 `excel/Daily_Risk_Report.xlsx`가 필요합니다. 파일이 없다면 아래 재구축 절차를 진행합니다. Excel은 보고서 시트 6개와 데이터 시트 7개로 구성되며 Microsoft Excel에서 열어 수식을 재계산합니다.

## 가상 데이터 및 리스크 보고서 재구축

새 작업 폴더와 사용되지 않은 데이터베이스 이름 `trading_risk_demo_db`를 사용합니다. PostgreSQL 명령줄 도구가 PATH에 등록되어 있어야 하며, 로컬 계정에는 DB 생성 및 `btree_gist` 설치 권한이 필요합니다. 연구용 또는 운영용 DB에는 실행하지 않습니다. 가격 생성기는 기존 원본 CSV를 덮어쓰지 않으므로, 재구축 전 별도 작업 사본에서 기존 생성 원본 파일을 이동합니다.

```bash
python -m pip install -r requirements-dev.txt
mkdir -p data/raw data/synthetic data/processed excel
createdb trading_risk_demo_db
psql -X -d trading_risk_demo_db -v ON_ERROR_STOP=1 -f sql/01_create_tables.sql
psql -X -d trading_risk_demo_db -v ON_ERROR_STOP=1 -f sql/13_policy_integrity.sql
psql -X -d trading_risk_demo_db -v ON_ERROR_STOP=1 -f sql/02_seed_master_data.sql
python scripts/generate_demo_market_data.py
psql -X -d trading_risk_demo_db -v ON_ERROR_STOP=1 -f sql/03_load_market_data.sql
python scripts/generate_trades.py
python scripts/validate_trades.py
for file in sql/0[4-9]_*.sql sql/1[0-2]_*.sql; do
  psql -X -d trading_risk_demo_db -v ON_ERROR_STOP=1 -f "$file" || break
done
```

모든 SQL 명령이 성공한 경우에만 다음 단계를 실행합니다.

```bash
psql -X -d trading_risk_demo_db -v ON_ERROR_STOP=1 -f tests/test_policy_integrity.sql
python scripts/build_excel_report.py
python -m pytest tests/ -v
```

시장가격 생성 시드: `20261212`, 거래 생성 시드: `42`. 저장소 최상위의 `DEMO_DATA.txt`를 유지해야 합니다. 공개용 데모에서는 연구용 시장가격 수집기가 비활성화됩니다. `build_public_demo.py`는 연구용 환경에서 공개용 작업 폴더를 생성하기 위한 도구이며, 이미 생성된 데모의 재구축 진입점은 아닙니다.

## 검증 및 내부 통제

- **독립 거래 검증:** 체결가격 범위, 거래 시간, 음수 현금 및 음수 포지션 여부 등 11개 항목을 검사합니다.
- **금융 산출 대사:** Python `Decimal`을 이용해 포지션, 부서별 현금, NAV, 일일 가격 손익, 전사 집계 및 집중도를 독립적으로 재계산하고 SQL 추출값과 비교합니다.
- **한도 정책 무결성:** 중복 정책 등록 차단을 SQL 테스트로 검증하고 테스트 트랜잭션을 롤백합니다.
- **데이터 품질:** 거래일 완전성, 미지원 주식분할 차단 및 보고서 정합성을 검사합니다.
- **시각화 정합성:** 반올림된 소진율이 아닌 SQL 상태를 기준으로 히트맵 색상을 표시하며 평가 누락은 정상으로 분류하지 않습니다.

로컬 공개용 데모에서 Python 회귀 테스트 18개를 모두 통과했으며 Excel 보고서 재생성 및 CSV 정합성·워크북 구조 검증도 성공했습니다. SQL 한도 정책 테스트와 대시보드 UI는 이전 로컬 검증에서 확인했습니다. 수정 후 Excel 수식 재계산 및 클라우드 UI는 별도 확인이 필요합니다. Excel과 Streamlit은 일별 한도 건수 및 개별 사건 정합성 검증을 공유하며, Excel은 숫자 변환 오류 시 생성을 중단합니다. 이는 실운영 환경에 대한 인증을 의미하지 않습니다.

## 기술 문서

- [시스템 아키텍처 및 데이터 파이프라인](docs/architecture.md)
- [ERD 및 데이터베이스 제약조건](docs/erd.md)
- [데이터 정의서 및 SQL 뷰](docs/data-dictionary.md)
- [리스크 산출 방법론 및 한도 초과 사건 관리](docs/risk-methodology.md)

## 저장소 구조

```text
.streamlit/       대시보드 테마
data/           가상 입력 데이터 및 보고용 스냅샷
docs/           아키텍처, ERD 및 방법론
excel/          일일 리스크 보고서
scripts/        데이터 생성, 검증 및 보고
sql/            스키마, 기준정보, 리스크 뷰 및 추출
tests/          회귀 테스트 및 SQL 정책 테스트
risk_dashboard.py
risk_ui_logic.py
requirements.txt
requirements-dev.txt
DEMO_DATA.txt
```

## 주요 가정 및 한계

- USD 기준 매수 전용(Long-only) 포트폴리오이며 레버리지 및 공매도는 없고 가상 거래는 즉시 결제되는 것으로 가정합니다.
- 가격 손익은 배당금, 수수료, 세금 및 외부 현금흐름을 제외하며 총수익률 성과를 의미하지 않습니다.
- 섹터 익스포저는 ETF 기초자산을 투시(Look-through)하지 않으며 주식분할은 보정하지 않고 실행을 중단합니다.
- 거래일 검증과 사전 설정된 시나리오는 2026년 분석 기간에 한정됩니다.
- 장 마감 기준의 과거 데이터 배치 모니터링 시스템으로, 실시간 거래, 주문 차단, 규제자본 산출 또는 실운영 리스크 플랫폼이 아닙니다.
- 공개용 가상 가격은 실제 시장에 보정되지 않았으며 클라우드에서는 CSV 기반 조회용 대시보드를 배포했으며, 전체 데이터 파이프라인의 다른 플랫폼 설치 및 재구축은 추가 검증이 필요합니다.

## 개발자

조윤제 (Yoonjae Cho) — 금융 리스크관리 개인 포트폴리오.
