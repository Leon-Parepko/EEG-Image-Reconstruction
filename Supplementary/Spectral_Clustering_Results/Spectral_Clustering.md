---
title: "Spectral Clustering — результаты"
source: "Notion: https://app.notion.com/p/Spectral-Clustering-20a063e4eac480a0af88c76e769bddc2"
notion_last_edited: 2026-07-13
exported: 2026-12-01
language: ru
related_notebooks:
  - "Notebooks/Spectral_Analysis/Spectral_Clustering_All(FFT_PCA).ipynb"
  - "Notebooks/Spectral_Analysis/Spectral_Clustering_All(FFT_UMAP).ipynb"
  - "Notebooks/Spectral_Analysis/Spectral_Clustering_Exec(FFT_PCA).ipynb"
  - "Notebooks/Spectral_Analysis/Spectral_Clustering_Exec(FFT_UMAP).ipynb"
---

<!--
Как читать этот файл (для агентов).
- Это полный перенос страницы Notion «Spectral Clustering». Текст автора сохранён дословно
  (включая опечатки); изменена только разметка.
- Таблицы «Детальные выводы» в Notion имеют вид «строка = алгоритм кластеризации,
  столбец = пространство (PCA / t-SNE / UMAP / NTF)». Здесь каждая ячейка — отдельный
  раздел: `#### <Алгоритм> → <Пространство>`. Пустые ячейки помечены «(пусто в Notion)».
- Метки внутри ячеек: `**` — ключевой вывод по кластеризации, `*` — обычный вывод.
  В Notion они стоят в начале строки ячейки; здесь, чтобы не путать с разметкой Markdown,
  они записаны в начале пункта списка как «[**]» и «[*]».
- Разделы «Сводка … (машинно-читаемая)» добавлены при переносе: это выжимка из текста
  страницы, новых утверждений в них нет.
- `SCD optimized` — оптимальные параметры кластеризации.
- Обозначения записей: `S<id>` — испытуемый, `_T1`/`_T2` — сессия (trial).
- Исходный экспорт Notion без правок: `Spectral_Clustering_notion_export_raw.md`.
-->

# Spectral Clustering

## Задачи

- Выделить **Core Cluster** (основное скопление данных 70–80% всех данных)
- Выделить **Outliers** (конкретные записи, которые точно нельзя использовать)

---

## Часть 1. Между испытуемыми (FFT)

### Метод

1. Используем FFT спектры полных записей экспериментов - 60 записей (показывает усредненный спектр для каждого триала каждого человека).
2. Далее снижаем размерность с помощью PCA или UMAP (пространства оптимизированы по методу лолоктя, и trustworthiness соответственно).
3. На этом пространстве считаем кластеризации (KNN, DBSCAN, HDBSCAN, GMM, Spectral Clustering, Agglomerative), так же с оптимизированными параметрами.
4. Изучаем полученные результаты, интерпретируем, и исследуем окрестности оптимизированных параметров.

### Результаты

- **Core Cluster Candidates (испытуемые):**
    1. PCA - Поскольку почти все кластеризации непреднамеренно разделяют по гендеру, на мой взгляд, наиболее репрезентативным будет использовать основной кластер KNN/DBSCAN или слить 2 “гендер кластера” из AC.
    2. UMAP -такая же ситуация, но я бы рекомендовал протестировать все кластеры кроме SC (ибо там результат как в PCA).

- **Outliers Candidates (испытуемые):**
    1. 🔴 **S6 - Аномальный:**
        - **Положение в пространстве:** дaльше всех от основного скопления.
        - **Кластеризации:** почти на всех отделяется.
        - **Спектры+NTF:** Очень много альфа ритма. Более того, на T1 (частично на T2) рассинхронизация участков. Mного высокочатотной активности.
    2. 🔴 **S34 - Аномальный:**
        - **Положение в пространстве:** на PCA далеко от скопления, а на UMAP нет.
        - **Кластеризации:** на PCA часто образуют отдельный кластер, на UMAP часто в клстере с S6.
        - **Спектры+NTF:** Спектры относительно плоские без четких пиков. На NTF много неидентифицированной компоненты 10.
    3. 🔴 **S27 - Aномальный (ломает стат тесты):**
        - **Положение в пространстве:** норм.
        - **Кластеризации:** норм.
        - **Спектры+NTF:** фронтальный канал очень мощный на спектре (можно удалить этот канал). В кластеризации выглядит норм.
    4. 🟡 **S21 - Возможно:**
        - **Положение в пространстве:** немного отделен от скопления.
        - **Кластеризации:** норм.
        - **Спектры+NTF:** много высокочастотной активности на NTF.
    5. 🟡 **S20 - Возможно:**
        - **Положение в пространстве:** на UMAP дальше всех, а на PCA норм.
        - **Кластеризации:** на UMAP в большинстве кластеризаций объеденяет c S6 в один кластер.
        - **Спектры+NTF:** Много альфа ритма на NTF.

