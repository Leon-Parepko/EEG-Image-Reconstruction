import json
import numpy as np
import pandas as pd
import mne
import re
import os
from multiprocessing import Pool, cpu_count
from functools import partial
from tqdm import tqdm
import torch
from torch.utils.data import Dataset as TorchDataset
from glob import glob
from pathlib import Path
from typing import Dict, Tuple, List, Union, Optional
from enum import Enum


class EIRDataset:
    def __init__(self, dataset_path, task_type='all', n_jobs=8):
        
        self.dataset_path = dataset_path
        self.task_type = task_type
        self.n_jobs = n_jobs
        
        self.exp_paths = self.__collect_valid_paths(dataset_path)
        self.suply_data = pd.DataFrame(columns=["index", "subject_id", "trial_id", "task_type"])
        self.eeg_arr = []
        self.eye_arr = []
        self.labels = []
        self.imgs = []

        self.__load_dataset()


    def __collect_valid_paths(self, root_dir):
        valid_dirs = []
        
        # Регулярка для S_директорий: S_ и только цифры после
        s_dir_pattern = re.compile(r"^S_\d+$")
        # Регулярка для Trial_директорий: Trial_ и только цифры
        trial_dir_pattern = re.compile(r"^Trial_\d+$")
        
        for s_dir in os.listdir(root_dir):
            s_path = os.path.join(root_dir, s_dir)
            if os.path.isdir(s_path) and s_dir_pattern.match(s_dir):
                for trial_dir in os.listdir(s_path):
                    trial_path = os.path.join(s_path, trial_dir)
                    if os.path.isdir(trial_path) and trial_dir_pattern.match(trial_dir):
                        # Проверяем, есть ли хотя бы один файл
                        if any(os.path.isfile(os.path.join(trial_path, f)) for f in os.listdir(trial_path)):
                            valid_dirs.append(trial_path)
        return valid_dirs

    
    def load_fif_wrapper(self, args):
        eeg_path, eye_path, index = args

        eeg = mne.io.read_raw_fif(eeg_path, preload=True, verbose='ERROR')
        eye = mne.io.read_raw_fif(eye_path, preload=True, verbose='ERROR')

        return eeg, eye


    def __load_dataset(self):
        all_tasks = []
        index = 0
    
        for exp_path in tqdm(self.exp_paths, desc="Processing exp_paths"):
            subject_id = int(os.path.basename(os.path.dirname(exp_path)).replace("S_", ""))
            trial_id = int(os.path.basename(exp_path).replace("Trial_", ""))
    
            with open(os.path.join(exp_path, "labels.json"), "r") as f:
                labels_data = json.load(f)["blocks"]
    
            for block in labels_data:
                task_type = block["type"]
                if task_type == self.task_type or self.task_type == 'all':
                    exec_idx = block["Exec_Block_Index"]
                    pattern_id = block.get("pattern_id", -1)
    
                    # search files by the template <any_text>_EEG_<index>.fif and <any_text>_EOG_<index>.fif 
                    eeg_candidates = glob(os.path.join(exp_path, f"*_EEG_{exec_idx}.fif"))
                    eog_candidates = glob(os.path.join(exp_path, f"*_EOG_{exec_idx}.fif"))
    
                    if not eeg_candidates or not eog_candidates:
                        print(f"Skipping: EEG or EOG file missing for exec_idx={exec_idx} in {exp_path}")
                        continue
    
                    # Get first candidate (mostly there is only 1 candidate)
                    eeg_path = eeg_candidates[0]
                    eye_path = eog_candidates[0]
    
                    self.suply_data.loc[len(self.suply_data)] = {
                        "index": index,
                        "subject_id": subject_id,
                        "trial_id": trial_id,
                        "task_type": task_type
                    }
    
                    self.labels.append(pattern_id)
                    self.imgs.append(np.array(block["img"]))
                    all_tasks.append((eeg_path, eye_path, index))
                    index += 1


        # Параллельная загрузка данных
        with Pool(self.n_jobs) as pool:
            results = list(tqdm(pool.imap(self.load_fif_wrapper, all_tasks), total=len(all_tasks), desc="Loading .fif files"))

        # Распакуем результаты
        for eeg, eye in results:
            self.eeg_arr.append(eeg)
            self.eye_arr.append(eye)

    
    def __getitem__(self, idx):
        return (
            self.eeg_arr[idx],       # mne.Raw EEG
            self.eye_arr[idx],       # mne.Raw EYE
            self.suply_data.iloc[idx].to_dict(),
            self.labels[idx],        # pattern_id
            self.imgs[idx]           # numpy 6x6 array
        )

    def __setitem__(self, idx, value):
        eeg_sample, eye_sample, metadata_dict, label, img = value

        self.eeg_arr[idx] = eeg_sample
        self.eye_arr[idx] = eye_sample
        self.suply_data.iloc[idx] = metadata_dict  # если нужно — или опустить, если не редактируется
        self.labels[idx] = label
        self.imgs[idx] = img

        
    def __len__(self):
        return len(self.suply_data)

    
    def to_torch(self):
        class TorchEIRDataset(TorchDataset):
            def __init__(self, eeg_arr, eye_arr, metadata, labels, imgs):
                self.eeg_arr = [e.get_data() for e in eeg_arr]
                self.eye_arr = [e.get_data() for e in eye_arr]
                self.metadata = metadata
                self.labels = labels
                self.imgs = imgs

            def __getitem__(self, idx):
                return (
                    torch.tensor(self.eeg_arr[idx], dtype=torch.float32),
                    torch.tensor(self.eye_arr[idx], dtype=torch.float32),
                    self.metadata.iloc[idx].to_dict(),
                    torch.tensor(self.labels[idx], dtype=torch.long),
                    torch.tensor(self.imgs[idx], dtype=torch.float32)
                )

            def __len__(self):
                return len(self.labels)

        return TorchEIRDataset(self.eeg_arr, self.eye_arr, self.suply_data, self.labels, self.imgs)

        
    # def to_tensorflow(self):
    #     eeg_data = np.array([e.get_data() for e in self.eeg_arr], dtype=np.float32)
    #     eye_data = np.array([e.get_data() for e in self.eye_arr], dtype=np.float32)
    #     labels = np.array(self.labels, dtype=np.int64)
    #     imgs = np.array(self.imgs, dtype=np.float32)

    #     def gen():
    #         for i in range(len(labels)):
    #             yield eeg_data[i], eye_data[i], labels[i], imgs[i]

    #     return tf.data.Dataset.from_generator(
    #         gen,
    #         output_signature=(
    #             tf.TensorSpec(shape=eeg_data.shape[1:], dtype=tf.float32),
    #             tf.TensorSpec(shape=eye_data.shape[1:], dtype=tf.float32),
    #             tf.TensorSpec(shape=(), dtype=tf.int64),
    #             tf.TensorSpec(shape=(6, 6), dtype=tf.float32)
    #         )
    #     )

    
    # def to_catboost(self):
    #     # Плоские признаки (средние по времени)
    #     features = []
    #     for eeg, eye in zip(self.eeg_arr, self.eye_arr):
    #         eeg_feat = np.mean(eeg.get_data(), axis=1)
    #         eye_feat = np.mean(eye.get_data(), axis=1)
    #         features.append(np.concatenate([eeg_feat, eye_feat]))
    #     features = np.array(features)

    #     labels = np.array(self.labels)
    #     return CatBoostPool(data=features, label=labels)







