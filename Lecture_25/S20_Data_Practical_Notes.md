# From Churn Risk to a Cost-Aware Review Decision

**Data and Practical Notes**

## The prediction question

Using information available over months 1–9, estimate whether a telecom customer will be recorded as having churned at the end of month 12. Each row is one recorded customer observation. UCI describes the input attributes as summaries from the first nine months and the label as customer status at month 12. The three months in between form the planning gap. A review flag means the record is prioritised for consideration in this exercise. The dataset does not establish that every customer was still active at month nine. [UCI dataset documentation](https://archive.ics.uci.edu/dataset/563/iranian+churn+dataset)

The earlier regression workflow introduced inputs, targets and training-fitted preparation. Here the target is a category. The model estimates the probability of the churn category, and a separate rule uses that estimate to decide whether to flag the record.

## Source and reuse

*Iranian Churn* [Dataset]. (2020). UCI Machine Learning Repository. [DOI 10.24432/C5JW3Z](https://doi.org/10.24432/C5JW3Z)

Retrieved on **20 November 2026**. UCI’s download archive contains `Customer Churn.csv`. The local file `S20_Churn_Data.csv` is the same 131,728 bytes under a new filename. The records, header spacing, column order and row order are preserved. The SHA-256 below matches both the original ZIP member and the local copy. [Official UCI download archive](https://archive.ics.uci.edu/static/public/563/iranian%2Bchurn%2Bdataset.zip) · [Local CSV](S20_Churn_Data.csv)

```text
90d5fb6bd1630cd4de4b4d28fcf8b4cb92a8f6ab7484605b0799d47386f7dbe1
```

UCI lists the dataset under Creative Commons Attribution 4.0 International. If you redistribute it, keep the attribution and licence link with the data, identify the filename change and identify any further changes you make. The licence deed also notes that rights such as privacy rights can still apply. [UCI licence statement](https://archive.ics.uci.edu/dataset/563/iranian+churn+dataset#License) · [CC BY 4.0 deed](https://creativecommons.org/licenses/by/4.0/)

## Field dictionary and model inputs

The table uses the names after loading. It follows source column order. Field meanings are drawn from UCI’s variable documentation, with limits where definitions are incomplete. [UCI variable definitions](https://archive.ics.uci.edu/dataset/563/iranian+churn+dataset)

| Field | Role in this practical | Meaning and units or codes |
| --- | --- | --- |
| `Call Failure` | Numerical input | Count of failed calls. |
| `Complains` | Categorical input | `0` means no complaint, `1` means complaint. The code indicates whether a complaint was recorded. |
| `Subscription Length` | Numerical input | Total subscription length in months. |
| `Charge Amount` | Excluded | Ordered charge code. UCI describes `0` as lowest and `9` as highest. The file also contains seven records coded `10`. Its meaning and any currency amounts are unspecified. |
| `Seconds of Use` | Numerical input | Total calling time in seconds. |
| `Frequency of use` | Numerical input | Total number of calls. |
| `Frequency of SMS` | Numerical input | Total number of text messages. |
| `Distinct Called Numbers` | Numerical input | Count of distinct numbers called. |
| `Age Group` | Excluded | Ordered age category, from `1` (younger) to `5` (older). UCI does not give age cutoffs. |
| `Tariff Plan` | Categorical input | `1` means pay as you go, `2` means contractual. These codes name plans. |
| `Status` | Excluded | Status code in the input data, with `1` active and `2` non-active. The source does not establish eligibility at month nine. |
| `Age` | Excluded | Age-related integer field. Observed values are `15`, `25`, `30`, `45` and `55`. UCI does not specify its units or how these values were assigned. |
| `Customer Value` | Excluded | Calculated customer value. UCI does not give its formula or units. The file contains decimal values. |
| `Churn` | Target (`y`) | Observed outcome at month 12. `0` means non-churn and `1` means churn. The **positive class** is `1`. |

Use the following eight raw inputs in `X` and preserve their order.

```text
Call Failure, Subscription Length, Seconds of Use, Frequency of use,
Frequency of SMS, Distinct Called Numbers, Complains, Tariff Plan
```

The five excluded fields remain in the CSV for source transparency. A smaller set of readily described attributes keeps the practical focused. Predictive value and leakage for the excluded fields are outside the exercise. Use only the ordered list above in `X`. The target, original row position and input-profile group key have separate roles.

## What the CSV contains

The downloaded file has **3,150 data rows and 14 columns**, comprising 13 source features and the target. That agrees with the feature count in UCI’s summary. The introductory prose on the same page mentions 13 columns and its variable notes mention an anonymous customer ID. The actual CSV has no customer ID column or direct identifiers such as names or phone numbers.

**Exact CSV header in source order**

```text
Call  Failure,Complains,Subscription  Length,Charge  Amount,Seconds of Use,Frequency of use,Frequency of SMS,Distinct Called Numbers,Age Group,Tariff Plan,Status,Age,Customer Value,Churn
```

`Call  Failure`, `Subscription  Length` and `Charge  Amount` each have two spaces between words. On load, map just those three names to their single-space versions in the dictionary. Keep case, all other names and row order as supplied. Apply the rename to the in-memory table.

All 14 fields individually have **0 blank cells, 0 parsed nulls and 0 nonfinite values**. With pandas 2.3.3, `Customer Value` parses as `float64` and each of the other 13 fields as `int64`. Integer storage does not make plan or complaint codes quantities. Keep recorded zeroes as values.

| Field | Observed code counts |
| --- | --- |
| `Churn` | `0`: 2,655 (84.29%), `1`: 495 (15.71%) |
| `Complains` | `0`: 2,909, `1`: 241 |
| `Tariff Plan` | `1`: 2,905, `2`: 245 |

These three fields contain exactly the documented codes. The excluded `Charge Amount` has observed codes `0–10`. The seven `10` values stay as recorded.

| Compared values | Distinct | Repeated groups | Rows in repeated groups | Extra occurrences after the first | Largest group |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full row (all 14 fields) | 2,850 | 165 | 465 | 300 | 6 |
| Input profile (eight predictors) | 2,778 | 167 | 539 | 372 | 16 |

Twenty identical input-profile groups contain both target labels, spanning 128 rows. Keep every row. Even a full-row match cannot establish that two records are copies for the same customer. Input profiles are useful for grouping identical model inputs, with no certified customer identifier available.

## How the notebook allocates training, validation and test rows

1. Read the local CSV and apply the three header aliases. Record the zero-based original record position as an internal **row ordinal**, with `0` for the first data row. Take `X` and `y` from the same rows in source order.
2. Form each profile from the exact tuple of the eight ordered raw integer inputs. Assign integer group codes by lexicographically sorting the distinct tuples, using `np.unique(X.to_numpy(dtype=np.int64), axis=0, return_inverse=True)` and its inverse codes. Equal tuples share one code. The tuple uses predictors only, even when matching records differ in their labels or excluded fields.
3. Create `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)`. Call `split(X, y=y, groups=groups)` once to produce the allocation. For each returned pair, take the **second** index array, which contains that fold’s held-out rows. Number those arrays in the order returned, starting at zero.
4. Use fold 0 for **final test**, fold 1 for **validation**, and the union of folds 2, 3 and 4 for **training**. Sort the indices of each partition by original record position before taking the rows. This yields a single three-way split of roughly 60% / 20% / 20%. The splitter tries to preserve class proportions while keeping groups intact, so fold sizes and class proportions can vary. [scikit-learn 1.7 grouped splitter](https://scikit-learn.org/1.7/modules/generated/sklearn.model_selection.StratifiedGroupKFold.html)

### Counts to check before fitting

| Held-out fold | Used for | Rows | Churn 0 | Churn 1 | Churn share | Profiles |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 0 | Final test | 634 | 530 | 104 | 16.40% | 562 |
| 1 | Validation | 622 | 531 | 91 | 14.63% | 554 |
| 2 | Training | 667 | 561 | 106 | 15.89% | 565 |
| 3 | Training | 645 | 536 | 109 | 16.90% | 558 |
| 4 | Training | 582 | 497 | 85 | 14.60% | 539 |

| Partition | Rows | Share of file | Churn 0 | Churn 1 | Churn share | Profiles |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Training | 1,894 | 60.13% | 1,594 | 300 | 15.84% | 1,662 |
| Validation | 622 | 19.75% | 531 | 91 | 14.63% | 554 |
| Final test | 634 | 20.13% | 530 | 104 | 16.40% | 562 |

A second run with the same settings reproduced every row’s fold assignment. All 3,150 rows appear exactly once across the three partitions, in source order within each partition. Each partition contains both labels and no pair shares a row or an input profile. Both complaint and tariff codes appear in training. These counts were reproduced with Python 3.12.10, pandas 2.3.3, NumPy 2.1.3, SciPy 1.14.1 and scikit-learn 1.7.2.

| Use | What belongs there |
| --- | --- |
| **Training** | Fit the scaler, encoder, logistic classifier and class-prior baseline. |
| **Validation** | Use the training-fitted pipeline to obtain scores, compare candidate policies and choose one. Keep the feature list fixed. |
| **Final test** | Evaluate the unchanged training-fitted pipeline with the frozen policy once, with the predeclared reference policies. Keep the chosen policy after this report. |

## Start in a local Python/Jupyter environment

When `S20_Classification_Practical.ipynb` is supplied, put it beside `S20_Churn_Data.csv`. Open the notebook in your existing Jupyter environment and select a fresh Python kernel. Relative paths resolve from the kernel’s working directory. If the notebook cannot locate the CSV, check `Path.cwd()` and confirm that `Path("S20_Churn_Data.csv").is_file()` is true in that directory. The exercise reads the local CSV and requires no UCI download, login, API key or previous notebook state.

Use the practical’s `S20_requirements.txt` once it is supplied to prepare the kernel before class. The versions listed above describe the executed data and allocation checks. Consult the eventual requirements file for the complete notebook environment. A separate trainer-only solution will provide exact model checkpoints.

To confirm your copy, compare the printed checksum with the SHA-256 in **Source and reuse**. The header before renaming should match the exact CSV header above. After renaming, check the names against the field dictionary and confirm the table shape, codes and allocation counts before fitting.

```python
from hashlib import sha256
from pathlib import Path

import pandas as pd

csv_path = Path("S20_Churn_Data.csv")
print(sha256(csv_path.read_bytes()).hexdigest())
data = pd.read_csv(csv_path, encoding="utf-8")
data = data.rename(columns={
    "Call  Failure": "Call Failure",
    "Subscription  Length": "Subscription Length",
    "Charge  Amount": "Charge Amount",
})
```

## Model, probability and review flag

The practical uses one unweighted logistic-regression `Pipeline`. Its `ColumnTransformer` standardizes the six numerical inputs and reference-encodes the two binary categorical inputs. Check category codes before fitting or scoring a new row. The encoder uses `OneHotEncoder(drop="if_binary", handle_unknown="error", sparse_output=False)`. For a field with two categories, one serves as the reference and the other gets an indicator. An unknown code is an error.

The classifier recipe is `LogisticRegression(solver="lbfgs", penalty="l2", C=1.0, max_iter=2000, class_weight=None)`. The comparison baseline, `DummyClassifier(strategy="prior")`, is fitted on the same training labels. Its `predict()` returns the training majority label for every row. Its `predict_proba()` returns the training class proportions for every row. [Logistic regression](https://scikit-learn.org/1.7/modules/generated/sklearn.linear_model.LogisticRegression.html) · [One-hot encoding](https://scikit-learn.org/1.7/modules/generated/sklearn.preprocessing.OneHotEncoder.html) · [Class-prior baseline](https://scikit-learn.org/1.7/modules/generated/sklearn.dummy.DummyClassifier.html)

- **Estimated churn probability** `p` is the `predict_proba()` value for label `1`. Find the column by inspecting the fitted `classes_`. Keep full precision when making decisions and round only for display.
- **Predicted label** is the classifier’s default `predict()` result, either `0` or `1`.
- **Review flag** is the exercise’s decision. For a threshold policy it is `1` when `p >= t` and `0` otherwise. Equality sets the flag, including at `0.50`. The library’s default `predict()` may handle that exact tie differently. [Decision thresholds in scikit-learn 1.7](https://scikit-learn.org/1.7/modules/classification_threshold.html)

## Reading errors and metrics

Use the label order `[0, 1]` with **actual labels in rows** and **predicted labels in columns**. For a policy report, the review flag supplies the predicted label. The matrix is `[[TN, FP], [FN, TP]]`.

| Actual outcome | Predicted 0 (unflagged) | Predicted 1 (flagged) |
| --- | --- | --- |
| `0`, non-churn | **TN** · correctly left unflagged | **FP** · flagged a non-churner |
| `1`, churn | **FN** · missed a churner | **TP** · flagged a churner |

| Metric | Calculation | Question it answers |
| --- | --- | --- |
| Accuracy | `(TP + TN) / N` | Of all evaluated records, what share was correctly classified? |
| Precision | `TP / (TP + FP)` | Of all flagged records, what share actually churned? |
| Recall | `TP / (TP + FN)` | Of all records that churned, what share was flagged? |
| F1 | `2 * TP / (2 * TP + FP + FN)` | What is the harmonic mean of precision and recall? |

`N` is the number of records in the evaluated partition. With no flags, precision has a zero denominator and is mathematically undefined. When a numeric table needs a value, use `zero_division=0` and mark the undefined case. Accuracy should be read alongside class prevalence and the error counts, since non-churn is the more common outcome.

**ROC-AUC** summarizes how well the scores rank churners above non-churners. The ROC curve plots recall against the false-positive rate. The precision–recall (PR) curve plots precision against recall. Use the evaluated partition’s observed churn share as the PR reference. **Average precision (AP)** summarizes PR as precision weighted by each increase in recall. Trapezoidal PR area uses a different calculation. Calculate ROC-AUC and AP on the same unthresholded positive-class estimates. Moving one review threshold changes the flags and errors while leaving those scores and their ranking fixed. These ranking summaries do not measure accuracy or establish probability calibration. [Classification metrics](https://scikit-learn.org/1.7/modules/model_evaluation.html) · [Average precision](https://scikit-learn.org/1.7/modules/generated/sklearn.metrics.average_precision_score.html)

## Choose a review policy on validation

For this exercise, a false positive costs **1** illustrative unit, a false negative costs **5**, and both correct outcomes cost **0**.

- Total error cost is `FP + 5 * FN`.
- Cost per 100 records is `100 * (FP + 5 * FN) / N`, where `N` is the evaluated partition size.

The predeclared display order is **0.05, 0.10, 0.20, 0.30, 0.40, 0.50, 0.70, 0.90, always-flag, never-flag**. The two constant policies explicitly flag every row or leave every row unflagged, respectively.

Rank these policies on validation by **lowest total error cost**, then **fewest FN**, then **fewest flags**, then **first in the display order**. Either constant policy can win. This rule selects the best of the tried policies on this validation set under the stated costs.

For each policy, identify the evaluated partition and report TN, FP, FN, TP, flag count and rate, all four label metrics, total cost and cost per 100. Use the same validation probabilities throughout the comparison. Keep ROC-AUC and AP with the score-based results.

## Route through the practical

1. **Open and audit the data.** Identify `X`, `y` and the positive class. Check the split and explain what each partition is for.
2. **Fit on training and inspect validation probabilities.** Use the same training-fitted preparation for all later scoring. Find the class-1 probability column and relate a probability to a predicted label and a review flag.
3. **Count errors and compare costs.** Determine TP, FP, TN and FN, compute the four metrics, and describe how changing the threshold affects missed churners, unnecessary reviews and the number flagged.
4. **Read ROC and PR from the fixed validation scores.** Relate one point to an operating threshold and explain what the overall ranking summaries leave unresolved about that decision.
5. **Choose on validation and freeze.** Cite validation cost, error counts and flag volume in your choice. If offered, try an FN cost of 10 units as a validation-only sensitivity exercise.
6. **Report once on final test.** Keep the training-fitted pipeline and frozen rule. Compare with the predeclared `0.50` threshold and constant references. Do not sweep thresholds on test or refit on training plus validation.
7. **Score one clearly synthetic row.** Use only the eight raw inputs. Report the probability and flag separately. With no observed label there is no error score for this row.

## What the exercise can support

This is historical data from one Iranian telecom company. The split guards against identical input profiles crossing partitions. It gives no evidence of independence by customer or performance on a later time cohort. Estimated probabilities have no demonstrated calibration in a new population. Excluding age fields does not establish fairness.

Review flags are teaching decisions. The data do not measure whether contact prevents churn, what an intervention costs, or what returns it produces. The cost units are assumptions. Review capacity, actual costs and changes in the customer population can affect which rule is sensible elsewhere.
