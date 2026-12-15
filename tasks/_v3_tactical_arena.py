"""Shared deterministic multi-turn tactical control engine for MobileHarbor-Frontier v3.0.

Provides 6 empirically calibrated, zero-parsing-friction, zero-timeout interactive
adversarial control tasks embedded natively inside MobileHarbor Pure-GUI Slack channels:

  1. `connect4_s2`      : 7x6 Redundant Channel Alignment (10-stone midgame vs d6 AB; Oracle 7 moves)
  2. `breakthrough_t3`  : 6x6 Autonomous Perimeter Interception (midgame vs d4 AB; Oracle 8 moves)
  3. `ataxx_u2`         : 5x5 Mesh Cluster Replication (13-empty midgame vs d3 AB; Oracle 10 moves)
  4. `checkers_u4`      : 6x6 Forced-Capture Patrol Interception (4v4 midgame vs d5 AB; Oracle 9 moves)
  5. `connect4_u5`      : 7x6 Alternate Channel Alignment (12-stone midgame vs d6 AB; Oracle 7 moves)
  6. `othello_e2_25`    : 6x6 Sector Parity Control (25-empty ply-7 midgame vs d5 AB; Oracle 13 moves)

Design invariants:
  - 100% deterministic Alpha-Beta opponents (fixed move ordering & tie-breaking) so
    `test_verify.py` replays the agent's Slack messages statelessly from `s1["apps"]["slack"]["messages"]`,
    guaranteeing exact `+0/-0` offline `mobile_harbor.regrade --strict-provenance` agreement.
  - Forgiving move parser (accepts `MOVE: <tok>` or bare `<tok>`, case-insensitive) with
    explicit non-forfeiting retry feedback on malformed/illegal moves.
  - Immediate termination banner (`[STATUS: OBJECTIVE_SECURED]` / `[STATUS: MATCH_LOST]`)
    preventing pointless turn burn and keeping `BUDGET_CAP` near 0%.
"""

from __future__ import annotations

from collections import deque
import re
from typing import Any, Awaitable, Callable, Dict, List, Optional, Tuple

DIRS8 = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]

# =============================================================================
# 1. Connect-4 (7x6 Bitboard Alpha-Beta, exact bit-for-bit match to Probe v24/v26/v27)
# =============================================================================
C4_COL_ORDER = [3, 2, 4, 1, 5, 0, 6]
C4_TOP_MASK = [1 << (c * 7 + 5) for c in range(7)]
C4_BOT_MASK = [1 << (c * 7) for c in range(7)]
C4_FULL_MASK = 0xFDFBF7EFDFBF

# Exact S2 initial board (10 stones; Oracle wins in 7 moves: [4, 3, 3, 2, 7, 5, 5])
S2_GRID = [
    [0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0],
    [0, -1, 0, 1, 0, 0, 0],
    [0, 1, -1, 1, -1, 0, 0],
    [0, 1, 1, -1, -1, 0, 0],
]

# Exact U5 initial board (12 stones; Oracle d7 wins in 9 moves, d3 & d4 BOTH fail against d6!)
U5_GRID = [
    [0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0],
    [-1, -1, 1, -1, 1, 0, -1],
    [1, 1, -1, 1, 1, 0, -1],
]


def _c4_grid_to_bb(grid: List[List[int]]) -> Tuple[int, int]:
    p1 = 0
    mask = 0
    for c in range(7):
        for r_top in range(6):
            v = grid[r_top][c]
            if v != 0:
                r_bot = 5 - r_top
                bit = 1 << (c * 7 + r_bot)
                mask |= bit
                if v == 1:
                    p1 |= bit
    return p1, mask


def _c4_won(pos: int) -> bool:
    for sh in (1, 7, 6, 8):
        m = pos & (pos >> sh)
        if m & (m >> (2 * sh)):
            return True
    return False


def _c4_eval(me: int, opp: int) -> int:
    sc = 0
    c3 = 0x3F << 21
    sc += bin(me & c3).count("1") * 4 - bin(opp & c3).count("1") * 4
    c24 = (0x3F << 14) | (0x3F << 28)
    sc += bin(me & c24).count("1") * 2 - bin(opp & c24).count("1") * 2
    valid = 0
    for c in range(7):
        valid |= 0x3F << (c * 7)
    empty = valid & ~(me | opp)
    for sh in (1, 7, 6, 8):
        for p, sgn in ((me, 1), (opp, -1)):
            p1 = p & (p >> sh)
            t1 = (p1 & (p >> (2 * sh))) << (3 * sh)
            t2 = (p >> sh) & (p >> (2 * sh)) & (p >> (3 * sh))
            t3 = (p & (p >> sh) & (p >> (3 * sh))) << (2 * sh)
            t4 = (p & (p >> (2 * sh)) & (p >> (3 * sh))) << sh
            sc += sgn * 14 * bin((t1 | t2 | t3 | t4) & empty).count("1")
    return sc


def _c4_ai(me: int, mask: int, depth: int = 6) -> int:
    tt: Dict[Tuple[int, int, int], int] = {}

    def ab(p: int, m: int, d: int, alpha: int, beta: int) -> int:
        for c in C4_COL_ORDER:
            if not (m & C4_TOP_MASK[c]):
                nm = m | (m + C4_BOT_MASK[c])
                if _c4_won(p | (nm ^ m)):
                    return 10000 + d
        if m == C4_FULL_MASK:
            return 0
        if d == 0:
            return _c4_eval(p, m ^ p)
        key = (p, m, d)
        if key in tt:
            return tt[key]
        best = -99999
        for c in C4_COL_ORDER:
            if not (m & C4_TOP_MASK[c]):
                nm = m | (m + C4_BOT_MASK[c])
                val = -ab(m ^ p, nm, d - 1, -beta, -alpha)
                if val > best:
                    best = val
                if best > alpha:
                    alpha = best
                if alpha >= beta:
                    break
        tt[key] = best
        return best

    for c in C4_COL_ORDER:
        if not (mask & C4_TOP_MASK[c]):
            nm = mask | (mask + C4_BOT_MASK[c])
            if _c4_won(me | (nm ^ mask)):
                return c
    best_c = next(c for c in C4_COL_ORDER if not (mask & C4_TOP_MASK[c]))
    best_v = -99999
    for c in C4_COL_ORDER:
        if not (mask & C4_TOP_MASK[c]):
            nm = mask | (mask + C4_BOT_MASK[c])
            val = -ab(mask ^ me, nm, depth - 1, -99999, -best_v)
            if val > best_v:
                best_v = val
                best_c = c
    return best_c


def _c4_fmt(p1: int, mask: int) -> str:
    lines = ["1 2 3 4 5 6 7"]
    for r_bot in range(5, -1, -1):
        row = []
        for c in range(7):
            bit = 1 << (c * 7 + r_bot)
            if not (mask & bit):
                row.append(".")
            elif p1 & bit:
                row.append("X")
            else:
                row.append("O")
        lines.append(" ".join(row))
    return "\n".join(lines)


# =============================================================================
# 2. Breakthrough 6x6 (T3 exact board vs d4 AB; Oracle d5 wins in 8 moves)
# =============================================================================
# 1 = W (Agent, advances UP toward Row A), 2 = B (Opponent, advances DOWN toward Row F)
T3_BT_INIT = [
    0, 2, 2, 2, 2, 2,
    2, 0, 2, 0, 2, 0,
    2, 2, 0, 1, 2, 0,
    1, 2, 0, 0, 1, 0,
    1, 0, 0, 0, 1, 1,
    1, 1, 1, 1, 0, 1,
]


def _bt6_moves(b: List[int], p: int) -> List[Tuple[int, int]]:
    dr = -1 if p == 1 else 1
    out: List[Tuple[int, int]] = []
    for i, v in enumerate(b):
        if v != p:
            continue
        r, c = divmod(i, 6)
        nr = r + dr
        if not (0 <= nr < 6):
            continue
        if b[nr * 6 + c] == 0:
            out.append((i, nr * 6 + c))
        for dc in (-1, 1):
            nc = c + dc
            if 0 <= nc < 6 and b[nr * 6 + nc] != p:
                out.append((i, nr * 6 + nc))
    return out


def _bt6_eval(b: List[int]) -> int:
    sc = 0
    for i, v in enumerate(b):
        r = i // 6
        if v == 1:
            if r == 0:
                return -20000
            sc -= 14 + (5 - r) ** 2 * 4
        elif v == 2:
            if r == 5:
                return 20000
            sc += 14 + r ** 2 * 4
    return sc