- **Bonus:**
    1. UMAP+KNN разделяет записи по gender c точностью acc 0.78.

        ```text
        Cluster 0: {'f': 22, 'm': 5}
        Cluster 1: {'m': 25, 'f': 8}

        precision    recall  f1-score   support
        f       0.81      0.73      0.77        30
        m       0.76      0.83      0.79        30
        ```

> **TODO** Перепроверить этот вывод на новых кластерах.
>
> 1. на 2x2 суб-кластера. Для большего понимания разделим их на 1.1, 1.2, 2.1, 2.2:
>     1. 1 кластер (в сравнении со 2) - имеет 2 пика на 7hz и 10hz и пологий пик на 20hz.

### Сводка по испытуемым (машинно-читаемая)

Сводка составлена из текста выше и вывода таблицы ниже; новых утверждений не добавлено.

| Запись | Статус | Кто указывает |
| --- | --- | --- |
| S6 | 🔴 аномальный (точно) | визуально (PCA), DBSCAN, Spectral, Agglomerative; UMAP — далеко от скопления |
| S34 | 🔴 аномальный (точно) | визуально (PCA), KNN, Agglomerative |
| S27 | 🔴 аномальный (ломает стат тесты) | спектры: мощный фронтальный канал; в кластеризации норм |
| S21 | 🟡 возможно | визуально (PCA), Agglomerative; NTF — высокочастотная активность |
| S3_T2 | 🟡 возможно | визуально (PCA), GMM |
| S20 | 🟡 возможно | UMAP (дальше всех), Spectral; NTF — альфа |
| S33_T2, S8_T1, S4_T2 | маловероятно | HDBSCAN |
| S29_T1, S1_T1 | маловероятно | Spectral |
| S21_T2 | маловероятно | GMM |
| S10_T2 | маловероятно | Agglomerative |

### Детальные выводы (между испытуемыми)

`SCD optimized` - оптимальные параметры кластеризации

`**` - Ключевой вывод по кластеризации, результат который считается главным

Столбцы таблицы Notion: **PCA (Normal)**, **t-SNE (Normal)**, **UMAP (Normal)**, **NTF (NON-Normal) rank=12**.

#### Визуально → PCA (Normal)

PCA n_components=3

- [*] Gender отлично различается в самом пространстве
- [*] Age возможно тоже разделяется , но зависимость не четкая.
- [*] S6, S34, S21, S3_T2 находятся на значительном расстоянии от общего скопления. Возможно это аномальные значения.

#### Визуально → t-SNE (Normal)

- [*] Ничего интересного - сильно диффузное пространство при cosine и при euclidean

#### Визуально → UMAP (Normal)

**Для Core Cluster - 10 соседей (16% выборки)**
*Почему: Мы ожидаем что статистически, максимальный размер выбросов составляет 16% всей выборки (среднее между 10%-20%), а значит core cluster должен однозначно быть больше этого значения.*

UMAP n_components=3, n_neighbors=10, min_dist=0.005, metric='cosine’ (по trustworthiness 0.922, отличное, но не лучшее)

- Евклидова метрика не репрезентативна (низкий trustworthiness).
- 2 клстера четко разделяют по Gender.
- Разбиение по Age, S_id, T_id, Handiness не наблюдается

**Для Outlier - 5 соседей (8% выборки)**
*Почему: Такая же логика, но теперь допускаем дробление на мелкие sub-кластеры.*

