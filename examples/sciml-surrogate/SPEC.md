# PhysGate Lock Receipt: `sciml-surrogate`

- **Source Specification**: [`physics.yaml`](./physics.yaml)
- **Target Module**: `src/heat_surrogate.py`
- **Locked Test Suite**: `tests/test_physics.py` | **SHA-256**: `eccb88fa6f33ebaf3e4b6177ce2ebd721169eabe801aea1c456c3fb3b99f6237`

Generated directly from `physics.yaml` via `physgate spec-compile physics.yaml --out tests/test_physics.py`.
Run out of the box with:

```bash
physgate test --canary src/heat_surrogate.py --project examples/sciml-surrogate
```
