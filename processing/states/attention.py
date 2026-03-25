# import numpy as np
# import pandas as pd


# class FocusDetector:
#     def __init__(self, warmup_segments=2, ema=0.05, thresh=2.5, eps=1e-9, debug=True):
#         self.warmup_segments = warmup_segments
#         self.ema = ema
#         self.thresh = thresh
#         self.eps = eps
#         self.debug = debug

#         self.baseline_mean = None
#         self.baseline_mad = None
#         self.segment_count = 0

#         # HRV (RMSSD) baseline (optional)
#         self.baseline_rmssd = None
#         self.baseline_rmssd_dev = None  # running abs-dev baseline (simple robust proxy)

#     def update_segment(self, df_eeg: pd.DataFrame, rmssd_value=None) -> bool:
#         self.segment_count += 1

#         denom = df_eeg["alpha"] + df_eeg["beta"] + df_eeg["theta"]
#         if float(denom.mean()) < 1e-6:
#             if self.debug:
#                 print(f"[SEG {self.segment_count:03d}] no signal (denom ~ 0)")
#             return False

#         rel_alpha = df_eeg["alpha"] / (denom + self.eps)

#         cur_mean = float(rel_alpha.mean())
#         cur_mad = float(np.median(np.abs(rel_alpha - np.median(rel_alpha))) + self.eps)

#         # --- update HRV baseline if provided ---
#         if rmssd_value is not None and rmssd_value > 0:
#             if self.baseline_rmssd is None:
#                 self.baseline_rmssd = float(rmssd_value)
#                 self.baseline_rmssd_dev = 0.0
#             else:
#                 a_hrv = min(0.02, self.ema)  # HRV changes slower than EEG
#                 dev = abs(float(rmssd_value) - float(self.baseline_rmssd))
#                 self.baseline_rmssd = (1 - a_hrv) * self.baseline_rmssd + a_hrv * float(rmssd_value)
#                 self.baseline_rmssd_dev = (1 - a_hrv) * self.baseline_rmssd_dev + a_hrv * float(dev)

#         # init
#         if self.baseline_mean is None:
#             self.baseline_mean = cur_mean
#             self.baseline_mad = cur_mad
#             if self.debug:
#                 extra = ""
#                 if rmssd_value is not None and self.baseline_rmssd is not None:
#                     extra = f", rmssd={float(rmssd_value):.3f}, rmssd_base={self.baseline_rmssd:.3f}"
#                 print(
#                     f"[SEG {self.segment_count:03d}] INIT | "
#                     f"cur_mean={cur_mean:.4f}, cur_mad={cur_mad:.4f}"
#                     + extra
#                 )
#             return False

#         # warm-up
#         if self.segment_count <= self.warmup_segments:
#             self.baseline_mean = 0.5 * self.baseline_mean + 0.5 * cur_mean
#             self.baseline_mad  = 0.5 * self.baseline_mad  + 0.5 * cur_mad
#             if self.debug:
#                 extra = ""
#                 if rmssd_value is not None and self.baseline_rmssd is not None:
#                     extra = f", rmssd={float(rmssd_value):.3f}, rmssd_base={self.baseline_rmssd:.3f}"
#                 print(
#                     f"[SEG {self.segment_count:03d}] WARMUP | "
#                     f"cur_mean={cur_mean:.4f}, "
#                     f"baseline_mean={self.baseline_mean:.4f}, "
#                     f"baseline_mad={self.baseline_mad:.4f}"
#                     + extra
#                 )
#             return False

#         # decision vs previous baseline
#         delta = cur_mean - self.baseline_mean
#         threshold = -self.thresh * self.baseline_mad
#         is_affected = delta < threshold

#         # optional HRV gate: don't call it "good focus" if HRV is clearly tanking
#         if is_affected and rmssd_value is not None and self.baseline_rmssd is not None:
#             hrv_delta = float(rmssd_value) - float(self.baseline_rmssd)
#             hrv_thresh = -2.0 * float(self.baseline_rmssd_dev if self.baseline_rmssd_dev is not None else 0.0)
#             if hrv_delta < hrv_thresh:
#                 is_affected = False

#         if self.debug:
#             extra = ""
#             if rmssd_value is not None and self.baseline_rmssd is not None:
#                 hrv_delta = float(rmssd_value) - float(self.baseline_rmssd)
#                 extra = (
#                     f" | rmssd={float(rmssd_value):.3f}, "
#                     f"rmssd_base={self.baseline_rmssd:.3f}, "
#                     f"rmssd_d={hrv_delta:+.3f}, "
#                     f"rmssd_dev_base={float(self.baseline_rmssd_dev if self.baseline_rmssd_dev is not None else 0.0):.3f}"
#                 )
#             print(
#                 f"[SEG {self.segment_count:03d}] CHECK | "
#                 f"cur_mean={cur_mean:.4f}, "
#                 f"baseline_mean={self.baseline_mean:.4f}, "
#                 f"delta={delta:+.4f}, "
#                 f"baseline_mad={self.baseline_mad:.4f}, "
#                 f"thresh={threshold:.4f} | "
#                 f"affected={is_affected}"
#                 + extra
#             )

#         # update baseline AFTER decision
#         a = self.ema
#         self.baseline_mean = (1 - a) * self.baseline_mean + a * cur_mean
#         self.baseline_mad  = (1 - a) * self.baseline_mad  + a * cur_mad

#         return is_affected

# import numpy as np
# import pandas as pd


# def _scalarize(v):
#     """Robust scalar collapse: accepts float/int or list/np.array."""
#     if v is None:
#         return 0.0
#     if isinstance(v, (list, tuple, np.ndarray)):
#         if len(v) == 0:
#             return 0.0
#         return float(np.median(np.asarray(v, dtype=float)))
#     return float(v)


# def _robust_mad(x, eps=1e-9):
#     x = np.asarray(x, dtype=float)
#     med = np.median(x)
#     return float(np.median(np.abs(x - med)) + eps)


# class FocusDetector:
#     """
#     Sustained-attention detector based on your findings:
#       - theta ↑, alpha ↓  => log(theta/alpha) ↑
#       - beta is ambiguous => use lightly via engagement index beta/(alpha+theta)

#     Produces a per-segment focus score (higher = more sustained attention vs baseline).
#     Optionally blends RMSSD as a soft modifier (NOT a hard gate by default).
#     """

#     def __init__(
#         self,
#         warmup_segments: int = 3,
#         ema: float = 0.08,
#         thresh_z: float = 1.2,
#         eps: float = 1e-9,
#         debug: bool = True,
#         # weights for EEG features -> combined EEG focus score
#         w_log_theta_alpha: float = 1.0,
#         w_engagement: float = 0.25,
#         # RMSSD handling
#         use_rmssd: bool = True,
#         rmssd_ema: float = 0.03,
#         rmssd_weight: float = 0.35,
#         rmssd_min_valid: float = 1.0,
#         min_valid_samples: int = 10,
#     ):
#         self.warmup_segments = warmup_segments
#         self.ema = float(ema)
#         self.thresh_z = float(thresh_z)
#         self.eps = float(eps)
#         self.debug = debug

#         self.w_log_theta_alpha = float(w_log_theta_alpha)
#         self.w_engagement = float(w_engagement)

#         self.use_rmssd = use_rmssd
#         self.rmssd_ema = float(rmssd_ema)
#         self.rmssd_weight = float(rmssd_weight)
#         self.rmssd_min_valid = float(rmssd_min_valid)

#         self.min_valid_samples = int(min_valid_samples)

#         self.segment_count = 0

#         # Baselines for EEG combined score
#         self.base_mean = None
#         self.base_mad = None

