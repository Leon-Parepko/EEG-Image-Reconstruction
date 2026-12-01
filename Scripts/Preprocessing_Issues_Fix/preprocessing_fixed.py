"""Исправленная предобработка EEG Visual Experiment.

Номера пунктов — разделы Scripts/Preprocessing_Issues_Fix/Preprocessing_Issues.md.
Отличия от Scripts/Preprocessing.py:
  1, 6  время блоков: своя задержка δ у каждой записи + поправка по зрачку; без передискретизации блоков
        и без обрезки записи до 1560 с;
  3     единицы — вольты (отсчёты × resolution × 1e-6); Cz возвращается перед средним референтом;
  4     пропуски сэмплов усилителя вставляются и интерполируются; пропуски айтрекера остаются NaN;
        режекторный фильтр убран (после ФНЧ 40 Гц он ничего не делает);
  6.5   эпохи воображения [начало + 1 с, начало + 14 с], без захвата подсказки;
  6.8   синхронность айтрекера и ЭЭГ проверяется по горизонтальному ЭОГ; сдвиг поправляется; если файл
        айтрекера не соответствует ЭЭГ (S_32_T1), запись пропускается целиком (решение 30.11.2026);
  2     ICA (разделы 2.1–2.3, решение 30.11.2026): 20 компонент, как в Preprocessing.py; исключаются
        компоненты морганий и саккад (старое правило: |r| с метками айтрекера > «среднее + 2·SD») и компонента
        горизонтального положения глаз (|r| с координатой x взгляда > «среднее + 2·SD» и ≥ 0.1, а вес в лобных
        каналах хотя бы вдвое больше, чем в затылочных).

Вход (только чтение): <root>/S_<n>/Trial_<n>/{EEG.csv, EEG_Properties.json, EEG_Markers.csv, Experiment.json,
Eyetracker.asc}; <root> — Datasets/Data (нумерация как у Scripts/Preprocessing.py и Generated/Data) или
Datasets/Data_Anonimized (своя нумерация, см. его README).
Выход по умолчанию — Generated/Preprocessed_Fixed/<имя root> (Data, Data_Anonimized); писать можно только внутрь
Generated/Preprocessed_Fixed или в папку вне Datasets/ и Generated/: исходные и старые данные не затираются.
Пропускаются записи, у которых ЭЭГ короче эксперимента (6 оборванных записей в Datasets/Data, их нет и в
Generated/Data), и записи, у которых айтрекер не от этой ЭЭГ (S_32_T1 в нумерации Datasets/Data). Остаётся 59.
Выход — в раскладке Scripts/Preprocessing.py (Generated/Data и Generated/Data_Train), чтобы прежние скрипты
работали со сменой пути; содержание исправлено (разделы 1–6):
  <out>/Data/<S>/<Trial>/
    EEG_clean.fif    непрерывная ЭЭГ: 64 канала (63 + Cz последним), В, средний референт, 1–40 Гц, после ICA,
                     настоящая длина записи; аннотации — блоки эксперимента
    EOG_clean.fif    айтрекер на оси ЭЭГ: EOG_x, EOG_y (пиксели), EOG_pupil, EOG_blink, EOG_saccade (0/1);
                     пропуски — NaN (в старом скрипте — 0)
    Experiment.json  исходное расписание + timestamp (НАСТОЯЩЕЕ начало блока, с от начала записи),
                     duration_real, паттерн у execution — как у старого скрипта
    blocks.csv       84 блока: тип, номер подсказки, паттерн, начало, длительность, пометки (flag)
    info.json        параметры синхронности, времени блоков и ICA; нода, версии библиотек, пик памяти
  <out>/Data_Train/<S>/<Trial>/
    exec_EEG_<i>.fif, exec_EOG_<i>.fif   21 эпоха воображения: [начало + 1 с, начало + 14 с), 13000 отсчётов
                     (в старом скрипте [начало − 0.5, начало + 15.5] с с захватом подсказки)
    labels.json      как у старого скрипта (Exec_Block_Index, type, pattern_id | seed, img) + cue, block, onset

Запуск из корня репозитория на одной машине:
  /opt/jupyterhub-env/bin/python3.9 Scripts/Preprocessing_Issues_Fix/preprocessing_fixed.py \
      [--root Datasets/Data] [--jobs 12] [S_1/Trial_1 ...]
На кластере (массив заданий Slurm, одно задание — одна запись): Scripts/Preprocessing_Issues_Fix/run_slurm.sh.
"""
import argparse
import ast
import contextlib
import fcntl
import getpass
import json
import os
import re
import resource
import socket
import sys
import time
from multiprocessing import Pool

