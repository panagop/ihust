"""EN 1998-1 seismic action and lateral force method (Greek NA values where noted).

Copied from strex-py (``strex/codes/en1998_1_2004/seismic_action.py``, 2026-11-28), which is not
public. Replaces ``streng``'s ``SpectraEc8``. Keep in step with strex-py by copying again, not by
editing here.

Sources (Library):

- EN 1998-1 §3.2.2.2 (elastic spectrum, Table 3.2 Type 1), §3.2.2.5 (design spectrum),
  §4.3.3.2 (lateral force method), §5.2.2.2 (behaviour factor q).
- Greek NA (library: `en.1998.1.2003.na.gr.rev2.pdf`, the NA for prEN 1998-1:2003, rev2, a
  pre-publication version): reference ground acceleration per zone Z1/Z2/Z3 =
  0.16/0.24/0.36 g (Table ΕΠ.1, p. 2); Type 1 spectrum in all zones, S, T_B, T_C as Table 3.2
  and T_D = 2.5 s for all ground types (Table ΕΠ.3, p. 17; EN 1998-1 recommends 2.0 s); β = 0.20
  (3.2.2.5(4)P, p. 17); γI = 0.80/1.00/1.20/1.40 (4.2.5(5)P, pp. 17-18). All checked
  2026-11-23.

StrexCore (C#): `EN1998_1_2004.Ch3.GroundTypes`, `.Ch3.SeismicAction`, `.Ch4.LateralForceMethod`
(which also cover the Type 2, vertical and displacement spectra).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

G = 9.81  # m/s²

Ground = Literal["A", "B", "C", "D", "E"]

# EN 1998-1 Table 3.2, Type 1 spectrum: S, TB, TC, TD, as Greek NA Table ΕΠ.3 (TD = 2.5 s;
# the main text of EN 1998-1 recommends 2.0 s)
TD_NA = 2.5
TYPE1: dict[str, tuple[float, float, float, float]] = {
    "A": (1.00, 0.15, 0.40, TD_NA),
    "B": (1.20, 0.15, 0.50, TD_NA),
    "C": (1.15, 0.20, 0.60, TD_NA),
    "D": (1.35, 0.20, 0.80, TD_NA),
    "E": (1.40, 0.15, 0.50, TD_NA),
}

# Greek NA, reference ground acceleration agR/g per zone
ZONES: dict[str, float] = {"Z1": 0.16, "Z2": 0.24, "Z3": 0.36}

# EN 1998-1 Table 4.3, importance factor γI
IMPORTANCE: dict[str, float] = {"I": 0.8, "II": 1.0, "III": 1.2, "IV": 1.4}

T_MAX = 4.0  # s: end of Eq. (3.5), §3.2.2.2(1)P; beyond it, §3.2.2.2(6) and Annex A


def eta(xi: float) -> float:
    r"""Return the horizontal elastic spectrum damping correction for xi in percent.

    EN 1998-1:2004 §3.2.2.2(3), Eq. (3.6), PDF p. 42. Pass 5 for 5% damping.
    Negative damping raises ValueError.

    .. math::

        \eta = \max\left(\sqrt{\frac{10}{5+\xi}},\,0.55\right)

    .. doctest::

        >>> from ihust_codes.en1998_1_2004.seismic_action import eta
        >>> eta(5.0)
        1.0
    """
    if xi < 0:
        raise ValueError(f"damping ratio must not be negative, not {xi}")
    return max(math.sqrt(10 / (5 + xi)), 0.55)


def _check_period(t: float, upper: bool = True) -> None:
    r"""Reject periods outside the range of the spectrum's expressions, in seconds.

    EN 1998-1:2004 §3.2.2.2(1)P: Eq. (3.5) of the elastic spectrum applies for
    T_D ≤ T ≤ 4 s (printed p. 37, PDF p. 39); for longer periods §3.2.2.2(6) (printed p. 40,
    PDF p. 42) points to the displacement spectrum of Annex A. The design spectrum, Eq. (3.16),
    has no upper limit (``upper=False``).

    .. math::

        0 \le T \le 4\,\mathrm{s}
    """
    if t < 0:
        raise ValueError(f"T must not be negative, not {t}")
    if upper and t > T_MAX:
        raise ValueError(f"T = {t} s above 4 s: EN 1998-1 Eq. (3.5) ends at 4 s; beyond it use "
                         "the displacement spectrum of Annex A (§3.2.2.2(6))")


@dataclass(frozen=True)
class Spectrum:
    """EN 1998-1 horizontal spectrum. Accelerations in units of g."""

    ag: float  # design ground acceleration on ground A, in g (ag = γI·agR)
    s: float
    tb: float
    tc: float
    td: float
    eta: float = 1.0  # damping correction, 1.0 for 5 %

    @classmethod
    def type1(cls, ag: float, ground: Ground) -> Spectrum:
        r"""Build the Type 1 horizontal spectrum for ground type A to E.

        EN 1998-1:2004 §3.2.2.2, Table 3.2, PDF p. 40. Pass design ground
        acceleration ag on ground type A as a fraction of g. The defaults are
        5% damping and a 2.5 s long-period corner from the Greek National Annex.
        Periods are in seconds.

        .. math::

            a_g = \gamma_I a_{gR}

        .. doctest::

            >>> from ihust_codes.en1998_1_2004.seismic_action import Spectrum
            >>> spectrum = Spectrum.type1(0.24, "C")
            >>> spectrum.s, spectrum.tb, spectrum.tc, spectrum.td
            (1.15, 0.2, 0.6, 2.5)
        """
        s, tb, tc, td = TYPE1[ground]
        return cls(ag, s, tb, tc, td)

    def se(self, t: float) -> float:
        r"""Return horizontal elastic spectral acceleration as a fraction of g.

        EN 1998-1:2004 §3.2.2.2(1)P, Eqs. (3.2)–(3.5), printed p. 37 (PDF p. 39). The
        oscillator period t and the corners of the spectrum are in seconds. The method accepts
        periods from 0 to 4 s, where (3.5) ends, and uses this spectrum's damping factor.

        .. math::

            S_e(T) = a_g S
            \begin{cases}
              1 + \dfrac{T}{T_B}(2.5\eta-1) & 0 \le T \le T_B,\\
              2.5\eta & T_B < T \le T_C,\\
              2.5\eta \dfrac{T_C}{T} & T_C < T \le T_D,\\
              2.5\eta \dfrac{T_C T_D}{T^2} & T_D < T \le 4\,\mathrm{s}.
            \end{cases}

        .. doctest::

            >>> from ihust_codes.en1998_1_2004.seismic_action import Spectrum
            >>> round(Spectrum.type1(0.24, "C").se(0.3), 3)
            0.69
        """
        _check_period(t)
        a = self.ag * self.s
        if t <= self.tb:
            return a * (1 + t / self.tb * (self.eta * 2.5 - 1))
        if t <= self.tc:
            return a * self.eta * 2.5
        if t <= self.td:
            return a * self.eta * 2.5 * self.tc / t
        return a * self.eta * 2.5 * self.tc * self.td / t**2

    def sd(self, t: float, q: float, beta: float = 0.2) -> float:
        r"""Return horizontal design spectral acceleration as a fraction of g.

        EN 1998-1:2004 §3.2.2.5(4)P, Eqs. (3.13)–(3.16), printed pp. 41–42 (PDF pp. 43–44).
        Pass t in seconds, a positive behaviour factor q and, if needed, a lower-bound factor
        beta. Any T ≥ 0: (3.16) applies for T_D ≤ T with no upper limit, so beyond 4 s the
        floor β·ag soon governs (unlike :meth:`se`, which ends at 4 s). The default beta is the
        CEN recommended value.

        .. math::

            S_d(T) =
            \begin{cases}
              a_g S\left[\dfrac{2}{3} + \dfrac{T}{T_B}\left(\dfrac{2.5}{q}-\dfrac{2}{3}\right)\right]
                & 0 \le T \le T_B,\\
              a_g S \dfrac{2.5}{q} & T_B < T \le T_C,\\
              \max\left(a_g S \dfrac{2.5}{q}\dfrac{T_C}{T},\,\beta a_g\right)
                & T_C < T \le T_D,\\
              \max\left(a_g S \dfrac{2.5}{q}\dfrac{T_C T_D}{T^2},\,\beta a_g\right)
                & T_D < T.
            \end{cases}

        .. doctest::

            >>> from ihust_codes.en1998_1_2004.seismic_action import Spectrum
            >>> round(Spectrum.type1(0.24, "C").sd(0.1435, q=3.3), 3)
            0.202
        """
        _check_period(t, upper=False)
        a = self.ag * self.s
        if t <= self.tb:
            return a * (2 / 3 + t / self.tb * (2.5 / q - 2 / 3))
        if t <= self.tc:
            return a * 2.5 / q
        if t <= self.td:
            return max(a * 2.5 / q * self.tc / t, beta * self.ag)
        return max(a * 2.5 / q * self.tc * self.td / t**2, beta * self.ag)


def correction_factor(t1: float, tc: float, n_storeys: int) -> float:
    r"""Return the base-shear correction factor for the lateral force method.

    EN 1998-1:2004 §4.3.3.2.2(1), Eq. (4.5), PDF p. 59. Pass the fundamental
    period t1 and corner period tc in seconds and the number of storeys.

    .. math::

        \lambda =
        \begin{cases}
          0.85 & T_1 \le 2T_C \text{ and the building has more than two storeys},\\
          1.0 & \text{otherwise}.
        \end{cases}

    .. doctest::

        >>> from ihust_codes.en1998_1_2004.seismic_action import correction_factor
        >>> correction_factor(0.753, 0.60, 3)
        0.85
    """
    return 0.85 if t1 <= 2 * tc and n_storeys > 2 else 1.0


def base_shear(sd_g: float, mass_t: float, lam: float) -> float:
    r"""Return the seismic base shear in kN.

    EN 1998-1:2004 §4.3.3.2.2(1), Eq. (4.5), PDF p. 59. Pass design spectral
    acceleration at the fundamental period as a fraction of g, mass in tonnes,
    and the dimensionless correction factor. The function applies g = 9.81 m/s².

    .. math::

        F_b = S_{d,g}(T_1)\,g\,m\,\lambda

    .. doctest::

        >>> from ihust_codes.en1998_1_2004.seismic_action import base_shear
        >>> round(base_shear(0.20, 100.0, 0.85), 2)
        166.77
    """
    return sd_g * G * mass_t * lam


def storey_forces(fb: float, masses: list[float], shape: list[float]) -> list[float]:
    r"""Distribute base shear over storeys in the order of the input lists.

    EN 1998-1:2004 §4.3.3.2.3, Eq. (4.10), PDF p. 60. Pass one mass m_i and
    fundamental mode displacement s_i per storey. Use consistent units within
    each list. A constant mode shape gives a distribution proportional to
    mass. The force unit is the same as fb.

    .. math::

        F_i = F_b \frac{m_i s_i}{\sum_j m_j s_j}

    .. doctest::

        >>> from ihust_codes.en1998_1_2004.seismic_action import storey_forces
        >>> storey_forces(90.0, [30.0, 30.0], [1.0, 2.0])
        [30.0, 60.0]
    """
    total = sum(s * m for s, m in zip(shape, masses, strict=True))
    return [fb * s * m / total for s, m in zip(shape, masses, strict=True)]
