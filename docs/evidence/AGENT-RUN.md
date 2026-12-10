# Agent run — in-app AI agent with a real LLM, tools discovered from the MCP server

**Status:** **DONE** (2026-12-10 12:53 UTC, live). Also recorded on video on 2026-12-05 (beats 5–6 of `artifacts/video/mcp-demo.mp4`, stills `artifacts/verify/frame-07-beat5-agent-read.png`, `frame-08-beat6-agent-demo.png`).
**Goal:** the app's agent connects to the MCP server, lists the tools at runtime and completes a multi-step task with chained tool calls (bonus guide §5.1).
**Input:** on the EC2 instance, the `api` image runs `python -m agent --demo` with `MCP_URL=https://pubgoracle.duckdns.org/mcp` (public HTTPS through Caddy), the agent's write token and a Groq key from `.env` (masked below).
**Expected:** 7 tools discovered from the server (not hard-coded); at least two chained tool calls; a final answer.
**Evidence type:** measured.

## Command

```bash
set -a; source <(grep -E '^(LLM_PROVIDER|LLM_MODEL|LLM_BASE_URL|LLM_API_KEY|MCP_AGENT_TOKEN|MCP_URL)=' .env); set +a
docker compose -f docker-compose.yml -f compose.aws.yaml run --rm --no-deps -T   -e MCP_URL -e MCP_AGENT_TOKEN -e LLM_PROVIDER -e LLM_MODEL -e LLM_BASE_URL -e LLM_API_KEY   api python -m agent --demo | sed -e "s#$LLM_API_KEY#<LLM_API_KEY>#g" -e "s#$MCP_AGENT_TOKEN#<MCP_AGENT_TOKEN>#g"
```

## Output

```text
### Thu Dec 10 12:53:04 UTC 2026 python -m agent --demo (api image, on EC2; MCP over public HTTPS https://pubgoracle.duckdns.org/mcp; LLM groq openai/gpt-oss-20b)
 Container pubg-oracle-api-run-fedf97945773 Creating 
 Container pubg-oracle-api-run-fedf97945773 Created 
[agent] Discovered 7 MCP tools: evaluate_listing, get_market_summary, get_item_price, list_recent_deals, list_my_alert_rules, set_alert_rule, delete_alert_rule
[step 1/8] Tool call: evaluate_listing({"asking_price": 6000, "text": "حساب ببجي لفل 75 امفور تلجي لفل 5 مع مومياء وسعره 6000 جنيه"})
[step 1/8] Tool result [OK]: {"fair_value_egp": 4300.0, "price_range": "0 - 9646 EGP", "asking_price": 6000.0, "segment": "Capped: High Lvl M4 + Anchors (Dynamic)", "confidence": {"score": "91%", "label": "🟢 ثقة عالية (الموديل متأكد جداً من السعر)"}, "detected_items": ["glacier_m416", "mummy_white"], "highlighted_anchors": [{"name": "🔥 M416 Glacier (امفور تلجي)", "tier": "S+", "icon": "🔥"}, {"name": "🧟 Mummy Outfit (المومياء)", "tier": "S", "icon": "🧟"}], "inventory": {"account_level": 75, "collection_level": null, "mythics_count": null, "guns_count": null, "xsuits_count": null, "cars_total": null, "cars_mythic": null, "conqueror_frames": null, "prestige_score": 190, "combo_multiplier": 1.4}, "security": {"trust_score": 50, "risk_level": "MODERATE", "verdict_arabic": "مخاطرة متوسطة - يوصى بالتأكد عبر وس
...[truncated]
[step 2/8] Tool call: set_alert_rule({"enabled": true, "item_keyword": "glacier", "max_price_egp": 4300, "min_profit_egp": 0, "name": "Glacier Watch"})
[step 2/8] Tool result [OK]: {"status": "updated", "rule": {"id": 3, "user_id": "agent", "name": "Glacier Watch", "item_keyword": "glacier", "max_price_egp": 4300.0, "min_profit_egp": 0.0, "enabled": true, "created_at": "2026-12-05T14:29:38.784385", "updated_at": "2026-12-10T12:53:32.136862"}}

[agent] Final answer:
**Listing Evaluation**

- **Fair value:** 4,300 EGP  
- **Price range:** 0 – 9,646 EGP  
- **Deal verdict:** OVERPRICED (asking price 6,000 EGP)  
- **Detected items:** Glacier M416, Mummy Outfit  
- **Security:** Moderate risk – recommend using an approved broker and changing account credentials immediately.

**Alert Rule Created**

- **Name:** Glacier Watch  
- **Item keyword:** glacier  
- **Max price (EGP):** 4,300  
- **Min profit (EGP):** 0  
- **Status:** Updated (Rule ID 3)
exit=0
Thu Dec 10 12:53:35 UTC 2026
```

## Result: PASS

- `[agent] Discovered 7 MCP tools` — the list comes from the server's `tools/list`, not from code in the agent.
- Chained calls: `evaluate_listing` (fair value 4,300 EGP for an asking price of 6,000) → `set_alert_rule` using that value (`max_price_egp 4300`) → rule `id 3` "Glacier Watch" stored in PostgreSQL for user `agent` (the token's user).
- Final answer summarises both results. LLM: Groq `openai/gpt-oss-20b`.