UMAP n_components=3, n_neighbors=5, min_dist=0.07, metric=cosine (по trustworthiness 0.934, отличное, но не лучшее.)

- Евклидова метрика не репрезентативна (низкий trustworthiness).
- 4-5 мелких клстеров со сложной структурой.
- Основное скопление отделяется.
- Разбиение по gender нечеткое, по Age, S_id, T_id, Handiness не наблюдается.
- S20 дальше всего от отосновного скопления
- Интересно, S6 далеко от главного скопления, а вот S34 не очень.

#### Визуально → NTF (NON-Normal) rank=12

- [*] Альфа ритм хорошо локализуется в затылочной коре с правой стороны. Много присутствует у S6 и S20. смотреть rank 11.
- [*] Высокочастотна составляющая (возможно шум) присутствует в основном в височных (немного в теменных) долях. Много у S6, S30, S21, S15_T1. Смотреть rank 12.
- [*] Низкочастотная дельта выделяется только в НЕ репрезентативных компонентах, но почти всегда в фронтальных облостях.
- [*] БОльшая часть ранков относятся только к одному subject (отражают его специффический спектр) и НЕ могут быть использованы для генерализации. Оптимальное окно rank [11, 12] (меньше - только 1 генерализирующая компонента, больше - слишком спеццифические паттерны).

#### KNN → PCA (Normal)

PCA n_components=34

- [**] При k=3:  2 из кластеров разделяют выборку по гендеру. A 1 кластер выделяет эсперименты S34.
- [*] При k=2: разделение по гендеру:

```text
Cluster 0: {'f': 18, 'm': 6}
Cluster 1: {'m': 24, 'f': 12}

precision    recall  f1-score   support
f       0.75      0.60      0.67        30
m       0.67      0.80      0.73        30

Accuracy: 0.7000
```

#### KNN → t-SNE (Normal)

PCA n_components=34

TSNE perplexity=10, max_iter=10000, metric='euclidean’

- [*] Ничего интересного

#### KNN → UMAP (Normal)

UMAP n_components=27, n_neighbors=5, min_dist=0.07, metric='cosine’

- [*] n_clusters=2 Разделение по гендеру:

```text
Cluster 0: {'f': 22, 'm': 5}
Cluster 1: {'m': 25, 'f': 8}

precision    recall  f1-score   support
f       0.81      0.73      0.77        30
m       0.76      0.83      0.79        30

Accuracy: 0.7833
```

- [**] n_clusters=3 выделяет S6, S34 и другие записи в отдельный кластер (возможно это кластер выбрасов).
- [*] n_clusters=4 не понятно, но кластер с S6, S34, идр. по прежнему остался.
- [*] n_clusters=5 не понятно, но кластер с S6, S34 разбивается на 2 отдельных.
- [*] n_clusters=12 (интересное по SCD) много средних кластеров, но можно отметить самый дальний кластер (8 точек) образованный S6, S1, S20, S29_T1, S8_T2.

#### KNN → NTF (NON-Normal) rank=12

(пусто в Notion)

#### DBSCAN → PCA (Normal)

PCA n_components=34

Тут я смотрел несколько удачных локтей при min_samples=2:

- [**] При eps=180: 3 кластера - 2 диффузных (хз что это) и 1 выделяет S6.
- [*] При eps=145: 2 кластера - разделение по гендеру (плохое)

```text
Cluster -1: {'f': 12, 'm': 7}
Cluster 0: {'f': 18, 'm': 23}

precision    recall  f1-score   support
f       0.63      0.40      0.49        30
m       0.56      0.77      0.65        30

Accuracy: 0.5833
```

#### DBSCAN → t-SNE (Normal)

PCA n_components=34

TSNE perplexity=10, max_iter=10000, metric='euclidean’

- [*] Не плохо отражает локализацию клстеров.

#### DBSCAN → UMAP (Normal)

UMAP n_components=27, n_neighbors=5, min_dist=0.07, metric='cosine’

- [**] При eps=1.25, min_samples=3: Не понятно 4 кластера.
- [*] При eps=1.17, min_samples=3: Не понятно 7 кластеров.

#### DBSCAN → NTF (NON-Normal) rank=12

Ничего интересного.