import mne
import numpy as np
import pandas as pd
from scipy.ndimage import binary_dilation, gaussian_filter1d
from scipy.signal import butter, fftconvolve, sosfiltfilt

ROOT = "Datasets/Data"
OUT_DEFAULT = "Generated/Preprocessed_Fixed"
PROTECTED = ("Datasets", "Generated")     # сюда скрипт не пишет, кроме OUT_DEFAULT
SFREQ = 1000.0

# Синхронность айтрекера и ЭЭГ (раздел 6.8)
SYNC_MAX_LAG = 1.0        # с, наибольший допустимый сдвиг айтрекера относительно ЭЭГ
SYNC_MIN_Z = 6.0          # высота пика корреляции ЭОГ–взгляд над фоном; ниже — файлы не соответствуют

# Время блоков (раздел 6.4): параметры подобраны и проверены на записях с надёжными точками по зрачку.
PUPIL_LATENCY = 0.61      # с, от смены экрана до пика скорости сужения зрачка (медиана)
MIN_MARGIN = 0.45         # запас лучшей подгонки над соперницами; меньше — подгонка ненадёжна
A_GRID = np.arange(-6.0, 6.0001, 0.05)       # сдвиг старта эксперимента, с
B_GRID = np.arange(-0.15, 0.15001, 0.0025)   # поправка задержки на смену блока, с
# Разовый сбой (раздел 6.7, S_26_T2): ищется по «якорям» — отдельным началам отдыха, надёжно найденным по зрачку
ANCHOR_SEARCH = 8.0       # с, окно поиска пика сужения вокруг начала отдыха по формуле
ANCHOR_RATIO = 1.5        # пик сужения во столько раз выше второго пика (дальше 1 с от первого)
ANCHOR_MAX_STEP = 1.0     # с, соседние якоря цепочки различаются по сдвигу не больше чем на это
ANCHOR_MIN_RUN = 3        # якоря — только в цепочках из стольких подряд
JUMP_MIN_ANCHORS = 6      # сбой ищется, если якорей не меньше
JUMP_MIN_S = 1.5          # ... и они отклоняются от одной прямой больше чем на это, с
JUMP_MAX_RESID = 0.3      # две прямые с общим наклоном принимаются, если разброс якорей вокруг них меньше, с

# ICA (разделы 2–2.3)
ICA_COMPONENTS = 20
GAZE_MIN_R = 0.1          # компонента взгляда: |r| с x взгляда не меньше этого (кроме «среднее + 2·SD»)
GAZE_MIN_FRONT_POST = 2.0 # ... и средний |вес| в лобных каналах хотя бы вдвое больше, чем в затылочных
FRONT = ["Fp1", "Fp2", "AF7", "AF8", "F7", "F8"]
POST = ["O1", "Oz", "O2", "PO7", "PO8", "Iz"]

# Эпохи воображения (разделы 6.5, 6.7)
IMAGERY_WINDOW = (1.0, 14.0)  # с от начала блока
GEOMETRIC_PATTERNS = "Supplementary/geometric_patterns.txt"   # те же 13 паттернов, что в программе показа (5.1)
EOG_NAMES = ["EOG_x", "EOG_y", "EOG_pupil", "EOG_blink", "EOG_saccade"]   # как в Generated/Data/*/EOG_clean.fif


def interp_nans(v):
    """Линейная интерполяция пропусков (NaN) в 1-D массиве."""
    v = np.asarray(v, float).copy()
    bad = np.isnan(v)
    if bad.any() and not bad.all():
        v[bad] = np.interp(np.flatnonzero(bad), np.flatnonzero(~bad), v[~bad])
    return v


def robust_sd(v):
    return 1.4826 * np.nanmedian(np.abs(v - np.nanmedian(v)))


# ---------------------------------------------------------------- чтение

def read_schedule(path):
    """Блоки из Experiment.json с метками. Воображение получает паттерн из тройки по номеру подсказки."""
    e = json.load(open(path))
    rows, trio, cue = [], [], None
    for i, key in enumerate(sorted(e, key=lambda k: int(k.split("_")[1]))):
        typ, c = e[key]["type"], e[key]["content"]
        row = dict(block=i, type=typ, dur=float(c["duration"]), cue=None,
                   pattern_type=None, pattern_id=None, seed=None)
        if typ == "pattern":
            trio = (trio if len(trio) < 3 else []) + [(c["type"], c.get("pattern_id"), c.get("seed"))]
            row["pattern_type"], row["pattern_id"], row["seed"] = trio[-1]
        elif typ == "command":
            cue = row["cue"] = int(c["state"])
        elif typ == "execution":
            row["cue"] = cue
            row["pattern_type"], row["pattern_id"], row["seed"] = trio[cue - 1]
        rows.append(row)
    return pd.DataFrame(rows)


