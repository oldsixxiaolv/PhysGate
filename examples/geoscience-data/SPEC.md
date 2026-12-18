# PhysGate Lock Receipt: `geoscience-data`

- **Source Specification**: [`physics.yaml`](./physics.yaml)
- **Target Module**: `src/climate_metrics.py`
- **Locked Test Suite**: `tests/test_physics.py` | **SHA-256**: `e6ae99a6468b25da4c5dfca821f335bc8c85966211a8f0119a64f88183985424`

Generated directly from `physics.yaml` via `physgate spec-compile physics.yaml --out tests/test_physics.py`.
Run out of the box with:

```bash
physgate test --canary src/climate_metrics.py --project examples/geoscience-data
```
