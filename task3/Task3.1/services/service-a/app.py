from flask import Flask, jsonify
import requests
import os
from opentelemetry import trace
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.sdk.resources import Resource

app = Flask(__name__)

resource = Resource.create({"service.name": "service-a"})
trace.set_tracer_provider(TracerProvider(resource=resource))
tracer = trace.get_tracer(__name__)

jaeger_exporter = JaegerExporter(
    agent_host_name=os.getenv("JAEGER_AGENT_HOST", "simplest-agent"),
    agent_port=int(os.getenv("JAEGER_AGENT_PORT", "6831")),
)

span_processor = BatchSpanProcessor(jaeger_exporter)
trace.get_tracer_provider().add_span_processor(span_processor)

FlaskInstrumentor().instrument_app(app)
RequestsInstrumentor().instrument()

PRICE_SERVICE_URL = os.getenv("PRICE_SERVICE_URL", "http://service-b:8080")

@app.route("/", methods=["GET"])
def calculate():
    with tracer.start_as_current_span("calculate"):
        res = requests.get("http://service-b:8080",timeout=5)
        return jsonify({"Mock from service-a": res.json()})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)