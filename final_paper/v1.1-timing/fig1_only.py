"""Regenerate Figure 1 only, for the dated hosted configurations of this draft (model_ability.csv)."""
import pandas as pd
import prepare

prepare.A = next(p / "analysis" for p in prepare.OUT.parents if (p / "analysis" / "model_summary.csv").exists())

data = pd.read_csv(prepare.A / "model_summary.csv", parse_dates=["release_date"]).set_index("model_id")
panel = data.loc[pd.read_csv(prepare.OUT / "model_ability.csv").iloc[:, 0]].copy()
panel["rate"] = panel.pass_rate
prepare.plot_date(panel)