Пробовал по всем 15 ранкам и выборочно только по 7, 13, 15, находит только 1 кластер с разными параметрами eps, min_samples. При ранге 30 и eps [2.6 - 3.5] и min_samples 3 - число кластеров варируется от 2 до 4, но они похоже не очень репрезентативные.

#### HDBSCAN → PCA (Normal)

PCA n_components=34
HDBSCAN min_cluster_size=2 (не кластеризирует)

PCA n_components=20 (ниже - больше кластеров)
HDBSCAN min_cluster_size=2

- [**] 3 нечетких не надежных кластера, один из которых содержит только 3 записи (S33_T2, S8_T1, S4_T2).  Похоже на разбиение по полу.

```text
Cluster -1: {'f': 26, 'm': 18}
Cluster 0: {'m': 11, 'f': 2}
Cluster 1: {'m': 1, 'f': 2}

precision    recall  f1-score   support
f       0.60      0.93      0.73        30
m       0.85      0.37      0.51        30

Accuracy: 0.6500
```

#### HDBSCAN → t-SNE (Normal)

PCA n_components=34

TSNE perplexity=10, max_iter=10000, metric='euclidean’

- [*] Ничего интересного

#### HDBSCAN → UMAP (Normal)

UMAP n_components=27, n_neighbors=5, min_dist=0.07, metric='cosine’

- [*] При min_cluster_size≤3: Не понятно, мелкие кластеры.
- [**] При min_cluster_size>3: всегда 3 нестабильных кластера, один из которых возможно кластер выбросов.

#### HDBSCAN → NTF (NON-Normal) rank=12

(пусто в Notion)

#### GMM → PCA (Normal)

PCA n_components=34

- [*] При n_components=2: Идентично KNN k=2:

```text
Cluster 0: {'f': 18, 'm': 6}
Cluster 1: {'m': 24, 'f': 12}

precision    recall  f1-score   support
f       0.75      0.60      0.67        30
m       0.67      0.80      0.73        30

Accuracy: 0.7000
```

- [*] При n_components=3 (SCD optimized): Идентично KNN k=3
- [**] При n_components=4: более удачное разделение по гендеру 2х крупных кластеров, и добавляется кластер выброс из S3_T2, S21_T2

```text
Cluster 0: {'f': 17, 'm': 4}
Cluster 1: {'m': 25, 'f': 10}
Cluster 2: {'f': 2}
Cluster 3: {'f': 1, 'm': 1}

precision    recall  f1-score   support
f       0.80      0.67      0.73        30
m       0.71      0.83      0.77        30

Accuracy: 0.7500
```

- [*] При n_components=6 (BIC optimized): 1 крупный кластер и 5 мелких диффузных. Плохо интерпретируется.

#### GMM → t-SNE (Normal)

PCA n_components=34

TSNE perplexity=10, max_iter=10000, metric='euclidean’

- [*] Не плохо отражает локализацию клстеров.

#### GMM → UMAP (Normal)

UMAP n_components=27, n_neighbors=5, min_dist=0.07, metric='cosine’

- [*] При любых n_components: Идентично KNN:

```text
Cluster 0: {'f': 22, 'm': 5}
Cluster 1: {'m': 25, 'f': 8}

precision    recall  f1-score   support
f       0.81      0.73      0.77        30
m       0.76      0.83      0.79        30

Accuracy: 0.7833
```

#### GMM → NTF (NON-Normal) rank=12

(пусто в Notion)

#### Spectral Clustering → PCA (Normal)

PCA n_components=34
SC affinity='nearest_neighbors'

- [*] При n_clusters=2 разбиение по Gender. Качество классификации идентично почти как GMM (хотя там целых 4 класса).

```text
Cluster 0: {'f': 20, 'm': 6}
Cluster 1: {'f': 10, 'm': 24}

precision    recall  f1-score   support
f       0.77      0.67      0.71        30
m       0.71      0.80      0.75        30

Accuracy: 0.7333
```

- [**] При n_clusters=3 (SCD optimized): появляется еще один средний кластер из S6, S20, S29_T1, S1_T1.

#### Spectral Clustering → t-SNE (Normal)

PCA n_components=34