def read_eeg(rec_dir):
    """ЭЭГ в вольтах (каналы × время) с восстановленными пропусками сэмплов."""
    props = json.load(open(os.path.join(rec_dir, "EEG_Properties.json")))
    df = pd.read_csv(os.path.join(rec_dir, "EEG.csv"), header=None, engine="pyarrow")
    # столбцы: номер пакета усилителя, время, 63 канала; у последнего в конце строки ';'
    df[df.columns[-1]] = df[df.columns[-1]].astype(str).str.rstrip(";").astype(float)
    packet = df[0].to_numpy()
    data = df.iloc[:, 2:].to_numpy(float).T * np.array(props["resolutions"])[:, None] * 1e-6
    # пропуски сэмплов: строки "пакет, позиция, 1, -1, New Segment, LostSamples: N;"
    lost = []
    markers = os.path.join(rec_dir, "EEG_Markers.csv")
    if os.path.exists(markers):
        for line in open(markers).read().splitlines():
            m = re.search(r"LostSamples:\s*(\d+)", line)
            if m:
                pkt, pos = (int(v) for v in line.split(",")[:2])
                lost.append((np.flatnonzero(packet == pkt)[0] + pos, int(m.group(1))))
    for idx, n in sorted(lost, reverse=True):           # с конца, чтобы индексы не сдвигались
        data = np.insert(data, [idx] * n, np.nan, axis=1)
    if lost:
        data = np.array([interp_nans(ch) for ch in data])
    return data, props["channel_names"], sum(n for _, n in lost)


def read_eye(rec_dir, n_samples):
    """Айтрекер на оси ЭЭГ (общее начало записи, как в Preprocessing.py): x, y, pupil, blink, saccade."""
    raw = mne.io.read_raw_eyelink(os.path.join(rec_dir, "Eyetracker.asc"), verbose="ERROR")
    x, y, pupil = raw.get_data(picks=["xpos_left", "ypos_left", "pupil_left"])
    pupil[pupil <= 0] = np.nan                           # EyeLink пишет 0 во время моргания
    events = {"blink": np.zeros(raw.n_times), "saccade": np.zeros(raw.n_times)}   # 0/1 по аннотациям EyeLink
    for a in raw.annotations:
        for name, v in events.items():
            if name in a["description"].lower():
                i = int(a["onset"] * raw.info["sfreq"])
                v[i:i + int(a["duration"] * raw.info["sfreq"]) + 1] = 1
    fit = lambda v: np.r_[v, np.full(max(0, n_samples - len(v)), np.nan)][:n_samples]
    return dict(x=fit(x), y=fit(y), pupil=fit(pupil),
                blink=np.nan_to_num(fit(events["blink"])), saccade=np.nan_to_num(fit(events["saccade"])))


def eye_eeg_lag(heog, gaze_x, fs=50.0):
    """Сдвиг айтрекера относительно ЭЭГ: (lag, z), время айтрекера = время ЭЭГ + lag.

    Горизонтальный ЭОГ (F7 − F8) и координата x взгляда (оба 1–20 Гц) коррелируют при верном сдвиге.
    z — высота лучшего пика в пределах ±SYNC_MAX_LAG над корреляциями при сдвигах 5–30 с (фон).
    """
    sos = butter(4, [1, 20], "bandpass", fs=fs, output="sos")

    def prep(v):
        step = int(SFREQ / fs)
        n = len(v) // step
        bad = np.isnan(v[:n * step]).reshape(n, step).mean(1) > 0.5
        v = sosfiltfilt(sos, interp_nans(v)[:n * step].reshape(n, step).mean(1))
        v[bad] = 0
        v = np.clip(v, -5 * v.std(), 5 * v.std())
        return (v - v.mean()) / v.std()

    h, g = prep(heog), prep(gaze_x)
    lags = np.arange(-int(30 * fs), int(30 * fs) + 1)
    cc = np.abs(fftconvolve(g, h[::-1]))[len(h) - 1 + lags] / len(h)
    near, far = np.abs(lags) <= SYNC_MAX_LAG * fs, np.abs(lags) >= 5 * fs
    i = np.argmax(np.where(near, cc, -np.inf))
    return lags[i] / fs, (cc[i] - np.median(cc[far])) / robust_sd(cc[far])


