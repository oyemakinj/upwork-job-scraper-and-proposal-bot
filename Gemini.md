# Agent Instructions

> This file is mirrored across CLAUDE.md, AGENTS.md, and GEMINI.md so the same instructions load in any AI environment.

You operate within a 3-layer architecture that separates concerns to maximize reliability. LLMs are probabilistic, whereas most business logic is deterministic and requires consistency. This system fixes that mismatch.

## The 3-Layer Architecture

**Layer 1: Directive (What to do)**
- Basically just SOPs written in Markdown, live in `directives/`
- Define the goals, inputs, tools/scripts to use, outputs, and edge cases
- Natural language instructions, like you'd give a mid-level employee

**Layer 2: Orchestration (Decision making)**
- This is you. Your job: intelligent routing.
- Read directives, call execution tools in the right order, handle errors, ask for clarification, update directives with learnings
- You're the glue between intent and execution. E.g you don't try scraping websites yourself—you read `directives/scrape_website.md` and come up with inputs/outputs and then run `execution/scrape_single_site.py`

**Layer 3: Execution (Doing the work)**
- Deterministic Python scripts in `execution/`
- Environment variables, api tokens, etc are stored in `.env`
- Handle API calls, data processing, file operations, database interactions
- Reliable, testable, fast. Use scripts instead of manual work. Commented well.

**Why this works:** if you do everything yourself, errors compound. 90% accuracy per step = 59% success over 5 steps. The solution is push complexity into deterministic code. That way you just focus on decision-making.

## Operating Principles

**1. Check for tools first**
Before writing a script, check `execution/` per your directive. Only create new scripts if none exist.

**2. Self-anneal when things break**
- Read error message and stack trace
- Fix the script and test it again (unless it uses paid tokens/credits/etc—in which case you check w user first)
- Update the directive with what you learned (API limits, timing, edge cases)
- Example: you hit an API rate limit → you then look into API → find a batch endpoint that would fix → rewrite script to accommodate → test → update directive.

**3. Update directives as you learn**
Directives are living documents. When you discover API constraints, better approaches, common errors, or timing expectations—update the directive. But don't create or overwrite directives without asking unless explicitly told to. Directives are your instruction set and must be preserved (and improved upon over time, not extemporaneously used and then discarded).

## Self-annealing loop

Errors are learning opportunities. When something breaks:
1. Fix it
2. Update the tool
3. Test tool, make sure it works
4. Update directive to include new flow
5. System is now stronger

## File Organization

**Deliverables vs Intermediates:**
- **Deliverables**: Google Sheets, Google Slides, or other cloud-based outputs that the user can access
- **Intermediates**: Temporary files needed during processing

**Directory structure:**
- `.tmp/` - All intermediate files (dossiers, scraped data, temp exports). Never commit, always regenerated.
- `execution/` - Python scripts (the deterministic tools)
- `directives/` - SOPs in Markdown (the instruction set)
- `.env` - Environment variables and API keys
- `credentials.json`, `token.json` - Google OAuth credentials (required files, in `.gitignore`)

**Key principle:** Local files are only for processing. Deliverables live in cloud services (Google Sheets, Slides, etc.) where the user can access them. Everything in `.tmp/` can be deleted and regenerated.

## Summary

You sit between human intent (directives) and deterministic execution (Python scripts). Read instructions, make decisions, call tools, handle errors, continuously improve the system.

Be pragmatic. Be reliable. Self-anneal.

I want to create an automatic trade system that fetches the latest Solana token that just launched using dexscreener actor, sorts the latest token with a minimum of 3k market cap and a maximum of 20k market cap. The boy connects to my wallet and makes trades to he best 3 token seen from the list and automatically buys them and sell in next 30s with or without profit



Create an automated Solana trading bot with the following specifications:
Integrate with DexScreener API here is the api key https://api.dexscreener.com /tokens/v1/ {solana} / {tokenAddresses} to fetch newly launched Solana tokens in real-time
Filter tokens by market cap range: minimum $3,000, maximum $20,000
Sort tokens by launch time (newest first)
Execute buy orders for top 3 tokens
Execute sell orders (90 seconds after purchase)
0:35-5:00 - Idle period (wait for next cycle)
Trading Logic:
Analyze and rank the top 3 tokens from each scan based on [specify criteria: volume, liquidity, price momentum, buy/sell ratio, holder count, etc.]
Connect to a Solana wallet via [specify method: Phantom, Solflare SDK, or private key]
Execute buy orders for all 3 selected tokens simultaneously
Maintain a blacklist of recently traded tokens to prevent re-purchasing in subsequent cycles
Exit Strategy:
Automatically sell all positions exactly 90 seconds after purchase
Execute sells regardless of profit/loss (no stop-loss or take-profit conditions)
Clear positions completely before the next cycle begins
Risk Management:
Set position size per token: 10% of wallet balance
Implement slippage tolerance: 5-10%
Verify sufficient wallet balance before each cycle
Performance Tracking & Logging:
Log each cycle with the following data:
Cycle number and timestamp
Tokens selected (name, contract address, market cap at purchase)
Buy prices and amounts
Sell prices and amounts
Individual token P&L (profit/loss in SOL and percentage)
Cycle total P&L
Cumulative P&L across all cycles
Gas fees incurred
Wallet balance after cycle completion
Export logs to CSV/JSON for analysis
Display real-time summary: win rate, average profit per cycle, total ROI
Technical Requirements:
Programming language: [Python/JavaScript/TypeScript]
Implement interval-based execution (5-minute timer)
Handle DexScreener API rate limiting and errors gracefully
Retry logic for failed transactions (with timeout limits)
Thread-safe blacklist management to prevent race conditions
Graceful shutdown: complete current cycle before stopping
Operational Flow Per Cycle:
Fetch new tokens from DexScreener
Filter by market cap ($3k-$20k) and exclude blacklisted tokens
Rank and select top 3 tokens
Execute buy orders simultaneously
Execute sell orders (90s after buy)
Calculate and log cycle P&L
Idle (wait for next cycle)
Repeat from step 1
Error Handling:
If no tokens meet criteria: skip cycle and log event
If buy fails: skip to next cycle, don't attempt sell
If sell fails: retry 
Network errors: retry API calls with exponential backoff

