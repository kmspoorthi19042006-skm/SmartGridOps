from flask import Response, request, g
from prometheus_client import (
    Counter,
    Histogram,
    CollectorRegistry,
    generate_latest,
    CONTENT_TYPE_LATEST
)
from time import perf_counter


def register_metrics(app):
    registry = CollectorRegistry()

    requests_total = Counter(
        "smartgrid_http_requests_total",
        "Total HTTP requests",
        ["method", "endpoint", "status"],
        registry=registry
    )

    request_duration = Histogram(
        "smartgrid_http_request_duration_seconds",
        "HTTP request duration",
        ["method", "endpoint"],
        registry=registry
    )

    @app.before_request
    def start_timer():
        g.start_time = perf_counter()

    @app.after_request
    def record_metrics(response):
        if request.path != "/metrics":
            duration = perf_counter() - getattr(
                g, "start_time", perf_counter()
            )

            endpoint = request.endpoint or "unknown"

            requests_total.labels(
                request.method,
                endpoint,
                str(response.status_code)
            ).inc()

            request_duration.labels(
                request.method,
                endpoint
            ).observe(duration)

        return response

    @app.route("/metrics")
    def metrics():
        return Response(
            generate_latest(registry),
            mimetype=CONTENT_TYPE_LATEST
        )