def shift(v, lag, fill=np.nan):
    """Переводит сигнал айтрекера на ось ЭЭГ: out[t] = v[t + lag]; края заполняются fill."""
    n = int(round(lag * SFREQ))
    pad = np.full(abs(n), fill)
    return np.r_[v[n:], pad] if n >= 0 else np.r_[pad, v[:n]]


def align_eye(eye, lag):
    """Все сигналы айтрекера на ось ЭЭГ. Метки морганий и саккад (0/1) на краях — 0, а не NaN:
    иначе корреляции с ними в ICA дают NaN, и правило молча ничего не исключает."""
    return {k: shift(v, lag, fill=0.0 if k in ("blink", "saccade") else np.nan) for k, v in eye.items()}


# ---------------------------------------------------------------- время блоков (разделы 1, 6)

def constriction_speed(pupil, fs_out=100):
    """Скорость сужения зрачка в робастных SD, 100 Гц. Моргания (±100 мс) исключены."""
    bad = binary_dilation(np.isnan(pupil), np.ones(201))
    p = interp_nans(np.where(bad, np.nan, pupil))
    step = int(SFREQ / fs_out)
    n = len(p) // step
    p = p[:n * step].reshape(n, step).mean(1)
    bad = bad[:n * step].reshape(n, step).mean(1) > 0.5
    p = (p - np.nanmedian(p)) / (np.subtract(*np.nanpercentile(p, [75, 25])) / 1.349)
    v = np.gradient(gaussian_filter1d(p, 0.05 * fs_out)) * fs_out
    v[bad] = np.nan
    return gaussian_filter1d(np.nan_to_num(-v / robust_sd(v)), 0.1 * fs_out)


def pupil_velocity(pupil, fs_out=100):
    """Скорость изменения зрачка (робастный z в секунду), 100 Гц; моргания ±100 мс — NaN.
    То же, что Block_Timing_tmp/common.load_eye + pupil_events.velocity."""
    bad = binary_dilation(np.isnan(pupil), np.ones(201))
    p = interp_nans(np.where(bad, np.nan, pupil))
    step = int(SFREQ / fs_out)
    n = len(p) // step
    p = p[:n * step].reshape(n, step).mean(1)
    bad = bad[:n * step].reshape(n, step).mean(1) > 0.5
    p = (p - np.nanmedian(p)) / (np.subtract(*np.nanpercentile(p, [75, 25])) / 1.349)
    v = np.gradient(gaussian_filter1d(p, 0.05 * fs_out)) * fs_out
    v[bad] = np.nan
    return v


def rest_anchors(blocks, formula, pupil, fs=100.0):
    """Якоря (Block_Timing_tmp/pupil_events.py + analyze_rest_onsets.py): для каждого начала отдыха — момент
    самого быстрого сужения зрачка в ±ANCHOR_SEARCH с от формулы. Якорь — если пик в ANCHOR_RATIO раз выше
    второго (дальше 1 с) и входит в цепочку из ≥ ANCHOR_MIN_RUN таких подряд со скачками < ANCHOR_MAX_STEP с.
    Возвращает номера блоков и отклонения от формулы dev = τ − PUPIL_LATENCY, с."""
    v = pupil_velocity(pupil, fs)
    good = []
    for k in blocks.block[(blocks.type == "rest").to_numpy() & (blocks.block > 0).to_numpy()]:
        a = max(int(round((formula[k] - ANCHOR_SEARCH) * fs)), 0)
        b = min(int(round((formula[k] + ANCHOR_SEARCH) * fs)), len(v))
        seg = -v[a:b]
        if b <= a or np.isnan(seg).mean() > 0.5:
            continue
        i = int(np.nanargmax(seg))
        tt = np.arange(a, b) / fs
        far = np.abs(tt - tt[i]) > 1.0
        second = np.nanmax(seg[far]) if far.any() else np.nan
        if seg[i] / second > ANCHOR_RATIO:
            good.append((int(k), tt[i] - formula[k]))
    runs, run = [], []
    for k, tau in good:                         # по порядку блоков
        if run and abs(tau - run[-1][1]) > ANCHOR_MAX_STEP:
            runs.append(run)
            run = []
        run.append((k, tau))
    runs.append(run)
    anchors = [x for r in runs if len(r) >= ANCHOR_MIN_RUN for x in r]
    return np.array([k for k, _ in anchors], float), np.array([t for _, t in anchors]) - PUPIL_LATENCY


