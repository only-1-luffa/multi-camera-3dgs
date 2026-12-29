# Reproduction notes

## Public evaluation data

`data/group10_temporal_signals.csv` exports six scalar fields from the full group_10 evaluation. It is ordered by sampled frame. Camera frames, person detections, coordinates and capture metadata are outside this export.

| Field | Meaning |
| --- | --- |
| `frame` | Zero-based sampled frame, consecutive through frame 1739 |
| `supporting_views` | Source-side count of usable depth votes |
| `trusted` | Source-side anchor and identity gate |
| `framewise_active` | Whether the original framewise head-and-shoulder correction ran |
| `scheduled_strength` | Archived strength requested by the offline temporal gate |
| `reason` | Archived explanation for the gate output |

The temporal rule needs two consecutive frames with at least four votes. It can bridge one trusted three-vote frame in an established track when neighboring support confirms it. Ordinary changes use a three-frame smooth ramp. An untrusted frame immediately gets zero strength. The rule can inspect neighboring future source frames, as the published evaluation is offline.

```bash
python -m reconstruction.verify_schedule data/group10_temporal_signals.csv
```

Expected counts:

| 1,740 frames | Framewise | Temporal |
| --- | ---: | ---: |
| Active frames | 1,140 | 891 |
| On/off changes between adjacent frames | 198 | 48 |
| Single-frame activations | 42 | 0 |

This replay recomputes the temporal control from the released scalar signals. Reconstruction images, the head-anchor extraction pipeline, and image-based metrics require the original inputs.

## Shared affine reference

`fit_to_rays` expects source points and associated target-ray origins and directions in initially aligned world coordinates. It solves for a common linear transform and offset by minimizing perpendicular point-to-ray distances with an identity regularizer. The production fit used calibrated pixel grids, multiple depths, depth-weighted projection residuals and independent ray checks. The public implementation demonstrates the same geometric constraint with a Euclidean residual.

`transform_gaussians` maps both the centers and their full world-space covariances. The tests verify recovery of a known nonuniform affine under multiple viewing rays and verify the covariance transform. Rendering requires an external Gaussian renderer and appropriate calibrated target poses.

## Full experimental order

1. Synchronize captures, reserve two physical cameras, and apply the undistortion and crop consistently to both pixels and calibration.
2. Run AnySplat on the six sources at each sampled time to obtain Gaussians and predicted camera parameters. Keep the model weights fixed for the geometry study.
3. Align the model scene and physical camera coordinates, then use shared ray constraints to estimate the remaining scene affine. Fit only on source data.
4. Estimate head and shoulder anchors from the sources and bound their displacement. Run the temporal gate over the source evidence and apply the weight to the 3D displacement.
5. Freeze predictions before loading the two held-out cameras for scoring. Report full-image, person and head-and-shoulder results on the same frames. For temporal comparison, use adjacent-frame residuals after motion alignment.
