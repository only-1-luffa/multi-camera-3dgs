"""Source-only gate for scaling the original world-space C displacement."""
from itertools import groupby


def easing(n):
    x = min(n/3,1.)
    return x*x*(3-2*x)


def schedule(support, trusted, confirmation):
    if len(support)!=len(trusted) or confirmation not in (2,3):
        raise ValueError('invalid temporal evidence or confirmation length')
    n = len(support)
    strong = [ok and v>=4 for v,ok in zip(support,trusted)]
    bridge = [False]*n
    for i in range(1,n-1):
        bridge[i] = (trusted[i] and support[i]==3 and strong[i-1] and strong[i+1] and
                     ((i>=2 and strong[i-2]) or (i+2<n and strong[i+2])))
    active = []
    reasons = []
    confirmed = False
    consecutive = 0
    for i in range(n):
        consecutive = (consecutive+1) if strong[i] else 0
        if confirmed:
            confirmed = bool(strong[i] or bridge[i])
        else:
            confirmed = consecutive>=confirmation
        active.append(confirmed)
        reasons.append('anchor_or_identity_rejected' if not trusted[i] else
                       ('bridged_three_votes' if bridge[i] else 'supported') if confirmed else
                       'awaiting_confirmation' if strong[i] else 'insufficient_depth_support')
    weights = [0.]*n
    for enabled,group in groupby(range(n),key=active.__getitem__):
        indices = list(group)
        if not enabled:
            continue
        if len(indices)==1:
            reasons[indices[0]] = 'single_frame_pulse_suppressed'
            continue
        following = indices[-1]+1
        ordinary_exit = following<n and trusted[following]
        for j,i in enumerate(indices):
            weights[i] = min(easing(j+1),easing(len(indices)-j)) if ordinary_exit else easing(j+1)
    return weights, reasons