def find_jump(k_an, dev):
    """Разовый сбой (Block_Timing_tmp/build_onsets.py): якоря отклоняются от одной прямой больше чем на
    JUMP_MIN_S, а две прямые с общим наклоном (разрыв между соседними якорями, ≥ 3 якоря с каждой стороны)
    описывают их с разбросом < JUMP_MAX_RESID. Возвращает (a1, a2, b, последний блок до, первый блок после) или None."""
    if len(k_an) < JUMP_MIN_ANCHORS:
        return None
    if np.abs(dev - np.polyval(np.polyfit(k_an, dev, 1), k_an)).max() <= JUMP_MIN_S:
        return None
    best = None
    for i in range(3, len(k_an) - 2):
        seg2 = (np.arange(len(k_an)) >= i).astype(float)
        X = np.column_stack([1 - seg2, seg2, k_an])
        coef, *_ = np.linalg.lstsq(X, dev, rcond=None)
        resid = dev - X @ coef
        if best is None or (resid ** 2).sum() < best[1]:
            best = (coef, (resid ** 2).sum(), resid.std(), int(k_an[i - 1]), int(k_an[i]))
    if best is None or best[2] >= JUMP_MAX_RESID:
        return None
    (a1, a2, b), _, _, k_before, k_after = best
    return a1, a2, b, k_before, k_after


def block_timing(blocks, eeg_len, pupil):
    """Начала блоков, с от первого отсчёта ЭЭГ.

    Формула: задержка набегает на каждой смене блока поровну, δ = (длина записи − сумма длительностей) / число блоков,
    начало_k = Σ_{j<k}(d_j + δ). Поправка: начало_k += a + b·k, где a (сдвиг старта) и b (поправка задержки)
    подбираются так, чтобы в предсказанные начала отдыха (яркий экран) зрачок сужался быстрее всего.
    Поправка применяется, только если подгонка однозначна и правдоподобна, иначе остаётся формула.
    Если по якорям найден разовый сбой (find_jump), сдвиг свой до сбоя и после: начало_k += a1|a2 + b·k, сбой
    ставится сразу после последнего якоря до него; блоки между якорями помечаются (info["jump_between"]).
    pupil = None (айтрекер не соответствует ЭЭГ) — только формула.
    """
    d, k = blocks.dur.to_numpy(), blocks.block.to_numpy()
    delta = (eeg_len - d.sum()) / len(d)
    formula = np.r_[0.0, np.cumsum(d + delta)[:-1]]
    if pupil is None:
        return formula, np.r_[np.diff(formula), d[-1] + delta], dict(delta=delta, timing_source="formula")

    jump = find_jump(*rest_anchors(blocks, formula, pupil))
    if jump is not None:
        a1, a2, b, k_before, k_after = jump
        onset = formula + np.where(k > k_before, a2, a1) + b * k
        duration = np.r_[np.diff(onset), d[-1] + delta + b]
        return onset, duration, dict(delta=delta, a=a1, a_after_jump=a2, b=b, jump_s=a2 - a1,
                                     jump_between=[k_before, k_after], timing_source="pupil_fit_two_segments")

    speed, fs = constriction_speed(pupil), 100.0
    rest = k[(blocks.type == "rest").to_numpy() & (k > 0)]
    t = (formula[rest] + PUPIL_LATENCY)[None, None, :] + A_GRID[:, None, None] + B_GRID[None, :, None] * rest
    score = speed[np.clip(np.round(t * fs).astype(int), 0, len(speed) - 1)].mean(axis=2)
    ia, ib = np.unravel_index(np.argmax(score), score.shape)
    a, b = A_GRID[ia], B_GRID[ib]
    # соперницы: подгонки, сдвигающие начала отдыха в среднем больше чем на 1 с
    shift = np.abs((A_GRID[:, None, None] - a) + (B_GRID[None, :, None] - b) * rest).mean(axis=2)
    margin = score[ia, ib] - score[shift > 1.0].max()
    end_shift = a + b * len(d)
    reliable = margin >= MIN_MARGIN and abs(a) <= 4 and -12 < end_shift < 3

    onset = formula + (a + b * k if reliable else 0.0)
    duration = np.r_[np.diff(onset), d[-1] + delta + (b if reliable else 0.0)]
    info = dict(delta=delta, a=a, b=b, margin=margin, timing_source="pupil_fit" if reliable else "formula")
    return onset, duration, info