#         # Baselines for RMSSD (optional)
#         self.base_rmssd = None
#         self.base_rmssd_dev = None  # EMA of abs deviations

#         # last outputs
#         self.last_score = None
#         self.last_details = None

#     def _get_series(self, df: pd.DataFrame, col: str) -> np.ndarray:
#         if col not in df.columns:
#             return np.zeros(len(df), dtype=float)
#         # handle if elements are lists/arrays
#         return np.array([_scalarize(v) for v in df[col].values], dtype=float)

#     def update_segment(self, df_eeg: pd.DataFrame, rmssd_value: float | None = None):
#         """
#         Returns: (is_helpful: bool, score: float, details: dict)

#         score is roughly a robust z-score vs baseline (bigger = more sustained attention).
#         """

#         self.segment_count += 1

#         # Pull bands (support both your Alpha/Beta/Theta casing)
#         alpha = self._get_series(df_eeg, "alpha")
#         beta = self._get_series(df_eeg, "beta")
#         theta = self._get_series(df_eeg, "theta")

#         if alpha.sum() == 0 and "Alpha" in df_eeg.columns:
#             alpha = self._get_series(df_eeg, "Alpha")
#         if beta.sum() == 0 and "Beta" in df_eeg.columns:
#             beta = self._get_series(df_eeg, "Beta")
#         if theta.sum() == 0 and "Theta" in df_eeg.columns:
#             theta = self._get_series(df_eeg, "Theta")

#         # basic sanity
#         denom = alpha + beta + theta
#         valid = denom > 1e-9

#         if int(valid.sum()) < self.min_valid_samples:
#             if self.debug:
#                 print(f"[SEG {self.segment_count:03d}] no/low EEG signal (valid={int(valid.sum())})")
#             return (False, 0.0, {"reason": "no_signal"})

#         a = alpha[valid]
#         b = beta[valid]
#         t = theta[valid]

#         # ---- EEG features grounded in your research ----
#         # main: theta up + alpha down => log(theta/alpha) increases
#         log_theta_alpha = np.log(t + self.eps) - np.log(a + self.eps)

#         # secondary: engagement index (beta / (alpha + theta))
#         # beta direction ambiguous, so small weight
#         engagement = (b + self.eps) / (a + t + self.eps)

#         # robust segment-level summaries
#         f1 = float(np.median(log_theta_alpha))
#         f2 = float(np.median(engagement))

#         # combine to a single EEG score (raw)
#         eeg_raw = self.w_log_theta_alpha * f1 + self.w_engagement * f2

#         # ---- baseline init/update (EEG) ----
#         if self.base_mean is None:
#             self.base_mean = eeg_raw
#             # scale: robust spread of *raw* EEG feature within segment as initial MAD
#             within = np.concatenate([log_theta_alpha - np.median(log_theta_alpha),
#                                      engagement - np.median(engagement)])
#             self.base_mad = max(_robust_mad(within, eps=self.eps), 1e-3)

#             if self.debug:
#                 print(f"[SEG {self.segment_count:03d}] INIT | eeg_raw={eeg_raw:.4f} base_mad={self.base_mad:.4f}")
#             self.last_score = 0.0
#             self.last_details = {"eeg_raw": eeg_raw, "f1": f1, "f2": f2}
#             return (False, 0.0, self.last_details)

#         # warmup: pull baseline towards current faster
#         if self.segment_count <= self.warmup_segments:
#             self.base_mean = 0.5 * self.base_mean + 0.5 * eeg_raw
#             # estimate within-segment variability for baseline MAD smoothing
#             within_mad = max(_robust_mad(log_theta_alpha, eps=self.eps), 1e-3)
#             self.base_mad = 0.7 * self.base_mad + 0.3 * within_mad

#             if self.debug:
#                 print(
#                     f"[SEG {self.segment_count:03d}] WARMUP | "
#                     f"eeg_raw={eeg_raw:.4f} base_mean={self.base_mean:.4f} base_mad={self.base_mad:.4f}"
#                 )
#             self.last_score = 0.0
#             self.last_details = {"eeg_raw": eeg_raw, "f1": f1, "f2": f2}
#             return (False, 0.0, self.last_details)

#         # robust z-like score
#         eeg_z = (eeg_raw - self.base_mean) / (self.base_mad + self.eps)

#         # ---- RMSSD soft modifier (optional) ----
#         # NOTE: HRV direction is tricky (focus can lower RMSSD; calm can raise it).
#         # So we do NOT hard-gate by default. We just compute a bounded modifier.
#         rmssd_mod = 0.0
#         if self.use_rmssd and (rmssd_value is not None) and (rmssd_value > self.rmssd_min_valid):
#             rv = float(rmssd_value)
#             if self.base_rmssd is None:
#                 self.base_rmssd = rv
#                 self.base_rmssd_dev = 0.0
#             else:
#                 dev = abs(rv - self.base_rmssd)
#                 self.base_rmssd = (1 - self.rmssd_ema) * self.base_rmssd + self.rmssd_ema * rv
#                 self.base_rmssd_dev = (1 - self.rmssd_ema) * self.base_rmssd_dev + self.rmssd_ema * dev

#             # normalize deviation; clamp to [-1, +1] ish
#             scale = max(float(self.base_rmssd_dev), 1e-3)
#             rmssd_z = (rv - float(self.base_rmssd)) / scale
#             rmssd_mod = np.tanh(rmssd_z / 2.0)  # smooth bounded

#         # final focus score: EEG drives it, RMSSD nudges it
#         score = float(eeg_z + self.rmssd_weight * rmssd_mod)

#         # decision: "helpful for sustained attention" means score is sufficiently above baseline
#         is_helpful = score > self.thresh_z

#         if self.debug:
#             print(
#                 f"[SEG {self.segment_count:03d}] CHECK | "
#                 f"eeg_raw={eeg_raw:.4f} base={self.base_mean:.4f} mad={self.base_mad:.4f} "
#                 f"eeg_z={eeg_z:+.2f} rmssd_mod={rmssd_mod:+.2f} score={score:+.2f} helpful={is_helpful}"
#             )

#         # update baseline AFTER decision (slow drift)
#         a_ = self.ema
#         self.base_mean = (1 - a_) * self.base_mean + a_ * eeg_raw
#         # update baseline scale using within-segment MAD of main feature
#         within_mad = max(_robust_mad(log_theta_alpha, eps=self.eps), 1e-3)
#         self.base_mad = (1 - a_) * self.base_mad + a_ * within_mad

#         details = {
#             "score": score,
#             "helpful": is_helpful,
#             "eeg_raw": eeg_raw,
#             "eeg_z": float(eeg_z),
#             "f_log_theta_alpha": f1,
#             "f_engagement": f2,
#             "rmssd": float(rmssd_value) if rmssd_value is not None else None,
#             "rmssd_mod": float(rmssd_mod),
#             "base_mean": float(self.base_mean),
#             "base_mad": float(self.base_mad),
#         }

#         self.last_score = score
#         self.last_details = details
#         return (is_helpful, score, details)

# import numpy as np
# import pandas as pd
#code that kind of works


# def _scalarize(v):
#     if v is None:
#         return 0.0
#     if isinstance(v, (list, tuple, np.ndarray)):
#         if len(v) == 0:
#             return 0.0
#         return float(np.median(np.asarray(v, dtype=float)))
#     return float(v)


# def _robust_mad(x, eps=1e-9):
#     x = np.asarray(x, dtype=float)
#     med = np.median(x)
#     return float(np.median(np.abs(x - med)) + eps)


# class FocusDetector:
#     """
#     Sustained attention:
#       - theta ↑, alpha ↓  -> log(theta/alpha) ↑ (main feature)
#       - beta ambiguous -> small weight via engagement beta/(alpha+theta)

