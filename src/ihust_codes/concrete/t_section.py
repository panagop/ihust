"""Gross properties of a T-section: area, centroid, second moment of area.

Copied from strex-py (``strex/concrete/t_section.py``, 2026-11-28), which is not public.
Replaces ``streng``'s ``TeeSectionGeometry``. Keep in step with strex-py by copying again, not by editing here.

Elementary section geometry, no code clause: a flange bf × hf on top of a centred web bw × hw,
the centroid by first moments, I by the parallel-axis theorem. Any one length unit (StrexCore's
pages use cm); distances from the top of the flange. A web wider than the flange is accepted
(the formulas hold for any two stacked rectangles).

StrexCore (C#): `Civil.Concrete.Beams.TSection` and `Civil.Concrete.Beams.Geometry.e0`
(here :func:`e0`, the same centroid from the total height, as in the teaching notes' equation
for e₀).
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class TSection:
    """Flange bf × hf over a centred web bw × hw, in one length unit."""

    bf: float
    hf: float
    bw: float
    hw: float

    def __post_init__(self) -> None:
        for name in ("bf", "hf", "bw", "hw"):
            v = getattr(self, name)
            if not (v > 0 and math.isfinite(v)):
                raise ValueError(f"{name} must be positive, not {v}")

    @property
    def h(self) -> float:
        """Total height h = hf + hw."""
        return self.hf + self.hw

    @property
    def a1(self) -> float:
        """Flange area A1 = bf·hf."""
        return self.bf * self.hf

    @property
    def a2(self) -> float:
        """Web area A2 = bw·hw."""
        return self.bw * self.hw

    @property
    def area(self) -> float:
        """Gross area A = A1 + A2."""
        return self.a1 + self.a2

    @property
    def y1(self) -> float:
        """Centroid of the flange from the top, hf/2."""
        return self.hf / 2

    @property
    def y2(self) -> float:
        """Centroid of the web from the top, hf + hw/2."""
        return self.hf + self.hw / 2

    @property
    def y_top(self) -> float:
        r"""Return the centroid ȳ from the top fibre.

        .. math::

            \bar y = \frac{A_1 y_1 + A_2 y_2}{A_1 + A_2}

        .. doctest::

            >>> from ihust_codes.concrete.t_section import TSection
            >>> round(TSection(150, 20, 25, 50).y_top, 4)
            20.2941
        """
        return (self.a1 * self.y1 + self.a2 * self.y2) / self.area

    @property
    def y_bottom(self) -> float:
        """Centroid from the bottom fibre, h − ȳ."""
        return self.h - self.y_top

    @property
    def i(self) -> float:
        r"""Return the second moment of area about the horizontal centroidal axis.

        .. math::

            I = \frac{b_f h_f^3}{12} + A_1(\bar y - y_1)^2 + \frac{b_w h_w^3}{12}
            + A_2(y_2 - \bar y)^2

        .. doctest::

            >>> from ihust_codes.concrete.t_section import TSection
            >>> TSection(30, 20, 30, 40).i  # rectangle 30 × 60: b·h³/12
            540000.0
        """
        yt = self.y_top
        return (self.bf * self.hf**3 / 12 + self.a1 * (yt - self.y1) ** 2
                + self.bw * self.hw**3 / 12 + self.a2 * (self.y2 - yt) ** 2)


def e0(bw: float, beff: float, h: float, hf: float) -> float:
    r"""Return the centroid e₀ of a T-beam from the top of the flange.

    The same ȳ as :attr:`TSection.y_top` with bf = beff and hw = h − hf, written with the total
    height h (StrexCore `Geometry.e0`; the teaching notes' equation for e₀). One length unit.

    .. math::

        e_0 = \frac{h}{2}\,\frac{b_w(h - h_f)}{b_{\mathrm{eff}}h_f + b_w(h - h_f)} + \frac{h_f}{2}

    .. doctest::

        >>> from ihust_codes.concrete.t_section import e0
        >>> round(e0(300.0, 1200.0, 600.0, 150.0), 1)
        203.6
    """
    if min(bw, beff, h, hf) <= 0 or hf >= h:
        raise ValueError("bw, beff, h, hf must be positive with hf < h")
    return h / 2 * bw * (h - hf) / (beff * hf + bw * (h - hf)) + hf / 2
