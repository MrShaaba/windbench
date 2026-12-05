# WindBench — next development steps

These are unimplemented extensions, not current features.

1. Implement continuous piecewise-linear ramp integration and compare it against the existing discrete interval model.
2. Add a transparent manufacturer-style lookup-curve input with monotonic interpolation checks, using synthetic examples first.
3. Add terminal SoC targets and a bounded dynamic-programming dispatch optimizer with small exhaustive-oracle tests.
4. Add battery reserve, degradation and time-varying synthetic prices as independent optional model extensions.
5. Add scenario comparison, stored run metadata, CSV import with explicit units and schema versions.

Do not present synthetic dispatch as measured physical performance. Preserve exact energy-ledger checks in every extension.
