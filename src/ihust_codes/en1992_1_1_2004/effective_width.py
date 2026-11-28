"""Effective flange width of T and L beams, EN 1992-1-1:2004 §5.3.2.1.

Copied from strex-py (``strex/codes/en1992_1_1_2004/effective_width.py``, 2026-11-28), which is not public.
Replaces ``streng``'s ``effective_width``. Keep in step with strex-py by copying again, not by editing here.

Source (Library): EN 1992-1-1:2004 (`en.1992.1.1.2004.pdf`), §5.3.2.1(2)-(3), Figure 5.2 and
Eq. (5.7), (5.7a), (5.7b), p. 60.

Any consistent length unit. StrexCore (C#): `EN1992_1_1_2004.Ch5.Idealization` (`beff`,
`beffi`); `l0` (Figure 5.2) is from streng (`ec2/raw/ch5/geometric_data/effective_width.py`).
"""

from __future__ import annotations

from enum import Enum


class Span(Enum):
    """Position along the beam, for l0 of Figure 5.2."""

    SIMPLY_SUPPORTED = "simply supported"   # l0 = l1 (no zero-moment points inside the span)
    END_SPAN = "end span"                   # l0 = 0.85·l1
    INNER_SPAN = "inner span"               # l0 = 0.70·l2
    INNER_SUPPORT = "inner support"         # l0 = 0.15·(l1 + l2)
    CANTILEVER_SUPPORT = "cantilever support"  # l0 = 0.15·l2 + l3


def l0(where: Span, l1: float = 0.0, l2: float = 0.0, l3: float = 0.0) -> float:
    r"""Return the distance between points of zero moment in a continuous or simple beam.

    EN 1992-1-1:2004 §5.3.2.1(2), Figure 5.2, PDF p. 60. Use one length unit
    for end span l1, inner span l2, and cantilever l3. Figure 5.2 assumes the
    cantilever is shorter than half the adjacent span and adjacent span length
    ratios are between 2/3 and 1.5.

    .. math::

        l_0 =
        \begin{cases}
          l_1 & \text{simply supported},\\
          0.85 l_1 & \text{end span},\\
          0.70 l_2 & \text{inner span},\\
          0.15(l_1 + l_2) & \text{inner support},\\
          0.15 l_2 + l_3 & \text{cantilever support}.
        \end{cases}

    .. doctest::

        >>> from ihust_codes.en1992_1_1_2004.effective_width import Span, l0
        >>> round(l0(Span.INNER_SUPPORT, l1=6.0, l2=7.0), 2)
        1.95
    """
    match where:
        case Span.SIMPLY_SUPPORTED:
            return l1
        case Span.END_SPAN:
            return 0.85 * l1
        case Span.INNER_SPAN:
            return 0.70 * l2
        case Span.INNER_SUPPORT:
            return 0.15 * (l1 + l2)
        case Span.CANTILEVER_SUPPORT:
            return 0.15 * l2 + l3


def b_eff_i(bi: float, l0_: float) -> float:
    r"""Return one side's effective flange width.

    EN 1992-1-1:2004 §5.3.2.1(3), Eqs. (5.7a) and (5.7b), PDF p. 60.
    Pass half the clear distance to the next web or the full overhang as bi.
    Use the same length unit for bi and the zero-moment distance ``l0_``.

    .. math::

        b_{\mathrm{eff},i} = \min(0.2 b_i + 0.1 l_0,\ 0.2 l_0,\ b_i)

    .. doctest::

        >>> from ihust_codes.en1992_1_1_2004.effective_width import b_eff_i
        >>> round(b_eff_i(1.0, 5.1), 2)
        0.71
    """
    if bi < 0 or l0_ <= 0:
        raise ValueError("bi must not be negative and l0 must be positive")
    return min(0.2 * bi + 0.1 * l0_, 0.2 * l0_, bi)


def b_eff(bw: float, b_eff_1: float, b_eff_2: float, b: float) -> float:
    r"""Return the total effective flange width.

    EN 1992-1-1:2004 §5.3.2.1(3), Eq. (5.7), PDF p. 60. Pass web width bw,
    the effective contributions of the two sides, and overall flange width b,
    all in the same length unit. A side with no flange contributes zero.

    .. math::

        b_{\mathrm{eff}} = \min(b_w + b_{\mathrm{eff},1} + b_{\mathrm{eff},2},\ b)

    .. doctest::

        >>> from ihust_codes.en1992_1_1_2004.effective_width import b_eff
        >>> round(b_eff(0.3, 0.71, 0.71, 2.3), 2)
        1.72
    """
    return min(bw + b_eff_1 + b_eff_2, b)
