---
title: "Feature Importance — результаты"
source: "Notion: страница «Feature Importance» (id 391063e4eac480ab9fa4dfa869b2c937)"
exported: 2026-12-01
language: ru
related_notebooks:
  - "Notebooks/Spectral_Analysis/Feature_Importance(Morlet_UMAP).ipynb"
---

<!--
Как читать этот файл (для агентов).
- Это полный перенос страницы Notion «Feature Importance». Текст автора сохранён дословно
  (включая опечатки и незаполненные пункты «…»); изменена только разметка.
- Под каждой картинкой — блок «Содержимое рисунка»: числа из таблиц переписаны с картинок
  дословно, топомапы описаны словами. Эти блоки добавлены при переносе, в Notion их нет.
- Раздел «Параметры прогона» и «Примечание при переносе» тоже добавлены при переносе
  (по ноутбуку Feature_Importance(Morlet_UMAP).ipynb и AGENTS.md); в Notion их нет.
- Исходный экспорт Notion без правок: notion_export_raw/.
-->

# Feature Importance

## Только Execution (Morlet)

### Задачи

- **Feature importance** - какие фичи несут в себе полезные данные для классификации 14 паттернов и random vs geometric
    - **По каналам**
    - **По частотам**

### Результаты

- **Feature importance по каналам**
    - …

### Детальные выводы

1. Визуально: пространство …
2. UMAP + Morlet: Используя phase + power каждого целевого блока получаем 1260x63 вектора длинной 120510 (вектора каждого канала для каждого целевого блока). Далее скармливаем это 63 раза (данные каждого канала отдельно) в UMAP c 6 разными seeds. Далее прогоняем кластеризации с фиксированным кол-вом кластеров (14 как и классов). Далее определяем какой кластер к какому классу относится,. …ПРОДЕЛАЙ ВСЕ ТО ЖЕ САМОЕ С ГРУППАМИ ЧАСТОТ …
    1. DBSCAN и HDBSCAN (со стандарнтыми настройками) не конкуретноспособны.
    2. результатаы без нормализации по испытуемым:
        1. Усреднение по классу и каналам "Какая кластеризация в среднем справляется лучше всего?”

            ![Средний F1 по кластеризациям](figs/01_mean_f1_by_clustering.png)

        2. Усреднение по классам "Какой канал в среднем наиболее полезный?"

            ![Средний F1 по каналу и кластеризации — верх и низ таблицы](figs/02_mean_f1_by_channel_top_bottom.png)

            ![Топомапы macro F1 по кластеризациям](figs/03_topomap_macro_f1_by_clustering.png)

        3. Деталка по классам

            ![Топ-6 каналов и кластеризаций по каждому классу](figs/04_top6_channels_per_class.png)

            ![Топомапы F1 по каналам: кластеризация × класс](figs/05_topomap_f1_clustering_x_class.png)

3. (пустой пункт в Notion)
4. UMAP + Embeddings
    1. …
5. Carboost + Morlet
    1. …
6. Catboost + Embeddings
    1. …

---

## Содержимое рисунков (добавлено при переносе)

### Рис. 1 — `figs/01_mean_f1_by_clustering.png`

«Какая кластеризация в среднем справляется лучше всего?» — `average_f1`, усреднение по классам и каналам.

| Место | clustering | average_f1 |
| --- | --- | --- |
| 1 | GMM | 0.073711 |
| 2 | K-Means | 0.073626 |
| 3 | Agglomerative | 0.073232 |
| 4 | Spectral Clustering | 0.071986 |

### Рис. 2 — `figs/02_mean_f1_by_channel_top_bottom.png`

«Какой канал в среднем наиболее полезный?» — `average_f1` по паре (канал, кластеризация), отсортировано
по убыванию. Всего 252 строки (63 канала × 4 кластеризации); на картинке видны только первые и последние 5.

| Ранг | channel | clustering | average_f1 |
| --- | --- | --- | --- |
| 0 | C6 | Spectral Clustering | 0.089590 |
| 1 | O2 | Agglomerative | 0.088130 |
| 2 | TP10 | GMM | 0.086865 |
| 3 | P8 | Spectral Clustering | 0.086856 |
| 4 | PO4 | K-Means | 0.086572 |
| … | … | … | … |
| 247 | FC3 | K-Means | 0.057239 |
| 248 | FC3 | Agglomerative | 0.055621 |
| 249 | FC1 | Spectral Clustering | 0.053993 |
| 250 | F8 | Spectral Clustering | 0.053462 |
| 251 | AF8 | Spectral Clustering | 0.048248 |