#     Decision is primarily EEG.
#     RMSSD is an optional small modifier, enabled only after HRV baseline stabilizes.
#     """

#     def __init__(
#         self,
#         warmup_segments=3,
#         ema=0.06,
#         thresh_z=0.4,
#         eps=1e-9,
#         debug=True,
#         w_log_theta_alpha=1.0,
#         w_engagement=0.20,
#         # RMSSD
#         use_rmssd=True,
#         rmssd_weight=0.08,          # MUCH smaller than before
#         rmssd_ema=0.02,             # slow baseline
#         rmssd_min_valid=1.0,
#         rmssd_min_history=4,        # require a few segments with rmssd before using it
#         rmssd_scale_floor=20.0  # prevents tiny dev blowing up z
#     ):
#         self.warmup_segments = warmup_segments
#         self.ema = float(ema)
#         self.thresh_z = float(thresh_z)
#         self.eps = float(eps)
#         self.debug = debug

#         self.w_log_theta_alpha = float(w_log_theta_alpha)
#         self.w_engagement = float(w_engagement)

#         self.use_rmssd = use_rmssd
#         self.rmssd_weight = float(rmssd_weight)
#         self.rmssd_ema = float(rmssd_ema)
#         self.rmssd_min_valid = float(rmssd_min_valid)
#         self.rmssd_min_history = int(rmssd_min_history)
#         self.rmssd_scale_floor = float(rmssd_scale_floor)

#         self.segment_count = 0

#         # EEG baseline
#         self.base_mean = None
#         self.base_mad = None

#         # RMSSD baseline
#         self.base_rmssd = None
#         self.base_rmssd_dev = None
#         self.rmssd_seen = 0  # how many segments had valid rmssd

#     def _get_series(self, df, col):
#         if col not in df.columns:
#             return np.zeros(len(df), dtype=float)
#         return np.array([_scalarize(v) for v in df[col].values], dtype=float)

#     def update_segment(self, df_eeg: pd.DataFrame, rmssd_value=None):
#         self.segment_count += 1

#         # support both cases
#         alpha = self._get_series(df_eeg, "alpha")
#         beta  = self._get_series(df_eeg, "beta")
#         theta = self._get_series(df_eeg, "theta")

#         if alpha.sum() == 0 and "Alpha" in df_eeg.columns:
#             alpha = self._get_series(df_eeg, "Alpha")
#         if beta.sum() == 0 and "Beta" in df_eeg.columns:
#             beta = self._get_series(df_eeg, "Beta")
#         if theta.sum() == 0 and "Theta" in df_eeg.columns:
#             theta = self._get_series(df_eeg, "Theta")

#         denom = alpha + beta + theta
#         valid = denom > 1e-9
#         if valid.sum() < 10:
#             if self.debug:
#                 print(f"[SEG {self.segment_count:03d}] no EEG signal")
#             return False, 0.0, {"reason": "no_signal"}

#         a = alpha[valid]
#         b = beta[valid]
#         t = theta[valid]

#         # main feature: theta/alpha
#         f_log_ta = float(np.median(np.log(t + self.eps) - np.log(a + self.eps)))


#         # secondary: engagement
#         f_eng = float(np.median((b + self.eps) / (a + t + self.eps)))

#         eeg_raw = self.w_log_theta_alpha * f_log_ta + self.w_engagement * f_eng

#         # init EEG baseline
#         if self.base_mean is None:
#             self.base_mean = eeg_raw
#             self.base_mad = max(_robust_mad(np.log(t + self.eps) - np.log(a + self.eps), eps=self.eps), 1e-3)
#             if self.debug:
#                 print(f"[SEG {self.segment_count:03d}] INIT | eeg_raw={eeg_raw:.4f} base_mad={self.base_mad:.4f}")
#             return False, 0.0, {"eeg_raw": eeg_raw, "f_log_theta_alpha": f_log_ta, "f_engagement": f_eng}

#         # warmup
#         if self.segment_count <= self.warmup_segments:
#             self.base_mean = 0.5 * self.base_mean + 0.5 * eeg_raw
#             within_mad = max(_robust_mad(np.log(t + self.eps) - np.log(a + self.eps), eps=self.eps), 1e-3)
#             self.base_mad = 0.7 * self.base_mad + 0.3 * within_mad
#             if self.debug:
#                 print(f"[SEG {self.segment_count:03d}] WARMUP | eeg_raw={eeg_raw:.4f} base_mean={self.base_mean:.4f} base_mad={self.base_mad:.4f}")
#             return False, 0.0, {"eeg_raw": eeg_raw, "f_log_theta_alpha": f_log_ta, "f_engagement": f_eng}

#         # EEG z
#         eeg_z = float((eeg_raw - self.base_mean) / (self.base_mad + self.eps))

#         # --- RMSSD modifier (safe version) ---
#         rmssd_mod = 0.0
#         if self.use_rmssd and rmssd_value is not None and rmssd_value > self.rmssd_min_valid:
#             rv = float(rmssd_value)

#             if self.base_rmssd is None:
#                 self.base_rmssd = rv
#                 self.base_rmssd_dev = 0.0
#                 self.rmssd_seen = 1
#             else:
#                 dev = abs(rv - self.base_rmssd)
#                 self.base_rmssd = (1 - self.rmssd_ema) * self.base_rmssd + self.rmssd_ema * rv
#                 self.base_rmssd_dev = (1 - self.rmssd_ema) * self.base_rmssd_dev + self.rmssd_ema * dev
#                 self.rmssd_seen += 1

#             # only start using rmssd after a bit of history
#             if self.rmssd_seen >= self.rmssd_min_history:
#                 scale = max(float(self.base_rmssd_dev), self.rmssd_scale_floor)
#                 rmssd_z = (rv - float(self.base_rmssd)) / scale
#                 # bounded but not saturating instantly
#                 rmssd_mod = float(np.clip(rmssd_z, -1.0, 1.0))

#         # final score: EEG dominates
#         score = float(eeg_z + self.rmssd_weight * rmssd_mod)
#         helpful = score > self.thresh_z

#         if self.debug:
#             print(
#                 f"[SEG {self.segment_count:03d}] CHECK | "
#                 f"eeg_raw={eeg_raw:.4f} base={self.base_mean:.4f} mad={self.base_mad:.4f} "
#                 f"eeg_z={eeg_z:+.2f} rmssd_mod={rmssd_mod:+.2f} score={score:+.2f} helpful={helpful}"
#             )

#         # update EEG baseline after decision
#         a_ = self.ema
#         self.base_mean = (1 - a_) * self.base_mean + a_ * eeg_raw
#         within_mad = max(_robust_mad(np.log(t + self.eps) - np.log(a + self.eps), eps=self.eps), 1e-3)
#         self.base_mad = (1 - a_) * self.base_mad + a_ * within_mad

#         details = {
#             "score": score,
#             "helpful": helpful,
#             "eeg_raw": eeg_raw,
#             "eeg_z": eeg_z,
#             "f_log_theta_alpha": f_log_ta,
#             "f_engagement": f_eng,
#             "rmssd": float(rmssd_value) if rmssd_value is not None else None,
#             "rmssd_mod": rmssd_mod,
#             "base_mean": float(self.base_mean),
#             "base_mad": float(self.base_mad),
#             "rmssd_seen": self.rmssd_seen,
#             "base_rmssd": float(self.base_rmssd) if self.base_rmssd is not None else None,
#             "base_rmssd_dev": float(self.base_rmssd_dev) if self.base_rmssd_dev is not None else None,
#         }
#         return helpful, score, details


# import numpy as np
# import pandas as pd
#doesnt work, donßt know why

