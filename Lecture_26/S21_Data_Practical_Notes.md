# From Credit Payment History to Tree Models and Explanations - Data and Practical Notes

## The prediction question

Can payment and account information available through September 2005 help distinguish accounts recorded as having a default payment in the following month? Each row is one historical credit-card client observation from Taiwan. The July, August and September fields describe earlier repayment history. The next-month outcome follows that history, so it is unavailable when the account is scored. **`DefaultNextMonth = 1` is the positive class**, the recorded default event. [UCI dataset and variable descriptions](https://archive.ics.uci.edu/dataset/350/default%2Bof%2Bcredit%2Bcard%2Bclients)

The practical uses these records to compare tree and ensemble classifiers and to read two kinds of explanation. Global importance summarizes what the fitted forest used across many observations. A local explanation describes how the forest arrived at one estimate. Both describe model behavior. The historical data and model explanations cannot establish what caused someone to default or justify lending or collections decisions. UCI’s variable summary leaves the exact operational definition of default and the sample’s representativeness unspecified.

## Source, reuse and exact derivation

I-Cheng Yeh (2009), *Default of Credit Card Clients* [dataset], UCI Machine Learning Repository, dataset 350. Retrieved **21 November 2026**. UCI lists the data under Creative Commons Attribution 4.0 International. If you share the CSV or an adaptation, credit Yeh and UCI, include the licence link, and identify the changes to the source and any further changes you make. [UCI dataset listing](https://archive.ics.uci.edu/dataset/350/default%2Bof%2Bcredit%2Bcard%2Bclients) · [DOI 10.24432/C55S3H](https://doi.org/10.24432/C55S3H) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

| File | Data rows × columns | Bytes | SHA-256 of the file |
| --- | ---: | ---: | --- |
| Original `default of credit card clients.xls` | 30,000 × 25 | 5,539,328 | `30c6be3abd8dcfd3e6096c828bad8c2f011238620f5369220bd60cfc82700933` |
| Teaching CSV `S21_Credit_Default_Data.csv` | 30,000 × 10 | 1,235,053 | `057025ec374080e33c6f191dde1e78d61859111f33a21c42b6d7509334fd8bbb` |

The UCI download archive contains one Excel workbook with one sheet, `Data`. Row 1 holds a blank ID cell followed by metadata labels `X1` through `X23` and `Y`. Row 2 holds the actual headers, from `ID` to `default payment next month`. Rows 3–30,002 are the observations. The 25 columns comprise one ID, 23 predictors and one outcome, which agrees with UCI’s count of 23 features. [Official UCI workbook archive](https://archive.ics.uci.edu/static/public/350/default%2Bof%2Bcredit%2Bcard%2Bclients.zip)

The teaching CSV retains all 30,000 observations in the original order. It keeps the eight predictors in the table below and renames two fields. `default payment next month` becomes `DefaultNextMonth`, with its original codes preserved one-to-one (`0 → 0`, `1 → 1`). `ID` becomes `SourceID`, with its original values preserved. The CSV omits `SEX`, `EDUCATION`, `MARRIAGE`, `AGE`, `PAY_4` through `PAY_6`, `BILL_AMT3` through `BILL_AMT6` and `PAY_AMT3` through `PAY_AMT6` to keep the exercise focused.

All 300,000 delivered values were checked against their workbook cells after reloading the saved CSV. All source data cells were finite, exactly integer-valued numeric cells. The CSV stores these values as decimal integers in UTF-8, with a single header, LF line endings and zero extra index columns.

**Exact CSV header**

```text
LIMIT_BAL,PAY_0,PAY_2,PAY_3,BILL_AMT1,BILL_AMT2,PAY_AMT1,PAY_AMT2,DefaultNextMonth,SourceID
```

## Field dictionary

Amounts are in New Taiwan dollars (NTD). All ten fields load as `int64` in the tested pandas version. The repayment columns are ordered status codes with an incomplete published legend. Integer storage preserves the source values without turning those codes into continuous measures of time. [UCI variable descriptions](https://archive.ics.uci.edu/dataset/350/default%2Bof%2Bcredit%2Bcard%2Bclients#AdditionalVariableInformation)

| Field | Role | Time reference | Meaning and units or codes |
| --- | --- | --- | --- |
| `LIMIT_BAL` | Predictor | Available by the September 2005 cutoff | Amount of credit granted (NTD), including any supplementary family credit described by UCI. Granted credit gives no direct measure of income. |
| `PAY_0` | Predictor | September 2005 | Repayment status code. The suffix is a column identifier. |
| `PAY_2` | Predictor | August 2005 | Repayment status code. The field name identifies the August column. The value in a row supplies the status. |
| `PAY_3` | Predictor | July 2005 | Repayment status code. Adjacent months’ statuses can carry overlapping information. |
| `BILL_AMT1` | Predictor | September 2005 | Statement amount (NTD). The file includes zero and negative amounts. |
| `BILL_AMT2` | Predictor | August 2005 | Statement amount (NTD). The file includes zero and negative amounts. |
| `PAY_AMT1` | Predictor | September 2005 | Amount paid (NTD). Zero is a recorded amount. |
| `PAY_AMT2` | Predictor | August 2005 | Amount paid (NTD). Zero is a recorded amount. |
| `DefaultNextMonth` | Target (`y`) | Following month | `1` recorded default, `0` recorded non-default. |
| `SourceID` | Audit only | Workbook record | Integer record identifier for tracing the source. The source does not establish that it identifies a unique person across accounts or time. |

Load the ordered eight-field predictor list in the setup below. Keep the later outcome out of `X` to avoid giving the model information unavailable at scoring time. Use `SourceID` only to trace a workbook row. It is excluded from both model inputs and profile grouping. The omission of direct demographics leaves open the possibility that payment or balance fields act as proxies.

## What the records contain

### Class balance and numeric contents

| `DefaultNextMonth` | Meaning | Rows | Share of file |
| --- | --- | ---: | ---: |
| `0` | Recorded non-default | 23,364 | 77.88% |
| `1` | Recorded default (positive class) | 6,636 | 22.12% |

Prevalence is the fraction of evaluated rows with label `1`. Record it alongside average precision because it gives a reference for interpreting the precision–recall results.

| CSV field | pandas dtype | Blank fields | Parsed nulls | Nonfinite values | Min | Max |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `LIMIT_BAL` | `int64` | 0 | 0 | 0 | 10,000 | 1,000,000 |
| `PAY_0` | `int64` | 0 | 0 | 0 | -2 | 8 |
| `PAY_2` | `int64` | 0 | 0 | 0 | -2 | 8 |
| `PAY_3` | `int64` | 0 | 0 | 0 | -2 | 8 |
| `BILL_AMT1` | `int64` | 0 | 0 | 0 | -165,580 | 964,511 |
| `BILL_AMT2` | `int64` | 0 | 0 | 0 | -69,777 | 983,931 |
| `PAY_AMT1` | `int64` | 0 | 0 | 0 | 0 | 873,552 |
| `PAY_AMT2` | `int64` | 0 | 0 | 0 | 0 | 1,684,259 |
| `DefaultNextMonth` | `int64` | 0 | 0 | 0 | 0 | 1 |
| `SourceID` | `int64` | 0 | 0 | 0 | 1 | 30,000 |

Each of the original workbook’s 25 observation columns also has 0 blanks, 0 parsed nulls and 0 nonfinite values. Negative statements occur in 590 September rows and 669 August rows. Zero statements occur in 2,008 and 2,506 rows, respectively. The paid amounts have 5,249 September zeros and 5,396 August zeros, with no negative payments in either field. Keep the amounts as recorded. UCI’s short dictionary gives the units and months and leaves the reasons for individual negative or zero amounts unspecified.

### Repayment status frequencies

UCI describes `-1` as on-time payment, `1` through `8` as delays of the corresponding number of months, and `9` as nine months or more. The workbook contains `-2` and `0` in all three selected status fields. UCI’s short legend leaves both codes undefined. The selected fields contain no `9` values. Retain the codes as recorded and avoid assigning elapsed months or an account status to the undocumented codes. [UCI repayment-status scale](https://archive.ics.uci.edu/dataset/350/default%2Bof%2Bcredit%2Bcard%2Bclients#AdditionalVariableInformation)

| Code | `PAY_0` (September) | `PAY_2` (August) | `PAY_3` (July) |
| ---: | ---: | ---: | ---: |
| `-2` | 2,759 | 3,782 | 4,085 |
| `-1` | 5,686 | 6,050 | 5,938 |
| `0` | 14,737 | 15,730 | 15,764 |
| `1` | 3,688 | 28 | 4 |
| `2` | 2,667 | 3,927 | 3,819 |
| `3` | 322 | 326 | 240 |
| `4` | 76 | 99 | 76 |
| `5` | 26 | 25 | 21 |
| `6` | 11 | 12 | 23 |
| `7` | 9 | 20 | 27 |
| `8` | 19 | 1 | 3 |
| `9` | 0 | 0 | 0 |

### Reading the repayment status fields: a plain-language guide

`PAY_0`, `PAY_2` and `PAY_3` record how each client was doing on repayments in each of three months. Each value is a status code.

| Column | Month | Think of it as |
| --- | --- | --- |
| `PAY_0` | September 2005 | Most recent month |
| `PAY_2` | August 2005 | One month before that |
| `PAY_3` | July 2005 | Two months before that |

There is no `PAY_1`. The suffixes are labels inherited from the source and don't count anything. Remember the order instead: `PAY_0` is the newest month and `PAY_3` is the oldest.

| Code | Meaning |
| --- | --- |
| `-1` | Paid on time |
| `1` to `8` | Payment delayed by that many months |
| `-2`, `0` | Undefined in UCI's legend. Both codes are common, but leave them as recorded rather than guessing what they mean. |

As a rule of thumb, larger positive codes mean the client is further behind.

**Example with three made-up clients**, with the months shown in time order (July → September). The CSV lists the columns newest first (`PAY_0, PAY_2, PAY_3`).

| Client | `PAY_3` (Jul) | `PAY_2` (Aug) | `PAY_0` (Sep) | Reading |
| --- | ---: | ---: | ---: | --- |
| A | -1 | -1 | -1 | Paid on time every month. A clean record. |
| B | -1 | 1 | 2 | On time in July, 1 month late in August, 2 months late in September. Falling further behind. |
| C | 2 | 2 | -1 | 2 months late in July and August, then on time in September. Caught up. |

The model predicts whether a client defaults in the following month (`DefaultNextMonth = 1`). A pattern of growing delays like client B's is the kind of signal a tree model can learn to associate with recorded default, which is why the most recent status, `PAY_0`, often ranks highly in importance. The adjacent months overlap strongly, though: a client late in August is often late in September too. Shuffling only one of these columns in permutation importance can therefore understate its contribution, because the other months still carry similar information.

### Source IDs and repeated inputs

The workbook IDs are complete and unique, with 30,000 integers from 1 through 30,000 in order. The CSV preserves them. A repeated ID in another extract would warrant investigation before removing any records because its relationship to a source observation or person would need verification.

| Compared fields | Distinct combinations | Repeated groups | Rows in repeated groups | Extra occurrences after the first | Largest group |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original workbook row (25 fields, including ID) | 30,000 | 0 | 0 | 0 | 1 |
| Teaching CSV row (all 10 fields, including SourceID) | 30,000 | 0 | 0 | 0 | 1 |
| Teaching CSV row without SourceID (eight inputs and target) | 28,761 | 242 | 1,481 | 1,239 | 45 |
| Input profile (eight predictors only) | 28,637 | 214 | 1,577 | 1,363 | 78 |

An input profile is one exact combination of the eight raw predictor values. There are 124 repeated profiles with both outcome labels, covering 1,321 rows. Matching inputs can accompany different outcomes. All observations remain in the file.

## Load your local copy

Place the CSV beside `S21_Trees_Ensembles_Practical.ipynb` and run the notebook in a Python/Jupyter kernel. Relative paths start at the kernel’s working directory. If the CSV cannot be found, inspect `Path.cwd()` and confirm that the file is in that directory. The code below reads the local file with pandas. Learners only need the CSV for data loading.

The workbook was read with Python 3.12.14, xlrd 2.0.2 and pandas 2.3.3. CSV checks used Python’s built-in `csv` module and pandas 2.3.3. The allocation used the same Python and pandas versions with NumPy 2.1.3, SciPy 1.14.1 and scikit-learn 1.7.2. Use the recorded allocation versions for an exact reproduction.

```python
from hashlib import sha256
from pathlib import Path

import pandas as pd

features = [
    "LIMIT_BAL", "PAY_0", "PAY_2", "PAY_3",
    "BILL_AMT1", "BILL_AMT2", "PAY_AMT1", "PAY_AMT2",
]
target = "DefaultNextMonth"
csv_path = Path("S21_Credit_Default_Data.csv")
assert csv_path.is_file(), f"Check the kernel working directory: {Path.cwd()}"
expected_sha256 = "057025ec374080e33c6f191dde1e78d61859111f33a21c42b6d7509334fd8bbb"
assert sha256(csv_path.read_bytes()).hexdigest() == expected_sha256

data = pd.read_csv(csv_path, encoding="utf-8")
assert data.columns.tolist() == features + [target, "SourceID"]
assert data.shape == (30000, 10)
assert data.dtypes.eq("int64").all()
assert set(data[target]) == {0, 1}
X = data[features]
y = data[target]
```

## Reproduce the training, validation and final-test allocation

Keep each row’s zero-based position in the freshly loaded file. Form an exact tuple of the eight predictors and assign a group number from the lexicographically sorted distinct tuples. Every matching tuple then has the same group, even when the labels or IDs differ. Grouping keeps matching inputs together, while the splitter uses `y` to try to balance classes across folds as group sizes and labels permit.

Read the five held-out arrays in the order returned. Fold 0 supplies final test, fold 1 supplies validation, and folds 2–4 supply training. Sorting indices within each partition restores the original record order. Use these folds to create the single three-way split before fitting any models. [scikit-learn 1.7.2 grouped splitter](https://scikit-learn.org/1.7/modules/generated/sklearn.model_selection.StratifiedGroupKFold.html)

Run this after the loading block. The indices in `partitions` are positions you can pass to `X.iloc` and `y.iloc`.

```python
import numpy as np
from sklearn.model_selection import StratifiedGroupKFold

_, groups = np.unique(X.to_numpy(), axis=0, return_inverse=True)
groups = groups.reshape(-1)
splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
folds = [held_out for _, held_out in splitter.split(X, y, groups)]

partitions = {
    "Training": np.sort(np.concatenate(folds[2:])),
    "Validation": np.sort(folds[1]),
    "Final test": np.sort(folds[0]),
}

fold_by_row = np.full(len(X), 255, dtype=np.uint8)
for fold_number, positions in enumerate(folds):
    assert np.all(fold_by_row[positions] == 255)
    fold_by_row[positions] = fold_number

assert np.all(fold_by_row < 5)
assert sha256(fold_by_row.tobytes()).hexdigest() == (
    "0be829d27ebc972191a994c1c10d1334662de12a769e1ff0247e383ccae2eea2"
)
```

The allocation checksum hashes one byte per CSV data row, in original order, holding that row’s fold number (0–4). Fresh Python processes returned exactly the same membership, including an independent check that sorted exact Python tuples produce the same group numbers. Every row appears once, each fold and partition contains both labels, and no input profile crosses a fold or partition boundary.

| Held-out fold | Used for | Rows | Class 0 | Class 1 | Class 1 share | Distinct profiles |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 0 | Final test | 5,940 | 4,600 | 1,340 | 22.56% | 5,734 |
| 1 | Validation | 6,142 | 4,789 | 1,353 | 22.03% | 5,736 |
| 2 | Training | 5,928 | 4,626 | 1,302 | 21.96% | 5,736 |
| 3 | Training | 5,912 | 4,637 | 1,275 | 21.57% | 5,693 |
| 4 | Training | 6,078 | 4,712 | 1,366 | 22.47% | 5,738 |

| Partition | Rows | Share of file | Rows vs. ideal size | Class 0 | Class 1 | Class 1 share | Distinct profiles |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Training | 17,918 | 59.73% | −82 | 13,975 | 3,943 | 22.01% | 17,167 |
| Validation | 6,142 | 20.47% | +142 | 4,789 | 1,353 | 22.03% | 5,736 |
| Final test | 5,940 | 19.80% | −60 | 4,600 | 1,340 | 22.56% | 5,734 |

The ideal 60/20/20 sizes are 18,000 training rows and 6,000 each for validation and final test. Exact-profile grouping guards against one kind of overlap. Customer-level independence is unknown, and evaluating future-time performance would require later-period data.

| Partition | Use in the practical |
| --- | --- |
| **Training** | Fit any preprocessing, the class-prior reference and each classifier. Derive the forest’s SHAP background sample here. |
| **Validation** | Compare the fixed recipes on common records. Use these rows for forest permutation importance and the local explanation example. |
| **Final test** | Report the frozen, validation-selected fit once. Keep model comparison and revisions on the development partitions. |

## How to read the later model evidence

- **Model comparison.** The training prior provides a reference independent of the features. The shallow tree, random forest and histogram gradient boosting are eligible for selection. The deliberately flexible tree illustrates the effect of capacity. Compare the fixed recipes by class-1 validation average precision (AP). For an exact AP tie, use higher validation ROC-AUC, then the specified order of shallow tree, forest and histogram gradient boosting. Report ROC-AUC on the unthresholded scores and positive-class precision, recall and F1 at `p >= 0.50`. Include the prevalence on each evaluated partition. Find the class-1 `predict_proba` column from the fitted estimator’s `classes_`. A model may rank observations well while its probabilities still differ from observed event frequencies. [Average precision](https://scikit-learn.org/1.7/modules/generated/sklearn.metrics.average_precision_score.html)
- **Global forest importance.** Mean decrease in impurity (MDI) summarizes the weighted impurity reduction credited to each feature in the fitted trees. Permutation importance measures the drop in validation AP after shuffling a feature without refitting. Two correlated payment-history inputs can partly stand in for each other, making either one look less important when shuffled on its own. [Forest importance methods](https://scikit-learn.org/1.7/auto_examples/ensemble/plot_forest_importances.html)
- **One local forest explanation.** The SHAP waterfall uses a training-derived background to give a reference class-1 probability. The signed contributions show how the reference moves to the forest’s class-1 estimate for one validation row. The same fitted forest supplies both global and local explanations, regardless of which model leads validation. The contributions describe an estimate. They cannot establish what would happen if a client changed their payment behavior. [SHAP waterfall documentation](https://shap.readthedocs.io/en/stable/example_notebooks/api_examples/plots/waterfall.html)

## Check your understanding

| Question | Short answer |
| --- | --- |
| Which fields form `X`? | The eight fields in the ordered `features` list, from `LIMIT_BAL` through `PAY_AMT2`. |
| Which outcome is positive? | `DefaultNextMonth = 1`, recorded default in the following month. |
| Which partition can select a model? | Validation. Final test is for the frozen choice. |
| What does a matching profile establish? | Two records share all eight predictor values. Their identities and outcomes can differ. |
