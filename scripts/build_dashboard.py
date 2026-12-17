"""Generates grafana/dashboards/diabetes-api.json (kept for reproducibility)."""
import json
from pathlib import Path

P = {"type": "prometheus", "uid": "prometheus"}
L = {"type": "loki", "uid": "loki"}
J = 'job="diabetes-api"'
panels, pid = [], 0


def add(kind, title, x, y, w, h, targets, ds=P, **extra):
    global pid
    pid += 1
    p = {"id": pid, "type": kind, "title": title, "datasource": ds,
         "gridPos": {"x": x, "y": y, "w": w, "h": h},
         "targets": [dict(t, refId=chr(65 + i), datasource=ds) for i, t in enumerate(targets)]}
    p.update(extra)
    panels.append(p)


def stat(title, expr, x, unit="short", thresholds=None, decimals=None):
    fc = {"defaults": {"unit": unit, "thresholds": {"mode": "absolute", "steps": thresholds or [
        {"color": "green", "value": None}]}}, "overrides": []}
    if decimals is not None:
        fc["defaults"]["decimals"] = decimals
    add("stat", title, x, 0, 6, 4, [{"expr": expr, "instant": True}], fieldConfig=fc,
        options={"colorMode": "background", "graphMode": "area", "reduceOptions": {"calcs": ["lastNotNull"]}})


stat("Total requests (range)", f"sum(increase(http_requests_total{{{J}}}[$__range]))", 0, decimals=0)
stat("5xx error rate (1m)",
     f'sum(rate(http_requests_total{{{J},status="5xx"}}[1m])) / sum(rate(http_requests_total{{{J}}}[1m]))',
     6, "percentunit", [{"color": "green", "value": None}, {"color": "orange", "value": 0.01},
                        {"color": "red", "value": 0.05}], 2)
stat("p95 latency (1m)",
     f"histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket{{{J}}}[1m])))",
     12, "s", [{"color": "green", "value": None}, {"color": "orange", "value": 0.5},
               {"color": "red", "value": 1}], 3)
stat("Model loaded", "diabetes_model_loaded", 18, "none",
     [{"color": "red", "value": None}, {"color": "green", "value": 1}])

ts = lambda unit: {"defaults": {"unit": unit, "custom": {"lineWidth": 2, "fillOpacity": 10}}, "overrides": []}
add("timeseries", "Request rate by endpoint (req/s)", 0, 4, 12, 8,
    [{"expr": f"sum by (handler) (rate(http_requests_total{{{J}}}[1m]))", "legendFormat": "{{handler}}"}],
    fieldConfig=ts("reqps"))
add("timeseries", "Response time (p50 / p95 / p99)", 12, 4, 12, 8,
    [{"expr": f"histogram_quantile({q}, sum by (le) (rate(http_request_duration_seconds_bucket{{{J}}}[1m])))",
      "legendFormat": f"p{int(q*100)}"} for q in (0.5, 0.95, 0.99)], fieldConfig=ts("s"))
add("timeseries", "Requests by status code", 0, 12, 12, 8,
    [{"expr": f"sum by (status) (rate(http_requests_total{{{J}}}[1m]))", "legendFormat": "{{status}}"}],
    fieldConfig=ts("reqps"))
add("piechart", "Predictions by result (ML)", 12, 12, 6, 8,
    [{"expr": "sum by (result) (increase(diabetes_predictions_total[$__range]))", "legendFormat": "{{result}}",
      "instant": True}], options={"reduceOptions": {"calcs": ["lastNotNull"]}, "legend": {"displayMode": "table",
                                                                                            "placement": "bottom", "values": ["value"]}})
add("bargauge", "Predicted risk probability distribution", 18, 12, 6, 8,
    [{"expr": "sum by (le) (increase(diabetes_risk_probability_bucket[$__range]))", "legendFormat": "≤ {{le}}",
      "instant": True, "format": "heatmap"}],
    options={"orientation": "horizontal", "displayMode": "gradient", "reduceOptions": {"calcs": ["lastNotNull"]}})
add("timeseries", "Model inference time p95 (predict_proba)", 0, 20, 12, 7,
    [{"expr": "histogram_quantile(0.95, sum by (le) (rate(diabetes_inference_seconds_bucket[1m])))",
      "legendFormat": "inference p95"}], fieldConfig=ts("s"))
add("timeseries", "Prediction errors by reason", 12, 20, 12, 7,
    [{"expr": "sum by (reason) (increase(diabetes_prediction_errors_total[1m]))", "legendFormat": "{{reason}}"}],
    fieldConfig=ts("short"))
add("logs", "Application logs (Loki) - filter with the 'level' variable", 0, 27, 24, 10,
    [{"expr": '{service="app", level=~"$level"} | json'}], ds=L,
    options={"showTime": True, "wrapLogMessage": True, "sortOrder": "Descending", "enableLogDetails": True})
add("timeseries", "Log lines per level (Loki)", 0, 37, 24, 7,
    [{"expr": 'sum by (level) (count_over_time({service="app"}[1m]))', "legendFormat": "{{level}}"}], ds=L,
    fieldConfig=ts("short"))

dashboard = {
    "uid": "diabetes-api",
    "title": "Diabetes Risk API - ESOF401 - AD SOYAD (OGRENCI_NO)",
    "tags": ["esof401", "mlops"],
    "timezone": "browser",
    "schemaVersion": 39,
    "refresh": "10s",
    "time": {"from": "now-15m", "to": "now"},
    "templating": {"list": [{
        "name": "level", "label": "Log level", "type": "custom",
        "query": "ERROR,WARNING,INFO", "multi": True, "includeAll": True,
        "current": {"text": ["All"], "value": ["$__all"]},
        "options": [], "allValue": ".*"}]},
    "panels": panels,
}
out = Path(__file__).resolve().parent.parent / "grafana" / "dashboards" / "diabetes-api.json"
out.write_text(json.dumps(dashboard, indent=2, ensure_ascii=False))
print("written", out, len(panels), "panels")
