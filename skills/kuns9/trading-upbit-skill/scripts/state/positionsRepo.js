const fs = require('fs').promises;
const path = require('path');

/**
 * 포지션 저장소 (positionsRepo.js)
 * - 상태 머신 기반 포지션 관리
 * - FLAT -> ENTRY_PENDING -> OPEN -> EXIT_PENDING -> CLOSED
 */

const POSITIONS_FILE = path.join(process.cwd(), 'resources', 'positions.json');

class PositionsRepo {
    async load() {
        try {
            const data = await fs.readFile(POSITIONS_FILE, 'utf8');
            return JSON.parse(data);
        } catch (err) {
            return { positions: [] };
        }
    }

    async save(data) {
        await fs.writeFile(POSITIONS_FILE, JSON.stringify(data, null, 2));
    }

    /**
     * 포지션 생성 (FLAT -> ENTRY_PENDING)
     */
    async createEntryPending(market, strategy, budget) {
        const data = await this.load();
        const newPos = {
            id: `pos_${Date.now()}`,
            market,
            state: 'ENTRY_PENDING',
            entry: {
                budgetKRW: budget,
                createdAt: new Date().toISOString()
            },
            meta: { strategy }
        };
        data.positions.push(newPos);
        await this.save(data);
        return newPos;
    }

    /**
     * 진입 완료 업데이트 (ENTRY_PENDING -> OPEN)
     */
    async updateToOpen(market, orderResult) {
        const data = await this.load();
        const pos = data.positions.find(p => p.market === market && p.state === 'ENTRY_PENDING');
        if (pos) {
            pos.state = 'OPEN';
            pos.entry.orderUuid = orderResult.uuid;
            pos.entry.avgFillPrice = parseFloat(orderResult.price || 0);
            pos.entry.openedAt = new Date().toISOString();
            await this.save(data);
        }
    }

    /**
     * 청산 대기 업데이트 (OPEN -> EXIT_PENDING)
     */
    async updateToExitPending(market, reason) {
        const data = await this.load();
        const pos = data.positions.find(p => p.market === market && p.state === 'OPEN');
        if (pos) {
            pos.state = 'EXIT_PENDING';
            pos.exit = { reason, triggeredAt: new Date().toISOString() };
            await this.save(data);
        }
    }

    /**
     * 포지션 종료 (EXIT_PENDING -> CLOSED)
     */
    async updateToClosed(market, orderResult) {
        const data = await this.load();
        const pos = data.positions.find(p => p.market === market && p.state === 'EXIT_PENDING');
        if (pos) {
            pos.state = 'CLOSED';
            pos.exit.orderUuid = orderResult.uuid;
            pos.exit.closedAt = new Date().toISOString();
            await this.save(data);
        }
    }
}

module.exports = new PositionsRepo();
