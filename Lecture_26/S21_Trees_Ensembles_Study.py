# S21 · Trees, Ensembles & Model Explainability (script version of the notebook)
# Run cell by cell: in VS Code click "Run Cell" above a "# %%" line (or Shift+Enter).
# Run cells in order; keep S21_Credit_Default_Data.csv in the same folder.

# %% Imports and chart style.
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.tree import DecisionTreeClassifier, plot_tree
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.dummy import DummyClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score, roc_auc_score, precision_score, recall_score, confusion_matrix
import warnings
warnings.filterwarnings("ignore", message="IProgress not found")   # quiet a harmless progress-bar notice
import shap

BLUE, LIGHT_BLUE, ORANGE, AQUA, INK, MUTED = "#2a78d6", "#cfe0f6", "#eb6834", "#1baf7a", "#0b0b0b", "#52514e"
plt.rcParams.update({"figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.25, "axes.titleweight": "bold", "font.size": 10})

# %% Part 1 · Load the data and check size, blanks, duplicates and value ranges.
credit = pd.read_csv("S21_Credit_Default_Data.csv")
FEATURES = ["LIMIT_BAL", "PAY_0", "PAY_2", "PAY_3", "BILL_AMT1", "BILL_AMT2", "PAY_AMT1", "PAY_AMT2"]
TARGET = "DefaultNextMonth"

print(credit.shape, "| missing values:", credit.isna().sum().sum(),
      "| duplicate rows:", credit.duplicated().sum(), "| SourceID unique:", credit["SourceID"].is_unique)
print(f"default share: {credit[TARGET].mean():.1%}")
print(credit[FEATURES].describe().T[["min", "50%", "max"]].astype(int))

# %% Count accounts that share an identical input profile (mostly dormant cards).
shared = credit[credit[FEATURES].duplicated(keep=False)]
dormant = (shared[["BILL_AMT1", "BILL_AMT2", "PAY_AMT1", "PAY_AMT2"]] == 0).all(axis=1)
print(f"{len(shared)} accounts share their exact 8-input profile with another account "
      f"({shared[FEATURES].drop_duplicates().shape[0]} distinct profiles)")
print(f"share of these that are dormant (no bills, no payments): {dormant.mean():.0%}")

# %% Explore: default rate by September payment status, credit limit by outcome.
by_status = credit.groupby("PAY_0")[TARGET].agg(rate="mean", accounts="size")
fig, axes = plt.subplots(1, 2, figsize=(12, 3.6))
bars = axes[0].bar(by_status.index.astype(str), by_status["rate"] * 100, color=BLUE)
axes[0].axhline(credit[TARGET].mean() * 100, color=MUTED, linestyle="--", label="overall 22%")
axes[0].set(xlabel="PAY_0: September repayment status code (higher = later)", ylabel="% defaulting next month",
            title="Default rate by September status")
axes[0].legend(frameon=False)
axes[1].boxplot([credit.loc[credit[TARGET] == k, "LIMIT_BAL"] / 1000 for k in [0, 1]], widths=0.5,
                patch_artist=True, boxprops=dict(facecolor=LIGHT_BLUE, edgecolor=BLUE),
                medianprops=dict(color=BLUE, linewidth=2))
axes[1].set_xticks([1, 2], ["no default", "default"])
axes[1].set(ylabel="credit limit (NT$ thousand)", title="Credit limit by outcome")
fig.tight_layout()
plt.show()
print(by_status.round(3).T.to_string())

# %% Part 2 · Grouped, stratified split into training / validation / test.
X, y = credit[FEATURES], credit[TARGET]
profile = pd.factorize(X.astype(str).agg("|".join, axis=1))[0]     # one group id per identical profile

folds = list(StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42).split(X, y, groups=profile))
test_idx, val_idx = folds[0][1], folds[1][1]
train_idx = np.setdiff1d(np.arange(len(X)), np.concatenate([test_idx, val_idx]))
X_train, y_train = X.iloc[train_idx], y.iloc[train_idx]
X_val, y_val = X.iloc[val_idx], y.iloc[val_idx]
X_test, y_test = X.iloc[test_idx], y.iloc[test_idx]

print(pd.DataFrame({"rows": [len(y_train), len(y_val), len(y_test)],
                    "default share": [y_train.mean(), y_val.mean(), y_test.mean()]},
                   index=["training", "validation", "test"]).round(3))
print("profiles shared between training and validation:",
      len(set(profile[train_idx]) & set(profile[val_idx])))

# %% Part 3 · Gini impurity by hand: which of two candidate splits is better?
def gini(n_default, n_ok):
    p = n_default / (n_default + n_ok)
    return 1 - p ** 2 - (1 - p) ** 2

def weighted_gini(children):
    total = sum(d + o for d, o in children)
    return sum((d + o) / total * gini(d, o) for d, o in children)

print(f"parent (6 default, 6 ok): Gini {gini(6, 6):.3f}")
for name, children in {"A": [(5, 1), (1, 5)], "B": [(3, 0), (3, 6)]}.items():
    w = weighted_gini(children)
    print(f"candidate {name}: children {children} -> child Gini "
          f"{[round(gini(*c), 3) for c in children]} -> weighted {w:.3f} -> gain {gini(6, 6) - w:.3f}")

# %% Part 4 · Fit a shallow tree (depth 3) and plot it.
shallow = DecisionTreeClassifier(max_depth=3, min_samples_leaf=40, random_state=42).fit(X_train, y_train)

fig, ax = plt.subplots(figsize=(15, 6))
plot_tree(shallow, feature_names=FEATURES, class_names=["no default", "default"], filled=True,
          impurity=False, proportion=True, rounded=True, fontsize=8, ax=ax)
ax.set_title("Shallow tree: left branch = condition true")
plt.show()

# %% Trace one validation account through the tree to its leaf.
row = X_val.iloc[[0]]                                   # the first validation account
path = shallow.decision_path(row).indices
tree = shallow.tree_
print("account inputs:", row.iloc[0].to_dict(), "\n")
for node in path:
    if tree.children_left[node] == -1:                  # a leaf
        print(f"-> leaf {node}: {tree.n_node_samples[node]} training rows, "
              f"default share {shallow.predict_proba(row)[0, 1]:.3f}")
    else:
        f, t = FEATURES[tree.feature[node]], tree.threshold[node]
        side = "≤ -> left" if row.iloc[0][f] <= t else "> -> right"
        print(f"node {node}: is {f} ({row.iloc[0][f]:,}) ≤ {t:,.1f}?  {side}")

# %% Part 5 · Overfitting: unlimited vs shallow tree, and AP by tree depth.
def ap_scores(model):
    return (average_precision_score(y_train, model.predict_proba(X_train)[:, 1]),
            average_precision_score(y_val, model.predict_proba(X_val)[:, 1]))

deep = DecisionTreeClassifier(random_state=42).fit(X_train, y_train)          # no limits
for name, m in [("shallow", shallow), ("unlimited", deep)]:
    tr, va = ap_scores(m)
    print(f"{name:<9} depth {m.get_depth():>2}, {m.get_n_leaves():>5} leaves | AP train {tr:.3f}, validation {va:.3f}")

depths = list(range(1, 21))
curve = [ap_scores(DecisionTreeClassifier(max_depth=d, random_state=42).fit(X_train, y_train)) for d in depths]
fig, ax = plt.subplots(figsize=(10, 3.8))
ax.plot(depths, [c[0] for c in curve], "o-", color=BLUE, label="training AP")
ax.plot(depths, [c[1] for c in curve], "o-", color=ORANGE, label="validation AP")
ax.axhline(y_val.mean(), color=MUTED, linestyle="--", label="no skill (default share)")
ax.set(xlabel="max_depth (how many questions deep)", ylabel="average precision", ylim=(0, 1.02),
       xticks=depths, title="Deeper trees memorise training rows and rank new ones worse")
ax.legend(frameon=False)
plt.show()

# %% Part 6 · Random Forest: a bootstrap draw, the forest fit, and averaging check.
rng = np.random.default_rng(3)
print("one bootstrap draw of 6 rows from A-F:", "".join(rng.choice(list("ABCDEF"), size=6)), "(repeats and gaps)")

forest = RandomForestClassifier(n_estimators=100, max_features="sqrt", min_samples_leaf=10,
                                bootstrap=True, random_state=42, n_jobs=-1).fit(X_train, y_train)
tree_probs = [t.predict_proba(row.to_numpy())[0, 1] for t in forest.estimators_]
print(f"first 3 trees say {np.round(tree_probs[:3], 3)} | mean of 100 trees {np.mean(tree_probs):.4f} "
      f"| forest says {forest.predict_proba(row)[0, 1]:.4f}")

tr, va = ap_scores(forest)
print(f"forest AP: training {tr:.3f}, validation {va:.3f}")

# %% Part 7 · Boosting: the learning-rate arithmetic, then fit gradient boosting.
sigmoid = lambda z: 1 / (1 + np.exp(-z))
score = 0.0
for i, correction in enumerate([0.80, 0.40], start=1):
    score += 0.25 * correction
    print(f"after tree {i}: score {score:.2f} -> probability {sigmoid(score):.3f}")

boost = HistGradientBoostingClassifier(max_iter=100, max_leaf_nodes=15, learning_rate=0.1,
                                       early_stopping=False, random_state=42).fit(X_train, y_train)
tr, va = ap_scores(boost)
print(f"\nboosting AP: training {tr:.3f}, validation {va:.3f}")

# %% Compare all models on the same validation rows (AP and ROC-AUC).
prior = DummyClassifier(strategy="prior").fit(X_train, y_train)
models = {"prior-only (reference)": prior, "shallow tree": shallow, "unlimited tree (contrast)": deep,
          "Random Forest": forest, "gradient boosting": boost}
rows = {}
for name, m in models.items():
    p_val = m.predict_proba(X_val)[:, 1]
    rows[name] = {"train AP": average_precision_score(y_train, m.predict_proba(X_train)[:, 1]),
                  "val AP": average_precision_score(y_val, p_val), "val ROC-AUC": roc_auc_score(y_val, p_val)}
compare = pd.DataFrame(rows).T
print(compare.round(4).to_string())

fig, ax = plt.subplots(figsize=(10, 3.4))
order = compare.index[::-1]
ax.barh(order, compare.loc[order, "train AP"], color=LIGHT_BLUE, height=0.38, align="edge", label="training AP")
ax.barh(order, compare.loc[order, "val AP"], color=BLUE, height=-0.38, align="edge", label="validation AP")
ax.axvline(y_val.mean(), color=ORANGE, linestyle="--", label="no skill (0.22)")
ax.set(xlabel="average precision", xlim=(0, 1.05), title="Training vs validation AP: read the gaps and the distance from 0.22")
ax.legend(frameon=False, loc="lower right")
plt.show()

# %% Part 8 · Feature importance for the forest: MDI vs permutation.
mdi = pd.Series(forest.feature_importances_, index=FEATURES)
perm = permutation_importance(forest, X_val, y_val, scoring="average_precision",
                              n_repeats=5, random_state=42, n_jobs=1)
perm_mean = pd.Series(perm.importances_mean, index=FEATURES)
perm_sd = pd.Series(perm.importances_std, index=FEATURES)

fig, axes = plt.subplots(1, 2, figsize=(12, 3.8))
o = mdi.sort_values().index
axes[0].barh(o, mdi[o], color=BLUE)
axes[0].set(title="MDI (training splits, shares add to 1)", xlabel="share of impurity reduction")
o = perm_mean.sort_values().index
axes[1].barh(o, perm_mean[o], xerr=perm_sd[o], color=ORANGE, capsize=3)
axes[1].set(title="Permutation (validation AP lost when shuffled)", xlabel="AP points lost (± SD over 5 shuffles)")
fig.tight_layout()
plt.show()
print(pd.DataFrame({"MDI": mdi, "perm AP drop": perm_mean, "perm SD": perm_sd}).sort_values("perm AP drop",
      ascending=False).round(3).to_string())
print("\ncorrelation BILL_AMT1 vs BILL_AMT2:", round(credit["BILL_AMT1"].corr(credit["BILL_AMT2"]), 2))

# %% Part 9 · SHAP: explain one account's forest probability (waterfall).
background = X_train.sample(64, random_state=42)
explainer = shap.TreeExplainer(forest, data=background, model_output="probability",
                               feature_perturbation="interventional")
explanation = explainer(row)
class_1 = list(forest.classes_).index(1)
contrib = pd.Series(explanation.values[0, :, class_1], index=FEATURES)
reference = float(explanation.base_values[0, class_1])
p_forest = forest.predict_proba(row)[0, class_1]

print(f"reference {reference:.4f} + contributions {contrib.sum():+.4f} = {reference + contrib.sum():.4f} "
      f"| forest says {p_forest:.4f} | difference {abs(reference + contrib.sum() - p_forest):.1e}")

order = contrib.abs().sort_values(ascending=False).index
fig, ax = plt.subplots(figsize=(10, 4))
running = reference
for i, f in enumerate(order):
    v = contrib[f]
    ax.barh(i, v, left=running, color=ORANGE if v > 0 else BLUE, height=0.6)
    ax.text(max(running, running + v) + 0.002, i, f"{v:+.3f}", va="center", fontsize=9)
    running += v
ax.axvline(reference, color=MUTED, linestyle="--", linewidth=1, label=f"reference {reference:.3f}")
ax.axvline(p_forest, color=INK, linewidth=1.5, label=f"forest probability {p_forest:.3f}")
ax.set_yticks(range(len(order)), [f"{f} = {row.iloc[0][f]:,}" for f in order])
ax.invert_yaxis()
ax.set(xlabel="probability of default", title="SHAP waterfall for one validation account (Random Forest)")
ax.legend(frameon=False, loc="lower right")
plt.show()

# %% Part 10 · Commit the best validation model, then score the test set once.
eligible = compare.loc[["shallow tree", "Random Forest", "gradient boosting"]]
chosen = eligible.sort_values(["val AP", "val ROC-AUC"], ascending=False).index[0]
final_model = models[chosen]
print(eligible.sort_values("val AP", ascending=False).round(5).to_string())
print(f"\ncommitted: {chosen} (margin over second: {eligible['val AP'].nlargest(2).diff().abs().iloc[-1]:.4f} AP)")

p_test = final_model.predict_proba(X_test)[:, 1]
flags = (p_test >= 0.5).astype(int)
tn, fp, fn, tp = confusion_matrix(y_test, flags).ravel()
print(f"\nTEST (reported once): AP {average_precision_score(y_test, p_test):.3f} "
      f"(no skill {y_test.mean():.3f}) | ROC-AUC {roc_auc_score(y_test, p_test):.3f}")
print(f"at p ≥ 0.50: precision {precision_score(y_test, flags):.3f}, recall {recall_score(y_test, flags):.3f} "
      f"| TN {tn}, FP {fp}, FN {fn}, TP {tp}")

# %% Try it
# Try it: refit the forest with min_samples_leaf=1 or max_features=None (plain bagging),
# then compare training and validation AP with the forest above.