# def _scalarize(v):
#     if v is None:
#         return 0.0
#     if isinstance(v, (list, tuple, np.ndarray)):
#         if len(v) == 0:
#             return 0.0
#         return float(np.median(np.asarray(v, dtype=float)))
#     return float(v)


# def _robust_mad(x, eps=1e-9):
#     x = np.asarray(x, dtype=float)
#     if x.size == 0:
#         return eps
#     med = np.median(x)
#     return float(np.median(np.abs(x - med)) + eps)


# class FocusDetector:
#     """
#     Sustained attention detector.

#     EEG:
#       - theta ↑, alpha ↓  -> log(theta / alpha) ↑   (main signal)
#       - beta ambiguous    -> weak engagement proxy

#     HRV:
#       - RMSSD is only a *small modifier*
#       - ignored until stable
#     """

#     def __init__(
#         self,
#         warmup_segments=3,
#         ema_mean=0.06,
#         ema_scale=0.08,
#         smooth_ema=0.25,
#         seg_thresh_z=1.0,
#         sustain_on=1.0,
#         sustain_off=0.4,
#         min_on_segments=2,
#         eps=1e-9,
#         debug=True,
#         # weights
#         w_log_theta_alpha=1.0,
#         w_engagement=0.15,
#         # RMSSD
#         use_rmssd=True,
#         rmssd_weight=0.12,
#         rmssd_ema=0.02,
#         rmssd_min_history=4,
#         rmssd_scale_floor=8.0,
#     ):
#         self.warmup_segments = warmup_segments
#         self.ema_mean = ema_mean
#         self.ema_scale = ema_scale
#         self.smooth_ema = smooth_ema
#         self.seg_thresh_z = seg_thresh_z
#         self.sustain_on = sustain_on
#         self.sustain_off = sustain_off
#         self.min_on_segments = min_on_segments
#         self.eps = eps
#         self.debug = debug

#         self.w_log_theta_alpha = w_log_theta_alpha
#         self.w_engagement = w_engagement

#         self.use_rmssd = use_rmssd
#         self.rmssd_weight = rmssd_weight
#         self.rmssd_ema = rmssd_ema
#         self.rmssd_min_history = rmssd_min_history
#         self.rmssd_scale_floor = rmssd_scale_floor

#         self.segment_count = 0

#         # EEG baseline
#         self.base_mean = None
#         self.base_scale = None

#         # sustained state
#         self.smooth_score = 0.0
#         self.on_streak = 0
#         self.is_sustained = False

#         # RMSSD baseline
#         self.base_rmssd = None
#         self.base_rmssd_dev = None
#         self.rmssd_seen = 0

#     def _get_series(self, df, col):
#         if col not in df.columns:
#             return np.zeros(len(df))
#         return np.array([_scalarize(v) for v in df[col].values])

#     def update_segment(self, df_eeg: pd.DataFrame, rmssd_value=None):
#         self.segment_count += 1

#         # --- extract bands ---
#         alpha = self._get_series(df_eeg, "alpha") or self._get_series(df_eeg, "Alpha")
#         beta  = self._get_series(df_eeg, "beta")  or self._get_series(df_eeg, "Beta")
#         theta = self._get_series(df_eeg, "theta") or self._get_series(df_eeg, "Theta")

#         denom = alpha + beta + theta
#         valid = denom > 1e-9
#         if valid.sum() < 10:
#             return False, self.smooth_score, 0.0, {"reason": "no_signal"}

#         a = alpha[valid]
#         b = beta[valid]
#         t = theta[valid]

#         # --- EEG features ---
#         log_ta = np.log(t + self.eps) - np.log(a + self.eps)
#         f_log_ta = float(np.median(log_ta))
#         f_eng = float(np.median((b + self.eps) / (a + t + self.eps)))

#         eeg_raw = (
#             self.w_log_theta_alpha * f_log_ta +
#             self.w_engagement * f_eng
#         )

#         within_scale = max(_robust_mad(log_ta), 1e-3)

#         # --- init ---
#         if self.base_mean is None:
#             self.base_mean = eeg_raw
#             self.base_scale = within_scale
#             if self.debug:
#                 print(f"[SEG {self.segment_count:03d}] INIT | eeg_raw={eeg_raw:.4f}")
#             return False, 0.0, 0.0, {"eeg_raw": eeg_raw}

#         # --- warmup ---
#         if self.segment_count <= self.warmup_segments:
#             self.base_mean = 0.5 * self.base_mean + 0.5 * eeg_raw
#             self.base_scale = 0.7 * self.base_scale + 0.3 * within_scale
#             if self.debug:
#                 print(f"[SEG {self.segment_count:03d}] WARMUP | eeg_raw={eeg_raw:.4f}")
#             return False, 0.0, 0.0, {"eeg_raw": eeg_raw}

#         # --- EEG z-score ---
#         eeg_z = (eeg_raw - self.base_mean) / (self.base_scale + self.eps)

#         # --- RMSSD modifier ---
#         rmssd_mod = 0.0
#         if self.use_rmssd and rmssd_value is not None:
#             rv = float(rmssd_value)
#             if self.base_rmssd is None:
#                 self.base_rmssd = rv
#                 self.base_rmssd_dev = 0.0
#                 self.rmssd_seen = 1
#             else:
#                 dev = abs(rv - self.base_rmssd)
#                 self.base_rmssd = (1 - self.rmssd_ema) * self.base_rmssd + self.rmssd_ema * rv
#                 self.base_rmssd_dev = (1 - self.rmssd_ema) * self.base_rmssd_dev + self.rmssd_ema * dev
#                 self.rmssd_seen += 1

#             if self.rmssd_seen >= self.rmssd_min_history:
#                 scale = max(self.base_rmssd_dev, self.rmssd_scale_floor)
#                 rmssd_mod = np.clip((rv - self.base_rmssd) / scale, -1.0, 1.0)

#         # --- scores ---
#         seg_score = eeg_z + self.rmssd_weight * rmssd_mod
#         self.smooth_score = (
#             (1 - self.smooth_ema) * self.smooth_score +
#             self.smooth_ema * seg_score
#         )

#         # --- sustained logic ---
#         if seg_score >= self.seg_thresh_z:
#             self.on_streak += 1
#         else:
#             self.on_streak = 0

#         if not self.is_sustained:
#             if self.on_streak >= self.min_on_segments and self.smooth_score >= self.sustain_on:
#                 self.is_sustained = True
#         else:
#             if self.smooth_score <= self.sustain_off:
#                 self.is_sustained = False

#         helpful = self.is_sustained

#         if self.debug:
#             print(
#                 f"[SEG {self.segment_count:03d}] CHECK | "
#                 f"eeg_z={eeg_z:+.2f} rmssd_mod={rmssd_mod:+.2f} "
#                 f"seg={seg_score:+.2f} smooth={self.smooth_score:+.2f} "
#                 f"streak={self.on_streak} helpful={helpful}"
#             )

#         # --- update baseline ---
#         self.base_mean = (1 - self.ema_mean) * self.base_mean + self.ema_mean * eeg_raw
#         self.base_scale = (1 - self.ema_scale) * self.base_scale + self.ema_scale * within_scale

#         details = {
#             "eeg_raw": eeg_raw,
#             "eeg_z": eeg_z,
#             "seg_score": seg_score,
#             "smooth_score": self.smooth_score,
#             "rmssd": rmssd_value,
#             "rmssd_mod": rmssd_mod,
#             "base_mean": self.base_mean,
#             "base_scale": self.base_scale,
#             "on_streak": self.on_streak,
#         }

#         return helpful, self.smooth_score, seg_score, details

# import numpy as np
# import pandas as pd