class LazyLoadMorletDataset(TorchDataset):
    dataset_path: Path
    morlet_data_path: Path
    idx_to_record: List[Tuple[int, int, int]] #Maps index in dataset to (Subject_id, Trial_id, Sample_id)

    subject_dir_pattern = 'S_*'
    trial_dir_pattern = 'Trial_*'
    sample_eeg_pattern = 'exec_EEG_*'
    sample_eog_pattern = 'exec_EOG_*'

    def __init__(self, 
                 dataset_path: Union[Path, str],
                 morlet_data_path: Union[Path, str],
                 task_type: str = 'all',
                 eeg_resampling_freq: Optional[int] = None,
                 max_morlet_wav_len: Optional[int] = 309,
                 samples_to_exclude: Tuple[int, ...] = (),
                 subjects_to_exclude: Tuple[int, ...] = (),
                 n_jobs: int = 8,
                 eog_needed: bool = True,
                 wavelet_needed: bool = True,
                 max_eeg_raw_length: Optional[int] = None,
                 max_eog_raw_length: Optional[int] = None):
        
        self.dataset_path = Path(dataset_path)
        self.morlet_data_path = Path(morlet_data_path)
        self.task_type = task_type
        self.n_jobs = n_jobs
        self.eog_needed = eog_needed
        self.wavelet_needed = wavelet_needed
        self.max_eeg_raw_length = max_eeg_raw_length
        self.max_eog_raw_length = max_eog_raw_length
        self.idx_to_record = []

        self.eeg_resampling_freq = eeg_resampling_freq
        self.max_morlet_wav_len = max_morlet_wav_len
        
        self.samples_to_excluse = samples_to_exclude
        self.subjects_to_exclude = subjects_to_exclude
        
        self.idx_to_record = self.__collect_valid_trial_paths(self.dataset_path)
        self.labels, self.images, self.metadata = self.__load_all_metadata(self.dataset_path, self.idx_to_record)


    def __getitem__(self, index):
        subject_index, trial_index, sample_index = self.idx_to_record[index]
        trial_path = self.get_trial_subpath_by_ids(subject_index, trial_index)
        eeg_sample_path = self.dataset_path / trial_path / (self.sample_eeg_pattern.replace("*", str(sample_index), 1) + ".fif")
        eog_sample_path = self.dataset_path / trial_path / (self.sample_eog_pattern.replace("*", str(sample_index), 1) + ".fif")
        morlet_sample_path = self.morlet_data_path / trial_path / f"exec_morlets_{subject_index}_{trial_index}_{sample_index}.npz"

        EEG = self.__load_eeg(eeg_sample_path, self.eeg_resampling_freq, self.max_eeg_raw_length)
        
        if self.eog_needed:
            EOG = self.__load_eog(eog_sample_path, self.max_eog_raw_length)

        if self.wavelet_needed:
            power_wav, phase_wav = self.__load_morlets(morlet_sample_path)

        label = self.labels[index]
        image = self.images[index]
        metadata = self.metadata.iloc[index]

        if self.eog_needed and self.wavelet_needed:
            return EEG, EOG, power_wav, phase_wav, label, image, metadata
        elif self.eog_needed:
            return EEG, EOG, label, image, metadata
        elif self.wavelet_needed:
            return EEG, power_wav, phase_wav, label, image, metadata
        else:
            return EEG, label, image, metadata

        
    def __len__(self):
        return len(self.idx_to_record)

    
    def __collect_valid_trial_paths(self, root_dir: str, check_eog_presense: bool = True):
        root_path = Path(root_dir)
        idx_to_record = []

        for s_path in root_path.glob(self.subject_dir_pattern):
            if not s_path.is_dir():
                continue
            current_subject_index = self.__get_index_from_dir_name(s_path, self.subject_dir_pattern)

            if current_subject_index in self.subjects_to_exclude:
                continue

            for trial_path in s_path.glob(self.trial_dir_pattern):
                if not trial_path.is_dir():
                    continue
                current_trial_index = self.__get_index_from_dir_name(trial_path, self.trial_dir_pattern)
                for eeg_sample_path in trial_path.glob(self.sample_eeg_pattern):
                    if not eeg_sample_path.is_file():
                        continue
                    current_sample_index = self.__get_index_from_dir_name(eeg_sample_path, self.sample_eeg_pattern)
                    eog_path = trial_path / self.sample_eog_pattern.replace("*", str(current_sample_index) + ".fif")
                    if check_eog_presense and not eog_path.exists():
                        continue
                    if current_sample_index in self.samples_to_excluse:
                        continue

                    idx_to_record.append((current_subject_index, current_trial_index, current_sample_index))
        idx_to_record.sort()
        return idx_to_record

    
    def get_index_by_ids(self, subject_id: int, trial_id: int, sample_id: int) -> int:
        triplet = (subject_id, trial_id, sample_id)
        if triplet not in self.idx_to_record:
            return None
        
        return self.idx_to_record.index(triplet)

    
    def get_trial_subpath_by_ids(self, subject_index: int, trial_index: int):
        return Path(self.subject_dir_pattern.replace("*", str(subject_index), 1)) / self.trial_dir_pattern.replace("*", str(trial_index), 1)

    
    def __get_index_from_dir_name(self, dir_path: Path, dir_pattern: str) -> int:
        return int(str(dir_path.name).replace(dir_pattern[:-1], "").replace(".fif", ""))


    def __load_eeg(self, 
                   eeg_path: Union[Path, str], 
                   eeg_resampling_freq: Optional[int] = None, 
                   max_length: Optional[int] = None):
        eeg = mne.io.read_raw_fif(eeg_path, preload=True, verbose='ERROR')
        if max_length:
            eeg.crop(tmax=max_length / eeg.info['sfreq'], include_tmax=False)
        if eeg_resampling_freq is not None:
            eeg.resample(eeg_resampling_freq, n_jobs=self.n_jobs, verbose='ERROR')
        eeg = torch.from_numpy(eeg.get_data(verbose='ERROR'))

        return eeg


    def __load_eog(self, 
                   eog_path: Union[Path, str], 
                   max_length: Optional[int] = None):
        eog = mne.io.read_raw_fif(eog_path, preload=True, verbose='ERROR')
        # Добавил проверку среза, чтобы не упало, если данные короче max_length
        eog_data = eog.get_data(verbose='ERROR')
        if max_length is not None:
            eog_data = eog_data[:, :max_length]
        eog = torch.from_numpy(eog_data)

        return eog


    def __load_morlets(self, morlet_path: Path) -> Tuple[np.array, np.array]:
        loaded_morlet_data = dict(np.load(morlet_path))

        power_wav = np.array(loaded_morlet_data[f'power'][:, :, :self.max_morlet_wav_len])
        phase_wav = np.array(loaded_morlet_data[f'phase'][:, :, :self.max_morlet_wav_len])

        power_wav_combined = power_wav.transpose(1, 0, 2).reshape(power_wav.shape[0], power_wav.shape[1]*power_wav.shape[2])
        phase_wav_combined = phase_wav.transpose(1, 0, 2).reshape(phase_wav.shape[0], phase_wav.shape[1]*phase_wav.shape[2])

        return torch.from_numpy(power_wav_combined), torch.from_numpy(phase_wav_combined)

    # def __load_metadata(self, trial_path: Path, subject_id: int, trial_id: int):
    #     labels = None
    #     images = None
    #     metadata_collection = None

    #     with open(os.path.join(trial_path, "labels.json"), "r") as f:
    #         labels_data = json.load(f)["blocks"]
    #         for block in labels_data:
    #             task_type = block["type"]
    #             if self.task_type == task_type or self.task_type == 'all':
    #                 exec_idx = block["Exec_Block_Index"]

    #                 if exec_idx in self.samples_to_excluse:
    #                     continue

    #                 labels.append(block.get("pattern_id", -1))
    #                 images.append(np.array(block["img"], dtype=np.int8))

    #                 metadata_collection.append({
    #                     "subject_id": subject_id,
    #                     "trial_id": trial_id,
    #                     "task_type": task_type
    #                 })            

    #     return labels, images, metadata_collection
    

    def __load_all_metadata(self, dataset_path: Path, idx_to_record: List[Tuple[int, int, int]]) -> Tuple[torch.Tensor, torch.Tensor, pd.DataFrame]:
        labels = []
        images = []
        metadata = pd.DataFrame(columns=["subject_id", "trial_id", "task_type"])

        last_pair = None

        for subject_id, trial_id, sample_id in idx_to_record:
            if last_pair == (subject_id, trial_id):
                continue
            last_pair = (subject_id, trial_id)

            trial_path = dataset_path / self.get_trial_subpath_by_ids(subject_id, trial_id)

            with open(os.path.join(trial_path, "labels.json"), "r") as f:
                labels_data = json.load(f)["blocks"]

                for block in labels_data:
                    task_type = block["type"]
                    if task_type == self.task_type or self.task_type == 'all':
                        exec_idx = block["Exec_Block_Index"]

                        if exec_idx in self.samples_to_excluse:
                            continue

                        pattern_id = block.get("pattern_id", -1)

                        metadata.loc[len(metadata)] = {
                            "subject_id": subject_id,
                            "trial_id": trial_id,
                            "task_type": task_type
                        }
                        labels.append(pattern_id)
                        images.append(np.array(block["img"]))

        labels = torch.tensor(labels, dtype=torch.int8)
        images = torch.tensor(images, dtype=torch.int8)

        return labels, images, metadata

