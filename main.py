"""Exact minimum set cover, least CPU.

For each instance (universe U <= 40, M <= 64 subsets) print the size of a
smallest cover, or -1 if some element is in no subset.

Method
------
1. Dedupe subsets and drop dominated ones (a subset of another subset can
   never help: swapping it for the larger one never hurts).
2. Renumber elements so the hardest element (the one whose covering sets
   are smallest in total) has the highest bit index; the branching element
   of a residual is then just its highest set bit.
3. Upper bound: greedy cover.  Lower bounds: the fewest largest subsets
   whose sizes sum to U, and a maximal packing (elements no two of which
   share a subset each need their own subset).
4. Decision search for k = lower bound, lower bound + 1, ... below the
   greedy bound: branch on the hardest uncovered element over the subsets
   covering it, prune when the residual has more elements than the k
   largest subset sizes can cover, prune with a packing bound near the
   root, and memoize residuals already shown uncoverable within a given
   number of subsets.  The first feasible k is the optimum; if none is,
   the greedy bound is.

The decision search is unrolled by depth: a small template below is
expanded into k nested loops (one per subset chosen) and compiled once
per k, which removes per-node function-call overhead in Python.  The
template is fixed text in this file; only the depth varies.
"""

import os

_BIT = [1 << i for i in range(40)]
_search_cache = {}


def _packing_lb(uncovered, conflict, limit):
    """Greedy maximal packing size of the residual, early-stopped."""
    blocked = 0
    count = 0
    while uncovered:
        e = uncovered.bit_length() - 1
        bit = 1 << e
        uncovered ^= bit
        if not blocked & bit:
            count += 1
            if count > limit:
                return count
            blocked |= conflict[e]
    return count


def _make_search(k):
    """Compile the depth-k unrolled decision search (see module docstring)."""
    lines = ["def search(full, elem_sets, lb_pc, memo, conflict, packing_lb):"]
    indent = "    "
    lines.append(indent + "u0 = full")
    for d in range(k):
        rem = k - d
        lines.append(indent + "for m%d in elem_sets[u%d.bit_length() - 1]:" % (d, d))
        indent += "    "
        lines.append(indent + "u%d = u%d & ~m%d" % (d + 1, d, d))
        lines.append(indent + "if u%d == 0: return True" % (d + 1))
        if d < k - 1:
            lines.append(
                indent + "if lb_pc[u%d.bit_count()] > %d: continue" % (d + 1, rem - 1)
            )
            if d < 1:
                lines.append(
                    indent
                    + "if packing_lb(u%d, conflict, %d) > %d: continue"
                    % (d + 1, rem - 1, rem - 1)
                )
            lines.append(
                indent + "if memo.get(u%d, -1) >= %d: continue" % (d + 1, rem - 1)
            )
            lines.append(indent + "memo[u%d] = %d" % (d + 1, rem - 1))
    lines.append("    return False")
    namespace = {}
    exec("\n".join(lines), namespace)
    return namespace["search"]


def _search(k, full, elem_sets, lb_pc, memo, conflict):
    fn = _search_cache.get(k)
    if fn is None:
        fn = _search_cache[k] = _make_search(k)
    return fn(full, elem_sets, lb_pc, memo, conflict, _packing_lb)


def solve_one(U, lists):
    """lists: the M subsets as lists of element indices.  Returns the
    minimum cover size, or -1 when the universe cannot be covered."""
    by_mask = {}
    union = 0
    for lst in lists:
        if not lst:
            continue
        mask = sum(map(_BIT.__getitem__, lst))
        union |= mask
        by_mask[mask] = lst
    full = (1 << U) - 1
    if union != full:
        return -1
    if full in by_mask:
        return 1

    # Drop dominated subsets: only a strictly larger kept subset can
    # dominate, and subsets are visited largest first.
    kept = []
    kept_sizes = []
    for mask in sorted(by_mask, key=int.bit_count, reverse=True):
        size = mask.bit_count()
        dominated = False
        for kept_size, kept_mask in zip(kept_sizes, kept):
            if kept_size <= size:
                break
            if mask & ~kept_mask == 0:
                dominated = True
                break
        if not dominated:
            kept.append(mask)
            kept_sizes.append(size)

    # Element hardness: total size of the subsets covering it.  Hardest
    # (smallest total) gets the highest bit index.
    degree = [0] * U
    total_size = [0] * U
    for mask, size in zip(kept, kept_sizes):
        for e in by_mask[mask]:
            degree[e] += 1
            total_size[e] += size
    order = sorted(range(U), key=lambda e: (total_size[e], -degree[e]), reverse=True)
    new_index = [0] * U
    new_bit = [0] * U
    for i, e in enumerate(order):
        new_index[e] = i
        new_bit[e] = 1 << i

    # Order subsets by size, then by how hard the elements they cover are;
    # this is the branching order within each element's option list.
    score = [1.0 / s if s else 0.0 for s in total_size]
    pairs = sorted(
        zip(kept, kept_sizes),
        key=lambda p: (p[1], sum(map(score.__getitem__, by_mask[p[0]]))),
        reverse=True,
    )
    masks = []
    elem_sets = [[] for _ in range(U)]
    conflict = [0] * U
    for mask, _size in pairs:
        lst = by_mask[mask]
        new_mask = sum(map(new_bit.__getitem__, lst))
        masks.append(new_mask)
        for e in lst:
            ne = new_index[e]
            elem_sets[ne].append(new_mask)
            conflict[ne] |= new_mask

    # Greedy upper bound.
    uncovered = full
    upper = 0
    while uncovered:
        best = max(masks, key=lambda m: (m & uncovered).bit_count())
        uncovered &= ~best
        upper += 1

    # lb_pc[pc]: fewest subsets whose sizes can sum to pc elements.
    pref = [0]
    running = 0
    for size in sorted(kept_sizes, reverse=True):
        running += size
        pref.append(running)
    lb_pc = [0] * (U + 1)
    r = 0
    for pc in range(U + 1):
        while pref[r] < pc:
            r += 1
        lb_pc[pc] = r
    lower = lb_pc[U]
    packing = _packing_lb(full, conflict, U)
    if packing > lower:
        lower = packing
    if lower >= upper:
        return upper

    memo = {}
    for k in range(lower, upper):
        if _search(k, full, elem_sets, lb_pc, memo, conflict):
            return k
    return upper


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = None
    for entry in os.listdir(in_dir):
        if entry.endswith(".in"):
            name = entry
            break
    with open(os.path.join(in_dir, name), "rb") as f:
        nums = list(map(int, f.read().split()))
    pos = 1
    answers = []
    for _ in range(nums[0]):
        U = nums[pos]
        M = nums[pos + 1]
        pos += 2
        lists = []
        for _ in range(M):
            k = nums[pos]
            pos += 1
            lists.append(nums[pos:pos + k])
            pos += k
        answers.append(str(solve_one(U, lists)))
    with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as f:
        f.write("\n".join(answers))
        f.write("\n")


if __name__ == "__main__":
    main()
