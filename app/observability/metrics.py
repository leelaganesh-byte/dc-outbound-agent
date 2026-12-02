from __future__ import annotations
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST

calls_initiated = Counter("dc_calls_initiated_total", "Total calls initiated", ["client_id", "mode"])
calls_connected = Counter("dc_calls_connected_total", "Calls answered by lead", ["client_id"])
calls_failed    = Counter("dc_calls_failed_total", "Calls that errored", ["client_id", "reason"])
appointments    = Counter("dc_appointments_total", "Appointments booked", ["client_id"])
dnc_requests    = Counter("dc_dnc_requests_total", "DNC requests received", ["client_id"])

llm_latency_ms  = Histogram("dc_llm_latency_ms", "LLM response latency", ["provider"], buckets=[100, 250, 500, 1000, 2000, 5000])
stt_latency_ms  = Histogram("dc_stt_latency_ms", "STT latency", buckets=[100, 250, 500, 1000, 2000])
tts_latency_ms  = Histogram("dc_tts_latency_ms", "TTS latency", buckets=[100, 250, 500, 1000, 2000])
concurrent_calls = Gauge("dc_concurrent_calls", "Active calls right now")


def metrics_response() -> tuple[bytes, str]:
    return generate_latest(), CONTENT_TYPE_LATEST