# def _scalarize(v):
#     if v is None:
#         return 0.0
#     if isinstance(v, (list, tuple, np.ndarray)):
#         if len(v) == 0:
#             return 0.0
#         return float(np.median(np.asarray(v, dtype=float)))
#     return float(v)


# def _robust_mad(x, eps=1e-9):
#     x = np.asarray(x, dtype=float)
#     med = np.median(x)
#     return float(np.median(np.abs(x - med)) + eps)


# class FocusDetector:
#     """
#     Sustained attention (per your research):
#       - theta ↑, alpha ↓  -> log(theta/alpha) ↑ (main feature)
#       - beta ambiguous -> small weight via engagement beta/(alpha+theta)

#     Decision is primarily EEG.
#     RMSSD is an optional small modifier, enabled only after HRV baseline stabilizes.

#     Adds within-segment stability gate (within_mad):
#       - measures how "noisy" log(theta/alpha) is inside the segment
#       - if much noisier than its own baseline, score is downweighted (not hard rejected)
#     """

#     def __init__(
#         self,
#         warmup_segments=3,
#         ema=0.06,
#         thresh_z=0.4,
#         eps=1e-9,
#         debug=True,
#         w_log_theta_alpha=1.0,
#         w_engagement=0.20,
#         # RMSSD
#         use_rmssd=True,
#         rmssd_weight=0.08,
#         rmssd_ema=0.02,
#         rmssd_min_valid=1.0,
#         rmssd_min_history=4,
#         rmssd_scale_floor=20.0,
#         # within-segment stability (artifact gate)
#         within_ema=0.05,
#         within_warmup=3,
#         within_ratio_bad=3.0,     # ratio: within_mad / base_within_mad
#         within_penalty=0.60,      # max shrink when ratio hits "bad" (0..1)
#         within_floor=1e-3,
#         within_clip_pct=(5, 95),  # clip log(theta/alpha) inside segment to reduce 1-sample spikes
#     ):
#         self.warmup_segments = warmup_segments
#         self.ema = float(ema)
#         self.thresh_z = float(thresh_z)
#         self.eps = float(eps)
#         self.debug = debug

#         self.w_log_theta_alpha = float(w_log_theta_alpha)
#         self.w_engagement = float(w_engagement)

#         self.use_rmssd = use_rmssd
#         self.rmssd_weight = float(rmssd_weight)
#         self.rmssd_ema = float(rmssd_ema)
#         self.rmssd_min_valid = float(rmssd_min_valid)
#         self.rmssd_min_history = int(rmssd_min_history)
#         self.rmssd_scale_floor = float(rmssd_scale_floor)

#         self.within_ema = float(within_ema)
#         self.within_warmup = int(within_warmup)
#         self.within_ratio_bad = float(within_ratio_bad)
#         self.within_penalty = float(within_penalty)
#         self.within_floor = float(within_floor)
#         self.within_clip_pct = within_clip_pct

#         self.segment_count = 0

#         # EEG baseline
#         self.base_mean = None
#         self.base_mad = None

#         # within-segment baseline (stability)
#         self.base_within_mad = None

#         # RMSSD baseline
#         self.base_rmssd = None
#         self.base_rmssd_dev = None
#         self.rmssd_seen = 0

#     def _get_series(self, df, col):
#         if col not in df.columns:
#             return np.zeros(len(df), dtype=float)
#         return np.array([_scalarize(v) for v in df[col].values], dtype=float)

#     def update_segment(self, df_eeg: pd.DataFrame, rmssd_value=None):
#         self.segment_count += 1

#         # support both cases
#         alpha = self._get_series(df_eeg, "alpha")
#         beta  = self._get_series(df_eeg, "beta")
#         theta = self._get_series(df_eeg, "theta")

#         if alpha.sum() == 0 and "Alpha" in df_eeg.columns:
#             alpha = self._get_series(df_eeg, "Alpha")
#         if beta.sum() == 0 and "Beta" in df_eeg.columns:
#             beta = self._get_series(df_eeg, "Beta")
#         if theta.sum() == 0 and "Theta" in df_eeg.columns:
#             theta = self._get_series(df_eeg, "Theta")

#         denom = alpha + beta + theta
#         valid = denom > 1e-9
#         if valid.sum() < 10:
#             if self.debug:
#                 print(f"[SEG {self.segment_count:03d}] no EEG signal")
#             return False, 0.0, {"reason": "no_signal"}

#         a = alpha[valid]
#         b = beta[valid]
#         t = theta[valid]

#         # ---------- main feature + within-segment stability ----------
#         log_ta = np.log(t + self.eps) - np.log(a + self.eps)

#         # clip inside-segment spikes (helps when you get a single crazy sample)
#         p_lo, p_hi = self.within_clip_pct
#         lo, hi = np.percentile(log_ta, [p_lo, p_hi])
#         log_ta_clip = np.clip(log_ta, lo, hi)

#         f_log_ta = float(np.median(log_ta_clip))
#         within_mad = max(_robust_mad(log_ta_clip, eps=self.eps), self.within_floor)

#         # secondary: engagement
#         f_eng = float(np.median((b + self.eps) / (a + t + self.eps)))

#         eeg_raw = self.w_log_theta_alpha * f_log_ta + self.w_engagement * f_eng

#         # ---------- init EEG baseline ----------
#         if self.base_mean is None:
#             self.base_mean = eeg_raw
#             self.base_mad = within_mad
#             self.base_within_mad = within_mad
#             if self.debug:
#                 print(
#                     f"[SEG {self.segment_count:03d}] INIT | "
#                     f"eeg_raw={eeg_raw:.4f} base_mad={self.base_mad:.4f} within_mad={within_mad:.4f}"
#                 )
#             return False, 0.0, {
#                 "eeg_raw": eeg_raw,
#                 "f_log_theta_alpha": f_log_ta,
#                 "f_engagement": f_eng,
#                 "within_mad": within_mad,
#             }

#         # ---------- warmup ----------
#         if self.segment_count <= self.warmup_segments:
#             self.base_mean = 0.5 * self.base_mean + 0.5 * eeg_raw
#             self.base_mad  = 0.7 * self.base_mad  + 0.3 * within_mad

#             if self.base_within_mad is None:
#                 self.base_within_mad = within_mad
#             else:
#                 self.base_within_mad = 0.7 * self.base_within_mad + 0.3 * within_mad

#             if self.debug:
#                 print(
#                     f"[SEG {self.segment_count:03d}] WARMUP | "
#                     f"eeg_raw={eeg_raw:.4f} base_mean={self.base_mean:.4f} "
#                     f"base_mad={self.base_mad:.4f} within_mad={within_mad:.4f} base_within={self.base_within_mad:.4f}"
#                 )
#             return False, 0.0, {
#                 "eeg_raw": eeg_raw,
#                 "f_log_theta_alpha": f_log_ta,
#                 "f_engagement": f_eng,
#                 "within_mad": within_mad,
#                 "base_within_mad": float(self.base_within_mad) if self.base_within_mad is not None else None,
#             }

#         # ---------- EEG z ----------
#         eeg_z = float((eeg_raw - self.base_mean) / (self.base_mad + self.eps))

#         # ---------- RMSSD modifier (safe version) ----------
#         rmssd_mod = 0.0
#         if self.use_rmssd and rmssd_value is not None and rmssd_value > self.rmssd_min_valid:
#             rv = float(rmssd_value)

#             if self.base_rmssd is None:
#                 self.base_rmssd = rv
#                 self.base_rmssd_dev = 0.0
#                 self.rmssd_seen = 1
#             else:
#                 dev = abs(rv - self.base_rmssd)
#                 self.base_rmssd = (1 - self.rmssd_ema) * self.base_rmssd + self.rmssd_ema * rv
#                 self.base_rmssd_dev = (1 - self.rmssd_ema) * self.base_rmssd_dev + self.rmssd_ema * dev
#                 self.rmssd_seen += 1

