/**
 * 이벤트 워커 (eventWorker.js)
 * - events.json 감시 및 처리
 * - TradeExecutor 호출
 */

const fs = require('fs').promises;
const path = require('path');
const { UpbitClient, Logger } = require('../execution/upbitClient');
const OrderService = require('../execution/orderService');
const TradeExecutor = require('../execution/tradeExecutor');
require('dotenv').config({ path: path.join(process.cwd(), '.env') });

const ACCESS_KEY = process.env.UPBIT_OPEN_API_ACCESS_KEY;
const SECRET_KEY = process.env.UPBIT_OPEN_API_SECRET_KEY;
const EVENTS_FILE = path.join(process.cwd(), 'resources', 'events.json');

const client = new UpbitClient(ACCESS_KEY, SECRET_KEY);
const orderService = new OrderService(client);
const executor = new TradeExecutor(orderService);

async function processEvents() {
    try {
        const data = await fs.readFile(EVENTS_FILE, 'utf8').catch(() => '[]');
        let events = JSON.parse(data);
        const pendingEvents = events.filter(e => !e.processed);

        if (pendingEvents.length === 0) return;

        for (const event of pendingEvents) {
            try {
                const success = await executor.execute(event);
                if (success) {
                    event.processed = true;
                    event.processedAt = new Date().toISOString();
                } else {
                    // 리스크 등에 의해 거부된 경우도 처리 완료로 표시 (중복 실행 방지)
                    event.processed = true;
                }
            } catch (err) {
                Logger.error(`Event Process Error (${event.id}): ${err.message}`);
            }
        }

        await fs.writeFile(EVENTS_FILE, JSON.stringify(events, null, 2));
    } catch (err) {
        Logger.error(`Worker Loop Error: ${err.message}`);
    }
}

function run() {
    processEvents();
    setTimeout(run, 5000); // 5초마다 체크
}

Logger.info('⚙️ Event Worker Started');
run();