### Рис. 3 — `figs/03_topomap_macro_f1_by_clustering.png`

«Macro F1 (avg by class)» — 4 топомапы (K-Means, GMM, Spectral Clustering, Agglomerative), общая шкала
F1 ≈ 0.048–0.090 (viridis). Описание словами:

- **K-Means:** пятна выше среднего — центрально-теменная область и височные края; в целом пёстро.
- **GMM:** самые высокие значения — правая теменно-затылочная область и правый височный край.
- **Spectral Clustering:** самый контрастный: высокие значения справа (центрально-височная зона в районе C6)
  и в правой теменно-затылочной области; самые низкие — правая лобная (AF8/F8) и правая височная окраина.
- **Agglomerative:** высокие значения — левая височная и правая теменно-затылочная области.

### Рис. 4 — `figs/04_top6_channels_per_class.png`

«Top 6 channels | clusterizations» — для каждого класса 6 лучших пар (кластеризация, канал) по F1 класса.

| Класс | Кластеризация | Канал | F1 |
| --- | --- | --- | --- |
| 0 | Spectral Clustering | CP4 | 0.167 |
| 0 | Spectral Clustering | PO8 | 0.164 |
| 0 | Spectral Clustering | CPz | 0.154 |
| 0 | Spectral Clustering | AF4 | 0.150 |
| 0 | Spectral Clustering | C5 | 0.149 |
| 0 | Spectral Clustering | P8 | 0.145 |
| 1 | Spectral Clustering | TP9 | 0.196 |
| 1 | Spectral Clustering | P8 | 0.182 |
| 1 | Spectral Clustering | FC4 | 0.179 |
| 1 | GMM | TP10 | 0.163 |
| 1 | Spectral Clustering | TP7 | 0.159 |
| 1 | Spectral Clustering | C3 | 0.156 |
| 2 | Spectral Clustering | C3 | 0.171 |
| 2 | Spectral Clustering | F1 | 0.170 |
| 2 | Spectral Clustering | AF4 | 0.163 |
| 2 | Spectral Clustering | PO8 | 0.159 |
| 2 | Spectral Clustering | CP2 | 0.154 |
| 2 | Agglomerative | PO8 | 0.151 |
| 3 | Spectral Clustering | C4 | 0.167 |
| 3 | Spectral Clustering | F3 | 0.160 |
| 3 | Spectral Clustering | PO3 | 0.155 |
| 3 | Spectral Clustering | FC5 | 0.155 |
| 3 | Agglomerative | TP7 | 0.155 |
| 3 | GMM | AF7 | 0.151 |
| 4 | Spectral Clustering | C1 | 0.186 |
| 4 | Spectral Clustering | P6 | 0.184 |
| 4 | Spectral Clustering | FC4 | 0.182 |
| 4 | Spectral Clustering | AF3 | 0.179 |
| 4 | Spectral Clustering | P1 | 0.178 |
| 4 | Spectral Clustering | CP4 | 0.176 |
| 5 | Agglomerative | PO4 | 0.159 |
| 5 | Spectral Clustering | F6 | 0.156 |
| 5 | GMM | PO7 | 0.153 |
| 5 | GMM | F8 | 0.152 |
| 5 | K-Means | PO7 | 0.151 |
| 5 | K-Means | F8 | 0.150 |
| 6 | Spectral Clustering | FC3 | 0.165 |
| 6 | Spectral Clustering | FC6 | 0.164 |
| 6 | Spectral Clustering | PO7 | 0.159 |
| 6 | GMM | CP3 | 0.152 |
| 6 | Spectral Clustering | AF4 | 0.151 |
| 6 | K-Means | CP5 | 0.151 |
| 7 | Spectral Clustering | AF7 | 0.166 |
| 7 | Spectral Clustering | T8 | 0.161 |
| 7 | Spectral Clustering | C1 | 0.158 |
| 7 | Agglomerative | AF3 | 0.154 |
| 7 | Spectral Clustering | FT7 | 0.151 |
| 7 | K-Means | AF3 | 0.147 |
| 8 | Spectral Clustering | C6 | 0.157 |
| 8 | Spectral Clustering | CP1 | 0.147 |
| 8 | Agglomerative | F6 | 0.141 |
| 8 | Agglomerative | Iz | 0.138 |
| 8 | GMM | F6 | 0.137 |
| 8 | Agglomerative | Fz | 0.133 |
| 9 | Spectral Clustering | P8 | 0.185 |
| 9 | K-Means | C1 | 0.169 |
| 9 | GMM | C1 | 0.166 |
| 9 | Spectral Clustering | AFz | 0.165 |
| 9 | Agglomerative | C1 | 0.163 |
| 9 | Spectral Clustering | P1 | 0.160 |
| 10 | Spectral Clustering | T7 | 0.156 |
| 10 | Spectral Clustering | PO3 | 0.154 |
| 10 | Agglomerative | TP8 | 0.152 |
| 10 | K-Means | FT8 | 0.150 |
| 10 | GMM | Fp2 | 0.147 |
| 10 | GMM | FT8 | 0.147 |
| 11 | Spectral Clustering | FT10 | 0.167 |
| 11 | Spectral Clustering | C4 | 0.166 |
| 11 | GMM | CP6 | 0.154 |
| 11 | K-Means | CP6 | 0.153 |
| 11 | Spectral Clustering | O2 | 0.150 |
| 11 | Agglomerative | C6 | 0.150 |
| 12 | Spectral Clustering | P5 | 0.181 |
| 12 | Spectral Clustering | CPz | 0.175 |
| 12 | Spectral Clustering | F3 | 0.156 |
| 12 | GMM | CP5 | 0.152 |
| 12 | K-Means | CP5 | 0.151 |
| 12 | GMM | FC6 | 0.149 |