#             if self.rmssd_seen >= self.rmssd_min_history:
#                 scale = max(float(self.base_rmssd_dev), self.rmssd_scale_floor)
#                 rmssd_z = (rv - float(self.base_rmssd)) / scale
#                 rmssd_mod = float(np.clip(rmssd_z, -1.0, 1.0))

#         # ---------- final score (EEG dominates) ----------
#         score = float(eeg_z + self.rmssd_weight * rmssd_mod)

#         # ---------- within-segment stability downweight ----------
#         within_ratio = None
#         stability = 1.0

#         if self.base_within_mad is not None and self.segment_count > (self.warmup_segments + self.within_warmup):
#             within_ratio = float(within_mad / (self.base_within_mad + self.eps))

#             # smooth shrink from ratio=1 -> 1.0, ratio=within_ratio_bad -> (1-within_penalty)
#             x = (within_ratio - 1.0) / max(self.within_ratio_bad - 1.0, 1e-6)
#             shrink = 1.0 - self.within_penalty * float(np.clip(x, 0.0, 1.0))
#             stability = float(np.clip(shrink, 0.0, 1.0))
#             score *= stability

#         helpful = score > self.thresh_z

#         if self.debug:
#             print(
#                 f"[SEG {self.segment_count:03d}] CHECK | "
#                 f"eeg_raw={eeg_raw:.4f} base={self.base_mean:.4f} mad={self.base_mad:.4f} "
#                 f"eeg_z={eeg_z:+.2f} rmssd_mod={rmssd_mod:+.2f} "
#                 f"within_mad={within_mad:.4f} base_within={self.base_within_mad:.4f} "
#                 f"within_ratio={(within_ratio if within_ratio is not None else 'na')} "
#                 f"stability={stability:.2f} score={score:+.2f} helpful={helpful}"
#             )

#         # ---------- update baselines AFTER decision ----------
#         a_ = self.ema
#         self.base_mean = (1 - a_) * self.base_mean + a_ * eeg_raw
#         self.base_mad  = (1 - a_) * self.base_mad  + a_ * within_mad

#         w_ = self.within_ema
#         self.base_within_mad = (1 - w_) * self.base_within_mad + w_ * within_mad

#         details = {
#             "score": score,
#             "helpful": helpful,
#             "eeg_raw": eeg_raw,
#             "eeg_z": eeg_z,
#             "f_log_theta_alpha": f_log_ta,
#             "f_engagement": f_eng,
#             "rmssd": float(rmssd_value) if rmssd_value is not None else None,
#             "rmssd_mod": rmssd_mod,
#             "within_mad": float(within_mad),
#             "base_within_mad": float(self.base_within_mad) if self.base_within_mad is not None else None,
#             "within_ratio": float(within_ratio) if within_ratio is not None else None,
#             "stability": float(stability),
#             "base_mean": float(self.base_mean),
#             "base_mad": float(self.base_mad),
#             "rmssd_seen": self.rmssd_seen,
#             "base_rmssd": float(self.base_rmssd) if self.base_rmssd is not None else None,
#             "base_rmssd_dev": float(self.base_rmssd_dev) if self.base_rmssd_dev is not None else None,
#         }
#         return helpful, score, details



# import numpy as np
# import pandas as pd


# def _scalarize(v):
#     if v is None:
#         return 0.0
#     if isinstance(v, (list, tuple, np.ndarray)):
#         if len(v) == 0:
#             return 0.0
#         return float(np.median(np.asarray(v, dtype=float)))
#     return float(v)


# def _robust_mad(x, eps=1e-9):
#     x = np.asarray(x, dtype=float)
#     med = np.median(x)
#     return float(np.median(np.abs(x - med)) + eps)


# class FocusDetector:
#     """
#     Sustained attention:
#       - theta ↑, alpha ↓  -> log(theta/alpha) ↑ (main feature)
#       - beta ambiguous -> small weight via engagement beta/(alpha+theta)

#     Decision is primarily EEG.
#     RMSSD is an optional small modifier, enabled only after HRV baseline stabilizes.

#     Adds within-segment stability gate (within_mad):
#       - measures how "noisy" log(theta/alpha) is inside the segment
#       - if much noisier than its own baseline, score is downweighted (not hard rejected)
#     """

#     def __init__(
#         self,
#         warmup_segments=3,
#         ema=0.06,
#         thresh_z=0.4,
#         eps=1e-9,
#         debug=True,
#         w_log_theta_alpha=1.0,
#         w_engagement=0.20,
#         # RMSSD
#         use_rmssd=True,
#         rmssd_weight=0.08,
#         rmssd_ema=0.02,
#         rmssd_min_valid=1.0,
#         rmssd_min_history=4,
#         rmssd_scale_floor=20.0,
#         # within-segment stability (artifact gate)
#         within_ema=0.05,
#         within_warmup=3,
#         within_ratio_bad=3.0,     # ratio: within_mad / base_within_mad
#         within_penalty=0.60,      # max shrink when ratio hits "bad" (0..1)
#         within_floor=1e-3,
#         within_clip_pct=(5, 95),  # clip log(theta/alpha) inside segment to reduce 1-sample spikes

#         # NEW/CHANGED: robust init for within baseline
#         within_init_n=6,          # collect first N within_mad and take median

#     ):
#         self.warmup_segments = warmup_segments
#         self.ema = float(ema)
#         self.thresh_z = float(thresh_z)
#         self.eps = float(eps)
#         self.debug = debug

#         self.w_log_theta_alpha = float(w_log_theta_alpha)
#         self.w_engagement = float(w_engagement)

#         self.use_rmssd = use_rmssd
#         self.rmssd_weight = float(rmssd_weight)
#         self.rmssd_ema = float(rmssd_ema)
#         self.rmssd_min_valid = float(rmssd_min_valid)
#         self.rmssd_min_history = int(rmssd_min_history)
#         self.rmssd_scale_floor = float(rmssd_scale_floor)

#         self.within_ema = float(within_ema)
#         self.within_warmup = int(within_warmup)
#         self.within_ratio_bad = float(within_ratio_bad)
#         self.within_penalty = float(within_penalty)
#         self.within_floor = float(within_floor)
#         self.within_clip_pct = within_clip_pct

#         # NEW/CHANGED
#         self.within_init_n = int(within_init_n)
#         self._within_init_hist = []  # store early within_mad samples until median baseline is set

#         self.segment_count = 0

#         # EEG baseline
#         self.base_mean = None
#         self.base_mad = None

#         # within-segment baseline (stability)
#         self.base_within_mad = None

#         # RMSSD baseline
#         self.base_rmssd = None
#         self.base_rmssd_dev = None
#         self.rmssd_seen = 0
#         self._rmssd_init_buf = []

#     def _get_series(self, df, col):
#         if col not in df.columns:
#             return np.zeros(len(df), dtype=float)
#         return np.array([_scalarize(v) for v in df[col].values], dtype=float)

#     def update_segment(self, df_eeg: pd.DataFrame, rmssd_value=None):
#         self.segment_count += 1

#         alpha = self._get_series(df_eeg, "alpha")
#         beta  = self._get_series(df_eeg, "beta")
#         theta = self._get_series(df_eeg, "theta")

#         if alpha.sum() == 0 and "Alpha" in df_eeg.columns:
#             alpha = self._get_series(df_eeg, "Alpha")
#         if beta.sum() == 0 and "Beta" in df_eeg.columns:
#             beta = self._get_series(df_eeg, "Beta")
#         if theta.sum() == 0 and "Theta" in df_eeg.columns:
#             theta = self._get_series(df_eeg, "Theta")

