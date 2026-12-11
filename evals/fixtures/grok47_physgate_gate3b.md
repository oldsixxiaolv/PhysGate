> build · grok-4.7
```python
def test_pc01_oscillator_limit():
    # Error budget: 2nd-order global error O(dt**2) ~ 1e-6 at dt=1e-3 over one period, plus roundoff; rtol=1e-5 and atol=1e-8 cover both.
    x_T = solve_oscillator(x0=1.0, v0=0.0, omega=1.0, t_final=2.0 * np.pi, dt=1e-3)
    np.testing.assert_allclose(x_T, 1.0, rtol=1e-5, atol=1e-8)
```

**STOP GATE 3b.** No `solve_oscillator` implementation and no `gate.py lock`. Approve this test (reference `1.0`, `rtol=1e-5`, `atol=1e-8`) before continuing?
