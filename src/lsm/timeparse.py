"""Conversão de horários digitados livremente (sem dependências do resto do app)."""
from __future__ import annotations


def fmt_hm(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def parse_time_loose(text: str) -> int | None:
    """Aceita '9', '930', '0930', '9:30', '9h30', '9.30'. Retorna minutos ou None."""
    t = (text or "").strip().lower().replace("h", ":").replace(".", ":").replace(",", ":")
    if not t:
        return None
    if ":" in t:
        h_s, _, m_s = t.partition(":")
        if not h_s.isdigit() or (m_s and not m_s.isdigit()):
            return None
        h, m = int(h_s), int(m_s or 0)
    else:
        if not t.isdigit() or len(t) > 4:
            return None
        if len(t) <= 2:
            h, m = int(t), 0
        elif len(t) == 3:
            h, m = int(t[0]), int(t[1:])
        else:
            h, m = int(t[:2]), int(t[2:])
    if m > 59 or h > 24 or (h == 24 and m != 0):
        return None
    return h * 60 + m
