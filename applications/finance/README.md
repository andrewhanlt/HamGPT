# HamGPT Finance — local OpenAPI tools

Run this alongside an existing local Open WebUI deployment. From this directory, identify the running WebUI container with `docker ps --format '{{.Names}}'`, then run in PowerShell (replace the example name with your own):

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\Start-Finance.ps1 -WebContainer YOUR_WEBUI_CONTAINER
```

If Windows marks the downloaded script as blocked, read the script before using Unblock-File on that file alone. Docker Desktop must be running with Linux containers and Compose v2. The first run downloads Python dependencies. The script builds a separate project, connects the explicitly selected running WebUI container to its bridge network and checks both tools from the web container. It requests LMT from Yahoo Finance once during the check. It does not edit the original Compose project. If the web container is recreated, run the script again to reconnect it.

## Connect Open WebUI

Use the admin section of Settings, Integrations, add an OpenAPI tool server. Use the server-side connection, URL http://hamgpt-finance:8788, Auth None and default openapi.json. Restrict access to approved users. Only attach the service to a trusted Docker network; it has no application-level authentication. Save. In a new HamGPT Finance chat open +, Tools and enable the server. Keep Native function calling. For the first test turn off Web Search and Code Interpreter in that chat. The service runs the simulation on CPU.

Suggested first message:

> Call get_stock_quote for LMT once. Show regular, after-hours and overnight prices with each timestamp. Label missing prices unavailable. Then call run_monte_carlo with regular.usd as price_usd, investment_usd 10000 and volatility_pct 25. Show all three rows. If the quote fails, use 627.32 only as an explicitly labeled historical test input. Do not search the web.

Look for both tool events. For the historical input the 8% scenario should return mean 679.02, median 657.18, loss probability 42.486%, VaR 3063.84 and CVaR 3721.06. Live prices change the mean and median. Use decimal USD prices without dollar signs.

## Scope and data

- The two GET operations cannot submit trades or run model-generated code. No Windows port is published. Access is unauthenticated inside the Docker network. Keep it limited to trusted containers. Do not expose it on the internet.
- get_stock_quote sends the ticker to Yahoo Finance via yfinance. For personal research only. No API key. Data can be stale or missing, throttled or revised. Timed requests fail after 16 seconds and the server caches by UTC minute. Each market session uses only its own timestamped pair. A timestamped price may belong to an earlier session. Regular price is not necessarily an official close. Only USD securities on New York exchange time are supported. Valuation fields can use different reporting periods. Read the provider timestamp, not retrieval time. No market data is guaranteed.
- run_monte_carlo uses NumPy default_rng(42) for 100,000 common standard normal draws, one year and price multiplier exp(drift - volatility^2/2 + volatility * Z). Volatility is supplied in percentage points. Dollar VaR is the 95th percentile of losses and CVaR is the mean at or above that threshold. These are conditional scenarios. No price prediction, dividends, borrowing, fees, taxes, chart or trading functionality. Research geopolitical developments, quarterly reports and order backlog separately from primary sources.
- Data source https://finance.yahoo.com/ and library https://ranaroussi.github.io/yfinance/
- Open WebUI instructions https://docs.openwebui.com/features/tools/openapi-servers/

## Stop or remove

From this directory, pause with docker compose stop and resume with docker compose start. For permanent removal first remove the server in Open WebUI, then run:

```powershell
docker network disconnect hamgpt-finance-net YOUR_WEBUI_CONTAINER
docker compose -p hamgpt-finance down
```

The service creates no data volume. If needed, inspect startup with docker compose -p hamgpt-finance logs --tail 40. A provider warning alone means the simulation can still run on user-supplied prices.
