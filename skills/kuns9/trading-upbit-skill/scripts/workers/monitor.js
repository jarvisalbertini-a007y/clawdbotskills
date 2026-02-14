/**
 * 새 아키텍처 기반 모니터 (monitor.js)
 * - 포지션 실시간 감시 (State-Aware)
 * - 주기적 시장 스캔
 */

const { UpbitClient, Logger } = require('../execution/upbitClient');
const marketData = require('../data/marketData');
const positionsRepo = require('../state/positionsRepo');
const strategies = require('../strategies/strategies');
const fs = require('fs').promises;
const path = require('path');
require('dotenv').config({ path: path.join(process.cwd(), '.env') });

const ACCESS_KEY = process.env.UPBIT_OPEN_API_ACCESS_KEY;
const SECRET_KEY = process.env.UPBIT_OPEN_API_SECRET_KEY;
const EVENTS_FILE = path.join(process.cwd(), 'resources', 'events.json');

const CONFIG = {
    priceCheckInterval: parseInt(process.env.PRICE_CHECK_INTERVAL) || 10000,
    scanInterval: 60000 * 5,
    watchlist: ['KRW-BTC', 'KRW-ETH', 'KRW-SOL'],
    targetProfit: parseFloat(process.env.TARGET_PROFIT) || 0.05,
    stopLoss: parseFloat(process.env.STOP_LOSS) || -0.05,
};

const client = new UpbitClient(ACCESS_KEY, SECRET_KEY);
let lastScanTime = 0;

async function addEvent(event) {
    try {
        const data = await fs.readFile(EVENTS_FILE, 'utf8').catch(() => '[]');
        const events = JSON.parse(data);
        const dedupeKey = `${event.type}:${event.market}`;

        // 1시간 내 동일 마켓 동일 타입 이벤트 중복 방지
        const hourAgo = Date.now() - 3600000;
        if (events.some(e => e.dedupeKey === dedupeKey && new Date(e.createdAt).getTime() > hourAgo && !e.processed)) {
            return;
        }

        events.push({
            id: `evt_${Date.now()}`,
            ...event,
            dedupeKey,
            processed: false,
            createdAt: new Date().toISOString()
        });
        await fs.writeFile(EVENTS_FILE, JSON.stringify(events, null, 2));
        Logger.warn(`📢 이벤트 등록: ${event.type} - ${event.market}`);
    } catch (err) {
        Logger.error(`Event Save Error: ${err.message}`);
    }
}

async function scanMarkets() {
    Logger.info('🔍 시장 스캔 시작...');
    try {
        const markets = await marketData.getMarkets(true);
        for (const m of markets) {
            // 전략 체크 로직 (Day + 60m 확인)
            // (기존 monitor.js 로직 재활용)
            const dayCandles = await marketData.getCandles('days', m.market, 2);
            if (dayCandles.length < 2) continue;

            const current = { high: dayCandles[0].high_price, close: dayCandles[0].trade_price };
            const range = dayCandles[1].high_price - dayCandles[1].low_price;

            const result = strategies.volatilityBreakout(current, range, 0.5);
            if (result.signal === 'BUY') {
                const sub = await marketData.getCandles('minutes', m.market, 1, 60);
                if (sub[0].trade_price > sub[0].opening_price) {
                    await addEvent({
                        type: 'BUY_SIGNAL',
                        market: m.market,
                        payload: { price: current.close },
                        meta: { strategy: 'VolatilityBreakout' }
                    });
                }
            }
        }
        Logger.info('시장 스캔 완료');
    } catch (err) {
        Logger.error(`Scan Error: ${err.message}`);
    }
}

async function monitor() {
    try {
        const data = await positionsRepo.load();
        const positions = (data.positions || []).filter(p => p.state === 'OPEN');

        // 시세 실시간 출력
        const combined = [...new Set([...positions.map(p => p.market), ...CONFIG.watchlist])];
        if (combined.length > 0) {
            const tickers = await marketData.getTickers(combined);
            const价格Map = {};
            tickers.forEach(t => 价格Map[t.market] = t.trade_price);

            Logger.info(`👀 [Watch] ${CONFIG.watchlist.map(m => `${m.split('-')[1]}: ${价格Map[m]?.toLocaleString()}`).join(' | ')}`);

            for (const pos of positions) {
                const current = 价格Map[pos.market];
                if (!current) continue;
                const entry = pos.entry.avgFillPrice;
                const pnl = (current - entry) / entry;
                Logger.info(`💰 [Hold] ${pos.market}: ${current.toLocaleString()}원 (${(pnl * 100).toFixed(2)}%)`);

                if (pnl >= CONFIG.targetProfit) {
                    await addEvent({ type: 'TARGET_HIT', market: pos.market });
                } else if (pnl <= CONFIG.stopLoss) {
                    await addEvent({ type: 'STOPLOSS_HIT', market: pos.market });
                }
            }
        }

        if (Date.now() - lastScanTime > CONFIG.scanInterval) {
            await scanMarkets();
            lastScanTime = Date.now();
        }
    } catch (err) {
        Logger.error(`Monitor Error: ${err.message}`);
    }
}

function run() {
    monitor();
    setTimeout(run, CONFIG.priceCheckInterval);
}

Logger.info('🚀 Monitor Engine Started');
run();