TSNE perplexity=10, max_iter=10000, metric='euclidean’

- [*] Не плохо отражает локализацию клстеров.

#### Spectral Clustering → UMAP (Normal)

UMAP n_components=27, n_neighbors=5, min_dist=0.07, metric='cosine’
SC affinity='nearest_neighbors'

- [*] При n_clusters=2 разбиение по Gender. Качество классификации идентично SC+PCA.

```text
Cluster 0: {'f': 20, 'm': 6}
Cluster 1: {'f': 10, 'm': 24}

precision    recall  f1-score   support
f       0.77      0.67      0.71        30
m       0.71      0.80      0.75        30

Accuracy: 0.7333
```

- [**] При n_clusters=3 (SCD optimized): идентично SC+PCA.
- [*] n_clusters=7 (интересное по SCD): Не понятно, много мелких кластеров

#### Spectral Clustering → NTF (NON-Normal) rank=12

(пусто в Notion)

#### Agglomerative Clustering → PCA (Normal)

PCA n_components=34
AC linkage='ward’

- [*] При n_clusters=2: Лучший результат классификации по gender:

```text
Cluster 0: {'f': 22, 'm': 8}
Cluster 1: {'m': 22, 'f': 8}

precision    recall  f1-score   support

f       0.73      0.73      0.73        30
m       0.73      0.73      0.73        30

Accuracy: 0.7333
```

- [*] При n_clusters=3: добавляется кластер из S34, S21.
- [**] При n_clusters=4: добавляет кластер из S6 и S10_T2.
- [*] При n_clusters>=5 дробит мелкие кластеры на отдельных субъектов.

#### Agglomerative Clustering → t-SNE (Normal)

PCA n_components=34

TSNE perplexity=10, max_iter=10000, metric='euclidean’

- [*] Ничего интересного

#### Agglomerative Clustering → UMAP (Normal)

UMAP n_components=27, n_neighbors=5, min_dist=0.07, metric='cosine’
AC linkage='ward’

- [*] При n_clusters=2: Разбиение по gender:

```text
Cluster 0: {'m': 25, 'f': 9}
Cluster 1: {'f': 21, 'm': 5}

precision    recall  f1-score   support
f       0.81      0.70      0.75        30
m       0.74      0.83      0.78        30

Accuracy: 0.7667
```

- [*] При n_clusters=3: Не понятно.
- [**] При n_clusters=4 (интересное по SCD): почти идентично KNN при n=3 но дополнительно дробит основной кластер на 2.
- [*] При n_clusters≥5: Не понятно

#### Agglomerative Clustering → NTF (NON-Normal) rank=12

(пусто в Notion)

#### Вывод → PCA (Normal)

- [*] Аномальные записи:
    - S6, S34 (точно),
    - S21, S3_T2 (возможно),
    - S33_T2, S8_T1, S4_T2, S29_T1, S10_T2 (маловероятно)
- [*] Gender четко сепарируется (balanced acc 0.73 для AC)

Визуально - S6, S34, S21, S3_T2
KNN - S34
DBSCAN - S6
HDBSCAN - S33_T2, S8_T1, S4_T2
GMM - согласен с KNN + S3_T2, S21_T2
Spectral - S6, S20, S29_T1, S1_T1
Agglomirative - S34, S21, S6, S10_T2

#### Вывод → t-SNE (Normal)

Попробовать TODO PCA Dim 17

#### Вывод → UMAP (Normal)

- Стабильное и четкое разбиение на 2 кластера (гендер).
- Интересно, S6 далеко от главного скопления, а вот S34 не очень.
- [*] Менее стабильное разбиение на 4-5 суб-кластера со сложной структурой: очень трудно интерпретировать.
- Если предположить что S6 и S34 - выбросы, возможный “кластер выбросов” находят KNN, GMM, HDBSCAN, и AC.

**TODO ПРОВЕРЬ ЭТО:**

- [*] UMAP разделяет четко разделяет по пикам alpha активности. Например кластер 1.2 отчечает за пик на 10hz.
- [*] UMAP разделяет по кол-ву высокочастотной активности. Кластер 2.2 отличается бОльшей мощностью высокочастотной активности.

#### Вывод → NTF (NON-Normal) rank=12

