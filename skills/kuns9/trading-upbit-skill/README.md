# Upbit Trading Engine 🚀

안정성과 확장성을 최우선으로 설계된 업비트 자동 매매 엔진입니다. SKILLS 규격을 준수하여 체계적으로 코드를 관리합니다.

## 주요 특징

- 🏗️ **SKILLS 구조**: `scripts/`(로직), `resources/`(데이터), `backup/`(백업)으로 체기적 관리
- 🛡️ **견고한 예외 처리**: `upbitClient.js`를 통한 중앙 집중식 에러 관리 및 **429(Rate Limit) 자동 재시도**
- 🔍 **다이나믹 스케너**: 업비트의 모든 KRW 마켓을 실시간으로 자동 탐색하여 기회 포착
- 🚀 **이중 확인 전략**: 1일봉 돌파 신호를 60분봉 추세로 검증하는 Multi-Timeframe 분석
- 🔄 **상태 머신**: `FLAT` -> `ENTRY_PENDING` -> `OPEN` -> `EXIT_PENDING` -> `CLOSED` 상태 관리

## 시작하기

### 설치

```bash
# 저장소 복제
git clone <repository-url>
cd trading-upbit-skill

# 의존성 설치
npm install
```

### 설정

1. [Upbit API 키 발급](https://upbit.com/mypage/open_api_management)
2. `.env` 파일 설정:
   ```bash
   cp .env.example .env
   # .env 파일을 열어 발급받은 Access Key와 Secret Key를 입력하세요.
   ```

### 실행

시스템은 모니터와 이벤트 워커 두 가지 프로세스로 구성됩니다. 별도의 터미널에서 각각 실행해 주세요.

```bash
# 마켓 스캔 및 포지션 감시
node scripts/workers/monitor.js

# 이벤트 처리 및 매매 실행
node scripts/workers/eventWorker.js
```

## 디렉토리 구조

- `scripts/`: 핵심 실행 로직 및 모듈
  - `workers/`: 배경에서 동작하는 작업자 프로세스
  - `execution/`: 매매 실행 엔진
  - `risk/`: 리스크 관리 필터
  - `state/`: 포지션 및 상태 관리
- `resources/`: `positions.json`, `events.json` 등 동적 데이터 저장소
- `backup/`: 이전 코드 및 로그 백업
- `examples/`: 참고용 예제 코드

## Core Scripts

- `scripts/workers/monitor.js`: 동적 마켓 스캔 및 포지션 감시
- `scripts/workers/eventWorker.js`: 이벤트 전파 및 처리 프로세서
- `scripts/execution/tradeExecutor.js`: 상태 전이 기반 매매 엔진
- `scripts/risk/riskManager.js`: 리스크 평가 및 사이징 필터
- `scripts/state/positionsRepo.js`: 상태 머신 영속성 관리

## 라이선스

이 프로젝트는 ISC 라이선스를 따릅니다.
