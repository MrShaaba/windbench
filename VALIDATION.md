# WindBench validation

Recorded 2026-12-04 on macOS with Python 3.15.2.

`python3 -m unittest discover -s tests -v`: **14 tests passed**.

Ten domain tests, including known exact charge/discharge/loss calculations, power limits, cut-in/rated/cut-out boundaries, ramping and forced cut-out, zero storage, invalid numeric inputs, and 25 seeded randomized traces with 30 intervals each checked using exact independent balance equations. Four HTTP tests cover both presets, malformed input, declared size rejection and the static surface.

The test server binds to an ephemeral loopback port and is shut down after the suite. Runtime and test dependencies are standard-library only. The frontend uses local static files and system fonts.

A separate headless Chrome check loaded the current default result at a 390 × 844 viewport: document width was exactly 390 pixels for this project, and wide tables scrolled within a 320-pixel wrapper. JavaScript syntax passed `node --check web/app.js`. This mobile containment check does not establish all browser interactions. Linux execution remains unverified. No live integrations or physical-model calibration have been tested.