#         denom = alpha + beta + theta
#         valid = denom > 1e-9
#         if valid.sum() < 10:
#             if self.debug:
#                 print(f"[SEG {self.segment_count:03d}] no EEG signal")
#             return False, 0.0, {"reason": "no_signal"}

#         a = alpha[valid]
#         b = beta[valid]
#         t = theta[valid]

#         # ---------- main feature + within-segment stability ----------
#         log_ta = np.log(t + self.eps) - np.log(a + self.eps)

#         p_lo, p_hi = self.within_clip_pct
#         lo, hi = np.percentile(log_ta, [p_lo, p_hi])
#         log_ta_clip = np.clip(log_ta, lo, hi)

#         f_log_ta = float(np.median(log_ta_clip))
#         within_mad = max(_robust_mad(log_ta_clip, eps=self.eps), self.within_floor)

#         f_eng = float(np.median((b + self.eps) / (a + t + self.eps)))
#         eeg_raw = self.w_log_theta_alpha * f_log_ta + self.w_engagement * f_eng

#         # ---------- init EEG baseline ----------
#         if self.base_mean is None:
#             self.base_mean = eeg_raw
#             self.base_mad = within_mad

#             # NEW/CHANGED: start collecting within_mad history
#             self._within_init_hist = [within_mad]
#             self.base_within_mad = None  # will be set to median later

#             if self.debug:
#                 print(
#                     f"[SEG {self.segment_count:03d}] INIT | "
#                     f"eeg_raw={eeg_raw:.4f} base_mad={self.base_mad:.4f} within_mad={within_mad:.4f}"
#                 )
#             return False, 0.0, {
#                 "eeg_raw": eeg_raw,
#                 "f_log_theta_alpha": f_log_ta,
#                 "f_engagement": f_eng,
#                 "within_mad": within_mad,
#             }

#         # ---------- warmup ----------
#         if self.segment_count <= self.warmup_segments:
#             self.base_mean = 0.5 * self.base_mean + 0.5 * eeg_raw
#             self.base_mad  = 0.7 * self.base_mad  + 0.3 * within_mad

#             # NEW/CHANGED: collect within_mad, set base_within_mad as median once ready
#             if self.base_within_mad is None:
#                 self._within_init_hist.append(within_mad)
#                 if len(self._within_init_hist) >= self.within_init_n:
#                     self.base_within_mad = float(np.median(np.asarray(self._within_init_hist, dtype=float)))
#             else:
#                 # if already set, you can still keep it gently adapting during warmup
#                 self.base_within_mad = 0.7 * self.base_within_mad + 0.3 * within_mad

#             if self.debug:
#                 bw = self.base_within_mad if self.base_within_mad is not None else float("nan")
#                 print(
#                     f"[SEG {self.segment_count:03d}] WARMUP | "
#                     f"eeg_raw={eeg_raw:.4f} base_mean={self.base_mean:.4f} "
#                     f"base_mad={self.base_mad:.4f} within_mad={within_mad:.4f} base_within={bw:.4f}"
#                 )
#             return False, 0.0, {
#                 "eeg_raw": eeg_raw,
#                 "f_log_theta_alpha": f_log_ta,
#                 "f_engagement": f_eng,
#                 "within_mad": within_mad,
#                 "base_within_mad": float(self.base_within_mad) if self.base_within_mad is not None else None,
#             }

#         # ---------- EEG z ----------
#         eeg_z = float((eeg_raw - self.base_mean) / (self.base_mad + self.eps))

# # ---------- RMSSD modifier (safe + sanity guard + bootstrap baseline) ----------
#         rmssd_mod = 0.0
#         if self.use_rmssd and rmssd_value is not None and rmssd_value > self.rmssd_min_valid:
#             rv = float(rmssd_value)

#             # ---- Bootstrap: build a robust baseline from the first few RMSSD values ----
#             if self.base_rmssd is None or self.rmssd_seen < self.rmssd_min_history:
#                 self._rmssd_init_buf.append(rv)
#                 # keep it bounded just in case
#                 if len(self._rmssd_init_buf) > self.rmssd_min_history:
#                     self._rmssd_init_buf = self._rmssd_init_buf[-self.rmssd_min_history:]

#                 buf = np.asarray(self._rmssd_init_buf, dtype=float)
#                 self.base_rmssd = float(np.median(buf))
#                 # robust variability estimate
#                 self.base_rmssd_dev = float(np.median(np.abs(buf - self.base_rmssd)) + self.eps)
#                 self.rmssd_seen = len(self._rmssd_init_buf)

#                 # don't use RMSSD yet during bootstrap (keeps it predictable)
#                 rmssd_mod = 0.0

#             else:
#                 # ---- Option B: sanity guard against crazy jumps (after baseline is stable) ----
#                 scale_now = max(float(self.base_rmssd_dev), self.rmssd_scale_floor)

#                 # if it’s way off baseline -> ignore RMSSD for this segment
#                 if abs(rv - float(self.base_rmssd)) > 3.0 * scale_now:
#                     rmssd_mod = 0.0
#                 else:
#                     # update baseline normally
#                     dev = abs(rv - self.base_rmssd)
#                     self.base_rmssd = (1 - self.rmssd_ema) * self.base_rmssd + self.rmssd_ema * rv
#                     self.base_rmssd_dev = (1 - self.rmssd_ema) * self.base_rmssd_dev + self.rmssd_ema * dev

#                     scale = max(float(self.base_rmssd_dev), self.rmssd_scale_floor)
#                     rmssd_z = (rv - float(self.base_rmssd)) / scale
#                     rmssd_mod = float(np.clip(rmssd_z, -1.0, 1.0))

#         score = float(eeg_z + self.rmssd_weight * rmssd_mod)

#         # ---------- within-segment stability downweight ----------
#         within_ratio = None
#         stability = 1.0

#         # NEW/CHANGED: if base_within_mad isn't set yet (because within_init_n > warmup_segments),
#         # set it now from whatever we collected so far.
#         if self.base_within_mad is None and len(self._within_init_hist) > 0:
#             self.base_within_mad = float(np.median(np.asarray(self._within_init_hist, dtype=float)))

#         if self.base_within_mad is not None and self.segment_count > (self.warmup_segments + self.within_warmup):
#             within_ratio = float(within_mad / (self.base_within_mad + self.eps))
#             x = (within_ratio - 1.0) / max(self.within_ratio_bad - 1.0, 1e-6)
#             shrink = 1.0 - self.within_penalty * float(np.clip(x, 0.0, 1.0))
#             stability = float(np.clip(shrink, 0.0, 1.0))
#             score *= stability

#         helpful = score > self.thresh_z

#         if self.debug:
#             bw = self.base_within_mad if self.base_within_mad is not None else float("nan")
#             print(
#                 f"[SEG {self.segment_count:03d}] CHECK | "
#                 f"eeg_raw={eeg_raw:.4f} base={self.base_mean:.4f} mad={self.base_mad:.4f} "
#                 f"eeg_z={eeg_z:+.2f} rmssd_mod={rmssd_mod:+.2f} "
#                 f"within_mad={within_mad:.4f} base_within={bw:.4f} "
#                 f"within_ratio={(within_ratio if within_ratio is not None else 'na')} "
#                 f"stability={stability:.2f} score={score:+.2f} helpful={helpful}"
#             )

#         # ---------- update baselines AFTER decision ----------
#         a_ = self.ema
#         self.base_mean = (1 - a_) * self.base_mean + a_ * eeg_raw
#         self.base_mad  = (1 - a_) * self.base_mad  + a_ * within_mad

