/**
 * 통합 매매 실행자 (tradeExecutor.js)
 * - 리스크 관리 확인
 * - 주문 실행 및 상태 전이 (PositionsRepo 활용)
 */

const { Logger } = require('./upbitClient');
const riskManager = require('../risk/riskManager');
const positionsRepo = require('../state/positionsRepo');

class TradeExecutor {
    constructor(orderService) {
        this.orderService = orderService;
    }

    async execute(event) {
        Logger.info(`[EXECUTOR] 이벤트 처리 시작: ${event.type} - ${event.market}`);

        try {
            // 1. 리스크 평가
            const riskResult = await riskManager.evaluate(this.orderService.client, event);
            if (!riskResult.allow) {
                Logger.warn(`[SKIP] 리스크 필터에 의해 생략됨: ${riskResult.reason} (${riskResult.detail || ''})`);
                return false;
            }

            // 2. 상태별 작업 및 전이
            if (event.type === 'BUY_SIGNAL') {
                // 이미 진행 중인 포지션이 있는지 확인 (중복 주문 방지)
                const data = await positionsRepo.load();
                if (data.positions.some(p => p.market === event.market && (p.state === 'OPEN' || p.state === 'ENTRY_PENDING'))) {
                    Logger.warn(`[SKIP] 이미 해당 마켓의 포지션이 존재하여 생략함: ${event.market}`);
                    return false;
                }

                // 상태 전이: FLAT -> ENTRY_PENDING
                await positionsRepo.createEntryPending(event.market, event.meta?.strategy || 'unknown', riskResult.budgetKRW);

                // 실제 주문 실행 (시장가 매수)
                const orderResult = await this.orderService.placeMarketBuy(event.market, riskResult.budgetKRW);
                Logger.info(`[DONE] 시장가 매수 주문 완료: ${orderResult.uuid}`);

                // 상태 전이: ENTRY_PENDING -> OPEN (실제 체결 확인은 FillWatcher에서 보완)
                await positionsRepo.updateToOpen(event.market, orderResult);
                return true;
            }

            if (event.type === 'TARGET_HIT' || event.type === 'STOPLOSS_HIT') {
                // 상태 전이: OPEN -> EXIT_PENDING
                await positionsRepo.updateToExitPending(event.market, event.type);

                // 실제 주문 실행 (시장가 매도)
                const orderResult = await this.orderService.placeMarketSell(event.market, riskResult.volume);
                Logger.info(`[DONE] 시장가 매도 주문 완료: ${orderResult.uuid}`);

                // 상태 전이: EXIT_PENDING -> CLOSED
                await positionsRepo.updateToClosed(event.market, orderResult);
                return true;
            }

            return false;
        } catch (err) {
            Logger.error(`Trade Execution Error: ${err.message}`);
            throw err;
        }
    }
}

module.exports = TradeExecutor;
