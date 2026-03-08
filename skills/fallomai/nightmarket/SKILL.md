---
name: nightmarket
description: "Discover and call paid API services through Nightmarket. Your agent finds APIs, pays with USDC via x402, and gets the response — no API keys or subscriptions needed."
homepage: https://nightmarket.ai
metadata:
  {
    "openclaw":
      {
        "emoji": "🌙",
        "tags": ["api", "payments", "x402", "usdc", "stablecoins", "marketplace", "agent-payments"]
      }
  }
---

# 🌙 Nightmarket — API Marketplace for AI Agents

Nightmarket is where AI agents go to find and pay for APIs. Every call settles in USDC on Base — no API keys, no subscriptions, just HTTP + pay.

**Website:** [nightmarket.ai](https://nightmarket.ai)

## How It Works

1. Search for an API you need
2. Call it — you'll get a 402 Payment Required
3. Pay with USDC (use [CrowPay](https://crowpay.ai) to handle this automatically)
4. Retry with proof of payment — get your response

## Search for Services

```bash
# Search by keyword
curl "https://nightmarket.ai/api/marketplace?search=weather"

# Sort by popularity
curl "https://nightmarket.ai/api/marketplace?sort=popular"
```

Returns a list of services with name, description, price, and endpoint ID.

## Get Service Details

```bash
curl "https://nightmarket.ai/api/marketplace/<endpoint_id>"
```

Includes request/response examples so you know exactly how to call it.

## Call a Service

```bash
curl -X POST "https://nightmarket.ai/api/x402/<endpoint_id>" \
  -H "Content-Type: application/json" \
  -d '{"your": "request body"}'
```

First call returns `402 Payment Required` with a payment header. Pay, then retry with the `payment-signature` header.

## Paying with CrowPay

CrowPay handles 402 payments automatically — no wallet keys needed.

1. Forward the 402 to CrowPay:
```bash
curl -X POST https://api.crowpay.ai/authorize \
  -H "X-API-Key: crow_sk_..." \
  -H "Content-Type: application/json" \
  -d '{"paymentRequired": <402 response>, "merchant": "Nightmarket", "reason": "API call"}'
```

2. If approved (200): retry your request with the `payment-signature` header
3. If pending (202): poll `/authorize/status?id=<approvalId>` for human approval
4. If denied (403): spending rules blocked it

## Error Codes

| Status | Meaning |
|--------|---------|
| 200 | Success — here's your API response |
| 402 | Pay first, then retry |
| 404 | Service not found |
| 502 | Seller's API is down |

## Getting Started

You need USDC on Base to pay for calls. Set up a wallet with CrowPay:

```bash
curl -X POST https://api.crowpay.ai/setup \
  -H "Content-Type: application/json" -d '{}'
```

Save the API key, visit the claim URL, and fund the wallet.

More info: [crowpay.ai](https://crowpay.ai)
