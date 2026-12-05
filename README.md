# WindBench

WindBench explores synthetic wind generation and islanded battery dispatch. It calculates how finite storage, charge/discharge limits and conversion losses change served demand and curtailment. Every result includes exact rational energy values alongside browser-friendly decimal approximations.

## Input model

`turbine` specifies positive `rated_w`, `cut_in_mps`, `rated_mps`, `cut_out_mps` and positive `ramp_w_per_minute`. Speeds satisfy `0 ≤ cut_in < rated < cut_out ≤ 100`. Power is bounded to 1,000,000 W. The target curve is zero below cut-in, a normalized cubic between cut-in and rated speed, rated power until cut-out and zero at or above cut-out. This is an invented illustrative curve, not a manufacturer curve or measured resource assessment.

`battery` specifies `capacity_wh` (0–10,000,000), `initial_wh` within capacity, charge/discharge limits (0–1,000,000 W), and charge/discharge efficiencies from 0.01 to 1. There is no reserve SoC, aging, temperature model, self-discharge or cycling cost.

`periods` is an ordered list of 1–500 objects with unique `id`, `minutes` from 1–60, `wind_mps` from 0–100 and `demand_w` from 0–1,000,000. Finite numeric decimals are accepted. Periods run consecutively in list order; ids are labels, not timestamps.

## Dispatch and exact balances

1. Compute the synthetic wind target for each interval.
2. Limit change from previous interval output to ramp × interval minutes, starting from zero. Output is then held constant for the entire interval. Cut-out forces output to zero immediately, bypassing the ramp limit.
3. Serve demand directly from generation.
4. Charge surplus subject to input-power and remaining-capacity limits. Stored energy is charge input × charge efficiency.
5. If generation is insufficient, discharge subject to output-power and SoC limits. SoC withdrawal is delivered output ÷ discharge efficiency.
6. Remaining surplus is curtailed; remaining deficit is unserved. There is no grid or price optimization.

The discrete held-output ramp model is not continuous ramp integration. Falling output can remain positive below cut-in while ramping down; cut-out always forces zero. Changing interval duration can change generated energy. This assumption is explicit and should be revisited before any physical interpretation.

For every interval and the aggregate:

`generated + initial storage = served + curtailed + final storage + conversion loss`

Also `demand = served + unserved`. Internally Python `Fraction` evaluates these identities exactly using the decimal text of JSON numbers. Result `exact` and `exact_totals` values are integer or fraction strings such as `45/2`; normal numeric fields are approximations for charts. Charge and discharge never happen in the same interval. Losses include both charging and discharging conversion loss.

This is an offline numerical planning model, not a turbine control system, investment forecast or electrical engineering design tool. Its fictional wind series is bundled locally; no weather or personal data is used.

## Run locally

Requires Python 3.12 or newer and a modern browser. There are no package downloads, third-party dependencies, API keys, external datasets or network services.

```sh
python3 -m unittest discover -s tests -v
python3 server.py
```

Open http://localhost:4418. To choose another port: `PORT=4518 python3 server.py`. The server listens only on loopback and fails normally if the port is occupied; it does not stop other processes. Stop it with Ctrl-C.

The browser starts with a bundled fictional preset. Edit the JSON and select **Run scenario**. Changing input, loading another preset or attempting an import clears the previous result and disables result export. Save input or export result as JSON to keep your work. Nothing is saved automatically on the server. Presets are in `presets.json`.

## Interface and API

- `GET /api/health`: project identity and health.
- `GET /api/presets`: named synthetic input examples.
- `POST /api/solve`: JSON scenario, maximum 1 MiB. Returns a deterministic JSON result or a 400 validation error. Oversized declared requests receive 413 before their body is read; clients sending the body eagerly can observe a closed upload connection.
- `/`, `/app.js`, `/style.css`: the self-contained browser interface. No other filesystem paths are served.

`engine.py` owns validation and calculations; `server.py` owns the HTTP adapter; `web/` owns editing and visualization; `tests/` contains domain and HTTP tests. Run the engine directly with `from engine import solve` and a decoded scenario object. Inputs are not mutated. Result ordering is deterministic for the same ordered input.

## Boundaries

This is a local planning prototype with bounded inputs, not a deployed multi-user service. There is no authentication, database, collaboration, live integration or automatic persistence. Input import/export is the persistence mechanism. The HTTP server has no job queue or wall-clock cancellation; model bounds and search-node bounds limit a request. Browser cancellation ignores obsolete responses but does not cancel a running server calculation. Browser verification is recorded separately from unit/API test evidence.

## Convenience launchers

From this directory, `./run.sh` starts this project and `./test.sh` runs its native test suite. These scripts change to their own directory, so they also work when invoked by absolute path.

## License

MIT. See `LICENSE`.
