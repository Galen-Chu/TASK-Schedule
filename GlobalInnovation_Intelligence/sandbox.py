"""Gymnasium back-test sandbox for turning-point detectors.

Framing (Galen, 2026-11-29: use https://gymnasium.farama.org/ to structure
how the report "understands the world"): the world is an environment that
emits one observation per step; a detector is a policy that must decide,
online and without hindsight, whether a turning point is happening NOW.
Replaying history through a ``gymnasium.Env`` scores detectors honestly —
the same idea as the twstock self-backtest.

Reward: +1 for the first alarm within ``horizon`` steps after a true turning
point, plus up to +1 for being early; −``false_alarm_cost`` for an alarm
with no true turning point in that window.

Tasks
  * enso_onset  — Niño 3.4 monthly anomaly; truth = El Niño / La Niña onsets
                  by the NOAA rule (ONI beyond ±0.5 for ≥ 5 overlapping seasons).
  * temp_break  — ERA5 monthly anomaly, detrended; truth = hindsight level
                  breaks (detect.change_points on the full record). Biased
                  towards mean-shift detectors — stated on the report page.

No training happens in the daily run: the policies are fixed rules. The
sandbox scores them; an RL policy can be dropped in later unchanged.
"""
import datetime

from GlobalInnovation_Intelligence import detect as Dt

try:
    import gymnasium as gym
    import numpy as np
    from gymnasium import spaces
    HAVE_GYM = True
except ImportError:  # sandbox optional: the report shows 「待補」
    HAVE_GYM = False


if HAVE_GYM:
    class TurningPointEnv(gym.Env):
        metadata = {"render_modes": []}

        def __init__(self, series, truth, window=24, horizon=6, false_alarm_cost=0.5):
            super().__init__()
            x = np.asarray(series, dtype=float)
            sd = x.std() or 1.0
            self.x = (x - x.mean()) / sd
            self.truth = sorted(t for t in truth if t >= window)
            self.window, self.horizon, self.fa_cost = window, horizon, false_alarm_cost
            # standardized values; clipped to ±10 σ so the Box has finite bounds
            self.x = np.clip(self.x, -10.0, 10.0)
            self.observation_space = spaces.Box(-10.0, 10.0, shape=(window,), dtype=np.float32)
            self.action_space = spaces.Discrete(2)

        def _obs(self):
            return self.x[self.t - self.window:self.t].astype(np.float32)

        def reset(self, seed=None, options=None):
            super().reset(seed=seed)
            self.t, self.hit = self.window, set()
            return self._obs(), {}

        def step(self, action):
            now = self.t - 1                       # index of the newest observation
            reward, info = 0.0, {}
            if int(action) == 1:
                match = next((c for c in self.truth
                              if c <= now < c + self.horizon and c not in self.hit), None)
                if match is not None:
                    delay = now - match
                    self.hit.add(match)
                    reward = 1.0 + (self.horizon - delay) / self.horizon
                    info["detect"] = (match, delay)
                elif not any(c <= now < c + self.horizon for c in self.truth):
                    reward = -self.fa_cost
                    info["false_alarm"] = now
            self.t += 1
            terminated = self.t > len(self.x)
            obs = self._obs() if not terminated else np.zeros(self.window, dtype=np.float32)
            return obs, reward, terminated, False, info


# ---- policies (fixed rules; each keeps its own state) -------------------------------------
class ZScorePolicy:
    name = "Z 分數門檻"

    def __init__(self, k=2.0, cooldown=6):
        self.k, self.cooldown = k, cooldown

    def reset(self):
        self.wait = 0

    def act(self, obs):
        if self.wait:
            self.wait -= 1
            return 0
        base = obs[:-1]
        z = (obs[-1] - base.mean()) / (base.std() or 1.0)
        if abs(z) > self.k:
            self.wait = self.cooldown
            return 1
        return 0


class CusumPolicy:
    name = "CUSUM 累積和"

    def __init__(self, h=4.0, drift=0.5):
        self.h, self.drift = h, drift

    def reset(self):
        self.pos = self.neg = 0.0

    def act(self, obs):
        base = obs[:-1]
        z = (obs[-1] - base.mean()) / (base.std() or 1.0)
        self.pos = max(0.0, self.pos + z - self.drift)
        self.neg = max(0.0, self.neg - z - self.drift)
        if self.pos > self.h or self.neg > self.h:
            self.pos = self.neg = 0.0
            return 1
        return 0


