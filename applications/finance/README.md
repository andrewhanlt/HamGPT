# HamGPT Finance 1.1.1 | Automatic volatility

Upgrade the existing default HamGPT Finance 1.0 or 1.1 deployment on Windows. Extract into a new folder. Open PowerShell in the folder and run the startup script with your local Open WebUI container name (find it using `docker ps`). It reuses the same Compose project, network and service name and replaces the running finance container. Keep the original directory for rollback. Do not run both versions at once. The first build needs internet access. If the web container was recreated, rerunning reconnects it.

    powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\Start-Finance.ps1 -WebContainer YOUR_WEBUI_CONTAINER

Look for Automatic analysis OK. If Windows blocks the downloaded script, review Start-Finance.ps1 before unblocking that file alone. If the provider check warns, wait until Yahoo has published the last completed session and retry. Run the following in this folder to repeat checks without rebuilding.

    Get-Content -Raw .\check.py | docker exec -i YOUR_WEBUI_CONTAINER python -

## Open WebUI
Edit the existing admin OpenAPI connector at http://hamgpt-finance:8788. Leave Auth None and openapi.json unchanged. Verify and save to refresh the schema. Keep access private. This service has no authentication inside the trusted finance network. Never publish it publicly. Under Workspace > Models > HamGPT Finance, keep the tool enabled and Native calling. Append FinancePrompt.txt to the system prompt, removing conflicting instructions to always call the old simulation tool. Start a new chat. For the first test leave Web Search and Code Interpreter off.

> Run a one-year Monte Carlo for $1,000 of GOOGL. Explain the median outcome and what the worst 5% mean.

Check for analyze_stock_risk. A search to discover the tool is normal. If missing, refresh the page and reselect the connector. The old tools get_stock_quote and run_monte_carlo remain available. The manual simulation endpoint retains its old 25% default for compatibility. Use /auto for measured volatility.

## Calculation
GET /auto?symbol=GOOGL&investment_usd=1000 uses 253 consecutive completed US sessions from the XNYS calendar. At market close the newest Yahoo row can lag. If only the latest adjusted close is missing, use the preceding complete window and label the lag. Use the latest daily close or a regular quote timestamped within five minutes after the scheduled close, otherwise report the prior close and its date. Interior gaps, invalid history or annual estimate outside (0,200]% stops the simulation. Yahoo data via yfinance may be delayed or revised. Intended for personal use. The symbol goes to Yahoo. No holdings or investment amounts go to the provider. History is cached by UTC minute.

The estimator is 100 times the sample standard deviation of daily adjusted-close log returns times sqrt(252), using the last 252 returns. Also reports 21 and 63 as comparisons. Historical volatility is a proxy, not an options-implied forecast. Starting price uses the unadjusted last completed close. 100,000 standard normal draws (NumPy seed 42) are reused across one-year scenarios. Terminal price = close times exp(drift - sigma squared / 2 + sigma times Z). Drifts 0%, 8% and 15% are assumptions. No dividend income, fees, jumps, taxes or variable volatility. VaR is the 95th percentile of dollar losses and CVaR averages losses at or above it. No orders are placed.

Rollback by rerunning the original Start-Finance.ps1 from the original finance directory using that release's documented parameters, removing the added prompt and refreshing the integration. Only the finance service changes.