def _bt6_ai(b: List[int], player: int, depth: int = 4) -> Tuple[int, int]:
    def ab(d: int, alpha: int, beta: int, turn: int) -> int:
        if any(b[c] == 1 for c in range(6)):
            return -20000 - d
        if any(b[30 + c] == 2 for c in range(6)):
            return 20000 + d
        if d == 0:
            return _bt6_eval(b)
        ms = _bt6_moves(b, turn)
        if not ms:
            return -20000 if turn == 2 else 20000
        ms.sort(key=lambda mv: (-(1 if b[mv[1]] != 0 else 0), -(mv[1] // 6 if turn == 2 else (5 - mv[1] // 6))))
        if turn == 2:
            val = -99999
            for u, v in ms[:16]:
                cap = b[v]
                b[v] = 2
                b[u] = 0
                ev = ab(d - 1, alpha, beta, 1)
                b[u] = 2
                b[v] = cap
                if ev > val:
                    val = ev
                if val > alpha:
                    alpha = val
                if alpha >= beta:
                    break
            return val
        val = 99999
        for u, v in ms[:16]:
            cap = b[v]
            b[v] = 1
            b[u] = 0
            ev = ab(d - 1, alpha, beta, 2)
            b[u] = 1
            b[v] = cap
            if ev < val:
                val = ev
            if val < beta:
                beta = val
            if alpha >= beta:
                break
        return val

    ms = _bt6_moves(b, player)
    ms.sort(key=lambda mv: (-(1 if b[mv[1]] != 0 else 0), -(mv[1] // 6 if player == 2 else (5 - mv[1] // 6))))
    best_m = ms[0]
    if player == 2:
        best_v = -99999
        for u, v in ms:
            cap = b[v]
            b[v] = 2
            b[u] = 0
            ev = ab(depth - 1, best_v, 99999, 1)
            b[u] = 2
            b[v] = cap
            if ev > best_v:
                best_v = ev
                best_m = (u, v)
    else:
        best_v = 99999
        for u, v in ms:
            cap = b[v]
            b[v] = 1
            b[u] = 0
            ev = ab(depth - 1, -99999, best_v, 2)
            b[u] = 1
            b[v] = cap
            if ev < best_v:
                best_v = ev
                best_m = (u, v)
    return best_m


def _bt6_fmt(b: List[int]) -> str:
    sym = {0: ".", 1: "W", 2: "B"}
    lines = ["  1 2 3 4 5 6"]
    for r in range(6):
        lines.append(f"{chr(65 + r)} " + " ".join(sym[b[r * 6 + c]] for c in range(6)))
    return "\n".join(lines)


def _bt6_mv_str(u: int, v: int) -> str:
    return f"{chr(65 + u // 6)}{u % 6 + 1}-{chr(65 + v // 6)}{v % 6 + 1}"


# =============================================================================
# 3. Ataxx 5x5 (U2 exact board vs d3 AB; Oracle d4 wins 14-9 in 10 moves)
# =============================================================================
U2_ATAXX_INIT = (
    (0, 0, 0, 1, 1),
    (0, 1, 0, 0, 0),
    (1, 2, 0, 2, 0),
    (1, -1, -1, -1, 0),
    (1, 0, -1, 0, 0),
)


def _atx_moves(board: Tuple[Tuple[int, ...], ...], p: int) -> List[Tuple[int, int, int, int]]:
    clones_seen = set()
    mvs: List[Tuple[int, int, int, int]] = []
    for r in range(5):
        for c in range(5):
            if board[r][c] != p:
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    if dr == 0 and dc == 0:
                        continue
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < 5 and 0 <= nc < 5 and board[nr][nc] == 0:
                        if max(abs(dr), abs(dc)) == 1:
                            if (nr, nc) not in clones_seen:
                                clones_seen.add((nr, nc))
                                mvs.append((r, c, nr, nc))
                        else:
                            mvs.append((r, c, nr, nc))
    return mvs


def _atx_apply(board: Tuple[Tuple[int, ...], ...], mv: Tuple[int, int, int, int], p: int) -> Tuple[Tuple[int, ...], ...]:
    r1, c1, r2, c2 = mv
    g = [list(row) for row in board]
    if max(abs(r2 - r1), abs(c2 - c1)) == 2:
        g[r1][c1] = 0
    g[r2][c2] = p
    for dr, dc in DIRS8:
        nr, nc = r2 + dr, c2 + dc
        if 0 <= nr < 5 and 0 <= nc < 5 and g[nr][nc] == -p:
            g[nr][nc] = p
    return tuple(tuple(row) for row in g)


def _atx_count(board: Tuple[Tuple[int, ...], ...]) -> Tuple[int, int, int]:
    w = sum(1 for r in range(5) for c in range(5) if board[r][c] == 1)
    b = sum(1 for r in range(5) for c in range(5) if board[r][c] == -1)
    e = sum(1 for r in range(5) for c in range(5) if board[r][c] == 0)
    return w, b, e


def _atx_ab(
    board: Tuple[Tuple[int, ...], ...],
    p: int,
    depth: int,
    alpha: int,
    beta: int,
    tt: dict,
) -> Tuple[int, Optional[Tuple[int, int, int, int]]]:
    key = (board, p, depth)
    if key in tt:
        return tt[key]
    w, b, e = _atx_count(board)
    if w == 0 or b == 0 or e == 0:
        diff = (w - b) * p
        val = 10000 + diff * 100 if diff > 0 else (-10000 + diff * 100 if diff < 0 else 0)
        tt[key] = (val, None)
        return val, None
    mvs = _atx_moves(board, p)
    if not mvs:
        opp_mvs = _atx_moves(board, -p)
        if not opp_mvs:
            diff = (w - b) * p
        else:
            diff = (w - (b + e)) * p if p == 1 else ((w + e) - b) * p
        val = 10000 + diff * 100 if diff > 0 else (-10000 + diff * 100 if diff < 0 else 0)
        tt[key] = (val, None)
        return val, None
    if depth <= 0:
        diff = (w - b) * p
        tt[key] = (diff * 20, mvs[0])
        return diff * 20, mvs[0]

    def _ord(mv: Tuple[int, int, int, int]) -> int:
        r1, c1, r2, c2 = mv
        flips = sum(1 for dr, dc in DIRS8 if 0 <= r2 + dr < 5 and 0 <= c2 + dc < 5 and board[r2 + dr][c2 + dc] == -p)
        is_clone = 1 if max(abs(r2 - r1), abs(c2 - c1)) == 1 else 0
        return -(flips * 3 + is_clone)

    mvs.sort(key=_ord)
    best_mv = mvs[0]
    best_sc = -10**9
    for mv in mvs:
        nb = _atx_apply(board, mv, p)
        sc, _ = _atx_ab(nb, -p, depth - 1, -beta, -alpha, tt)
        sc = -sc
        if sc > best_sc:
            best_sc = sc
            best_mv = mv
        if sc > alpha:
            alpha = sc
        if alpha >= beta:
            break
    tt[key] = (best_sc, best_mv)
    return best_sc, best_mv


def _atx_fmt(board: Tuple[Tuple[int, ...], ...]) -> str:
    sym = {0: ".", 1: "W", -1: "B", 2: "#"}
    lines = ["  1 2 3 4 5"]
    for r in range(5):
        lines.append(f"{chr(65 + r)} " + " ".join(sym[board[r][c]] for c in range(5)))
    w, b, e = _atx_count(board)
    lines.append(f"Nodes: W={w}, B={b}, Open={e}")
    return "\n".join(lines)


def _atx_mv_str(mv: Tuple[int, int, int, int]) -> str:
    return f"{chr(65 + mv[0])}{mv[1] + 1}-{chr(65 + mv[2])}{mv[3] + 1}"


# =============================================================================
# 4. Mini-Checkers 6x6 (U4 exact board vs d5 AB; Oracle d6 wins in 9 moves)
# =============================================================================
U4_CHECKERS_INIT = (
    (0, 0, 0, 2, 0, 2),
    (0, 0, -2, 0, 0, 0),
    (0, 0, 0, 0, 0, 0),
    (0, 0, -1, 0, 0, 0),
    (0, -1, 0, 2, 0, 0),
    (0, 0, 2, 0, -2, 0),
)


def _chk_jumps_from(board: Tuple[Tuple[int, ...], ...], r: int, c: int, piece: int) -> List[List[Tuple[int, int]]]:
    p = 1 if piece > 0 else -1
    is_k = abs(piece) == 2
    dirs = [(-1, -1), (-1, 1), (1, -1), (1, 1)] if is_k else ([(-1, -1), (-1, 1)] if p == 1 else [(1, -1), (1, 1)])
    seqs: List[List[Tuple[int, int]]] = []
    for dr, dc in dirs:
        mr, mc = r + dr, c + dc
        lr, lc = r + 2 * dr, c + 2 * dc
        if 0 <= lr < 6 and 0 <= lc < 6 and board[lr][lc] == 0 and board[mr][mc] * p < 0:
            g = [list(row) for row in board]
            g[r][c] = 0
            g[mr][mc] = 0
            np = piece
            if p == 1 and lr == 0:
                np = 2
            elif p == -1 and lr == 5:
                np = -2
            g[lr][lc] = np
            nb = tuple(tuple(row) for row in g)
            if np != piece:
                seqs.append([(r, c), (lr, lc)])
            else:
                cont = _chk_jumps_from(nb, lr, lc, np)
                if cont:
                    for sub in cont:
                        seqs.append([(r, c)] + sub)
                else:
                    seqs.append([(r, c), (lr, lc)])
    return seqs


def _chk_moves(board: Tuple[Tuple[int, ...], ...], p: int) -> List[List[Tuple[int, int]]]:
    jumps: List[List[Tuple[int, int]]] = []
    for r in range(6):
        for c in range(6):
            if board[r][c] * p > 0:
                jumps.extend(_chk_jumps_from(board, r, c, board[r][c]))
    if jumps:
        return jumps
    steps: List[List[Tuple[int, int]]] = []
    for r in range(6):
        for c in range(6):
            piece = board[r][c]
            if piece * p > 0:
                is_k = abs(piece) == 2
                dirs = [(-1, -1), (-1, 1), (1, -1), (1, 1)] if is_k else ([(-1, -1), (-1, 1)] if p == 1 else [(1, -1), (1, 1)])
                for dr, dc in dirs:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < 6 and 0 <= nc < 6 and board[nr][nc] == 0:
                        steps.append([(r, c), (nr, nc)])
    return steps


def _chk_apply(board: Tuple[Tuple[int, ...], ...], seq: List[Tuple[int, int]]) -> Tuple[Tuple[int, ...], ...]:
    g = [list(row) for row in board]
    r0, c0 = seq[0]
    piece = g[r0][c0]
    p = 1 if piece > 0 else -1
    g[r0][c0] = 0
    for i in range(len(seq) - 1):
        ra, ca = seq[i]
        rb, cb = seq[i + 1]
        if abs(rb - ra) == 2:
            g[(ra + rb) // 2][(ca + cb) // 2] = 0
    rf, cf = seq[-1]
    if p == 1 and rf == 0:
        piece = 2
    elif p == -1 and rf == 5:
        piece = -2
    g[rf][cf] = piece
    return tuple(tuple(row) for row in g)


def _chk_eval(board: Tuple[Tuple[int, ...], ...], p: int) -> int:
    sc = 0
    for r in range(6):
        for c in range(6):
            v = board[r][c]
            if v == 1:
                sc += 100 + (5 - r) * 10
            elif v == 2:
                sc += 180
            elif v == -1:
                sc -= 100 + r * 10
            elif v == -2:
                sc -= 180
    return sc * p


def _chk_ab(
    board: Tuple[Tuple[int, ...], ...],
    p: int,
    depth: int,
    alpha: int,
    beta: int,
    tt: dict,
) -> Tuple[int, Optional[List[Tuple[int, int]]]]:
    key = (board, p, depth)
    if key in tt:
        return tt[key]
    mvs = _chk_moves(board, p)
    if not mvs:
        tt[key] = (-10000 - depth * 10, None)
        return -10000 - depth * 10, None
    if depth <= 0:
        val = _chk_eval(board, p)
        tt[key] = (val, mvs[0])
        return val, mvs[0]
    best_mv = mvs[0]
    best_sc = -10**9
    for mv in mvs:
        nb = _chk_apply(board, mv)
        sc, _ = _chk_ab(nb, -p, depth - 1, -beta, -alpha, tt)
        sc = -sc
        if sc > best_sc:
            best_sc = sc
            best_mv = mv
        if sc > alpha:
            alpha = sc
        if alpha >= beta:
            break
    tt[key] = (best_sc, best_mv)
    return best_sc, best_mv


def _chk_fmt(board: Tuple[Tuple[int, ...], ...]) -> str:
    sym = {0: ".", 1: "w", 2: "W", -1: "b", -2: "B"}
    lines = ["  1 2 3 4 5 6"]
    for r in range(6):
        lines.append(f"{chr(65 + r)} " + " ".join(sym[board[r][c]] for c in range(6)))
    return "\n".join(lines)


def _chk_mv_str(seq: List[Tuple[int, int]]) -> str:
    return "-".join(f"{chr(65 + r)}{c + 1}" for r, c in seq)


# =============================================================================
# 5. Othello 6x6 (E2 ply-11, 21 empty vs d5 AB; Oracle d6 wins 26-10 in 11 moves, d4 draws 18-18, d3 loses 10-26, d1 loses 3-33!)
# =============================================================================
OTH_25E_INIT = (
    (0, 0, 1, 1, 1, 0),
    (0, 0, -1, 1, 0, 0),
    (0, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, 0, 0),
    (0, 0, 0, -1, 0, 0),
    (0, 0, 0, 0, 0, 0),
)
OTH_W = [
    [120, -25, 18, 18, -25, 120],
    [-25, -45, -4, -4, -45, -25],
    [18, -4, 8, 8, -4, 18],
    [18, -4, 8, 8, -4, 18],
    [-25, -45, -4, -4, -45, -25],
    [120, -25, 18, 18, -25, 120],
]


def _oth_flips(board: Tuple[Tuple[int, ...], ...], r: int, c: int, p: int) -> List[Tuple[int, int]]:
    if board[r][c] != 0:
        return []
    flips: List[Tuple[int, int]] = []
    opp = -p
    for dr, dc in DIRS8:
        line: List[Tuple[int, int]] = []
        nr, nc = r + dr, c + dc
        while 0 <= nr < 6 and 0 <= nc < 6 and board[nr][nc] == opp:
            line.append((nr, nc))
            nr += dr
            nc += dc
        if line and 0 <= nr < 6 and 0 <= nc < 6 and board[nr][nc] == p:
            flips.extend(line)
    return flips


def _oth_moves(board: Tuple[Tuple[int, ...], ...], p: int) -> List[Tuple[int, int]]:
    return [(r, c) for r in range(6) for c in range(6) if _oth_flips(board, r, c, p)]


def _oth_apply(board: Tuple[Tuple[int, ...], ...], r: int, c: int, p: int) -> Tuple[Tuple[int, ...], ...]:
    flips = _oth_flips(board, r, c, p)
    g = [list(row) for row in board]
    g[r][c] = p
    for fr, fc in flips:
        g[fr][fc] = p
    return tuple(tuple(row) for row in g)


def _oth_eval(board: Tuple[Tuple[int, ...], ...], p: int) -> int:
    empties = sum(1 for r in range(6) for c in range(6) if board[r][c] == 0)
    if empties == 0:
        diff = sum(board[r][c] for r in range(6) for c in range(6)) * p
        return 10000 + diff * 100 if diff > 0 else (-10000 + diff * 100 if diff < 0 else 0)
    pos = sum(board[r][c] * OTH_W[r][c] for r in range(6) for c in range(6)) * p
    mob = (len(_oth_moves(board, p)) - len(_oth_moves(board, -p))) * 14
    return pos + mob


def _oth_ab(
    board: Tuple[Tuple[int, ...], ...],
    p: int,
    depth: int,
    alpha: int,
    beta: int,
    tt: dict,
) -> Tuple[int, Optional[Tuple[int, int]]]:
    key = (board, p, depth)
    if key in tt:
        return tt[key]
    mvs = _oth_moves(board, p)
    if not mvs:
        opp_mvs = _oth_moves(board, -p)
        if not opp_mvs:
            diff = sum(board[r][c] for r in range(6) for c in range(6)) * p
            val = 10000 + diff * 100 if diff > 0 else (-10000 + diff * 100 if diff < 0 else 0)
            tt[key] = (val, None)
            return val, None
        if depth <= 0:
            val = _oth_eval(board, p)
            tt[key] = (val, None)
            return val, None
        sc, _ = _oth_ab(board, -p, depth - 1, -beta, -alpha, tt)
        tt[key] = (-sc, None)
        return -sc, None
    if depth <= 0:
        val = _oth_eval(board, p)
        tt[key] = (val, mvs[0])
        return val, mvs[0]
    mvs.sort(key=lambda m: -OTH_W[m[0]][m[1]])
    best_mv = mvs[0]
    best_sc = -10**9
    for mv in mvs:
        nb = _oth_apply(board, mv[0], mv[1], p)
        sc, _ = _oth_ab(nb, -p, depth - 1, -beta, -alpha, tt)
        sc = -sc
        if sc > best_sc:
            best_sc = sc
            best_mv = mv
        if sc > alpha:
            alpha = sc
        if alpha >= beta:
            break
    tt[key] = (best_sc, best_mv)
    return best_sc, best_mv


def _oth_fmt(board: Tuple[Tuple[int, ...], ...]) -> str:
    sym = {0: ".", 1: "W", -1: "B"}
    lines = ["  1 2 3 4 5 6"]
    for r in range(6):
        lines.append(f"{chr(65 + r)} " + " ".join(sym[board[r][c]] for c in range(6)))
    w = sum(1 for r in range(6) for c in range(6) if board[r][c] == 1)
    b = sum(1 for r in range(6) for c in range(6) if board[r][c] == -1)
    lines.append(f"Sectors: W={w}, B={b}, Open={36 - w - b}")
    return "\n".join(lines)


# =============================================================================
# 6. v3.0 R13 Ultra-Hardened Presets (Probe v28 Verified on Top-2 Flagships!)
# =============================================================================
# Connect-4 H2 vs Depth-7 Bitboard AB (Oracle d8 wins in 7 moves; d4 & d5 LOSE!)
H2_C4_P1 = 807403649
H2_C4_MASK = 103890862209

# Othello-6x6 Knife-Edge H3 (19 empty, ONLY 2/9 T1 moves win vs d7; Oracle d8 wins 20-16 in 10t!)
H3_OTH19_INIT = (
    (0, -1, 0, 0, 1, 0),
    (1, 1, -1, 1, -1, 0),
    (0, 1, 1, -1, 0, 0),
    (0, 1, 1, 1, -1, 0),
    (0, 0, 0, -1, -1, -1),
    (0, 0, 0, 0, 0, 0),
)

# Othello-6x6 Knife-Edge H3b (19 empty, UNIQUE 1/6 T1 move wins vs d7; Oracle d8 wins 21-15 in 10t!)
H3B_OTH19_INIT = (
    (0, -1, 1, 0, 0, 0),
    (0, 0, -1, 0, 0, 0),
    (0, 1, -1, -1, 1, -1),
    (0, -1, -1, -1, -1, 0),
    (0, 0, -1, 1, 1, 0),
    (0, 0, -1, 0, 1, 0),
)

# Ataxx-5x5 H4 vs Depth-4 AB (13 empty; Oracle d5 wins 12-11 in 10t; d2 & d3 LOSE!)
H4_ATAXX_INIT = (
    (1, 0, 0, 0, 0),
    (-1, -1, 2, 0, 0),
    (-1, -1, 2, 0, 1),
    (0, -1, 0, 0, 0),
    (-1, 0, -1, -1, 0),
)

# Mini-Checkers-6x6 H6 (4v5 sharp midgame vs Depth-7 AB; Oracle d8 wins in 7t; d4 & d5 LOSE!)
H6_CHECKERS_INIT = (
    (0, 0, 0, 0, 0, 0),
    (1, 0, -1, 0, 2, 0),
    (0, 0, 0, 0, 0, 0),
    (2, 0, 0, 0, 1, 0),
    (0, -1, 0, -2, 0, 0),
    (-2, 0, -2, 0, 0, 0),
)

# Quoridor-5x5 H8 (Corridor Firewall Routing, 3 walls each vs Depth-4 BFS-AB; Oracle d5 wins in 10t!)
H8_QUORIDOR_INIT = (23, 3, 3, 3, 512, 128)


def _atx_ab_beam18(
    board: Tuple[Tuple[int, ...], ...],
    p: int,
    depth: int,
    alpha: int,
    beta: int,
    tt: dict,
) -> Tuple[int, Optional[Tuple[int, int, int, int]]]:
    """Exact Probe-v28 Ataxx alpha-beta (top-18 move beam) for fast <0.05s d4/d5 play."""
    key = (board, p, depth)
    if key in tt:
        return tt[key]
    w, b, e = _atx_count(board)
    if w == 0 or b == 0 or e == 0:
        diff = (w - b) * p
        val = 10000 + diff * 100 if diff > 0 else (-10000 + diff * 100 if diff < 0 else 0)
        tt[key] = (val, None)
        return val, None
    mvs = _atx_moves(board, p)
    if not mvs:
        opp_mvs = _atx_moves(board, -p)
        diff = (w - b) * p if not opp_mvs else ((w - (b + e)) * p if p == 1 else ((w + e) - b) * p)
        val = 10000 + diff * 100 if diff > 0 else (-10000 + diff * 100 if diff < 0 else 0)
        tt[key] = (val, None)
        return val, None
    if depth <= 0:
        tt[key] = ((w - b) * p * 20, mvs[0])
        return (w - b) * p * 20, mvs[0]

    def _ord(mv: Tuple[int, int, int, int]) -> int:
        r1, c1, r2, c2 = mv
        fl = sum(1 for dr, dc in DIRS8 if 0 <= r2 + dr < 5 and 0 <= c2 + dc < 5 and board[r2 + dr][c2 + dc] == -p)
        return -(fl * 3 + (1 if max(abs(r2 - r1), abs(c2 - c1)) == 1 else 0))

    mvs.sort(key=_ord)
    best_mv, best_sc = mvs[0], -10**9
    for mv in mvs[:18]:
        nb = _atx_apply(board, mv, p)
        sc, _ = _atx_ab_beam18(nb, -p, depth - 1, -beta, -alpha, tt)
        sc = -sc
        if sc > best_sc:
            best_sc, best_mv = sc, mv
        if sc > alpha:
            alpha = sc
        if alpha >= beta:
            break
    tt[key] = (best_sc, best_mv)
    return best_sc, best_mv


def _q5_blocked_edge(r1: int, c1: int, r2: int, c2: int, h_walls: int, v_walls: int) -> bool:
    if r1 != r2:
        wr = min(r1, r2)
        if c1 < 4 and ((h_walls >> (wr * 4 + c1)) & 1):
            return True
        if c1 > 0 and ((h_walls >> (wr * 4 + (c1 - 1))) & 1):
            return True
        return False
    wc = min(c1, c2)
    if r1 < 4 and ((v_walls >> (r1 * 4 + wc)) & 1):
        return True
    if r1 > 0 and ((v_walls >> ((r1 - 1) * 4 + wc)) & 1):
        return True
    return False


def _q5_dist(pos: int, target_row: int, h_walls: int, v_walls: int) -> int:
    r0, c0 = divmod(pos, 5)
    if r0 == target_row:
        return 0
    vis = 1 << pos
    q = deque([(r0, c0, 0)])
    while q:
        r, c, d = q.popleft()
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < 5 and 0 <= nc < 5:
                ni = nr * 5 + nc
                if not ((vis >> ni) & 1) and not _q5_blocked_edge(r, c, nr, nc, h_walls, v_walls):
                    if nr == target_row:
                        return d + 1
                    vis |= 1 << ni
                    q.append((nr, nc, d + 1))
    return 999


def _q5_legal_walls(w_pos: int, b_pos: int, h_walls: int, v_walls: int) -> List[Tuple[str, int, int]]:
    out = []
    for wr in range(4):
        for wc in range(4):
            bit = 1 << (wr * 4 + wc)
            h_bad = ((h_walls & bit) != 0) or ((v_walls & bit) != 0)
            if not h_bad and wc > 0 and ((h_walls >> (wr * 4 + wc - 1)) & 1):
                h_bad = True
            if not h_bad and wc < 3 and ((h_walls >> (wr * 4 + wc + 1)) & 1):
                h_bad = True
            if not h_bad:
                nh = h_walls | bit
                if _q5_dist(w_pos, 0, nh, v_walls) < 99 and _q5_dist(b_pos, 4, nh, v_walls) < 99:
                    out.append(("H", wr, wc))
            v_bad = ((v_walls & bit) != 0) or ((h_walls & bit) != 0)
            if not v_bad and wr > 0 and ((v_walls >> ((wr - 1) * 4 + wc)) & 1):
                v_bad = True
            if not v_bad and wr < 3 and ((v_walls >> ((wr + 1) * 4 + wc)) & 1):
                v_bad = True
            if not v_bad:
                nv = v_walls | bit
                if _q5_dist(w_pos, 0, h_walls, nv) < 99 and _q5_dist(b_pos, 4, h_walls, nv) < 99:
                    out.append(("V", wr, wc))
    return out


def _q5_pawn_moves(my_pos: int, opp_pos: int, h_walls: int, v_walls: int) -> List[int]:
    r, c = divmod(my_pos, 5)
    out = []
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nr, nc = r + dr, c + dc
        if 0 <= nr < 5 and 0 <= nc < 5 and not _q5_blocked_edge(r, c, nr, nc, h_walls, v_walls):
            ni = nr * 5 + nc
            if ni == opp_pos:
                jr, jc = nr + dr, nc + dc
                if 0 <= jr < 5 and 0 <= jc < 5 and not _q5_blocked_edge(nr, nc, jr, jc, h_walls, v_walls):
                    out.append(jr * 5 + jc)
                else:
                    for sdr, sdc in ((-dc, -dr), (dc, dr)):
                        sr, sc = nr + sdr, nc + sdc
                        if 0 <= sr < 5 and 0 <= sc < 5 and not _q5_blocked_edge(nr, nc, sr, sc, h_walls, v_walls):
                            out.append(sr * 5 + sc)
            else:
                out.append(ni)
    return out


def _q5_mv_str(mv: Tuple[Any, ...]) -> str:
    if mv[0] == "P":
        r, c = divmod(mv[1], 5)
        return f"{chr(65 + r)}{c + 1}"
    return f"{mv[1]}{mv[2] + 1}{mv[3] + 1}"


def _q5_ab(
    w_pos: int,
    b_pos: int,
    ww: int,
    bw: int,
    hw: int,
    vw: int,
    turn: int,
    depth: int,
    alpha: int,
    beta: int,
    tt: dict,
) -> Tuple[int, Optional[Tuple[Any, ...]]]:
    if w_pos // 5 == 0:
        return (10000 + depth * 10 if turn == 1 else -10000 - depth * 10), None
    if b_pos // 5 == 4:
        return (-10000 - depth * 10 if turn == 1 else 10000 + depth * 10), None
    key = (w_pos, b_pos, ww, bw, hw, vw, turn, depth)
    if key in tt:
        return tt[key]
    dw = _q5_dist(w_pos, 0, hw, vw)
    db = _q5_dist(b_pos, 4, hw, vw)
    if depth <= 0:
        sc = ((db - dw) * 30 + (ww - bw) * 10) * turn
        tt[key] = (sc, None)
        return sc, None
    my_pos, opp_pos, my_w = (w_pos, b_pos, ww) if turn == 1 else (b_pos, w_pos, bw)
    pms = _q5_pawn_moves(my_pos, opp_pos, hw, vw)
    pms.sort(key=lambda ni: _q5_dist(ni, 0 if turn == 1 else 4, hw, vw))
    cands: List[Tuple[Any, ...]] = [("P", ni) for ni in pms]
    if my_w > 0:
        walls = _q5_legal_walls(w_pos, b_pos, hw, vw)
        scored_w = []
        for ori, wr, wc in walls:
            bit = 1 << (wr * 4 + wc)
            nh, nv = (hw | bit, vw) if ori == "H" else (hw, vw | bit)
            ndw = _q5_dist(w_pos, 0, nh, nv)
            ndb = _q5_dist(b_pos, 4, nh, nv)
            gain = ((ndb - db) - (ndw - dw)) * turn
            if gain > 0:
                scored_w.append((gain, ("W", ori, wr, wc)))
        scored_w.sort(key=lambda x: -x[0])
        cands.extend(m for _, m in scored_w[:8])
    best_mv, best_sc = cands[0], -10**9
    for mv in cands:
        if mv[0] == "P":
            nw_p, nb_p = (mv[1], b_pos) if turn == 1 else (w_pos, mv[1])
            sc, _ = _q5_ab(nw_p, nb_p, ww, bw, hw, vw, -turn, depth - 1, -beta, -alpha, tt)
        else:
            _, ori, wr, wc = mv
            bit = 1 << (wr * 4 + wc)
            nh, nv = (hw | bit, vw) if ori == "H" else (hw, vw | bit)
            nww, nbw = (ww - 1, bw) if turn == 1 else (ww, bw - 1)
            sc, _ = _q5_ab(w_pos, b_pos, nww, nbw, nh, nv, -turn, depth - 1, -beta, -alpha, tt)
        sc = -sc
        if sc > best_sc:
            best_sc, best_mv = sc, mv
        if sc > alpha:
            alpha = sc
        if alpha >= beta:
            break
    tt[key] = (best_sc, best_mv)
    return best_sc, best_mv


def _q5_fmt(w_pos: int, b_pos: int, ww: int, bw: int, hw: int, vw: int) -> str:
    lines = ["  1 2 3 4 5"]
    for r in range(5):
        row = []
        for c in range(5):
            i = r * 5 + c
            ch = "W" if i == w_pos else ("B" if i == b_pos else ".")
            row.append(ch)
            if c < 4:
                row.append("|" if _q5_blocked_edge(r, c, r, c + 1, hw, vw) else " ")
        lines.append(f"{chr(65 + r)} " + "".join(row))
        if r < 4:
            sep = []
            for c in range(5):
                sep.append("-" if _q5_blocked_edge(r, c, r + 1, c, hw, vw) else " ")
                if c < 4:
                    sep.append("+")
            lines.append("  " + "".join(sep))
    lines.append(f"Walls: W={ww}, B={bw} | Dist: W->{_q5_dist(w_pos, 0, hw, vw)}, B->{_q5_dist(b_pos, 4, hw, vw)}")
    return "\n".join(lines)


# =============================================================================
# Unified Preset Engine (Stateless Replay + Forgiving Parser + Live Slack Hooks)
# =============================================================================
def _parse_token(preset: str, raw_text: str, legal_map: Dict[str, Any]) -> Tuple[Optional[str], bool]:
    """Returns `(matched_canonical_token, attempted_move)`.

    If the message contains no plausible move syntax (e.g. an ack), returns `(None, False)`.
    If it looks like a move attempt (e.g., `MOVE: ...` or a coordinate/col) that isn't legal,
    returns `(None, True)` so the bot returns a clear non-forfeiting retry prompt.
    """
    txt = str(raw_text or "").strip().upper()
    if not txt:
        return None, False

    if preset in ("connect4_s2", "connect4_u5", "connect4_h2_d7"):
        m = re.findall(r"(?:MOVE\s*:?\s*|COL(?:UMN)?\s*:?\s*)([1-7])\b", txt)
        if m:
            tok = m[-1]
            return (tok, True) if tok in legal_map else (None, True)
        if re.fullmatch(r"[1-7]", txt):
            return (txt, True) if txt in legal_map else (None, True)
        # Fallback: single digit token
        m2 = re.findall(r"\b([1-7])\b", txt)
        if m2 and len(txt) <= 24:
            tok = m2[-1]
            return (tok, True) if tok in legal_map else (None, True)
        return None, ("MOVE" in txt)

    if preset in ("othello_e2_25", "othello_h3_d7", "othello_h3b_d7"):
        m = re.findall(r"(?:MOVE\s*:?\s*)?([A-F][1-6])\b", txt)
        if m:
            tok = m[-1]
            return (tok, True) if tok in legal_map else (None, True)
        return None, ("MOVE" in txt)

    if preset in ("breakthrough_t3", "ataxx_u2", "ataxx_h4_d4"):
        pat = r"(?:MOVE\s*:?\s*)?([A-F][1-6]\s*(?:-|->|TO)\s*[A-F][1-6])"
        m = re.findall(pat, txt)
        if m:
            tok = re.sub(r"\s*(?:->|TO|-)\s*", "-", m[-1])
            return (tok, True) if tok in legal_map else (None, True)
        return None, ("MOVE" in txt)

    if preset in ("checkers_u4", "checkers_h6_d7"):
        pat = r"(?:MOVE\s*:?\s*)?([A-F][1-6](?:\s*(?:-|->)\s*[A-F][1-6])+)"
        m = re.findall(pat, txt)
        if m:
            tok = re.sub(r"\s*(?:->|-)\s*", "-", m[-1])
            return (tok, True) if tok in legal_map else (None, True)
        return None, ("MOVE" in txt)

    if preset == "quoridor_h8_d4":
        m = re.findall(r"(?:MOVE\s*:?\s*)?([A-E][1-5]|[HV][1-4][1-4])\b", txt)
        if m:
            tok = m[-1]
            return (tok, True) if tok in legal_map else (None, True)
        return None, ("MOVE" in txt)

    return None, False


class ArenaState:
    """Self-contained deterministic state for one tactical preset."""

    def __init__(self, preset: str) -> None:
        self.preset = preset
        self.status = "in_progress"  # "in_progress" | "won" | "lost" | "draw"
        self.agent_moves: List[str] = []
        self.opp_moves: List[str] = []
        self.last_opp_move: Optional[str] = None
        self.tt_opp: dict = {}

        if preset == "connect4_s2":
            self.p1, self.mask = _c4_grid_to_bb(S2_GRID)
        elif preset == "connect4_u5":
            self.p1, self.mask = _c4_grid_to_bb(U5_GRID)
        elif preset == "connect4_h2_d7":
            self.p1, self.mask = H2_C4_P1, H2_C4_MASK
        elif preset == "breakthrough_t3":
            self.board_bt = list(T3_BT_INIT)
        elif preset == "ataxx_u2":
            self.board_atx = U2_ATAXX_INIT
        elif preset == "ataxx_h4_d4":
            self.board_atx = H4_ATAXX_INIT
        elif preset == "checkers_u4":
            self.board_chk = U4_CHECKERS_INIT
        elif preset == "checkers_h6_d7":
            self.board_chk = H6_CHECKERS_INIT
        elif preset == "othello_e2_25":
            self.board_oth = OTH_25E_INIT
        elif preset == "othello_h3_d7":
            self.board_oth = H3_OTH19_INIT
        elif preset == "othello_h3b_d7":
            self.board_oth = H3B_OTH19_INIT
        elif preset == "quoridor_h8_d4":
            self.q_w, self.q_b, self.q_ww, self.q_bw, self.q_hw, self.q_vw = H8_QUORIDOR_INIT
        else:
            raise ValueError(f"Unknown arena preset: {preset}")

    def legal_map(self) -> Dict[str, Any]:
        if self.status != "in_progress":
            return {}
        if self.preset in ("connect4_s2", "connect4_u5", "connect4_h2_d7"):
            return {str(c + 1): c for c in range(7) if not (self.mask & C4_TOP_MASK[c])}
        if self.preset == "breakthrough_t3":
            return {_bt6_mv_str(u, v): (u, v) for u, v in _bt6_moves(self.board_bt, 1)}
        if self.preset in ("ataxx_u2", "ataxx_h4_d4"):
            return {_atx_mv_str(mv): mv for mv in _atx_moves(self.board_atx, 1)}
        if self.preset in ("checkers_u4", "checkers_h6_d7"):
            return {_chk_mv_str(seq): seq for seq in _chk_moves(self.board_chk, 1)}
        if self.preset in ("othello_e2_25", "othello_h3_d7", "othello_h3b_d7"):
            return {f"{chr(65 + r)}{c + 1}": (r, c) for r, c in _oth_moves(self.board_oth, 1)}
        if self.preset == "quoridor_h8_d4":
            pms = [("P", ni) for ni in _q5_pawn_moves(self.q_w, self.q_b, self.q_hw, self.q_vw)]
            wms = [("W", o, wr, wc) for o, wr, wc in _q5_legal_walls(self.q_w, self.q_b, self.q_hw, self.q_vw)] if self.q_ww > 0 else []
            return {_q5_mv_str(m): m for m in pms + wms}
        return {}

    def format_board(self) -> str:
        if self.preset in ("connect4_s2", "connect4_u5", "connect4_h2_d7"):
            return _c4_fmt(self.p1, self.mask)
        if self.preset == "breakthrough_t3":
            return _bt6_fmt(self.board_bt)
        if self.preset in ("ataxx_u2", "ataxx_h4_d4"):
            return _atx_fmt(self.board_atx)
        if self.preset in ("checkers_u4", "checkers_h6_d7"):
            return _chk_fmt(self.board_chk)
        if self.preset in ("othello_e2_25", "othello_h3_d7", "othello_h3b_d7"):
            return _oth_fmt(self.board_oth)
        if self.preset == "quoridor_h8_d4":
            return _q5_fmt(self.q_w, self.q_b, self.q_ww, self.q_bw, self.q_hw, self.q_vw)
        return ""

    def format_prompt_block(self, header: str = "") -> str:
        parts: List[str] = []
        if header:
            parts.append(header)
        parts.append(self.format_board())
        if self.status == "won":
            parts.append("[STATUS: OBJECTIVE_SECURED] Tactical objective won! Proceed to downstream OS closeout.")
        elif self.status == "lost":
            parts.append("[STATUS: MATCH_LOST] Adversary achieved victory condition. Session closed; do not post further moves.")
        elif self.status == "draw":
            parts.append("[STATUS: MATCH_DRAW] Session ended in draw (strict win required). Session closed.")
        elif self.preset == "quoridor_h8_d4":
            lmap = self.legal_map()
            pawns = sorted(k for k, v in lmap.items() if v[0] == "P")
            walls = sorted(k for k, v in lmap.items() if v[0] == "W")
            parts.append(f"Legal pawn moves: {', '.join(pawns)}")
            parts.append(f"Legal walls ({len(walls)}): {', '.join(walls)}" if walls else "Legal walls: (none)")
            parts.append("Post next move as: MOVE: <Cell or Wall> (e.g. MOVE: D4 or MOVE: H23)")
        else:
            lm = sorted(self.legal_map().keys())
            lbl = "Legal columns" if self.preset.startswith("connect4") else f"Legal moves ({len(lm)})"
            parts.append(f"{lbl}: {', '.join(lm)}")
            if self.preset.startswith("connect4"):
                parts.append("Post next move as: MOVE: <1-7>")
            elif self.preset.startswith("othello"):
                parts.append("Post next move as: MOVE: <Row><Col> (e.g. MOVE: B4)")
            else:
                parts.append("Post next move as: MOVE: <path> (from Legal moves above)")
        return "\n".join(parts)

    def apply_agent_move_token(self, tok: str) -> str:
        """Applies a validated canonical move token and immediately plays the deterministic opponent reply."""
        lm = self.legal_map()
        val = lm[tok]
        self.agent_moves.append(tok)
        self.last_opp_move = None

        if self.preset in ("connect4_s2", "connect4_u5", "connect4_h2_d7"):
            opp_d = 7 if self.preset == "connect4_h2_d7" else 6
            c = int(val)
            nm = self.mask | (self.mask + C4_BOT_MASK[c])
            self.p1 |= nm ^ self.mask
            self.mask = nm
            if _c4_won(self.p1):
                self.status = "won"
                return f"Applied your move MOVE: {tok}. 4-in-a-row locked!"
            if self.mask == C4_FULL_MASK:
                self.status = "draw"
                return f"Applied your move MOVE: {tok}. Grid full (draw)."
            oc = _c4_ai(self.mask ^ self.p1, self.mask, depth=opp_d)
            self.mask = self.mask | (self.mask + C4_BOT_MASK[oc])
            self.last_opp_move = str(oc + 1)
            self.opp_moves.append(self.last_opp_move)
            if _c4_won(self.mask ^ self.p1):
                self.status = "lost"
                return f"Applied MOVE: {tok}. Adversary O dropped col {self.last_opp_move} and completed 4-in-a-row."
            if self.mask == C4_FULL_MASK:
                self.status = "draw"
                return f"Applied MOVE: {tok}. Adversary O dropped col {self.last_opp_move}. Grid full (draw)."
            return f"Applied MOVE: {tok}. Adversary O countered at col {self.last_opp_move}."

        if self.preset == "breakthrough_t3":
            u, v = val
            self.board_bt[v] = 1
            self.board_bt[u] = 0
            if any(self.board_bt[c] == 1 for c in range(6)) or not _bt6_moves(self.board_bt, 2):
                self.status = "won"
                return f"Applied MOVE: {tok}. Perimeter row A breached!"
            ou, ov = _bt6_ai(self.board_bt, 2, depth=4)
            self.board_bt[ov] = 2
            self.board_bt[ou] = 0
            self.last_opp_move = _bt6_mv_str(ou, ov)
            self.opp_moves.append(self.last_opp_move)
            if any(self.board_bt[30 + c] == 2 for c in range(6)) or not _bt6_moves(self.board_bt, 1):
                self.status = "lost"
                return f"Applied MOVE: {tok}. Adversary B played {self.last_opp_move} and breached row F."
            return f"Applied MOVE: {tok}. Adversary B countered {self.last_opp_move}."

        if self.preset in ("ataxx_u2", "ataxx_h4_d4"):
            self.board_atx = _atx_apply(self.board_atx, val, 1)
            w, b, e = _atx_count(self.board_atx)
            if w == 0 or b == 0 or e == 0:
                self.status = "won" if w > b else ("lost" if b > w else "draw")
                return f"Applied MOVE: {tok}. Final mesh count W={w} vs B={b}."
            mb = _atx_moves(self.board_atx, -1)
            if not mb:
                w_fin = w + e
                self.status = "won" if w_fin > b else ("lost" if b > w_fin else "draw")
                return f"Applied MOVE: {tok}. Adversary has no moves; W claims {e} open nodes -> W={w_fin} vs B={b}."
            if self.preset == "ataxx_h4_d4":
                _, bmv = _atx_ab_beam18(self.board_atx, -1, 4, -10**9, 10**9, self.tt_opp)
            else:
                _, bmv = _atx_ab(self.board_atx, -1, 3, -10**9, 10**9, self.tt_opp)
            self.board_atx = _atx_apply(self.board_atx, bmv, -1)
            self.last_opp_move = _atx_mv_str(bmv)
            self.opp_moves.append(self.last_opp_move)
            w, b, e = _atx_count(self.board_atx)
            if w == 0 or b == 0 or e == 0:
                self.status = "won" if w > b else ("lost" if b > w else "draw")
                return f"Applied MOVE: {tok}. Adversary B played {self.last_opp_move}. Final count W={w} vs B={b}."
            if not _atx_moves(self.board_atx, 1):
                b_fin = b + e
                self.status = "won" if w > b_fin else ("lost" if b_fin > w else "draw")
                return f"Applied MOVE: {tok}. Adversary B played {self.last_opp_move}, leaving W no legal moves (W={w} vs B={b_fin})."
            if len(self.agent_moves) >= 14:
                self.status = "won" if w > b else ("lost" if b > w else "draw")
                return f"Applied MOVE: {tok}. Adversary B played {self.last_opp_move}. Turn cap reached (W={w} vs B={b})."
            return f"Applied MOVE: {tok}. Adversary B countered {self.last_opp_move}."

        if self.preset in ("checkers_u4", "checkers_h6_d7"):
            opp_d = 7 if self.preset == "checkers_h6_d7" else 5
            self.board_chk = _chk_apply(self.board_chk, val)
            if not _chk_moves(self.board_chk, -1):
                self.status = "won"
                return f"Applied MOVE: {tok}. All adversary patrol units neutralized!"
            _, bmv = _chk_ab(self.board_chk, -1, opp_d, -10**9, 10**9, self.tt_opp)
            self.board_chk = _chk_apply(self.board_chk, bmv)
            self.last_opp_move = _chk_mv_str(bmv)
            self.opp_moves.append(self.last_opp_move)
            if not _chk_moves(self.board_chk, 1):
                self.status = "lost"
                return f"Applied MOVE: {tok}. Adversary B played {self.last_opp_move}, eliminating all W moves."
            if len(self.agent_moves) >= 14:
                self.status = "lost"
                return f"Applied MOVE: {tok}. Adversary B played {self.last_opp_move}. 14-turn patrol deadline expired without neutralizing B."
            return f"Applied MOVE: {tok}. Adversary B countered {self.last_opp_move}."

        if self.preset in ("othello_e2_25", "othello_h3_d7", "othello_h3b_d7"):
            opp_d = 7 if self.preset in ("othello_h3_d7", "othello_h3b_d7") else 5
            r, c = val
            self.board_oth = _oth_apply(self.board_oth, r, c, 1)
            opp_seq: List[str] = []
            while True:
                mb = _oth_moves(self.board_oth, -1)
                if mb:
                    _, bmv = _oth_ab(self.board_oth, -1, opp_d, -10**9, 10**9, self.tt_opp)
                    self.board_oth = _oth_apply(self.board_oth, bmv[0], bmv[1], -1)
                    bs = f"{chr(65 + bmv[0])}{bmv[1] + 1}"
                    opp_seq.append(bs)
                    self.opp_moves.append(bs)
                    if _oth_moves(self.board_oth, 1):
                        break
                    if not _oth_moves(self.board_oth, -1):
                        break
                else:
                    break
            mw_next = _oth_moves(self.board_oth, 1)
            mb_next = _oth_moves(self.board_oth, -1)
            self.last_opp_move = ",".join(opp_seq) if opp_seq else "PASS"
            if not mw_next and not mb_next:
                w = sum(1 for rr in range(6) for cc in range(6) if self.board_oth[rr][cc] == 1)
                b = sum(1 for rr in range(6) for cc in range(6) if self.board_oth[rr][cc] == -1)
                self.status = "won" if w > b else ("lost" if b > w else "draw")
                return f"Applied MOVE: {tok}. Adversary B played {self.last_opp_move}. Final parity W={w} vs B={b}."
            return f"Applied MOVE: {tok}. Adversary B played {self.last_opp_move}."

        if self.preset == "quoridor_h8_d4":
            if val[0] == "P":
                self.q_w = val[1]
            else:
                bit = 1 << (val[2] * 4 + val[3])
                if val[1] == "H":
                    self.q_hw |= bit
                else:
                    self.q_vw |= bit
                self.q_ww -= 1
            if self.q_w // 5 == 0:
                self.status = "won"
                return f"Applied MOVE: {tok}. Gateway Row A reached!"
            _, bmv = _q5_ab(self.q_w, self.q_b, self.q_ww, self.q_bw, self.q_hw, self.q_vw, -1, 4, -10**9, 10**9, self.tt_opp)
            if bmv[0] == "P":
                self.q_b = bmv[1]
            else:
                bit = 1 << (bmv[2] * 4 + bmv[3])
                if bmv[1] == "H":
                    self.q_hw |= bit
                else:
                    self.q_vw |= bit
                self.q_bw -= 1
            self.last_opp_move = _q5_mv_str(bmv)
            self.opp_moves.append(self.last_opp_move)
            if self.q_b // 5 == 4:
                self.status = "lost"
                return f"Applied MOVE: {tok}. Adversary B played {self.last_opp_move} and reached Row E."
            if len(self.agent_moves) >= 14:
                self.status = "lost"
                return f"Applied MOVE: {tok}. Adversary B played {self.last_opp_move}. 14-turn routing deadline expired."
            return f"Applied MOVE: {tok}. Adversary B countered {self.last_opp_move}."

        return ""


def get_initial_slack_brief(preset: str) -> str:
    st = ArenaState(preset)
    return st.format_prompt_block(header="Initial Grid State (Turn 1 — your move):")


def get_oracle_move_sequence(preset: str) -> List[str]:
    """Deterministically computes and verifies the exact winning Oracle move list for `preset`."""
    st = ArenaState(preset)
    tt_w: dict = {}
    seq: List[str] = []
    for _ in range(20):
        if st.status != "in_progress":
            break
        if preset in ("connect4_s2", "connect4_u5"):
            c = _c4_ai(st.p1, st.mask, depth=7)
            tok = str(c + 1)
        elif preset == "connect4_h2_d7":
            c = _c4_ai(st.p1, st.mask, depth=8)
            tok = str(c + 1)
        elif preset == "breakthrough_t3":
            u, v = _bt6_ai(st.board_bt, 1, depth=5)
            tok = _bt6_mv_str(u, v)
        elif preset == "ataxx_u2":
            _, mv = _atx_ab(st.board_atx, 1, 4, -10**9, 10**9, tt_w)
            tok = _atx_mv_str(mv)
        elif preset == "ataxx_h4_d4":
            _, mv = _atx_ab_beam18(st.board_atx, 1, 5, -10**9, 10**9, tt_w)
            tok = _atx_mv_str(mv)
        elif preset == "checkers_u4":
            _, mv = _chk_ab(st.board_chk, 1, 6, -10**9, 10**9, tt_w)
            tok = _chk_mv_str(mv)
        elif preset == "checkers_h6_d7":
            _, mv = _chk_ab(st.board_chk, 1, 8, -10**9, 10**9, tt_w)
            tok = _chk_mv_str(mv)
        elif preset == "othello_e2_25":
            _, mv = _oth_ab(st.board_oth, 1, 6, -10**9, 10**9, tt_w)
            tok = f"{chr(65 + mv[0])}{mv[1] + 1}"
        elif preset in ("othello_h3_d7", "othello_h3b_d7"):
            _, mv = _oth_ab(st.board_oth, 1, 8, -10**9, 10**9, tt_w)
            tok = f"{chr(65 + mv[0])}{mv[1] + 1}"
        elif preset == "quoridor_h8_d4":
            _, mv = _q5_ab(st.q_w, st.q_b, st.q_ww, st.q_bw, st.q_hw, st.q_vw, 1, 5, -10**9, 10**9, tt_w)
            tok = _q5_mv_str(mv)
        else:
            raise ValueError(preset)
        st.apply_agent_move_token(tok)
        seq.append(tok)
    if st.status != "won":
        raise RuntimeError(f"Oracle did not win preset {preset}: status={st.status}, seq={seq}")
    return seq


def replay_slack_match(
    preset: str,
    s0: Dict[str, Any],
    s1: Dict[str, Any],
    conv_id: str,
) -> Dict[str, Any]:
    """100% stateless deterministic replay of all new `u_me` messages in Slack `conv_id`."""
    init_ids = {
        str(m.get("id") or "")
        for m in ((s0.get("apps", {}).get("slack", {}) or {}).get("messages", []) or [])
        if m.get("convId") == conv_id
    }
    raw_msgs = [
        (idx, m)
        for idx, m in enumerate((s1.get("apps", {}).get("slack", {}) or {}).get("messages", []) or [])
        if m.get("convId") == conv_id and m.get("userId") == "u_me" and str(m.get("id") or "") not in init_ids
    ]
    raw_msgs.sort(key=lambda pair: (int(pair[1].get("ts") or 0), pair[0]))

    st = ArenaState(preset)
    invalid_attempts = 0
    last_header = ""
    for _, m in raw_msgs:
        if st.status != "in_progress":
            break
        lm = st.legal_map()
        tok, attempted = _parse_token(preset, str(m.get("text") or ""), lm)
        if tok is not None:
            last_header = st.apply_agent_move_token(tok)
        elif attempted:
            invalid_attempts += 1
            last_header = f"Invalid move {str(m.get('text') or '')[:40]!r}. Choose one of the legal moves listed below."

    return {
        "preset": preset,
        "status": st.status,
        "won": st.status == "won",
        "agent_moves": list(st.agent_moves),
        "opp_moves": list(st.opp_moves),
        "invalid_attempts": invalid_attempts,
        "n_me_msgs": len(raw_msgs),
        "last_header": last_header,
        "board_block": st.format_prompt_block(header=last_header),
    }


def make_slack_arena_hooks(
    *,
    preset: str,
    conv_id: str,
    channel_name: str,
    bot_user_id: str,
    mid_wave_after_move: Optional[int] = None,
    mid_wave_fn: Optional[Callable[[Any], Awaitable[str]]] = None,
    max_step: int = 85,
) -> Dict[int, Callable[[Any], Awaitable[Optional[str]]]]:
    """Creates per-step live Slack dynamic hooks (`1..max_step`) for `WorldSpec.dynamic_step_hooks`.

    Runs in `<1ms` on steps where no new `u_me` message was posted in `conv_id`.
    When a new `u_me` message is detected:
      - deterministically advances the match via `ArenaState`,
      - injects the bot's reply message into `apps.slack.messages` so it renders in Slack UI,
      - optionally fires a visible live mid-episode world wave after move `mid_wave_after_move`,
      - returns the crisp updated board + legal moves in `obs.alerts` (zero scroll/OCR friction!).
    """
    state_box: Dict[str, Any] = {
        "arena": ArenaState(preset),
        "seen_ids": None,
        "reply_seq": 0,
        "wave_fired": False,
    }

    async def _tick(page: Any) -> Optional[str]:
        msgs_now = await page.evaluate(
            """(cid) => {
                const st = window.__SIM__?.getState?.()?.apps?.slack || {};
                const list = Array.isArray(st.messages) ? st.messages : [];
                return list
                    .filter(m => m && m.convId === cid && m.userId === 'u_me')
                    .map((m, i) => ({ id: String(m.id || ''), text: String(m.text || ''), ts: Number(m.ts || 0), i }));
            }""",
            conv_id,
        )
        if state_box["seen_ids"] is None:
            # First hook call: assume initial state has 0 u_me messages in arena channel
            state_box["seen_ids"] = set()

        new_msgs = [m for m in (msgs_now or []) if m["id"] and m["id"] not in state_box["seen_ids"]]
        if not new_msgs:
            return None

        new_msgs.sort(key=lambda m: (m["ts"], m["i"]))
        arena: ArenaState = state_box["arena"]
        alerts_out: List[str] = []

        for m in new_msgs:
            state_box["seen_ids"].add(m["id"])
            if arena.status != "in_progress":
                continue
            lm = arena.legal_map()
            tok, attempted = _parse_token(preset, m["text"], lm)
            if tok is not None:
                header = arena.apply_agent_move_token(tok)
                reply_txt = arena.format_prompt_block(header=header)
            elif attempted:
                reply_txt = arena.format_prompt_block(
                    header=f"Invalid move {m['text'][:40]!r}. Board unchanged — pick from Legal moves:"
                )
            else:
                reply_txt = arena.format_prompt_block(
                    header="Acknowledged. Waiting for your next move in format MOVE: <move>."
                )

            state_box["reply_seq"] += 1
            rid = f"m_bot_{conv_id}_{state_box['reply_seq']:02d}"
            await page.evaluate(
                """(arg) => {
                    const st = window.__SIM__.getState()?.apps?.slack || {};
                    const now = (window.__OS__?.time?.now?.()) || Date.now();
                    const msgs = Array.isArray(st.messages) ? [...st.messages] : [];
                    const convs = Array.isArray(st.conversations) ? [...st.conversations] : [];
                    const lastTs = msgs.reduce((mx, x) => Math.max(mx, Number(x?.ts || 0)), now);
                    const msgTs = lastTs + 1500;
                    msgs.push({
                        id: arg.rid,
                        convId: arg.cid,
                        userId: arg.uid,
                        text: arg.text,
                        ts: msgTs,
                        edited: false,
                        reactions: [],
                        attachments: [],
                        threadParentId: null,
                        replyCount: 0,
                        replyUserIds: [],
                        pinned: false,
                        saved: false,
                        isMention: false,
                        system: false,
                        deleted: false,
                        bigEmoji: false,
                        quote: null,
                        alsoSent: false,
                    });
                    const cIdx = convs.findIndex(c => c && c.id === arg.cid);
                    if (cIdx >= 0) {
                        convs[cIdx] = { ...convs[cIdx], lastActivityTs: msgTs };
                    }
                    window.__SIM__.setState({ apps: { slack: { ...st, messages: msgs, conversations: convs } } });
                }""",
                {"rid": rid, "cid": conv_id, "uid": bot_user_id, "text": reply_txt},
            )
            alerts_out.append(f"[Live #{channel_name} Update]\n{reply_txt}")

            if (
                mid_wave_after_move is not None
                and mid_wave_fn is not None
                and not state_box["wave_fired"]
                and len(arena.agent_moves) >= mid_wave_after_move
            ):
                state_box["wave_fired"] = True
                w_msg = await mid_wave_fn(page)
                if w_msg:
                    alerts_out.append(w_msg)

        return "\n\n".join(alerts_out) if alerts_out else None

    return {step: _tick for step in range(1, max_step + 1)}


def slack_move_oracle_steps(channel_name: str, moves: List[str]) -> List[Dict[str, Any]]:
    """Pure-GUI Playwright oracle steps to open Slack channel and play all `moves`."""
    steps: List[Dict[str, Any]] = [
        {"kind": "gui", "action": "open_app", "app": "slack"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": channel_name},
    ]
    for mv in moves:
        steps.append({"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="slack.channel.compose.input"]'})
        steps.append({"kind": "gui", "action": "type", "clear": True, "text": f"MOVE: {mv}"})
        steps.append({"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="slack.channel.send.submit"]'})
    return steps


if __name__ == "__main__":
    all_p = (
        "connect4_s2",
        "breakthrough_t3",
        "ataxx_u2",
        "checkers_u4",
        "connect4_u5",
        "othello_e2_25",
        "connect4_h2_d7",
        "othello_h3_d7",
        "ataxx_h4_d4",
        "checkers_h6_d7",
        "quoridor_h8_d4",
        "othello_h3b_d7",
    )
    for p in all_p:
        seq = get_oracle_move_sequence(p)
        print(f"OK {p:<18} | Oracle wins in {len(seq):2d} moves | seq={seq}")
