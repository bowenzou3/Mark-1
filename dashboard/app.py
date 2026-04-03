from pathlib import Path
import json

import pandas as pd

try:
	from dash import Dash, Input, Output, dcc, html
	import plotly.express as px
except ImportError:  # pragma: no cover - optional dependency
	Dash = None
	Input = None
	Output = None
	dcc = None
	html = None
	px = None


def _load_summary(snapshot_path: Path) -> dict:
	if not snapshot_path.exists():
		return {}
	with snapshot_path.open("r", encoding="utf-8") as handle:
		return json.load(handle)


def build_dashboard(snapshot_path: str = "installations/latest_summary.json"):
	if Dash is None:
		raise ImportError("dash and plotly are required to run the dashboard")

	summary = _load_summary(Path(snapshot_path))
	market_rows = summary.get("kalshi_opportunities", [])
	stock_rows = summary.get("stock_predictions", [])

	app = Dash(__name__)
	app.layout = html.Div(
		[
			html.H1("Nexus Prediction Engine"),
			dcc.Dropdown(
				id="chart-type",
				options=[
					{"label": "Kalshi opportunities", "value": "kalshi"},
					{"label": "Stock predictions", "value": "stocks"},
				],
				value="kalshi",
				clearable=False,
			),
			dcc.Graph(id="summary-chart"),
		],
		style={"maxWidth": "1000px", "margin": "0 auto", "padding": "24px"},
	)

	@app.callback(Output("summary-chart", "figure"), Input("chart-type", "value"))
	def update_chart(chart_type: str):
		if chart_type == "stocks":
			frame = pd.DataFrame(stock_rows)
			if frame.empty:
				return px.bar(title="No stock prediction output available")
			return px.bar(frame, x="symbol", y="expected_return", color="signal", title="Stock Prediction Summary")
		frame = pd.DataFrame(market_rows)
		if frame.empty:
			return px.bar(title="No Kalshi opportunity output available")
		return px.bar(frame.head(20), x="ticker", y="expected_value", color="side", title="Top Kalshi Opportunities")

	return app


if __name__ == "__main__":
	build_dashboard().run(debug=True)