class EwmaPolicy:
    name = "EWMA 指數平滑"

    def __init__(self, lam=0.3, L=2.5, cooldown=6):
        self.lam, self.L, self.cooldown = lam, L, cooldown

    def reset(self):
        self.s, self.wait = None, 0

    def act(self, obs):
        base = obs[:-1]
        z = (obs[-1] - base.mean()) / (base.std() or 1.0)
        self.s = z if self.s is None else self.lam * z + (1 - self.lam) * self.s
        if self.wait:
            self.wait -= 1
            return 0
        limit = self.L * (self.lam / (2 - self.lam)) ** 0.5
        if abs(self.s) > limit:
            self.wait = self.cooldown
            return 1
        return 0


class RandomPolicy:
    name = "隨機基準"

    def __init__(self, p=0.05, seed=7):
        self.p, self.seed = p, seed

    def reset(self):
        self.rng = np.random.default_rng(self.seed)

    def act(self, obs):
        return int(self.rng.random() < self.p)


POLICIES = (ZScorePolicy, CusumPolicy, EwmaPolicy, RandomPolicy)


def run_policy(env, policy):
    obs, _ = env.reset(seed=0)
    policy.reset()
    total, delays, fa, last_alarm = 0.0, [], 0, None
    steps = 0
    while True:
        a = policy.act(obs)
        if a:
            last_alarm = env.t - 1
        obs, r, term, trunc, info = env.step(a)
        steps += 1
        total += r
        if "detect" in info:
            delays.append(info["detect"][1])
        if "false_alarm" in info:
            fa += 1
        if term or trunc:
            break
    n_truth = len(env.truth)
    return {"policy": policy.name, "score": round(total, 1),
            "detected": len(delays), "truths": n_truth,
            "hit_rate": round(len(delays) / n_truth * 100) if n_truth else None,
            "mean_delay": round(sum(delays) / len(delays), 1) if delays else None,
            "false_alarms_per_decade": round(fa / (steps / 120), 1) if steps else None,
            "last_alarm_index": last_alarm, "steps": steps}


# ---- tasks ----------------------------------------------------------------------------------
def enso_truth(oni, months):
    """Onset months of El Niño / La Niña episodes by the NOAA ONI rule."""
    idx = {d: i for i, (d, _) in enumerate(months)}
    onsets, run_sign, run = [], 0, []
    for _, d, v in oni:
        s = 1 if v >= 0.5 else (-1 if v <= -0.5 else 0)
        if s and s == run_sign:
            run.append(d)
        else:
            if run_sign and len(run) >= 5 and run[0] in idx:
                onsets.append(idx[run[0]])
            run_sign, run = s, ([d] if s else [])
    if run_sign and len(run) >= 5 and run[0] in idx:
        onsets.append(idx[run[0]])
    return onsets


def evaluate(nino34_monthly, oni, temp_monthly):
    """{task: {"rows": [...], "truths": [...dates], "n": steps}} or None without gymnasium."""
    if not HAVE_GYM:
        return None
    out = {}
    if nino34_monthly and oni:
        truth = enso_truth(oni, nino34_monthly)
        env = TurningPointEnv([v for _, v in nino34_monthly], truth, window=24, horizon=6)
        out["enso_onset"] = _task(env, nino34_monthly, truth, "聖嬰／反聖嬰發生", 6)
    if temp_monthly and len(temp_monthly) > 120:
        resid, _ = Dt.detrend([v for _, v in temp_monthly])
        truth = Dt.change_points(resid)
        env = TurningPointEnv(resid, truth, window=24, horizon=12)
        out["temp_break"] = _task(env, temp_monthly, truth, "全球氣溫跳階", 12)
    return out


def _task(env, series, truth, title, horizon):
    rows = [run_policy(env, P()) for P in POLICIES]
    last = len(series) - 1
    for r in rows:
        li = r.pop("last_alarm_index")
        r["alarm_recent"] = li is not None and last - li < 3          # alarmed in the last 3 months
        r["last_alarm"] = series[li][0].strftime("%Y-%m") if li is not None else None
    return {"title": title, "rows": rows, "horizon": horizon,
            "truths": [series[t][0].strftime("%Y-%m") for t in sorted(truth) if t < len(series)],
            "span": f"{series[0][0]:%Y-%m}–{series[-1][0]:%Y-%m}"}