#         # NEW/CHANGED: only EMA-update within baseline after it was robustly initialized
#         if self.base_within_mad is not None:
#             w_ = self.within_ema
#             self.base_within_mad = (1 - w_) * self.base_within_mad + w_ * within_mad

#         details = {
#             "score": score,
#             "helpful": helpful,
#             "eeg_raw": eeg_raw,
#             "eeg_z": eeg_z,
#             "f_log_theta_alpha": f_log_ta,
#             "f_engagement": f_eng,
#             "rmssd": float(rmssd_value) if rmssd_value is not None else None,
#             "rmssd_mod": rmssd_mod,
#             "within_mad": float(within_mad),
#             "base_within_mad": float(self.base_within_mad) if self.base_within_mad is not None else None,
#             "within_ratio": float(within_ratio) if within_ratio is not None else None,
#             "stability": float(stability),
#             "base_mean": float(self.base_mean),
#             "base_mad": float(self.base_mad),
#             "rmssd_seen": self.rmssd_seen,
#             "base_rmssd": float(self.base_rmssd) if self.base_rmssd is not None else None,
#             "base_rmssd_dev": float(self.base_rmssd_dev) if self.base_rmssd_dev is not None else None,
#         }
#         return helpful, score, details

import numpy as np
import pandas as pd
from processing.states.focus_logging import FocusRunLogger

def _scalarize(v):
    if v is None:
        return np.nan
    if isinstance(v, (list, tuple, np.ndarray)):
        print("was given as a list")
        if len(v) == 0:
            return np.nan
        return float(np.median(np.asarray(v, dtype=float)))
    return float(v)

def _linear_slope(y):
    """Slope of y over sample index (simple least squares)."""
    """ Takes an array without nan values"""
    #maybe adjust the len of x, due to nan values in y. But there shouldnßt be any nanvalues in y. 
    y = np.asarray(y, dtype=float)
    if not np.isfinite(y).all():
        print("NanValues in y array, linear slope")
        return 0.0
    n = len(y)
    if n < 5:
        return 0.0
    x = np.arange(n, dtype=float)
    x -= x.mean()
    y -= y.mean()
    denom = np.dot(x, x)
    if denom < 1e-12:
        return 0.0
    return float(np.dot(x, y) / denom)

class FocusDetector:
    """
    Minimal MVP:
      - feature x = median(log(theta/alpha)) within segment
      - optional slope of log(theta/alpha) within segment
      - compare to previous segment (no long baseline)
      - optional RMSSD delta (sanity-guarded)
    """

    def __init__(
        self,
        eps=1e-9,
        use_slope=True,
        use_rmssd=True,
        # weights (keep interpretable)
        w_delta=1.0,
        w_slope=0.3,
        w_rmssd=0.01,     # RMSSD is in ms, so weight is small
        # thresholds
        thresh=0.02,      # start small; tune with data
        # RMSSD sanity
        rmssd_min_valid=5.0,
        rmssd_max_jump=80.0,  # ms jump vs previous -> ignore
        debug=True,
    ):
        self.eps = float(eps)
        self.use_slope = bool(use_slope)
        self.use_rmssd = bool(use_rmssd)

        self.w_delta = float(w_delta)
        self.w_slope = float(w_slope)
        self.w_rmssd = float(w_rmssd)

        self.thresh = float(thresh)

        self.rmssd_min_valid = float(rmssd_min_valid)
        self.rmssd_max_jump = float(rmssd_max_jump)

        self.debug = debug

        # state (previous segment)
        self.prev_x = None
        self.prev_slope = None
        self.prev_rmssd = None
        self.segment_count = 0
        self.history = []
        self.logger = FocusRunLogger()


    def _get_series(self, df, col):
        if col not in df.columns:
            return np.zeros(len(df), dtype=float)
        return np.array([_scalarize(v) for v in df[col].values], dtype=float)

    def update_segment(self, df_eeg: pd.DataFrame, rmssd_value=None, track_id=None, track_name=None, progress_ms=None, duration_ms=None, t_wall=None,
    ):
            print("got to update segment")
            self.segment_count += 1

            alpha = self._get_series(df_eeg, "alpha")
            theta = self._get_series(df_eeg, "theta") 
            print("got alpha and theta", alpha, theta)
            if alpha is None or theta is None:
                return False, 0.0, {"reason": "missing_columns"}

            valid = np.isfinite(alpha) & np.isfinite(theta) & ((alpha + theta) > 1e-9)
            if valid.sum() < 10:
                return False, 0.0, {"reason": "no_signal"}
            #boolean array, sorting for valid data
            a = alpha[valid]
            t = theta[valid]

            # per-sample feature
            #get ratio of theta to alpha
            log_ta = np.log(t + self.eps) - np.log(a + self.eps)

            # segment stats
            x = float(np.median(log_ta))
            slope = _linear_slope(log_ta) if self.use_slope else 0.0

            # RMSSD delta with sanity guard
            rmssd_delta = 0.0
            rmssd_used = False

            if self.use_rmssd and rmssd_value is not None and rmssd_value > self.rmssd_min_valid:
                rv = float(rmssd_value)
                if self.prev_rmssd is not None and abs(rv - self.prev_rmssd) <= self.rmssd_max_jump:
                    rmssd_delta = rv - self.prev_rmssd
                    rmssd_used = True
                self.prev_rmssd = rv  # update prev regardless (keeps continuity)

            # if first segment: just store and return neutral
            if self.prev_x is None:
                self.prev_x = x
                self.prev_slope = slope

                # log with dx/ds unknown
                self.logger.log_segment(
                    segment_idx=self.segment_count,
                    a=a, t=t, log_ta=log_ta,
                    x=x, slope=slope,
                    dx=None, ds=None,
                    rmssd=rmssd_value,
                    rmssd_delta=0.0,
                    score=0.0,
                    focused=False,
                    track_id=track_id,
                    track_name=track_name,
                    progress_ms=progress_ms,
                    duration_ms=duration_ms,
                    t_wall=t_wall,
                )

                return False, 0.0, {"x": x, "slope": slope, "rmssd": rmssd_value}


            dx = x - self.prev_x
            ds = (slope - (self.prev_slope if self.prev_slope is not None else 0.0)) if self.use_slope else 0.0

            score = self.w_delta * dx + self.w_slope * ds + self.w_rmssd * rmssd_delta
            focused = score > self.thresh

            details = {
                "score": float(score),
                "focused": bool(focused),
                "x": x,
                "prev_x": self.prev_x,
                "dx": float(dx),
                "slope": float(slope),
                "prev_slope": float(self.prev_slope),
                "dslope": float(ds),
                "rmssd": float(rmssd_value) if rmssd_value is not None else None,
                "rmssd_delta": float(rmssd_delta),
                "rmssd_used": rmssd_used,
                "thresh": self.thresh,
            }

            # after you compute dx, ds, score, focused and details...
            self.logger.log_segment(
                segment_idx=self.segment_count,
                a=a, t=t, log_ta=log_ta,
                x=x, slope=slope,
                dx=dx, ds=ds,
                rmssd=rmssd_value,
                rmssd_delta=rmssd_delta,
                score=score,
                focused=focused,
                track_id=track_id,
                track_name=track_name,
                progress_ms=progress_ms,
                duration_ms=duration_ms,
                t_wall=t_wall,
            )




            if self.debug:
                print(
                    f"[SEG {self.segment_count:03d}] "
                    f"dx={dx:+.4f} ds={ds:+.4f} rmssd_d={rmssd_delta:+.1f} "
                    f"score={score:+.4f} focused={focused}"
                )

            # update prevs
            self.prev_x = x
            self.prev_slope = slope
            return focused, float(score), details