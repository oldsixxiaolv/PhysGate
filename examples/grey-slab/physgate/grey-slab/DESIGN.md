# DESIGN.md — Approved Physics Research Design (Task 1)
- **Task**: Single-Layer Grey Atmosphere Radiative Balance (`grey-slab`) | **Mode**: Open | **Approved**: 2026-12-09

## 1. Problem & Units
- **Question**: Compute global annual-mean TOA emission temperature $T_e$, surface equilibrium temperature $T_s$ under optional forcing $\Delta F$, and linearized column radiative relaxation timescale $\tau_{\text{rad}}$.
- **Inputs & Units**: $S_0$ ($\text{W m}^{-2}$), shortwave planetary albedo $\alpha_{\text{SW}} \in [0, 1)$, atmospheric IR emissivity $\varepsilon_{\text{atm}} \in [0, 1]$, radiative forcing $\Delta F$ ($\text{W m}^{-2}$), surface pressure $p_{\text{sfc}}$ ($\text{Pa}$).
- **Outputs & Units**: $T_e$ ($\text{K}$), $T_s$ ($\text{K}$), $\tau_{\text{rad}}$ ($\text{s}$).

## 2. Human-Decided Assumptions (`A-01..03`)
| ID | Ambiguity / Regime Choice | Human Ruling | Exact Mathematical Realization |
| :--- | :--- | :--- | :--- |
| `A-01` | Local vs. global-mean insolation | Global annual mean with spherical $1/4$ factor | $F_{\text{abs}} = \frac{S_0}{4}(1 - \alpha_{\text{SW}}) + \Delta F$ |
| `A-02` | Atmospheric SW absorption & surface LW emissivity | SW-transparent isothermal atmosphere, blackbody surface ($\varepsilon_{\text{sfc}} = 1$) | $T_s = \left(\frac{2}{2 - \varepsilon_{\text{atm}}}\right)^{1/4}\!\left(\frac{F_{\text{abs}}}{\sigma}\right)^{1/4}$ |
| `A-03` | Invalid physical domain handling | Raise `ValueError` (never clamp or return `0.0`) | Reject $S_0 \le 0$, $\alpha_{\text{SW}} \notin [0,1)$, $\varepsilon_{\text{atm}} \notin [0,1]$, $F_{\text{abs}} \le 0$ |

## 3. Dual-Register Design
### 3.1 Technical Specification
- Governing equations: $\sigma T_e^4 = \frac{S_0}{4}(1 - \alpha_{\text{SW}})$, $\sigma T_s^4 = \frac{2}{2 - \varepsilon_{\text{atm}}}\left(\frac{S_0}{4}(1 - \alpha_{\text{SW}}) + \Delta F\right)$, and $\tau_{\text{rad}} = \frac{c_p p_{\text{sfc}}}{4 g \sigma T_e^3}$ (linearized about $T_e$).
- Constants (CODATA 2018): $\sigma = 5.670374419 \times 10^{-8}\ \text{W m}^{-2}\text{K}^{-4}$, $g = 9.80665\ \text{m s}^{-2}$, $c_p = 1004.65\ \text{J kg}^{-1}\text{K}^{-1}$.
### 3.2 Plain-Language Summary
Sunlight averaged over a spinning sphere gives $S_0(1-\alpha_{\text{SW}})/4$ absorbed per square meter. A single infrared-absorbing atmospheric layer traps part of the outgoing heat ($\varepsilon_{\text{atm}}$) and radiates half back down, raising surface temperature smoothly from $T_e$ (transparent) to $2^{1/4} T_e$ (opaque blackbody layer).

## 4. Rejected Alternatives & Rationale
- **Setting $\varepsilon_{\text{atm}} = 1 - \alpha_{\text{SW}}$** — **Why rejected**: Confuses visible shortwave co-albedo with thermal infrared opacity (violates Kirchhoff's law across distinct spectral bands).
