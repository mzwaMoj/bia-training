# From Customer Behaviour to Repeat-Purchase Prediction and Customer Segmentation

Model Selection, KNN & Clustering · Data and practical notes

1. **Prediction.** Using only purchasing history available on 1 September 2011, can we predict whether an eligible customer will make a qualifying recorded UK purchase during September or October?
2. **Segmentation.** Using the same three historical measures, what groups of customers show similar purchasing behaviour within the development set?

Each CSV row represents one customer with at least one qualifying historical purchase. At the prediction boundary, the historical features are available and the September–October outcome is still unknown. The outcome is added retrospectively for supervised learning. `CustomerID` is a key for checking and matching rows. Both analyses use the same three historical features, and clustering uses those features alone.

## Source and attribution

This snapshot adapts Daqing Chen (2015), *Online Retail*, UCI Machine Learning Repository, dataset 352, DOI `10.24432/C5BW33`, under Creative Commons Attribution 4.0 International. The adaptation filters and deduplicates transaction lines, aggregates eligible UK purchasing history per customer, and derives a binary outcome from a later window. [UCI dataset record](https://archive.ics.uci.edu/dataset/352/online-retail) · [DOI](https://doi.org/10.24432/C5BW33) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

UCI describes 541,909 transaction records from 1 December 2010 to 9 December 2011 for a UK-registered online retailer whose customers include many wholesalers. It defines invoice and customer identifiers as nominal, `InvoiceDate` as the transaction timestamp, `UnitPrice` in sterling, `Country` as recorded country of residence, and a C-prefixed invoice as a cancellation. The listing reports six features and shows eight variables including identifiers. [UCI variable descriptions](https://archive.ics.uci.edu/dataset/352/online-retail)

Acquired from UCI on **30 November 2026** via the dataset record's Download link. [Official ZIP download](https://archive.ics.uci.edu/static/public/352/online%2Bretail.zip)

| File | Size in bytes | SHA-256 |
| --- | ---: | --- |
| `online+retail.zip` | 23,715,478 | `f5385cbb54bbebf7196389109c6b0621faab0c304e3702548165e71c84aede8b` |
| `Online Retail.xlsx` | 23,715,344 | `43465a06f2ccf7c8b5bd2892bc7defb52f97487934fe93b16ae4c3936424676d` |

## How the snapshot is constructed

The anchor is **1 September 2011 at 00:00**. Each window includes its start and excludes its end. Timestamps are read as recorded in the workbook with no timezone conversion.

| Use | Start, inclusive | End, exclusive |
| --- | --- | --- |
| Historical features and cohort | 2010-12-01 00:00 | 2011-09-01 00:00 |
| Repeat-purchase outcome | 2011-09-01 00:00 | 2011-11-01 00:00 |

1. Keep the first occurrence of each exact eight-field record. Genuine repeat items can appear identical at this level of detail. The effect of the assumption is quantified below.
2. In both windows, require the exact recorded `Country` value `United Kingdom`, valid invoice and customer IDs, a recognized Excel timestamp, a non-cancellation invoice, and finite strictly positive `Quantity` and `UnitPrice`. Missing descriptions alone do not disqualify lines. Positive invoice-line charges count toward gross value.
3. Build the cohort from qualifying history. For each customer, subtract the last purchase's **calendar date** from the anchor date, count distinct invoice IDs, and add up `Quantity × UnitPrice` across qualifying historical lines.
4. Build the set of qualifying September–October buyers separately. Assign 1 to a historical customer found in that set and 0 otherwise. A customer with only later purchases is outside the historical cohort. All historical customers remain in the output, including those without a later qualifying event.

The builder converts integral Excel customer IDs to canonical five-digit text, removes surrounding whitespace from text IDs, and accepts an all-zero fractional suffix on a five-digit customer ID. Blanks and malformed IDs are excluded without imputation. Invoice numbers stored as integral cells become digit strings, and existing alphanumeric text tokens keep their recorded token after trimming. The C prefix is tested without regard to case. Dates must be decoded as actual Excel timestamps. Amounts are checked before aggregation, and the builder uses decimal arithmetic on the parsed numeric cell values. It writes money as plain decimal without display rounding or a transform. The CSV uses UTF-8, commas, LF line endings and ascending normalized customer ID order, with no exported index.

## Data dictionary

| CSV column | Type and role | Interpretation and valid values |
| --- | --- | --- |
| `CustomerID` | Text identifier, audit and join key | One valid source customer identifier per row. Treat the digits as a name for the customer. Their magnitude carries no distance information. |
| `RecencyDays` | Integer feature, days | Calendar days from the last qualifying historical purchase date to 1 September. Minimum 1. Smaller means a more recent purchase. |
| `FrequencyInvoices` | Integer feature, invoices | Distinct qualifying historical invoices. Minimum 1. An invoice with multiple item lines counts once. |
| `MonetaryGBP` | Decimal feature, GBP | Sum of positive qualifying historical line values. Finite and strictly positive. This measures gross recorded value before returns or refunds. |
| `RepeatPurchaseNext2Months` | Binary integer outcome | `1` for an eligible customer with at least one qualifying recorded UK purchase in September–October. `0` when no such event is recorded. |

The fixed feature order is `RecencyDays`, `FrequencyInvoices`, `MonetaryGBP`. Select those names explicitly for both `X` and `X_cluster`. Use `RepeatPurchaseNext2Months` as the supervised `y`.

## What the workbook and CSV contain

The single `Online Retail` sheet contains **541,909 data rows and eight columns**. The headers are `InvoiceNo`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `UnitPrice`, `CustomerID`, `Country`, in that order. The reader decoded all 541,909 timestamps, from 1 December 2010 at 08:26 to 9 December 2011 at 12:50. The file extends beyond the close of the outcome window. The identifiers and stock codes include nominal codes with digits, and Excel stores the invoice and stock columns as a mix of integers and text. The observed customer cells are integers or empty. Quantities are integers, prices are numeric, and country values are text.

The workbook has 135,080 empty customer IDs and 1,454 empty descriptions, despite the listing's missing-value indicator. No other field has empty cells, and no whitespace-only cells were observed. There were no malformed populated customer or invoice IDs under the stated validation rules, unparseable dates, or nonnumeric or nonfinite quantities or prices. Across the raw workbook, 9,288 cancellation lines, 10,624 nonpositive quantities and 2,517 nonpositive prices were flagged. These counts overlap with one another and with missing IDs.

Of the raw rows, 495,478 are UK-recorded and 46,431 have other recorded country values. The latter consist of 27,847 historical rows, 10,914 outcome-window rows and 7,670 later rows. Another 102,566 UK rows are at or after 1 November, and no rows precede the historical start. Across all countries and dates, dropping 5,268 exact duplicate lines leaves 536,641 records. The following table reconciles the in-scope UK rows by the first applicable rejection after deduplication.

| UK transaction-line stage | Historical window | Outcome window |
| --- | ---: | ---: |
| Raw rows in window | 292,858 | 100,054 |
| Exact duplicate rows removed | 2,448 | 1,107 |
| Rows after deduplication | 290,410 | 98,947 |
| Rejected first for missing customer ID | 87,678 | 19,098 |
| Rejected next for cancellation | 4,773 | 1,573 |
| Rejected next for nonpositive quantity | 0 | 0 |
| Rejected next for nonpositive price | 11 | 4 |
| Qualifying lines | **197,948** | **78,272** |
| Distinct qualifying invoices | 10,281 | 3,273 |
| Distinct qualifying customers | 2,989 | 1,931 |

In the deduplicated, in-scope UK rows, the overlapping counts for cancellations are 4,999 historical and 1,643 outcome-window lines. The corresponding counts for nonpositive quantities are 5,924 and 1,887, and for nonpositive prices, 1,782 and 397. Every in-scope nonpositive quantity already failed an earlier rule. The builder prints both first-rejection and overlapping counts.

The duplicate rule removes 2,405 otherwise qualifying historical lines totalling £11,450.53 across 564 customers. That is about 0.27% of pre-deduplication historical gross. The resulting historical gross is £4,222,364.612. The rule also removes 1,095 otherwise qualifying outcome-window lines totalling £5,519.67 across 311 customers. Retaining the first copy preserves each affected customer's eligibility, last purchase date, distinct invoice count and outcome membership. Removing the copies changes the historical monetary sums. Repeated line items without separate line IDs remain a source limitation.

Each invoice with a known customer maps to one known customer, and each invoice maps to one country. Eight known customers have lines under multiple countries across the workbook. The UK rule applies to each line using its recorded country. Forty-three invoice IDs have multiple recorded times. Among qualifying lines in the two windows, 25 invoices show a one-minute timestamp difference and none straddles either cutoff. Recency uses the date of the last qualifying line, and frequency counts the invoice once per customer. The three non-cancellation `A`-prefixed invoices (`A563185`, `A563186`, `A563187`) all lack a customer ID, and two also have a negative price. The historical gross includes qualifying charge lines recorded with codes such as `POST`, `DOT` and `BANK CHARGES`.

The CSV contains **2,989 unique customer rows and five columns**, with zero missing cells, duplicate rows or invalid feature values. Of 1,931 qualifying outcome-window customers, 1,331 belong to the historical cohort (44.53% of the CSV, class 1). The other 600 are outcome-only and excluded. The 1,658 historical customers without a qualifying recorded event remain in the CSV (55.47%, class 0). All 2,989 customers have distinct exact RFM tuples in this snapshot. Equal feature profiles would be retained as separate rows if their IDs differ.

| Feature | Minimum | Median | 95th percentile | Maximum |
| --- | ---: | ---: | ---: | ---: |
| Recency (days) | 1 | 74 | 260 | 274 |
| Frequency (invoices) | 1 | 2 | 10.6 | 127 |
| Monetary value (GBP) | 2.90 | 521.66 | 4,365.814 | 130,537.23 |

Percentiles are linearly interpolated. The frequency percentile can therefore fall between integer observations. Frequency and monetary value have long right tails. For example, the median customer has 2 historical invoices and £521.66 in gross value, while the maxima reach 127 invoices and £130,537.23. Recency is bounded by the historical window and also extends further above its median than below. The CSV retains these observed differences. Money has up to three decimal places in the emitted values.

### Source-to-CSV checks

A separate pandas calculation reopened the workbook, applied full-record deduplication and the purchase rules, and grouped the in-scope history independently of the builder. It matched every historical customer ID, calendar-day recency, distinct invoice count and exact decimal GBP sum in the re-read CSV. It also matched the complete set of positive and negative labels against the separate outcome-window customer set. [pandas Excel reader](https://pandas.pydata.org/pandas-docs/version/2.3/reference/api/pandas.read_excel.html)

| Source customer | Historical evidence | Later evidence |
| --- | --- | --- |
| `12747` | 70 qualifying lines across 8 invoices. One invoice has 14 lines. The last purchase on 22 August gives 10 days of recency and the gross sum is £2,769.40. | 15 qualifying lines from 4 October onward within the window. Label 1. |
| `12346` | One qualifying invoice on 18 January gives 226 days of recency and £77,183.60 in gross value. The negative cancellation line is excluded. | No qualifying September–October lines. Label 0. |
| `12828` | 21 qualifying lines across 2 invoices. The last purchase on 19 August gives 13 days of recency and the gross sum is £338.20. | 17 qualifying lines in the window, beginning on 1 September at 17:14. Label 1. |
| `13292` | 14 qualifying lines on one invoice on 28 February give 185 days of recency and £249.57 in gross value. | A purchase on 1 November at 10:04 is outside the window. No qualifying September–October lines. Label 0. |

The real data contain 1,308 otherwise qualifying UK lines on 1 September and 1,536 on 1 November, with none at exactly midnight on either date. Checked exclusions include cancellation and negative-quantity line `C536379`, zero-price line `539263`, and missing-customer line `536544`. The midnight cases were checked with a controlled fixture during the rebuild tests.

## How the practical uses the data

### Development, folds and one final test

Start with the CSV in its delivered order. Split its zero-based row positions with `train_test_split(positions, test_size=0.20, stratify=y, random_state=42)`. Keep the returned development order and build common folds within it using `StratifiedKFold(n_splits=3, shuffle=True, random_state=42)`. Each development customer serves as fold validation once. For a given fit, the other two folds supply the training rows. Reuse those same folds for all supervised comparisons. Keep the final test for the single frozen recipe. This is a customer holdout within one historical snapshot. [train_test_split](https://scikit-learn.org/1.7/modules/generated/sklearn.model_selection.train_test_split.html) · [StratifiedKFold](https://scikit-learn.org/1.7/modules/generated/sklearn.model_selection.StratifiedKFold.html)

| Audited partition | Customers | Class 0 | Class 1 | Class 1 share |
| --- | ---: | ---: | ---: | ---: |
| Development | 2,391 | 1,326 | 1,065 | 44.54% |
| Final test | 598 | 332 | 266 | 44.48% |
| Training in each of the three folds | 1,594 | 884 | 710 | 44.54% |
| Validation in each of the three folds | 797 | 442 | 355 | 44.54% |

The split covers all customers with no overlap, and both classes occur in both partitions and in every training and validation fold. Each development customer appears in exactly one validation fold. The largest planned neighbour count of 51 is feasible with 1,594 training rows in each fold. The development set has 2,391 distinct feature vectors, enough for the planned K-Means sweep through six clusters. A fit is still needed to assess the resulting partitions. The partition audit ran on CPython 3.12.10 with NumPy 2.1.3, SciPy 1.14.1, pandas 2.3.3 and scikit-learn 1.7.2. These checks used raw CSV values and performed only partitioning and data inspection.

### Planned supervised comparison

KNN uses distances across features measured in days, invoices and pounds. `log1p` applies `log(1 + x)` to each value and compresses the upper tail, so the same absolute difference has less effect at larger values. `StandardScaler` then centres and scales each logged feature by its training mean and standard deviation. This changes the relative weight of feature differences in a distance. A fixed log transform estimates no parameters. The scaler must be fitted within each training fold and then applied to that fold's validation rows. The main KNN pipeline steps are `log`, `scale`, `knn`, with `FunctionTransformer(np.log1p, feature_names_out="one-to-one")` as the first step. [Pipeline and leakage guidance](https://scikit-learn.org/1.7/common_pitfalls.html) · [StandardScaler](https://scikit-learn.org/1.7/modules/generated/sklearn.preprocessing.StandardScaler.html)

| Recipe | Planned configuration |
| --- | --- |
| Prior reference | `DummyClassifier(strategy="prior")`, with no feature signal. |
| Fixed logistic | Log and scale, then `LogisticRegression(C=1.0, max_iter=1000, random_state=42)` with L2 and `lbfgs` defaults in the intended version. |
| Fixed shallow tree | Raw RFM with `DecisionTreeClassifier(max_depth=3, min_samples_leaf=20, random_state=42)`. |
| Scaling contrast | Log-only versus log and scale, with the same `KNeighborsClassifier(n_neighbors=7, weights="uniform", metric="minkowski", p=2, n_jobs=1)` settings and folds. |
| Grid search | Log and scale KNN. `knn__n_neighbors=[3,7,15,31]`, `knn__weights=["uniform","distance"]`, `knn__p=[1,2]`. All 16 configurations, 48 fold fits, then refit. |
| Randomized search | Same pipeline, weights and `p`. `knn__n_neighbors=[3,5,7,9,11,15,21,31,41,51]`. Sample `n_iter=8` from 40 configurations with seed 42, giving 24 fold fits, then refit. |

Use `average_precision` (AP) for class 1, `return_train_score=False`, `error_score="raise"`, `refit=True`, and initially `n_jobs=1` for searches. Compare full-precision mean fold validation AP (`mean_test_score`), and record fold standard deviation, candidate settings and rank. Fold variation describes the spread across these folds. When a search score ties exactly, retain the first in returned candidate order. Resolve exact ties between eligible representatives in the order logistic, shallow tree, grid KNN, randomized KNN. The prior and log-only recipes serve as references. A shared configuration across searches represents the same candidate evidence. [Grid and randomized search](https://scikit-learn.org/1.7/modules/grid_search.html) · [Average precision](https://scikit-learn.org/1.7/modules/generated/sklearn.metrics.average_precision_score.html)

Choose the recipe using development evidence, then refit it on all development rows or use the winning search's refitted estimator. Freeze it before obtaining final-test predictions. The planned final report contains AP, ROC-AUC, positive prevalence, the confusion matrix, precision, recall and F1 under the default `predict` label rule. Unequal tuning budgets limit conclusions about which algorithm family would win under other budgets or conditions.

### Planned development-only segmentation

Fit a separate log and standardization transform using the development rows and the same three historical features. Keep the key and the outcome outside fitting, candidate choice, profiling and evaluation. Fit `KMeans(n_clusters=k, init="k-means++", n_init=10, max_iter=300, random_state=42, algorithm="lloyd")` for `k=1..6` on the same transformed matrix. Compare inertia for all six and Euclidean silhouette for valid candidates from 2 to 6. Record the number of distinct labels and cluster sizes and shares. A collapsed solution is invalid. Prefer silhouette on all development rows. If timing later requires a sample, use documented common membership, size and seed and validate the sampled labels. [KMeans](https://scikit-learn.org/1.7/modules/generated/sklearn.cluster.KMeans.html) · [Silhouette score](https://scikit-learn.org/1.7/modules/generated/sklearn.metrics.silhouette_score.html)

Among valid silhouette candidates with at least 5% of development customers in every cluster, choose the highest mean silhouette, breaking exact ties by smaller `k`. If no candidate clears the size rule, disclose the limitation and use the highest-silhouette valid candidate for illustration. Use the elbow curve and profiles to explain the result. Attach the selected fit's labels to the matching raw development rows and report count, share and median days, invoices and GBP. These original units explain how groups differ in terms the reader can interpret. A two-feature scatter shows part of the feature space. The brief hierarchy exercise uses a separate fictional example.

## Open the prepared data locally

Place `S22_Retail_Customer_Snapshot.csv` where the notebook kernel can see it, typically alongside the notebook. The prepared CSV is the only data input for the practical. The workbook, rebuild script, Excel reader and network access are unnecessary for local analysis once the classroom environment is installed.

```python
from pathlib import Path
import pandas as pd

csv_path = Path("S22_Retail_Customer_Snapshot.csv")
customers = pd.read_csv(csv_path, dtype={"CustomerID": "string"})
features = ["RecencyDays", "FrequencyInvoices", "MonetaryGBP"]
X = customers[features]
y = customers["RepeatPurchaseNext2Months"]
```

### Classroom setup and practical results

The notebooks use the package versions in **S22_requirements.txt** and a CPython 3.12 kernel. The tested environment uses 64-bit CPython 3.12.10 and Jupyter Notebook 7.4.7 on Windows 11. Place **S22_Retail_Customer_Snapshot.csv** and the requirements file beside the notebook. From PowerShell in that folder, run the setup before class.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r S22_requirements.txt
python -m ipykernel install --sys-prefix --name retail-practical --display-name "Python (Retail Practical)"
python -m notebook
~~~

If PowerShell blocks activation, use ` .\.venv\Scripts\python.exe ` in place of **python** in the remaining commands. On macOS or Linux, use **python3.12 -m venv .venv** and **source .venv/bin/activate** for the first two commands. In Jupyter, open **S22_Model_Selection_Clustering_Practical.ipynb**, select **Python (Retail Practical)** and run the first three code cells to check package versions, load the CSV and check the split. If a package or file check fails, verify the selected kernel and launch folder. After installation, the notebook runs with local files and needs no network.

Run the learner tasks in order. Record your model choice before the final test and your cluster count before opening the profiles. The trainer solution **S22_Model_Selection_Clustering_Solution.ipynb** contains worked reasoning and computed results after the relevant checkpoints, including the search tables, final test report, cluster-quality plots, raw-unit profiles and brief hierarchy example. A fresh trainer kernel and a separately completed learner run reproduced the same outputs. [Jupyter kernel setup](https://ipython.readthedocs.io/en/stable/install/kernel_install.html)

## Rebuild from the source workbook

For a reproducibility review, download the official ZIP above and extract `Online Retail.xlsx` without resaving it. Compare its SHA-256 to the recorded input checksum. From a working directory containing the official workbook and the builder, run:

```text
python -m pip install openpyxl==3.1.5 et-xmlfile==2.0.0
python S22_Build_Retail_Snapshot.py "Online Retail.xlsx" S22_Retail_Customer_Snapshot.csv
```

The dependency installation may use the network. The rebuild itself reads only the local workbook and writes the CSV to the specified location. Pass explicit input and output paths when the files live in different folders. The output folder must already exist. The builder prints a JSON audit with the source and CSV checksums, observed source fields, stage counts, and detected build dependency versions. Excel support comes from the read-only `.xlsx` reader in openpyxl, which decodes Excel dates as timezone-free Python values. [openpyxl 3.1.5](https://pypi.org/project/openpyxl/3.1.5/) · [Read-only mode](https://openpyxl.readthedocs.io/en/3.1/optimized.html) · [Excel dates and times](https://openpyxl.readthedocs.io/en/3.1/datetime.html)

Two runs used CPython 3.12.10 on Windows with openpyxl 3.1.5 and et-xmlfile 2.0.0. Each ran offline from a separate clean working directory using the invocation below with full paths substituted. The two runs emitted no warnings and produced byte-identical 60,827-byte CSVs.

```text
python "<path to S22_Build_Retail_Snapshot.py>" "<path to Online Retail.xlsx>" "<path to S22_Retail_Customer_Snapshot.csv>"
```

The delivered CSV SHA-256 is `0c66e1d7b7a20c3ca62f2b96ac45032d2eddc3511009fce56b5cb7f722c0a902`. Tests with a missing file, mismatched headers and a non-Excel file all failed clearly and preserved the existing test destination. A small, controlled workbook also verified exact-midnight inclusion on 1 September and exclusion on 1 November, including a later-only customer and in-window cancellation, missing-ID and nonpositive-amount lines.

## Limits of interpretation

The source is a historical observational record from one retailer with a wholesale presence. The cohort depends on having a known identifier and qualifying UK history. A zero outcome reflects the absence of a qualifying recorded UK purchase during two months. Other countries, channels, transactions without known IDs, and events outside the window are outside that outcome. Gross positive recorded line value includes qualifying charges and excludes returns and refunds, so it cannot establish profit, net revenue or lifetime value. Deduplication assumes identical records represent one line. The evaluation design checks separation between customers in one snapshot. Evidence for another period, a different retailer or the effect of a customer intervention would require a separate study. The groups describe similarity under the chosen representation and provide no causal or marketing outcome validation.
