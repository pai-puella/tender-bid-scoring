"""Build the analysis notebook programmatically as a .ipynb file.

Run once: ``python src/build_notebook.py``
Then open notebooks/tender_scoring_analysis.ipynb in Jupyter and Run All.
"""

from pathlib import Path

import nbformat as nbf


def md(text: str) -> nbf.NotebookNode:
    return nbf.v4.new_markdown_cell(text)


def code(text: str) -> nbf.NotebookNode:
    return nbf.v4.new_code_cell(text)


def build() -> None:
    nb = nbf.v4.new_notebook()
    cells: list[nbf.NotebookNode] = []

    cells.append(md(
        "# Tender Bid Scoring — Analysis\n\n"
        "**Business question:** which procurement opportunities (tenders) "
        "should a supplier prioritize for a bid, and which should be skipped?\n\n"
        "This notebook scores synthetic tenders on margin, technical fit, "
        "delivery feasibility and risk, then classifies each as "
        "**Go / Review / No-Go**.\n\n"
        "> The dataset is synthetic and created for educational purposes. "
        "No confidential procurement data was used."
    ))

    cells.append(code(
        "import sys\n"
        "from pathlib import Path\n\n"
        "# Make the project root importable when running inside notebooks/\n"
        "ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()\n"
        "sys.path.insert(0, str(ROOT))\n\n"
        "import pandas as pd\n"
        "import plotly.express as px\n"
        "import plotly.io as pio\n\n"
        "from src.scoring import score_tenders, GO_THRESHOLD, REVIEW_THRESHOLD\n\n"
        "pio.renderers.default = 'notebook'\n"
        "IMAGES = ROOT / 'images'\n"
        "IMAGES.mkdir(exist_ok=True)\n"
        "pd.set_option('display.max_columns', None)"
    ))

    cells.append(md("## 1. Load data"))
    cells.append(code(
        "df = pd.read_csv(ROOT / 'data' / 'synthetic_tenders.csv')\n"
        "print('Shape:', df.shape)\n"
        "df.head()"
    ))

    cells.append(md("## 2. Data quality checks\n\n"
                    "Check types, missing values, duplicates and value ranges."))
    cells.append(code(
        "print('--- Types ---')\n"
        "print(df.dtypes)\n"
        "print('\\n--- Missing values ---')\n"
        "print(df.isna().sum())\n"
        "print('\\n--- Duplicate rows:', df.duplicated().sum())\n"
        "print('--- Duplicate tender_id:', df['tender_id'].duplicated().sum())"
    ))
    cells.append(code(
        "# Range / constraint checks\n"
        "checks = {\n"
        "    'budget > cost always': bool((df['budget_rub'] > df['estimated_cost_rub']).all()),\n"
        "    'technical_match 0-100': bool(df['technical_match_pct'].between(0, 100).all()),\n"
        "    'risk_score 0-100': bool(df['risk_score'].between(0, 100).all()),\n"
        "    'supplier_rating 1-5': bool(df['supplier_rating'].between(1, 5).all()),\n"
        "    'delivery_days > 0': bool((df['delivery_days'] > 0).all()),\n"
        "    'deadline_days > 0': bool((df['deadline_days'] > 0).all()),\n"
        "}\n"
        "for name, ok in checks.items():\n"
        "    print(f'{name}: {ok}')"
    ))
    cells.append(md(
        "**Вывод по качеству данных:** проверь, что пропусков и дубликатов нет, "
        "а все ограничения `True`. Это подтверждает, что синтетические данные "
        "корректны и пригодны для расчётов."
    ))

    cells.append(md("## 3. Scoring\n\n"
                    "Apply the rule-based scoring pipeline from `src/scoring.py`."))
    cells.append(code(
        "scored = score_tenders(df)\n"
        "scored[['tender_id', 'margin_pct', 'technical_match_pct',\n"
        "        'deadline_buffer_days', 'risk_score', 'bid_score',\n"
        "        'decision', 'stop_factors']].head(10)"
    ))
    cells.append(code(
        "decision_counts = scored['decision'].value_counts()\n"
        "print(decision_counts)\n"
        "print('\\nScore summary:')\n"
        "print(scored['bid_score'].describe().round(2))"
    ))

    cells.append(md("## 4. Visualizations"))

    # Chart 1: scatter margin vs risk
    cells.append(md("### 4.1. Margin vs Risk (color = decision, size = budget)"))
    cells.append(code(
        "fig1 = px.scatter(\n"
        "    scored, x='risk_score', y='margin_pct',\n"
        "    color='decision', size='budget_rub',\n"
        "    hover_data=['tender_id', 'technical_match_pct', 'bid_score'],\n"
        "    category_orders={'decision': ['Go', 'Review', 'No-Go']},\n"
        "    color_discrete_map={'Go': '#2ca02c', 'Review': '#ff7f0e', 'No-Go': '#d62728'},\n"
        "    title='Margin vs Risk by decision',\n"
        "    labels={'risk_score': 'Risk score', 'margin_pct': 'Margin, %'},\n"
        ")\n"
        "fig1.write_image(IMAGES / 'margin_vs_risk.png', width=1000, height=600, scale=2)\n"
        "fig1.show()"
    ))
    cells.append(md(
        "**Бизнес-вывод:** опиши, где концентрируются Go-тендеры "
        "(ожидаемо — высокая маржа и низкий риск, левый верхний угол), "
        "и как No-Go смещены к высокому риску или низкой марже."
    ))

    # Chart 2: score distribution
    cells.append(md("### 4.2. Distribution of bid scores"))
    cells.append(code(
        "fig2 = px.histogram(\n"
        "    scored, x='bid_score', nbins=25,\n"
        "    title='Distribution of bid scores',\n"
        "    labels={'bid_score': 'Bid score (0-100)'},\n"
        ")\n"
        "fig2.add_vline(x=GO_THRESHOLD, line_dash='dash', line_color='green',\n"
        "               annotation_text='Go threshold')\n"
        "fig2.add_vline(x=REVIEW_THRESHOLD, line_dash='dash', line_color='orange',\n"
        "               annotation_text='Review threshold')\n"
        "fig2.write_image(IMAGES / 'score_distribution.png', width=1000, height=600, scale=2)\n"
        "fig2.show()"
    ))
    cells.append(md(
        "**Бизнес-вывод:** посмотри на форму распределения и где проходят "
        "пороги 70/50. Если в зоне Go оказывается слишком мало или слишком "
        "много тендеров, пороги можно осознанно скорректировать."
    ))

    # Chart 3: decisions bar
    cells.append(md("### 4.3. Number of tenders by decision"))
    cells.append(code(
        "counts = scored['decision'].value_counts().reindex(['Go', 'Review', 'No-Go']).reset_index()\n"
        "counts.columns = ['decision', 'count']\n"
        "fig3 = px.bar(\n"
        "    counts, x='decision', y='count', text='count', color='decision',\n"
        "    color_discrete_map={'Go': '#2ca02c', 'Review': '#ff7f0e', 'No-Go': '#d62728'},\n"
        "    title='Tenders by decision',\n"
        ")\n"
        "fig3.update_traces(textposition='outside')\n"
        "fig3.write_image(IMAGES / 'decisions_by_status.png', width=800, height=600, scale=2)\n"
        "fig3.show()"
    ))
    cells.append(md(
        "**Бизнес-вывод:** укажи долю Go / Review / No-Go. Это показывает, "
        "насколько избирателен фильтр и сколько закупок доходит до детальной оценки."
    ))

    # Chart 4: top 10 table
    cells.append(md("### 4.4. Top-10 tenders by bid score"))
    cells.append(code(
        "top10 = scored.sort_values('bid_score', ascending=False).head(10)\n"
        "top10[['tender_id', 'category', 'budget_rub', 'margin_pct',\n"
        "       'technical_match_pct', 'deadline_buffer_days', 'risk_score',\n"
        "       'bid_score', 'decision']].round(1)"
    ))
    cells.append(md(
        "**Бизнес-вывод:** это шорт-лист приоритетных закупок для аналитика. "
        "Отметь, все ли из топ-10 получили статус Go."
    ))

    # Chart 5: no-go reasons
    cells.append(md("### 4.5. Reasons for No-Go"))
    cells.append(code(
        "no_go = scored[scored['decision'] == 'No-Go'].copy()\n"
        "reasons = (\n"
        "    no_go['stop_factors']\n"
        "    .str.split('; ')\n"
        "    .explode()\n"
        "    .replace('', pd.NA)\n"
        "    .dropna()\n"
        "    .value_counts()\n"
        "    .reset_index()\n"
        ")\n"
        "reasons.columns = ['reason', 'count']\n"
        "fig5 = px.bar(\n"
        "    reasons, x='count', y='reason', orientation='h', text='count',\n"
        "    title='Reasons for No-Go decisions',\n"
        ")\n"
        "fig5.update_layout(yaxis={'categoryorder': 'total ascending'})\n"
        "fig5.write_image(IMAGES / 'no_go_reasons.png', width=1000, height=600, scale=2)\n"
        "fig5.show()"
    ))
    cells.append(md(
        "**Бизнес-вывод:** назови самую частую причину отказа. Обрати внимание, "
        "что у одного тендера может быть несколько стоп-факторов одновременно."
    ))

    cells.append(md(
        "## 5. Model limitations\n\n"
        "- **Синтетические данные.** Датасет сгенерирован случайно и не отражает "
        "реальный рынок закупок.\n"
        "- **Субъективность весов.** Веса (маржа 0.41 / техсоответствие 0.35 / "
        "срок 0.24, штраф за риск 0.15) заданы экспертно, а не выведены из данных.\n"
        "- **Нет исторических данных о победах.** Модель не обучалась на реальных "
        "исходах тендеров, поэтому не предсказывает вероятность выигрыша.\n"
        "- **Поддержка решения, а не замена аналитика.** Скоринг помогает "
        "приоритизировать закупки для ручной оценки, но не принимает решение за человека.\n"
        "- **Пороги требуют калибровки.** Пороги Go/Review подобраны на "
        "синтетическом распределении и на реальных данных должны настраиваться."
    ))

    nb["cells"] = cells

    out_path = Path(__file__).resolve().parents[1] / "notebooks" / "tender_scoring_analysis.ipynb"
    out_path.parent.mkdir(exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        nbf.write(nb, f)
    print(f"Notebook written to {out_path}")


if __name__ == "__main__":
    build()