# ---------------------------------------------------------------- ЭЭГ (разделы 2, 3, 4)

def clean_eeg(data, ch_names, eye):
    raw = mne.io.RawArray(data, mne.create_info(ch_names, SFREQ, "eeg"), verbose="ERROR")
    mne.add_reference_channels(raw, "Cz", copy=False)               # референт записи — Cz
    raw.set_montage("standard_1020")
    raw.set_eeg_reference("average", projection=False, verbose="ERROR")
    raw.filter(1.0, 40.0, fir_design="firwin", verbose="ERROR")

    # ICA как в Scripts/Preprocessing.py (строки 300–338): 20 компонент, полные данные, random_state=42.
    # Исключаются (разделы 2.1–2.3):
    #   - моргания и саккады: |r| источника с меткой (0/1) морганий или саккад айтрекера > «среднее + 2·SD»
    #     по компонентам — старое правило;
    #   - горизонтальное положение глаз: |r| с координатой x взгляда (вне морганий и пропусков) > «среднее + 2·SD»
    #     и ≥ GAZE_MIN_R, а вес компоненты в лобных каналах ≥ GAZE_MIN_FRONT_POST × вес в затылочных.
    ica = mne.preprocessing.ICA(n_components=ICA_COMPONENTS, random_state=42, verbose=False)
    ica.fit(raw, verbose="ERROR")
    src = ica.get_sources(raw).get_data()
    corr = lambda v, m: np.array([abs(np.corrcoef(si[m], v[m])[0, 1]) for si in src])
    allm = np.ones(src.shape[1], bool)
    ok = ~np.isnan(eye["x"]) & ~np.isnan(eye["y"]) & (eye["blink"] == 0)
    r_blink, r_sacc, r_x = corr(eye["blink"], allm), corr(eye["saccade"], allm), corr(eye["x"], ok)
    del src
    mix = ica.get_components()                       # каналы × компоненты
    weight = lambda names: np.abs(mix[[raw.ch_names.index(c) for c in names]]).mean(axis=0)
    front_post = weight(FRONT) / weight(POST)
    blink_bad = np.flatnonzero(r_blink > r_blink.mean() + 2 * r_blink.std())
    sacc_bad = np.flatnonzero(r_sacc > r_sacc.mean() + 2 * r_sacc.std())
    gaze_bad = np.flatnonzero((r_x > r_x.mean() + 2 * r_x.std()) & (r_x >= GAZE_MIN_R)
                              & (front_post >= GAZE_MIN_FRONT_POST))
    ica.exclude = sorted(set(blink_bad) | set(sacc_bad) | set(gaze_bad))
    ica.apply(raw, verbose="ERROR")
    info = dict(ica_n_components=ICA_COMPONENTS, ica_n_iter=int(ica.n_iter_),
                ica_excluded=[int(i) for i in ica.exclude], ica_blink=[int(i) for i in blink_bad],
                ica_saccade=[int(i) for i in sacc_bad], ica_gaze_x=[int(i) for i in gaze_bad],
                r_blink=r_blink.round(3).tolist(), r_saccade=r_sacc.round(3).tolist(),
                r_gaze_x=r_x.round(3).tolist(), front_post_ratio=front_post.round(2).tolist())
    return raw, info


# ---------------------------------------------------------------- одна запись

@contextlib.contextmanager
def io_slot(n_slots):
    """Не больше n_slots одновременных чтений/записей сетевого диска на одной машине (0 — без ограничения).

    Задания одной ноды делят её канал к хранилищу (~100 МБ/с), так что одновременное чтение всеми только
    задерживает начало счёта у всех. Блокировки — файлы в /dev/shm этой машины, общие для всех процессов.
    """
    if not n_slots:
        yield
        return
    files = [open(f"/dev/shm/{getpass.getuser()}_eeg_prep_io_{k}.lock", "a") for k in range(n_slots)]
    held = None
    while held is None:
        for f in files:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                held = f
                break
            except BlockingIOError:
                pass
        else:
            time.sleep(0.2)
    try:
        yield
    finally:
        fcntl.flock(held, fcntl.LOCK_UN)
        for f in files:
            f.close()


def segment(raw, start, n):
    """Кусок непрерывной записи [start, start + n) отсчётов как Raw с тем же началом отсчёта времени (как crop)."""
    return mne.io.RawArray(raw.get_data(start=start, stop=start + n), raw.info, first_samp=raw.first_samp + start,
                           verbose="ERROR")


