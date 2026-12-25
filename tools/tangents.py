"""The tangents of a surface with a normal map, as MikkTSpace makes them (Morten Mikkelsen, mikktspace.c, with its default angle of 180 degrees).

The names of the steps are those of mikktspace.c. Two things differ from it. It adds numbers of 32 bits and this file adds numbers of 64 bits, so the
last digits differ. And with its default angle it still keeps two triangles of one group apart if their tangents point in exactly opposite directions. This file does not.
"""
from collections import defaultdict

import numpy as np

SMALLEST = np.finfo("<f4").tiny


def unit(v):
    length = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.where(length > SMALLEST, length, 1)


def along(v, n):
    """The part of v in the plane of the normal n, with the length 1."""
    return unit(v - (v * n).sum(-1, keepdims=True) * n)


def neighbours(triangles):
    """The pairs of corners that lie at one point in two triangles with a common edge. A corner has its triangle times 3, plus its place there."""
    first = np.arange(triangles.size)
    after = first - first % 3 + (first + 1) % 3
    start, end = triangles.reshape(-1)[first], triangles.reshape(-1)[after]
    edge, forward = np.minimum(start, end) * (triangles.max(initial=0) + 1) + np.maximum(start, end), start < end
    # Of several triangles at one edge the first that runs forward meets the first that runs backward, and so on.
    order = np.lexsort((first, forward, edge))
    fresh = np.r_[True, (np.diff(edge[order]) != 0) | (np.diff(forward[order].astype("i1")) != 0)]
    starts = np.flatnonzero(fresh)
    turn = np.empty(len(first), "<i8")
    turn[order] = np.arange(len(first)) - np.repeat(starts, np.diff(np.r_[starts, len(first)]))
    order = np.lexsort((forward, turn, edge))
    one, other = order[:-1], order[1:]
    meets = (edge[one] == edge[other]) & (turn[one] == turn[other])
    one, other = one[meets], other[meets]
    return np.r_[one, after[one]], np.r_[after[other], other]


def join_flat(label, links, is_flat, keeps):
    """Gives the triangles without an area on the texture to the first group that reaches them, in the order of `Build4RuleGroups`.
    Such a triangle takes the orientation of that group, and it can join two groups. Python walks over these triangles alone."""
    near, doors = defaultdict(list), defaultdict(list)
    for a, b in zip(*(side.tolist() for side in links)):
        near[a].append(b)
        near[b].append(a)
    for corner in near:
        if not is_flat[corner // 3]:
            doors[int(label[corner])].append(corner)
    owner, turned, taken, joined = {}, {}, set(), {}
    for group in sorted(doors):
        if group in taken:
            continue
        taken.add(group)
        way, reached = bool(keeps[group // 3]), list(doors[group])
        while reached:
            for corner in near[reached.pop()]:
                if is_flat[corner // 3]:
                    if corner not in owner and turned.setdefault(corner // 3, way) == way:
                        owner[corner] = group
                        reached.append(corner)
                elif (other := int(label[corner])) not in taken and bool(keeps[corner // 3]) == way:
                    taken.add(other)
                    joined[other] = group
                    reached.extend(doors[other])
    return owner, joined


def generate(places, normals, coordinates, corners):
    """The tangent of each corner, and 1 or -1 for its bitangent, which is `cross(normal, tangent) * sign`. The first three arrays have a row for each point.
    `coordinates` are those of glTF, where v grows downwards. MikkTSpace lets the bitangent grow with v, and in a normal map of glTF green points up, so the sign is the opposite one."""
    _, same = np.unique(np.column_stack([places, normals, coordinates]) + 0.0, axis=0, return_inverse=True)
    all_triangles = same.reshape(-1)[corners].reshape(-1, 3).astype("<i8")
    p = places[corners].reshape(-1, 3, 3).astype(float)
    is_line = (p[:, 0] == p[:, 1]).all(1) | (p[:, 0] == p[:, 2]).all(1) | (p[:, 1] == p[:, 2]).all(1)
    good = np.flatnonzero(~is_line)
    tangent, sign = np.tile([1.0, 0.0, 0.0], (len(corners), 1)), np.full(len(corners), 1.0)
    if len(good) == 0:
        return tangent, sign
    triangles, p = all_triangles[good], p[good]
    t = coordinates[corners].reshape(-1, 3, 2).astype(float)[good]
    n = normals[corners].reshape(-1, 3, 3).astype(float)[good]
    # InitTriInfo
    d1, d2, t1, t2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    area = t1[:, 0] * t2[:, 1] - t1[:, 1] * t2[:, 0]
    across, down = t2[:, 1:] * d1 - t1[:, 1:] * d2, t1[:, :1] * d2 - t2[:, :1] * d1
    size = np.maximum(np.abs(area), SMALLEST)
    keeps, is_flat = area > 0, (np.abs(area) <= SMALLEST) | (np.linalg.norm(across, axis=1) / size <= SMALLEST) | (np.linalg.norm(down, axis=1) / size <= SMALLEST)
    across = unit(across) * np.where(keeps, 1, -1)[:, None]
    # Build4RuleGroups: the corners round one point that hang together by edges and have the same orientation. The number of a group is that of its first corner.
    one, other = neighbours(triangles)
    touches_flat = is_flat[one // 3] | is_flat[other // 3]
    a, b = (side[~touches_flat & (keeps[one // 3] == keeps[other // 3])] for side in (one, other))
    label = np.arange(triangles.size)
    while True:
        lowest = np.minimum(label[a], label[b])
        if (label[a] == lowest).all() and (label[b] == lowest).all():
            break
        for side in (a, b):
            np.minimum.at(label, label[side], lowest)
            np.minimum.at(label, side, lowest)
        label = label[label]
    owner, joined = join_flat(label, (one[touches_flat], other[touches_flat]), is_flat, keeps)
    if joined:
        new = np.arange(triangles.size)
        new[list(joined)] = list(joined.values())
        label = new[label]
    label[np.repeat(is_flat, 3)] = -1
    if owner:
        label[list(owner)] = list(owner.values())
    # EvalTspace: each triangle counts with its angle at the point.
    counts = np.flatnonzero(np.repeat(~is_flat, 3))
    face, corner = counts // 3, counts % 3
    normal, here = n[face, corner], p[face, corner]
    before, after = along(p[face, (corner + 2) % 3] - here, normal), along(p[face, (corner + 1) % 3] - here, normal)
    share = along(across[face], normal) * np.arccos(np.clip((before * after).sum(1), -1, 1))[:, None]
    total = np.column_stack([np.bincount(label[counts], share[:, k], triangles.size) for k in range(3)])
    found, has_group = np.tile([1.0, 0.0, 0.0], (triangles.size, 1)), label >= 0
    found[has_group] = unit(total)[label[has_group]]
    way = np.where(has_group & keeps[np.maximum(label, 0) // 3], -1.0, 1.0)
    into = (good[:, None] * 3 + np.arange(3)).reshape(-1)
    tangent[into], sign[into] = found, way
    # DegenEpilogue: a triangle without an area takes the tangents of the first good triangles at its points.
    points, first = np.unique(triangles.reshape(-1), return_index=True)
    rest = np.flatnonzero(np.repeat(is_line, 3))
    wanted = all_triangles.reshape(-1)[rest]
    at = np.minimum(np.searchsorted(points, wanted), len(points) - 1)
    has_twin = points[at] == wanted
    tangent[rest[has_twin]], sign[rest[has_twin]] = found[first[at[has_twin]]], way[first[at[has_twin]]]
    return tangent, sign