(пусто в Notion)

---

## Часть 2. Только Execution (FFT)

### Метод

Самое главное отличие здесь, что мы переходим от испытуемых к целевым блокам.

1. Используем FFT спектры уже только целевых блоков Execution - 1260 записей (показывает слой целевого сигнала, а не слой испытуемых).
2. Далее все так же как и в предыдущем случае …

### Результаты

- **Core Cluster Candidates (целевые блоки):**
    1. PCA - В разрезе целевых блоков, тут прастренство стремится разделяеться уже по испытуемым (а не по гендеру), что более актуально для задачи Core Cluster. Более того, подобный Core Cluster более эффективно использует данные (не выкидывать испытуемого, а выкинуть только его плохие блоки). Однако, как и в предыдущем анализе, я бы рекомендовал брать Core Cluster из KNN, DBSCAN, или их пересечение.
    2. UMAP - метод тоже стремится разделить данные по испытуемым, но из за особенностей umap, я бы не использовал его для Core Cluster в целом. umap притягивает друг к другу схожие точки, от чего плохие блоки одного испытуемого, могут притянуться, смазав outlierы (увеличение min_dist …TODO… ).

- **Outliers Candidates (целевые блоки):**

    Найденные аномальные целевые блоки (PCA, TSNE, UMAP согласны) смогли объяснить нескольких аномальных испытуемых из предыдущего анализа:

    1. 🔴 S34_T1 - 3 random блока
    2. 🔴 S27_T1 - 7 geometric блока

- **Bonus:**
  UMAP выдал несеолько полезных но сомнительных выводов:
    1. 🟡 S9 - вероятный выброс. но тут umap отделяет не конкретные блоки, а всего испытуемого.
    2. SC возможно находит какую-то сложную зафисимость, ибо кластеры отличны от PCA.

### Сводка по блокам (машинно-читаемая)

Сводка составлена из текста выше и вывода таблицы ниже; новых утверждений не добавлено.

| Блоки | Статус | Кто указывает |
| --- | --- | --- |
| S27_T1, 7 geometric блоков | 🔴 аномальные | KNN k=8 (PCA), t-SNE визуально, UMAP |
| S34_T1, 3 random блока | 🔴 аномальные | KNN k=4 (PCA) |
| S34_T1, 2 random блока | 🔴 аномальные | визуально (PCA) |
| S34, все блоки | аномальные по UMAP | UMAP (в отличие от PCA указывает на все блоки) |
| S9 (весь испытуемый; почти все блоки S9_T2) | 🟡 вероятный выброс, сомнительно | UMAP |
| S3_T2, 4 geometric блока | далеко от скопления | визуально (PCA) |
| S10, 3 random блока | далеко от скопления | визуально (PCA) |
| S8, 2 rand/geom блока | далеко от скопления | визуально (PCA) |
| S5 (блоки) | отделены | HDBSCAN min_cluster_size=5 (PCA) |
| S14, S7 (некоторые блоки) | отделены от основного кластера | UMAP (Core Cluster, 30 соседей) |

Рекомендованный **Core Cluster** (целевые блоки): PCA — KNN k=2; DBSCAN min_samples=4 eps=300 (или пересечение KNN и DBSCAN); UMAP — DBSCAN min_samples=4 eps=1.2; HDBSCAN min_cluster_size=2.

### Детальные выводы (только Execution)

`SCD optimized` - оптимальные параметры кластеризации

`**` - Ключевой вывод по кластеризации, результат который считается главным

Столбцы таблицы Notion: **PCA (Normal)**, **t-SNE (Normal)**, **UMAP (Normal)** (столбца NTF здесь нет).

#### Визуально → PCA (Normal)

PCA n_components=3

- Gender различается в самом пространстве но хуже
- Отдельные блоки находятся на значительном расстоянии от общего скопления. Возможно эти блоки, делают записи плохих субъектов, из предыдущего анализа, аномальными:
    - 4 geometric блока S3_T2
    - 3 random блока S10
    - 2 random блока S34_T1
    - 2 rand/geom блока S8

#### Визуально → t-SNE (Normal)

- [*] Сильно диффузное пространство при euclidean.
- [*] При cosine четко разделяет по субъектам

