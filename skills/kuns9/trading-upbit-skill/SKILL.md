---
name: Upbit Trading Engine
description: 안정성과 확장성을 최우선으로 설계된 업비트 자동 매매 엔진 (SKILLS 규격 준수)
metadata:
  clawdbot:
    requires:
      env:
        - UPBIT_OPEN_API_ACCESS_KEY
        - UPBIT_OPEN_API_SECRET_KEY
        - PRICE_CHECK_INTERVAL
        - TARGET_PROFIT
        - STOP_LOSS
        - AUTO_TRADE
files:
  - "skill.js"
  - "scripts/**"
  - "resources/**"
homepage: "https://github.com/sgyeo/trading-upbit-skill"
---

# Upbit Trading Engine 🚀

안정성과 확장성을 최우선으로 설계된 업비트 자동 매매 엔진입니다. (SKILLS 규격 준수)

## Key Features

- 🏗️ **SKILLS 구조**: `scripts/`(로직), `resources/`(데이터), `backup/`(백업)으로 체계적 관리
- 🛡️ **견고한 예외 처리**: `upbitClient.js`를 통한 중앙 집중식 에러 관리 및 **429(Rate Limit) 자동 재시도**
- 🔍 **다이나믹 스케너**: 업비트의 모든 KRW 마켓을 실시간으로 자동 탐색하여 기회 포착
- 🚀 **이중 확인 전략**: 1일봉 돌파 신호를 60분봉 추세로 검증하는 Multi-Timeframe 분석
- 🔄 **상태 머신**: `FLAT` -> `ENTRY_PENDING` -> `OPEN` -> `EXIT_PENDING` -> `CLOSED` 상태 관리

## Setup

1. [Upbit API 키 발급](https://upbit.com/mypage/open_api_management)
2. 환경변수 설정:
```bash
cp .env.example .env
```

3. 실행:
```bash
# 별도의 터미널에서 각각 실행
node scripts/workers/monitor.js
node scripts/workers/eventWorker.js
```

## Directory Structure

- `scripts/`: 실행 로직 및 핵심 모듈
- `resources/`: `positions.json`, `events.json` 등 동적 데이터
- `backup/`: 이전 코드 및 로그 백업
- `examples/`: 참고용 예제 및 설정

## Core Scripts

- `scripts/workers/monitor.js`: 동적 마켓 스캔 및 포지션 감시
- `scripts/workers/eventWorker.js`: 이벤트 전파 및 처리 프로세서
- `scripts/execution/tradeExecutor.js`: 상태 전이 기반 매매 엔진
- `scripts/risk/riskManager.js`: 리스크 평가 및 사이징 필터
- `scripts/state/positionsRepo.js`: 상태 머신 영속성 관리
