# PhysGate Lock Receipt: `geoscience-data`

- **Source Specification**: [`physics.yaml`](./physics.yaml)
- **Target Module**: `src/climate_metrics.py`
- **Locked Test Suite**: `tests/test_physics.py` | **SHA-256**: `0bff1d4dc3976c8523030e812ca5459b78f5197b1ea010d49213953c66447765`

Generated directly from `physics.yaml` via `physgate spec-compile physics.yaml --out tests/test_physics.py`.
Run out of the box with:

```bash
physgate test --canary src/climate_metrics.py --project examples/geoscience-data
```