#### Визуально → UMAP (Normal)

**Для Core Cluster - 30 соседей (2.5% выборки)**
*Почему: крупный масштаб, вывел имперически, меньше и больше дает неустойчивость. …TODO…*

UMAP n_components=3, n_neighbors=30, min_dist=0.05, metric='cosine’ (по trustworthiness 0.935)

- Евклидова метрика не репрезентативна (низкий trustworthiness).
- Четкое разделение по исаытуемым (не Gender).
- Разбиение по Age, T_id, Handiness не наблюдается
- Отделяет от основного кластера некотороые блоки записи S34, S14, S9, S7

**Для Outlier - 5 соседей (<1% выборки)**
*Почему: Хотим рассмотреть отдельные outlier блоки не фокусируясь на испытуемых (масштаб 5 блоков < 42 (на испытуемого), 21 (на сессию), 7 (на task)).*

UMAP n_components=3, n_neighbors=5, min_dist=0.3, metric=cosine (по trustworthiness 0.982)

- Евклидова метрика не репрезентативна (низкий trustworthiness).
- Четкое разделение по исаытуемым (не Gender).
- Разбиение по Age, T_id, Handiness не наблюдается
- Основное скопление состоит из 2 крупных кластеров.
- Отделяет от основного скопления те самые 7 geometric блока у S27_T1.
- Помимо этого отделяет почти все блоки S9_T2 и S34

#### KNN → PCA (Normal)

PCA n_components=800

- [*] При k=2: отсекает хвост всего распределения (можно использовать как Core Cluster).
- [*] При k=3: отделяет по 1 блоку
- [*] При k=4: дополнительно отделяет 3 random целевых блока S34_T1
- [*] При k=5-7: отделяет по 1 блоку
- [**] При k=8 (SCD optimized): дополнительно отделяет 7 geometric целевых блока S27_T1.

#### KNN → t-SNE (Normal)

PCA n_components=800

TSNE perplexity=10, max_iter=20000, metric="cosine", init="pca”

- [*] 7 geometric целевых блока S27_T1 четко визуализируются и находятся далеко от общего скопления.

#### KNN → UMAP (Normal)

UMAP n_components=19, n_neighbors=5, min_dist=1, metric='cosine’ (по trustworthiness 0.989)

- [*] n_clusters=2: отделяет S9_T2
- [*] n_clusters=3-4: разделяет основной кластер на 2-3 субкластера
- [**] n_clusters=5-7: лучше всего, стабильно разделяет основной кластер уже на 4 субкластера
- [*] n_clusters=8 (SCD optimized): отделяет дальние точки (S9 и S27_T1), а основной кластер разделяет на 4-5 суб-кластеров

#### DBSCAN → PCA (Normal)

PCA n_components=800

Тут я смотрел несколько удачных локтей при min_samples=4:

- [*] При eps≤250: отделяет хвосты, но шумно.
- [**] При eps=300 (SCD optimized): тоже отделяет хвосты, менее шумно (можно использовать как Core Cluster).
- [*] При eps≥350: тоже отделяет хвосты, но уже слишком.

#### DBSCAN → t-SNE (Normal)

PCA n_components=800

TSNE perplexity=10, max_iter=20000, metric="cosine", init="pca”

- [*] Ничего интересного

#### DBSCAN → UMAP (Normal)

UMAP n_components=19, n_neighbors=5, min_dist=1, metric='cosine’ (по trustworthiness 0.989)

Тут я смотрел несколько удачных локтей при min_samples=4:

- [*] При eps≤1.0 (SCD optimized): месево какое-то (или скрытая зависимость)
- [**] При eps=1.2: менее шумно отделяет хвосты (можно использовать как Core Cluster)
- [*] При eps≥1.4: тоже отделяет хвосты, но уже слишком.

#### HDBSCAN → PCA (Normal)

PCA n_components=800

- [*] min_cluster_size=2: не кластеризирует
- [*] min_cluster_size=4: отделил S5 и частично S10_T2 (но в центре основного скопления данных)
- [**] min_cluster_size=5: точно отделил блоки S5
- [*] min_cluster_size >= 7: не кластеризирует

#### HDBSCAN → t-SNE (Normal)