def labels_json(blocks):
    """labels.json как у Scripts/Preprocessing.py (Exec_Block_Index, type, pattern_id | seed, img; img: 1 — тёмная
    клетка, как показано на экране, раздел 5.1) плюс cue, block и onset — начало блока, с от начала записи."""
    geometric = ast.literal_eval(open(GEOMETRIC_PATTERNS).read())
    out = []
    for i, r in enumerate(blocks[blocks.type == "execution"].itertuples(), start=1):
        e = dict(Exec_Block_Index=i, type=r.pattern_type)
        if r.pattern_type == "geometric":
            e.update(pattern_id=int(r.pattern_id), img=geometric[int(r.pattern_id)])
        else:
            np.random.seed(int(r.seed) % 2 ** 32)
            e.update(seed=int(r.seed), img=(1 - np.random.randint(0, 2, size=(6, 6))).tolist())
        e.update(cue=int(r.cue), block=int(r.block), onset=round(float(r.onset), 3))
        out.append(e)
    return dict(blocks=out)


def experiment_json(path, blocks):
    """Experiment.json как у Scripts/Preprocessing.py: исходный файл + timestamp у каждого блока и паттерн у
    execution (pattern_type, pattern_id; у случайных pattern_id = seed). Отличие: timestamp — настоящее начало
    блока (раздел 6.7), а не сумма номинальных длительностей; duration_real — настоящая длительность."""
    e = json.load(open(path))
    for key, r in zip(sorted(e, key=lambda k: int(k.split("_")[1])), blocks.itertuples()):
        e[key]["timestamp"] = round(float(r.onset), 3)
        e[key]["duration_real"] = round(float(r.duration), 3)
        if r.type == "execution":
            e[key]["content"]["pattern_type"] = r.pattern_type
            e[key]["content"]["pattern_id"] = int(r.pattern_id if r.pattern_type == "geometric" else r.seed)
    return e


def process(rec, out_root, root=ROOT, io_slots=0):
    """Одна запись. Выход — в раскладке Scripts/Preprocessing.py: <out>/Data/<rec>/ и <out>/Data_Train/<rec>/."""
    t0 = time.time()
    rec_dir = os.path.join(root, rec)
    data_dir, train_dir = os.path.join(out_root, "Data", rec), os.path.join(out_root, "Data_Train", rec)
    with io_slot(io_slots):
        blocks = read_schedule(os.path.join(rec_dir, "Experiment.json"))
        data, ch_names, n_lost = read_eeg(rec_dir)
        if data.shape[1] / SFREQ < blocks.dur.sum():
            return rec, f"пропущена: ЭЭГ {data.shape[1] / SFREQ:.0f} с короче эксперимента {blocks.dur.sum():.0f} с", 0
        eye = read_eye(rec_dir, data.shape[1])
    t_read = time.time() - t0
    heog = data[ch_names.index("F7")] - data[ch_names.index("F8")]
    lag, sync_z = eye_eeg_lag(heog, eye["x"])
    if sync_z < SYNC_MIN_Z:   # айтрекер не от этой ЭЭГ (S_32_T1): без него нет ни чистки глаз, ни времени по зрачку
        return rec, f"пропущена: айтрекер не соответствует ЭЭГ (z = {sync_z:.1f} < {SYNC_MIN_Z})", 0
    eye = align_eye(eye, lag)

    eeg_len = data.shape[1] / SFREQ
    blocks["onset"], blocks["duration"], timing = block_timing(blocks, eeg_len, eye["pupil"])
    blocks["flag"] = ""
    blocks.loc[blocks.onset < 0, "flag"] = "starts_before_eeg"
    blocks.loc[blocks.onset + blocks.duration > eeg_len, "flag"] = "ends_after_eeg"
    if "jump_between" in timing:   # сбой: неизвестно, до или после него шли эти блоки, ошибка до jump_s
        kb, ka = timing["jump_between"]
        blocks.loc[(blocks.block >= kb) & (blocks.block < ka), "flag"] = f"jump_between_{kb}_and_{ka}"

    raw, ica_info = clean_eeg(data, ch_names, eye)
    del data
    raw.set_annotations(mne.Annotations(blocks.onset, blocks.duration, blocks.type))
    eog = mne.io.RawArray(np.vstack([eye[k] for k in ("x", "y", "pupil", "blink", "saccade")]),
                          mne.create_info(EOG_NAMES, SFREQ, "eog"), verbose="ERROR")
    imag = blocks[blocks.type == "execution"]
    n_ep = int(round((IMAGERY_WINDOW[1] - IMAGERY_WINDOW[0]) * SFREQ))
    starts = np.round((imag.onset.to_numpy() + IMAGERY_WINDOW[0]) * SFREQ).astype(int)
    t_compute = time.time() - t0 - t_read

    os.makedirs(data_dir, exist_ok=True)
    os.makedirs(train_dir, exist_ok=True)
    with io_slot(io_slots):
        raw.save(os.path.join(data_dir, "EEG_clean.fif"), fmt="single", overwrite=True, verbose="ERROR")
        eog.save(os.path.join(data_dir, "EOG_clean.fif"), fmt="single", overwrite=True, verbose="ERROR")
        json.dump(experiment_json(os.path.join(rec_dir, "Experiment.json"), blocks),
                  open(os.path.join(data_dir, "Experiment.json"), "w"), indent=2, ensure_ascii=False)
        blocks.round({"onset": 3, "duration": 3}).to_csv(os.path.join(data_dir, "blocks.csv"), index=False)
        for i, st in enumerate(starts, start=1):
            segment(raw, st, n_ep).save(os.path.join(train_dir, f"exec_EEG_{i}.fif"), fmt="single",
                                        overwrite=True, verbose="ERROR")
            segment(eog, st, n_ep).save(os.path.join(train_dir, f"exec_EOG_{i}.fif"), fmt="single",
                                        overwrite=True, verbose="ERROR")
        json.dump(labels_json(blocks), open(os.path.join(train_dir, "labels.json"), "w"), indent=2)
    info = dict(recording=rec, root=root, eeg_len=eeg_len, lost_samples=n_lost, n_imagery_epochs=len(starts),
                imagery_window=list(IMAGERY_WINDOW), eye_lag=lag, eye_sync_z=sync_z, **timing, **ica_info,
                host=socket.gethostname(), slurm_job=os.environ.get("SLURM_JOB_ID"),
                versions=dict(python=sys.version.split()[0], mne=mne.__version__, numpy=np.__version__,
                              pandas=pd.__version__),
                seconds=dict(read=round(t_read, 1), compute=round(t_compute, 1),
                             write=round(time.time() - t0 - t_read - t_compute, 1)),
                peak_rss_gb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20, 2))
    json.dump(info, open(os.path.join(data_dir, "info.json"), "w"), indent=1, default=float)
    return rec, timing["timing_source"], len(ica_info["ica_excluded"])


