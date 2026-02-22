# FlightSeatMap API Reference

## Public API

### Get Seatmap
```
GET https://flightseatmap.com/api/seatmaps/{flight_number}
```

No authentication required. Returns cached seatmap data.

**Query Parameters:**
- `flight_date` (optional) — Date in YYYY-MM-DD format

**Response (200):**
```json
{
  "flightNumber": "QF1",
  "airline": "Qantas",
  "airlineCode": "QF",
  "origin": "SYD",
  "destination": "LHR",
  "aircraftName": "Airbus A380-800",
  "aircraftCode": "388",
  "totalSeats": 485,
  "availableSeats": 312,
  "decks": [
    {
      "deckType": "MAIN",
      "seats": [
        {
          "number": "12A",
          "cabin": "ECONOMY",
          "characteristicsCodes": ["W"],
          "coordinates": { "x": 0, "y": 12 },
          "travelerPricing": [
            { "seatAvailabilityStatus": "AVAILABLE" }
          ]
        }
      ]
    }
  ]
}
```

**Response (404):**
```json
{ "error": "Flight not found" }
```

## MCP Server

### Endpoint
```
https://mcp.flightseatmap.com/mcp
```

### Tools

| Tool | Description | Auth |
|------|-------------|------|
| `get_seatmap` | Full seat map for a flight | None |
| `find_best_seats` | Ranked seats by preference | None |
| `get_seat_info` | Details on a specific seat | None |
| `search_flight` | Fetch fresh data (uses credit) | JWT |
| `interactive_seat_finder` | Guided seat selection | None |

### Setup

**Claude Desktop / Cursor:**
```json
{
  "mcpServers": {
    "flightseatmap": {
      "url": "https://mcp.flightseatmap.com/mcp"
    }
  }
}
```

**Claude Code:**
```bash
claude mcp add flightseatmap https://mcp.flightseatmap.com/mcp
```

## Seat Characteristic Codes

| Code | Meaning |
|------|---------|
| W | Window seat |
| A | Aisle seat |
| E | Exit row |
| L | Extra legroom |
| B | Bulkhead |
| 1 | First/Business class |
| K | Blocked seat |
| CH | Chargeable |
| UP | Upper deck |
| GN | No inflight entertainment |
| MA | Medically restricted |
