"""Image registration current -> reference (I4).

* ``legacy_whole_frame``: the eaed45e SIFT + FLANN (ratio 0.65) +
  RANSAC homography on the whole frame (same code as ``legacy.py``), here
  also returning H for coordinate mapping.
* ``roi_homography``: matches restricted to the painting ROI (reference side,
  eroded by a few px), RANSAC 3 px with >= 15 inliers, then ECC refinement
  (``cv2.findTransformECCWithMask``, MOTION_HOMOGRAPHY, ROI mask in the golden
  = template frame, 2-3 pyramid levels, H rescaled between levels with S H S^-1). ECC failure keeps the RANSAC H.
  v2.3: SIFT runs on the image CROPPED to the ROI (current image: ROI grown by
  8 % of the image width) after CLAHE, so the feature budget is spent on the
  painting and not on the markers around it. CLAHE is for detection only.
* ``ecc_identity``: PN (Nishidate et al. 2024, our reimplementation): ECC on the
  L channels after CLAHE, started from the identity.

One failure rule for the ROI methods (v2.3, ``unreasonable_h``): a failed
registration has ``reg.failure`` set and must not be compared.

ROI-AFD (Appendix A.4): mean |p_ref - p_cur| over SIFT inlier pairs whose
reference point lies in the ROI, measured on the UNWARPED images.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np

from .photometric import LAB_CLAHE_CLIP, LAB_CLAHE_GRID, lab_l_clahe
from .roi import point_in_polygon, roi_mask

# Protocol v2.3 constants. In code on purpose (the profile hashes are locked); every log record carries them.
REGISTRATION_VERSION = "v2.3.1"          # v2.3.1: ECC mask in the golden frame, PN steps in the order of the paper
SEARCH_GROW_FRAC = 0.08                 # current image: ROI grown by this fraction of the image width
CLAHE_CLIP, CLAHE_GRID = 2.0, 8
AREA_RATIO_RANGE = (0.8, 1.25)          # area of the ROI quadrilateral in the current image / area of the ROI
MAX_CORNER_SHIFT_FRAC = 0.08            # largest ROI corner displacement / image width
SIFT_NFEATURES, SIFT_RATIO, MIN_INLIERS, RANSAC_PX, ECC_MIN_RHO, ECC_MAX_DRIFT_PX = 3000, 0.65, 15, 3.0, 0.5, 20.0


def registration_params(method: str, cfg=None) -> dict:
    """The parameters in force for ``method`` (written into every log record)."""
    if method not in ("roi_homography", "ecc_identity"):
        return {"method": method, "sift_nfeatures": SIFT_NFEATURES, "ratio": SIFT_RATIO, "ransac_px": RANSAC_PX,
                "min_inliers": MIN_INLIERS}
    out = {"method": method, "area_ratio_range": list(AREA_RATIO_RANGE), "max_corner_shift_frac": MAX_CORNER_SHIFT_FRAC}
    if method == "roi_homography":
        out.update(sift_nfeatures=SIFT_NFEATURES, ratio=SIFT_RATIO, ransac_px=RANSAC_PX, min_inliers=MIN_INLIERS,
                   search_grow_frac=SEARCH_GROW_FRAC, clahe_clip=CLAHE_CLIP, clahe_grid=CLAHE_GRID,
                   ecc_max_drift_px=ECC_MAX_DRIFT_PX)
    else:
        out.update(ecc_min_rho=ECC_MIN_RHO, ecc_input="lab_l_clahe", clahe_clip=LAB_CLAHE_CLIP, clahe_grid=LAB_CLAHE_GRID)
    if cfg is not None:
        out.update(roi_erode_px=cfg.roi_erode_px, ecc_levels=cfg.ecc.levels, ecc_max_iter=cfg.ecc.max_iter,
                   ecc_eps=cfg.ecc.eps, ecc_max_side_px=cfg.ecc.max_side_px)
        if method == "roi_homography":
            out["ecc_enabled"] = cfg.ecc.enabled
    return out


@dataclass
class Registration:
    method: str
    H_ref_from_cur: np.ndarray | None
    aligned: np.ndarray | None
    valid_mask: np.ndarray | None
    n_matches: int = 0
    n_inliers: int = 0
    ecc_ok: bool | None = None
    ecc_rho: float | None = None
    roi_afd_px: float | None = None
    quality: str = "resize_fallback"
    notes: dict = field(default_factory=dict)

    @property
    def failure(self) -> str | None:
        """Reason of a failed registration (ROI methods), None = usable."""
        return self.notes.get("failure")

    def to_json(self) -> dict:
        return {"method": self.method, "H_ref_from_cur": None if self.H_ref_from_cur is None else self.H_ref_from_cur.tolist(),
                "n_matches": self.n_matches, "n_inliers": self.n_inliers, "ecc_ok": self.ecc_ok,
                "ecc_rho": self.ecc_rho, "roi_afd_px": self.roi_afd_px, "quality": self.quality, **self.notes}


def _gray(img):
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img


def _features(sift, img, mask=None):
    """SIFT keypoints (full-image pixels) + descriptors; with a mask: crop to its bounding box, CLAHE, detect
    inside it. The crop matters: OpenCV keeps the ``nfeatures`` strongest points BEFORE it applies the mask."""
    gray = _gray(img)
    if mask is None:
        kp, des = sift.detectAndCompute(gray, None)
        return [k.pt for k in kp], des
    x, y, w, h = cv2.boundingRect(mask)
    if not w or not h:
        return [], None
    crop = cv2.createCLAHE(CLAHE_CLIP, (CLAHE_GRID, CLAHE_GRID)).apply(gray[y:y + h, x:x + w])
    kp, des = sift.detectAndCompute(crop, mask[y:y + h, x:x + w])
    return [(k.pt[0] + x, k.pt[1] + y) for k in kp], des


def _sift_matches(cur, ref, ratio=SIFT_RATIO, nfeatures=SIFT_NFEATURES, cur_mask=None, ref_mask=None):
    sift = cv2.SIFT_create(nfeatures=nfeatures)
    kp1, des1 = _features(sift, cur, cur_mask)
    kp2, des2 = _features(sift, ref, ref_mask)
    if des1 is None or des2 is None or len(kp1) < 15 or len(kp2) < 15:
        return np.empty((0, 2)), np.empty((0, 2))
    flann = cv2.FlannBasedMatcher({"algorithm": 1, "trees": 5}, {"checks": 50})
    good = [m for pair in flann.knnMatch(des1, des2, k=2) if len(pair) == 2
            for m, n in [pair] if m.distance < ratio * n.distance]
    src = np.float64([kp1[m.queryIdx] for m in good]).reshape(-1, 2)
    dst = np.float64([kp2[m.trainIdx] for m in good]).reshape(-1, 2)
    return src, dst


def _roi_in_current(roi_polygon, ref_shape, cur_shape) -> np.ndarray:
    """ROI at the same relative place of the current image (identity when both sizes are equal)."""
    return np.float64(roi_polygon) * [cur_shape[1] / ref_shape[1], cur_shape[0] / ref_shape[0]]


def unreasonable_h(H_ref_from_cur, roi_polygon, ref_shape, cur_shape) -> tuple[str | None, dict]:
    """The v2.3 rule, the same for P2 and PN: (reason or None, measured numbers).

    The ROI corners are mapped into the current image. Failed when H is not finite, flips or folds the
    quadrilateral, changes its area outside ``AREA_RATIO_RANGE`` or moves a corner by more than
    ``MAX_CORNER_SHIFT_FRAC`` of the image width.
    """
    H = np.asarray(H_ref_from_cur, float)
    if not np.isfinite(H).all() or abs(np.linalg.det(H)) < 1e-12:
        return "h_not_finite", {}
    roi = np.float64(roi_polygon).reshape(-1, 2)
    base = _roi_in_current(roi, ref_shape, cur_shape)
    q = np.column_stack([roi, np.ones(len(roi))]) @ np.linalg.inv(H).T
    w = q[:, 2] * np.sign(np.linalg.inv(H)[2, 2] or 1.0)
    if not (w > 1e-9).all():
        return "h_folds_roi", {}
    quad = q[:, :2] / q[:, 2:]
    signed = lambda p: float(cv2.contourArea(np.float32(p), oriented=True))  # noqa: E731
    ratio = signed(quad) / signed(base)
    shift = float(np.linalg.norm(quad - base, axis=1).max())
    info = {"roi_area_ratio": ratio, "roi_max_corner_shift_px": shift}
    if ratio <= 0:
        return "h_flips_roi", info
    if not cv2.isContourConvex(np.float32(cv2.convexHull(np.float32(quad)) if len(roi) != 4 else quad)):
        return "h_not_convex", info
    if not AREA_RATIO_RANGE[0] <= ratio <= AREA_RATIO_RANGE[1]:
        return "h_area_ratio", info
    if shift > MAX_CORNER_SHIFT_FRAC * cur_shape[1]:
        return "h_corner_shift", info
    return None, info


def _warp(cur, ref_shape, H):
    h, w = ref_shape[:2]
    aligned = cv2.warpPerspective(cur, H, (w, h))
    ones = np.ones(cur.shape[:2], dtype=np.uint8) * 255
    valid = cv2.warpPerspective(ones, H, (w, h))
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))
    return aligned, cv2.erode(valid, kernel, iterations=2)


def roi_afd(src_cur, dst_ref, inlier_mask, roi_polygon=None) -> float | None:
    if inlier_mask is None or not len(src_cur):
        return None
    keep = np.asarray(inlier_mask, bool).ravel()
    if roi_polygon is not None:
        keep &= point_in_polygon(dst_ref, roi_polygon)
    if not keep.any():
        return None
    return float(np.mean(np.linalg.norm(dst_ref[keep] - src_cur[keep], axis=1)))


def legacy_whole_frame(cur, ref, roi_polygon=None) -> Registration:
    """Same computation as ``legacy.sift_align_with_mask`` plus H and ROI-AFD."""
    src, dst = _sift_matches(cur, ref)
    reg = Registration("legacy_whole_frame", None, None, None, n_matches=len(src))
    if len(src) < 15:
        reg.aligned = cv2.resize(cur, (ref.shape[1], ref.shape[0]))
        return reg
    H, inl = cv2.findHomography(np.float32(src).reshape(-1, 1, 2), np.float32(dst).reshape(-1, 1, 2), cv2.RANSAC, 3.0)
    if H is None:
        reg.aligned = cv2.resize(cur, (ref.shape[1], ref.shape[0]))
        return reg
    reg.H_ref_from_cur = H
    reg.n_inliers = int(inl.sum()) if inl is not None else 0
    reg.aligned, reg.valid_mask = _warp(cur, ref.shape, H)
    reg.quality = "sift_homography" if reg.n_inliers >= 15 else "resize_fallback"
    reg.roi_afd_px = roi_afd(src, dst, inl, roi_polygon)
    return reg


def _ecc(ref, cur, H0, mask, levels: int, max_iter: int, eps: float, max_side_px: int = 2000):
    """ECC on a pyramid, W: template(ref) -> input(cur). ``mask`` (uint8 0/255) is drawn on the reference, so it is
    the TEMPLATE mask: the pixels used stay on the painting wherever the camera moved.
    The finest level is capped at ``max_side_px`` (long side)."""
    W = np.linalg.inv(H0)
    W = W / W[2, 2]
    rho = None
    g_ref, g_cur = np.float32(_gray(ref)), np.float32(_gray(cur))
    base = min(1.0, max_side_px / float(max(ref.shape[:2])))
    for level in reversed(range(levels)):
        s = base / (2 ** level)
        S = np.diag([s, s, 1.0])
        Wl = (S @ W @ np.linalg.inv(S)).astype(np.float32)
        r = cv2.resize(g_ref, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else g_ref
        c = cv2.resize(g_cur, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else g_cur
        m = cv2.resize(mask, (r.shape[1], r.shape[0]), interpolation=cv2.INTER_NEAREST) if s < 1 else mask
        rho, Wl = cv2.findTransformECCWithMask(r, c, m, None, Wl, cv2.MOTION_HOMOGRAPHY,
                                               (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, max_iter, eps), 5)
        W = np.linalg.inv(S) @ Wl.astype(np.float64) @ S
    H = np.linalg.inv(W)
    return H / H[2, 2], float(rho)


def ecc_identity(cur, ref, roi_polygon, *, levels: int = 3, max_iter: int = 100, eps: float = 1e-6,
                 erode_px: int = 4, max_side_px: int = 2000, min_rho: float = ECC_MIN_RHO) -> Registration:
    """PN (Nishidate et al. 2024, our reimplementation): ECC MOTION_HOMOGRAPHY between the L channels after CLAHE
    (whole frame, both images), started from the IDENTITY on a pyramid, template mask = painting ROI; no features
    (fixed camera assumption). ``cur`` and ``ref`` are the BGR images; ``aligned`` is the warped BGR image.

    Failure (``ecc_ok`` False, quality ``ecc_failed``, current image used unwarped): ECC raises,
    returns a non-finite H, a correlation rho < ``min_rho`` (assumption of this
    reimplementation, not taken from the paper), or an H that breaks the v2.3 rule
    (``unreasonable_h``: ECC can converge on a wrong H with rho > ``min_rho``).
    """
    if cur.shape[:2] != ref.shape[:2]:
        cur = cv2.resize(cur, (ref.shape[1], ref.shape[0]))
    reg = Registration("ecc_identity", None, None, None)
    reg.ecc_ok = False
    try:
        H, rho = _ecc(lab_l_clahe(ref), lab_l_clahe(cur), np.eye(3), roi_mask(ref.shape, roi_polygon, erode_px), levels,
                      max_iter, eps, max_side_px)
        reg.ecc_rho = rho
        if np.isfinite(H).all() and np.isfinite(rho) and rho >= min_rho:
            why, info = unreasonable_h(H, roi_polygon, ref.shape, cur.shape)
            reg.notes.update(info)
            reg.ecc_ok = why is None
            if why:
                reg.notes["ecc_failure"] = why
        else:
            reg.notes["ecc_failure"] = f"rho={rho:.3f} < {min_rho}" if np.isfinite(rho) else "non-finite"
    except cv2.error as exc:
        reg.notes["ecc_failure"] = str(exc).splitlines()[-1][:200]
    if not reg.ecc_ok:
        reg.aligned, reg.quality = cur, "ecc_failed"
        reg.notes["failure"] = reg.notes["ecc_failure"]
        return reg
    reg.H_ref_from_cur = H
    reg.aligned, warp_valid = _warp(cur, ref.shape, H)
    reg.valid_mask = cv2.bitwise_and(warp_valid, roi_mask(ref.shape, roi_polygon, erode_px))
    reg.quality = "ecc_identity"
    return reg


def roi_homography(cur, ref, roi_polygon, *, ecc: bool = True, levels: int = 3, max_iter: int = 100,
                   eps: float = 1e-6, erode_px: int = 4, ratio: float = SIFT_RATIO, min_inliers: int = MIN_INLIERS,
                   max_side_px: int = 2000) -> Registration:
    grow = 2 * int(round(SEARCH_GROW_FRAC * cur.shape[1])) + 1
    cur_mask = cv2.dilate(roi_mask(cur.shape, _roi_in_current(roi_polygon, ref.shape, cur.shape)),
                          cv2.getStructuringElement(cv2.MORPH_RECT, (grow, grow)))
    src, dst = _sift_matches(cur, ref, ratio=ratio, cur_mask=cur_mask, ref_mask=roi_mask(ref.shape, roi_polygon, erode_px))
    reg = Registration("roi_homography", None, None, None, n_matches=len(src))
    keep = point_in_polygon(dst, roi_polygon, margin_px=erode_px) if len(dst) else np.zeros(0, bool)
    src_r, dst_r = src[keep], dst[keep]
    reg.notes["n_roi_matches"] = int(len(src_r))
    if len(src_r) < min_inliers:
        reg.aligned = cv2.resize(cur, (ref.shape[1], ref.shape[0]))
        reg.notes["failure"] = "too_few_roi_matches"
        return reg
    H, inl = cv2.findHomography(np.float32(src_r).reshape(-1, 1, 2), np.float32(dst_r).reshape(-1, 1, 2),
                                cv2.RANSAC, RANSAC_PX)
    reg.n_inliers = 0 if inl is None else int(inl.sum())
    if H is None or reg.n_inliers < min_inliers:
        reg.aligned = cv2.resize(cur, (ref.shape[1], ref.shape[0]))
        reg.notes["failure"] = "ransac_failed"
        return reg
    why, info = unreasonable_h(H, roi_polygon, ref.shape, cur.shape)
    reg.notes.update(info)
    if why:
        reg.aligned = cv2.resize(cur, (ref.shape[1], ref.shape[0]))
        reg.notes["failure"] = why
        return reg
    reg.roi_afd_px = roi_afd(src_r, dst_r, inl, None)
    reg.ecc_ok = False
    if ecc:
        try:
            H_ecc, rho = _ecc(ref, cur, H, roi_mask(ref.shape, roi_polygon, erode_px), levels, max_iter, eps,
                              max_side_px)
            # Reject ECC solutions that drift far from the feature-based H.
            corners = np.float64(roi_polygon).reshape(-1, 1, 2)
            drift = np.max(np.linalg.norm(cv2.perspectiveTransform(corners, H_ecc) - cv2.perspectiveTransform(corners, H), axis=2))
            why, info = unreasonable_h(H_ecc, roi_polygon, ref.shape, cur.shape)
            if why is None and drift < ECC_MAX_DRIFT_PX:
                reg.notes.update(info)
                H, reg.ecc_ok, reg.ecc_rho = H_ecc, True, rho
                reg.notes["ecc_drift_px"] = float(drift)
            else:
                reg.notes["ecc_rejected_drift_px"] = float(drift)
        except cv2.error as exc:
            reg.notes["ecc_error"] = str(exc).splitlines()[-1][:200]
    reg.H_ref_from_cur = H
    reg.aligned, warp_valid = _warp(cur, ref.shape, H)
    reg.valid_mask = cv2.bitwise_and(warp_valid, roi_mask(ref.shape, roi_polygon, erode_px))
    reg.quality = "roi_homography_ecc" if reg.ecc_ok else "roi_homography"
    return reg
