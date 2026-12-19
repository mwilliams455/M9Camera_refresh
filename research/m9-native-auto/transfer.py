"""Diagnostic M9 gain transfers. Inputs are positive green-normalised white vectors.
P maps linear camera RGB into virtual M9 sensor RGB before gains.
All output operations are green-normalised. No lamp, history fitting or camera ID here.
"""
import numpy as np
from native_cal import unit

ONE = np.ones(3)


def pull(matrix, white):
    return unit(np.linalg.solve(matrix, white))


def balanced(matrix, n):
    # Divide each response row by its prediction for the observed starting white.
    response = matrix @ n
    if np.min(response) <= 0 or not np.isfinite(response).all():
        raise ValueError("Nonpositive or invalid projected neutral")
    return matrix * n[None, :] / response[:, None]


def instructions(n, p, q, t0, t1, check=True):
    """Each path returns (white used to divide RAW, gain applied after colour conversion).
    t0 and t1 are the original and revised final virtual whites after the same Auto code.
    The caller chooses a common or per-input lookup independently.
    """
    n, t0, t1 = map(unit, (n, t0, t1))
    w0, w1 = unit(p @ n), unit(q @ n)
    f0, f1, cross = pull(p, t0), pull(q, t1), pull(q, t0)
    d0, d1 = w0 / t0, w1 / t1
    # Move only the endpoint using the same return map on both sides of the ratio.
    relative = f0 * (f1 / cross)
    if check:
        # Re-expressing the same inverse around n must reproduce the direct mapping.
        for matrix, w, t, f in ((p,w0,t0,f0), (q,w1,t1,f1)):
            b = balanced(matrix,n)
            assert np.max(abs(b @ ONE - ONE)) < 1e-11
            assert np.max(abs(pull(matrix,w) - n)) < 1e-11
            assert np.max(abs(unit(matrix @ f) - t)) < 1e-11
            assert np.max(abs(n * pull(b,t/w) - f)) < 1e-11
        # Anchoring on f0 at t0 also has an exact expression with a rescaled inverse.
        assert np.max(abs(pull(q * (cross/f0)[None,:],t1) - relative)) < 1e-11
    return {
        'recorded': (n, ONE),
        'original': (f0, ONE),
        'direct': (f1, ONE),
        'originalVirtual': (n, d0),
        'fullVirtual': (n, d1),
        'originalBasis': (n * pull(balanced(p,n), t1/w1), ONE),
        'decisionPhone': (relative, ONE),
        'decisionVirtual': (f0, t0 / t1),
        'gainRatio': (f0, d1 / d0),
        'cross': (cross, ONE),
    }


def controls(n, p, q, t0, t1):
    """Identity, constant decision, constant projection, scale and neutral tests."""
    paths = instructions(n,p,q,t0,t1)
    same = instructions(n,p,q,t0,t0)
    identical = instructions(n,p,p,t0,t0)
    scaled = instructions(2*n, .25*p, 4*q, 3*t0, .5*t1)
    start = instructions(n,p,q,unit(p@n),unit(q@n))
    for key in ('decisionPhone','decisionVirtual'):
        assert np.max(np.abs(np.array(same[key]) - np.array(paths['original']))) < 1e-11
    for key in ('direct','decisionPhone','decisionVirtual','originalBasis','gainRatio'):
        assert np.max(np.abs(np.array(identical[key]) - np.array(paths['original']))) < 1e-11
    for key in ('original','direct','originalVirtual','fullVirtual','originalBasis'):
        assert np.max(np.abs(np.array(start[key]) - np.array(paths['recorded']))) < 1e-11
    for key in paths:
        assert np.max(np.abs(np.array(scaled[key]) - np.array(paths[key]))) < 1e-11
    return paths


def output_matrix(pair, lookup):
    """Applied to a column of unbalanced linear native RGB. The caller owns lookup."""
    white, virtual = pair
    return virtual[:, None] * lookup / white[None,:]


def matched_gain(pair, selected_white, lut):
    """Enforce neutrality of the inverse-mapped white after the chosen renderer matrix.
    This is a diagnostic that tests agreement of two colour transforms.
    """
    start, _ = pair
    predicted = lut @ (selected_white/start)
    if predicted.min() <= 0 or not np.isfinite(predicted).all():
        raise ValueError('Selected white is outside output support')
    return start, 1./unit(predicted)


MATCHES = {
    'matchedOriginal': ('originalVirtual', 'original'),
    'matchedDirect': ('fullVirtual', 'direct'),
    'matchedStep': ('decisionVirtual', 'decisionPhone'),
}


def expanded(ops, lookup):
    """Lock lookup to the input white of each path before computing the output gains."""
    used = {name: lookup(pair[0]) for name,pair in ops.items()}
    options = {name: (pair,used[name]) for name,pair in ops.items()}
    for name, (start, requested) in MATCHES.items():
        selected = ops[requested][0]
        pair = matched_gain(ops[start], selected, used[start])
        matrix = output_matrix(pair,used[start])
        assert np.max(abs(unit(matrix @ selected)-ONE)) < 1e-10
        options[name] = (pair,used[start])
    return options


SWAPS = ('whiteOnlyPhone', 'whiteOnlyVirtual', 'colourOnlyPhone', 'colourOnlyVirtual')


def swap_matrices(n, p, q):
    """Yield projections that alter only the white or only the balanced response.
    The previous and revised matrices already share the source green level.
    """
    assert abs((p@n)[1] - (q@n)[1]) < 1e-10
    for key, shape, anchor in (('whiteOnly',p,q), ('colourOnly',q,p)):
        mix = shape * ((anchor@n)/(shape@n))[:,None]
        assert np.max(abs(balanced(mix,n)-balanced(shape,n))) < 1e-10
        assert np.max(abs(mix@n-anchor@n)) < 1e-10
        yield key, mix


def rerun_swaps(ops, n, p, q, raw, bv):
    from estimator import evaluate, target
    for key, mix in swap_matrices(n,p,q):
        end = target(*evaluate(raw@mix.T,bv)[1])
        ops[key+'Phone'] = (pull(mix,end),ONE)
        ops[key+'Virtual'] = (n,unit(mix@n)/end)
    return ops