def all_recordings(root=ROOT):
    """Папки S_<n>/Trial_<n> со всеми исходными файлами — как в Scripts/Preprocessing.py."""
    need = ("EEG.csv", "EEG_Properties.json", "Experiment.json", "Eyetracker.asc")
    subjects = sorted((s for s in os.listdir(root) if re.fullmatch(r"S_\d+", s)), key=lambda s: int(s[2:]))
    return [f"{s}/{t}" for s in subjects
            for t in sorted(os.listdir(os.path.join(root, s))) if re.fullmatch(r"Trial_\d+", t)
            and all(os.path.exists(os.path.join(root, s, t, f)) for f in need)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("recordings", nargs="*", help="например S_1/Trial_1; по умолчанию все")
    ap.add_argument("--root", default=ROOT, help="исходные данные: Datasets/Data или Datasets/Data_Anonimized")
    ap.add_argument("--out", default=None, help="по умолчанию Generated/Preprocessed_Fixed/<имя root>")
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--io-slots", type=int, default=0, help="одновременных чтений/записей на машину, 0 — без ограничения")
    args = ap.parse_args()
    args.out = args.out or os.path.join(OUT_DEFAULT, os.path.basename(os.path.normpath(args.root)))
    out = os.path.abspath(args.out)
    inside = lambda p: out == os.path.abspath(p) or out.startswith(os.path.abspath(p) + os.sep)
    if not inside(OUT_DEFAULT) and any(inside(p) for p in PROTECTED):
        sys.exit(f"Отказ: {args.out} внутри {PROTECTED} — там исходные и старые данные.")
    recs = args.recordings or all_recordings(args.root)
    tasks = [(r, args.out, args.root, args.io_slots) for r in recs]
    if args.jobs == 1 or len(recs) == 1:
        results = (process(*t) for t in tasks)
    else:
        pool = Pool(min(args.jobs, len(recs)))
        results = pool.starmap(process, tasks)
    for rec, source, n_ica in results:
        print(f"{rec}: время блоков — {source}, исключено компонент ICA: {n_ica}", flush=True)