Лучшая пара по каждому классу: 0 — CP4 (0.167), 1 — TP9 (0.196), 2 — C3 (0.171), 3 — C4 (0.167),
4 — C1 (0.186), 5 — PO4 (0.159), 6 — FC3 (0.165), 7 — AF7 (0.166), 8 — C6 (0.157), 9 — P8 (0.185),
10 — T7 (0.156), 11 — FT10 (0.167), 12 — P5 (0.181). Spectral Clustering — лучшая кластеризация в 12 из 13
классов (исключение — класс 5, Agglomerative). Пары с самым высоким F1 по классу приходятся на
Spectral Clustering, у которого при этом самое низкое среднее (рис. 1) — его F1 по каналам самый разбросанный (рис. 5).

### Рис. 5 — `figs/05_topomap_f1_clustering_x_class.png`

«F1 по каналам: кластеризация × класс» — сетка 4 строки (K-Means, GMM, Spectral Clustering, Agglomerative) ×
13 столбцов (Class 0 … Class 12), общая шкала F1 0.000–0.200. Описание словами:

- Строки K-Means, GMM и Agglomerative — умеренно пёстрые карты, большая часть значений ~0.05–0.12.
- Строка Spectral Clustering — самая контрастная: крупные зоны около 0 и отдельные пятна до ~0.2.
- Повторяющийся мотив почти во всех строках — пятна высоких значений по краям, в затылочной, теменно-затылочной и
  височных областях (например, Class 1, 5, 9, 11). Устойчивого общего для всех классов «важного» участка нет.

---

## Параметры прогона (добавлено при переносе, по ноутбуку)

Из `Notebooks/Spectral_Analysis/Feature_Importance(Morlet_UMAP).ipynb`:

- Данные: `exec_morlets.npz`, по каждому каналу power и phase складываются в один вектор блока.
- `INCLUDE_RAND_PATTERN = False` — блоки random pattern (метка −1) исключены, классов 13 (0…12, как на рисунках).
  В тексте Notion сказано «14 паттернов» / «14 как и классов».
- UMAP: `n_components=400`, `n_neighbors=3`, `min_dist=0.4`, `metric="cosine"`,
  `random_state ∈ {42, 228, 1337, 67, 777, 911}` (метрики усредняются по 6 seeds).
- Кластеризации: K-Means `k=14`, GMM `n_components=14`, Spectral Clustering `n_clusters=14`,
  Agglomerative `n_clusters=14`. DBSCAN и HDBSCAN отключены (закомментированы).
- Метрики: F1 по каждому классу (`f1_class_<k>`) и их среднее (`average_f1`), по каждой паре (канал, кластеризация).

## Примечание при переносе

Для 13 сбалансированных классов случайный уровень macro F1 ≈ 1/13 ≈ 0.077. Средние F1 на рис. 1 (0.072–0.074)
на этом уровне; разброс по каналам (0.048–0.090, рис. 2) не проверен на значимость относительно перестановок.
Это согласуется с выводом из `AGENTS.md` (раздел `Feature_Importance(experimental)/`): идентичность паттерна по
ЭЭГ кросс-субъектно не декодируется. Поэтому топомапы и рейтинги каналов здесь нельзя читать как карту
важности без нуль-распределения.
