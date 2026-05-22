<div align="center">

# 🚦 router

### Intelligent LLM Routing for 60% Cost Reduction

**Stop overpaying for simple queries. Route by complexity, not by default.**

[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)

![router API](docs/screenshots/router-swagger-ui.png)

</div>

---

## 💸 The Problem

**GPT-4 costs 60x more than GPT-3.5.**

Most queries don't need GPT-4:

- ❌ `"What is 2+2?"` → GPT-4 → **$0.03 per 1K tokens**
- ✅ `"What is 2+2?"` → GPT-3.5 → **$0.0005 per 1K tokens**

On a typical workload (70% simple queries), you're burning 60% of your LLM budget for nothing.

## ✨ The Solution

`router` automatically classifies query complexity and picks the cheapest model that can handle it.

```python
# Simple query → cheap model
"What is 2+2?"  →  gpt-3.5-turbo  →  $0.0005

# Complex query → expensive model
"Explain the trade-offs between microservices and monoliths"  →  gpt-4  →  $0.03
```

## 📊 Measured Savings

| Workload Mix | Without Router | With Router | Savings |
|-------------|---------------|-------------|---------|
| 70% simple, 30% complex | $100/month | $40/month | **60%** |
| 50% simple, 50% complex | $100/month | $50/month | **50%** |
| 100% simple (best case) | $100/month | $1.67/month | **98%** |

## 🚀 Quick Start

```bash
# Install
pip install -r requirements.txt
cp .env.example .env  # add your API keys

# Start server
uvicorn main:app --reload

# Test routing
curl -X POST http://localhost:8000/route \
  -H "Content-Type: application/json" \
  -d '{"query": "What is 2+2?"}'
```

**Response:**

```json
{
  "model": "gpt-3.5-turbo",
  "complexity": "simple",
  "cost_per_1k": 0.0005,
  "response": "4",
  "latency_ms": 234
}
```

> **No API keys?** The router returns labeled mock responses so you can demo routing without credentials.

## 🎯 Complexity Classification

| Signal | Simple | Complex |
|--------|--------|---------|
| Length | < 50 words | > 100 words |
| Keywords | "what", "when", "who" | "explain", "compare", "analyze" |
| Questions | Single | Multiple |
| Score | 0–40 | 60–100 |

## 🔄 Fallback Chain

```
User Query
    ↓
Classifier → score 0-100
    ↓
Simple (0-40)   → gpt-3.5-turbo
Medium (40-60)  → claude-haiku
Complex (60-100) → gpt-4
    ↓ (on failure)
Next model in chain (automatic retry)
```

## 📈 Live Stats

```bash
curl http://localhost:8000/stats
```

```json
{
  "total_requests": 1000,
  "simple_queries": 700,
  "complex_queries": 300,
  "total_cost": "$40.21",
  "average_latency_ms": 312,
  "cost_saved": "$59.79"
}
```

## 🏗️ Architecture

```
FastAPI Server
    ├─ POST /route   — Route query to optimal model
    ├─ GET  /stats   — View cumulative savings
    ├─ GET  /health  — Health check
    └─ GET  /        — Web UI

Classifier (heuristic scoring)
    ├─ Length analysis
    ├─ Keyword matching
    └─ Question complexity

Router
    ├─ Simple  → GPT-3.5
    ├─ Medium  → Claude Haiku
    └─ Complex → GPT-4
```

## 📦 Tech Stack

`FastAPI` • `Pydantic` • `OpenAI` • `Anthropic` • `Google AI` • `Uvicorn`

## 🔧 Configuration

```bash
cp .env.example .env

OPENAI_API_KEY=sk-proj-...
ANTHROPIC_API_KEY=sk-ant-...
GOOGLE_API_KEY=AIza...
```

## 📄 License

MIT © 2026 MD Rahinul Islam Bhuiyan

---

<div align="center">

Built with 💰 by [@cyberjaya101](https://github.com/cyberjaya101)

[Report Bug](https://github.com/cyberjaya101/router/issues) • [Request Feature](https://github.com/cyberjaya101/router/issues)

</div>