PCA n_components=800

TSNE perplexity=10, max_iter=20000, metric="cosine", init="pca”

- [*] Ничего интересного

#### HDBSCAN → UMAP (Normal)

UMAP n_components=19, n_neighbors=5, min_dist=1, metric='cosine’ (по trustworthiness 0.989)

- [**] При min_cluster_size≥2: стабильно отделяет дальние точки (S9 и S27_T1) оставляя основной кластер (можно использовать как Core Cluster).

#### GMM → PCA (Normal)

PCA n_components=800

- [**] Идентично KNN

#### GMM → t-SNE (Normal)

PCA n_components=800

TSNE perplexity=10, max_iter=20000, metric="cosine", init="pca”

- [*] Аналогично KNN

#### GMM → UMAP (Normal)

UMAP n_components=19, n_neighbors=5, min_dist=1, metric='cosine’ (по trustworthiness 0.989)

- [**] Идентично KNN

#### Spectral Clustering → PCA (Normal)

PCA n_components=800
SC affinity='nearest_neighbors'

- [*] При n_clusters<=7: не понятно
- [**] При n_clusters=8 (SCD optimized): Просто разделяет по субъектам.

#### Spectral Clustering → t-SNE (Normal)

PCA n_components=800

TSNE perplexity=10, max_iter=20000, metric="cosine", init="pca”

- [*] Не плохо отражает локализацию клстеров (потому что SC и TSNE оба разделили по субъектам).

#### Spectral Clustering → UMAP (Normal)

UMAP n_components=19, n_neighbors=5, min_dist=1, metric='cosine’ (по trustworthiness 0.989)

- [**] n_clusters=7 (SCD optimized): не понятно (сильно диффузные кластеры), возможно скрытая зависимость
- [*] При иных значениях так же не понятно

#### Agglomerative Clustering → PCA (Normal)

PCA n_components=800
AC linkage='ward’

- [*] При n_clusters<=7: Отделяет хвосты
- [**] При n_clusters=8 (SCD optimized): Просто разделяет по субъектам.

#### Agglomerative Clustering → t-SNE (Normal)

PCA n_components=800

TSNE perplexity=10, max_iter=20000, metric="cosine", init="pca”

- [*] Не плохо отражает локализацию клстеров (потому что SC и TSNE оба разделили по субъектам).

#### Agglomerative Clustering → UMAP (Normal)

UMAP n_components=19, n_neighbors=5, min_dist=1, metric='cosine’ (по trustworthiness 0.989)

- [*] n_clusters=2: отделяет дальние точки (S27_T1)
- [*] n_clusters=3-8: разделил еще основной кластер на 2,3,4 субкластера, но немного криво относит очевидные выбросы (вроде S27_T1) к основному кластеру.
- [**] n_clusters=9 (SCD optimized): отделяет дальние точки (S9, S27_T1, S34), а основной кластер разделяет на 4-5 суб-кластеров

#### Вывод → PCA (Normal)

- [**] **Аномальные целевые блоки:**
    - 7 geometric блока S27_T1 (KNN)
    - 3 random блока S34_T1 (KNN)
    - 2 random блока S34_T1 (визуально)
- [**] **Core Cluster:**
    - KNN k=2
    - DBSCAN min_samples=4 eps=300

#### Вывод → t-SNE (Normal)

- [*] Подтверждает аномальность 7 geometric блока S27_T1

#### Вывод → UMAP (Normal)

- [**] **Аномальные целевые блоки:**
    - Подтверждает аномальность S27_T1 - 7 geometric блока
    - Подтверждает аномальность S34 - но в отличии от PCA указывает на все его блоки.
- [**] **Core Cluster:**
    - DBSCAN min_samples=4 eps=1.2
    - HDBSCAN min_cluster_size=2
- [*] Хорошо разделяет основной кластер на 4 субкластера (KNN, GMM, AC). Может быть полезно далее.
- [*] Вероятным выбросом, может быть S9. Но это выглядетт сомнительно - umap отделяет не конкретные блоки, а всего испытуемого, однако, стоит учесть.
- [*] SC возможно находит какую-то сложную зафисимость, ибо кластеры отличны от PCA.
