"""Fit an affine map from source 3D samples to corresponding target rays.

Inputs use an already roughly aligned world frame. This portable implementation
uses Euclidean point-to-ray residuals. The archived experiment used
depth-weighted image-plane residuals and calibrated multi-depth sampling.
"""

import numpy as np


def fit_to_rays(points, origins, directions, *, weights=None, regularization=0.015):
    """Return a 3-by-3 linear transform and a length-3 translation.

    Each row of points associates one source-world sample with a destination
    ray given by its origin and direction. Multiple samples may share a ray.
    Optional per-sample weights multiply squared distances. The regularizer
    favors the identity affine.
    """
    points = np.asarray(points, dtype=float)
    origins = np.asarray(origins, dtype=float)
    directions = np.asarray(directions, dtype=float)
    if points.ndim != 2 or points.shape[1] != 3 or points.shape != origins.shape or points.shape != directions.shape:
        raise ValueError("points, origins and directions must all have shape (N, 3)")
    if len(points) < 6 or not all(np.isfinite(a).all() for a in (points, origins, directions)):
        raise ValueError("at least six finite ray constraints are required")
    lengths = np.linalg.norm(directions, axis=1)
    if np.any(lengths == 0) or not np.isfinite(regularization) or regularization < 0:
        raise ValueError("ray directions must be nonzero and regularization nonnegative")

    directions = directions / lengths[:, None]
    projection = np.eye(3) - directions[:, :, None] * directions[:, None, :]
    coordinates = np.column_stack((points, np.ones(len(points))))
    design = (projection[:, :, :, None] * coordinates[:, None, None, :]).reshape(-1, 12)
    outcome = np.einsum("nij,nj->ni", projection, origins).ravel()
    if weights is not None:
        weights = np.asarray(weights, dtype=float)
        if weights.shape != (len(points),) or not np.isfinite(weights).all() or np.any(weights < 0):
            raise ValueError("weights must be finite and nonnegative, one per ray")
        scale = np.repeat(np.sqrt(weights), 3)
        design *= scale[:, None]
        outcome *= scale
    if np.linalg.matrix_rank(design) != 12:
        raise ValueError("ray constraints do not uniquely determine an affine transform")
    if regularization:
        scale = np.sqrt(regularization)
        identity = np.column_stack((np.eye(3), np.zeros(3)))
        design = np.vstack((design, scale * np.eye(12)))
        outcome = np.concatenate((outcome, scale * identity.ravel()))
    parameters = np.linalg.lstsq(design, outcome, rcond=None)[0].reshape(3, 4)
    linear, offset = parameters[:, :3], parameters[:, 3]
    if np.linalg.det(linear) <= 0:
        raise ValueError("affine fit reverses orientation or is singular")
    return linear, offset


def transform_gaussians(centers, covariances, linear, offset):
    """Map Gaussian centers and full 3-by-3 covariances to the target frame."""
    centers = np.asarray(centers, dtype=float)
    covariances = np.asarray(covariances, dtype=float)
    linear = np.asarray(linear, dtype=float)
    offset = np.asarray(offset, dtype=float)
    if centers.ndim != 2 or centers.shape[1] != 3 or covariances.shape != (len(centers), 3, 3):
        raise ValueError("expected centers (N, 3) and covariances (N, 3, 3)")
    if linear.shape != (3, 3) or offset.shape != (3,):
        raise ValueError("expected a 3-by-3 transform and a length-3 offset")
    return centers @ linear.T + offset, linear @ covariances @ linear.T
