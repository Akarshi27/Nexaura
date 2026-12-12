"""Base primitives, deterministic scenario store, and timeout wrapper for simulated IT tools."""

import concurrent.futures
import uuid
from dataclasses import dataclass
from typing import Any, Callable, Set

from app.core.config import get_settings
from app.models.schemas import DiagnosticResult, ToolClassification, utc_now_iso


@dataclass(frozen=True)
class ToolSpec:
    name: str
    domain: str
    classification: ToolClassification
    description: str
    handler: Callable[..., DiagnosticResult]
    impact_template: str = ""


class SimulatedEnvironmentState:
    """In-memory deterministic state for simulated actions so post-action verification reflects changes."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.vpn_profiles_reset: Set[str] = set()
        self.printer_queues_cleared: Set[str] = set()
        self.restarted_apps: Set[str] = set()
        self.cleared_caches: Set[str] = set()
        self.synced_entitlements: Set[str] = set()
        self.forced_failures: Set[str] = set()
        self.forced_timeouts: Set[str] = set()


SIM_STATE = SimulatedEnvironmentState()

KNOWN_SIM_DEVICE_IDS = {"laptop-042"}
KNOWN_SIM_PRINTER_IDS = {"printer-3f-west"}
SIM_TEST_TAGS = ("fault", "battery", "blocked", "camera-fail", "corrupt", "gw-down", "fail")


def is_known_simulated_device(device_id: str) -> bool:
    """Only registered demo/test devices have simulated telemetry; real devices return unavailable."""
    key = (device_id or "").lower().strip()
    if key in KNOWN_SIM_DEVICE_IDS:
        return True
    return any(tag in key for tag in SIM_TEST_TAGS)


def is_known_simulated_printer(printer_id: str) -> bool:
    key = (printer_id or "").lower().strip()
    return key in KNOWN_SIM_PRINTER_IDS or "offline" in key


def make_request_id(prefix: str = "SIM") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10].upper()}"


def run_tool_with_timeout(fn: Callable[..., DiagnosticResult], **kwargs: Any) -> DiagnosticResult:
    """Execute a simulated tool function within configured timeout bounds."""
    settings = get_settings()
    timeout_sec = settings.tool_timeout_seconds
    tool_name = fn.__name__

    if tool_name in SIM_STATE.forced_timeouts:
        return DiagnosticResult(
            request_id=make_request_id(),
            tool_name=tool_name,
            domain=kwargs.get("_domain", "unknown"),
            classification=kwargs.get("_classification", ToolClassification.READ_ONLY),
            simulated=True,
            status="timeout",
            summary=f"Simulated tool '{tool_name}' timed out after {timeout_sec}s.",
            details={"timeout_seconds": timeout_sec, "simulated": True},
            timestamp=utc_now_iso(),
        )

    call_kwargs = {k: v for k, v in kwargs.items() if not k.startswith("_")}
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(fn, **call_kwargs)
        try:
            return future.result(timeout=timeout_sec)
        except concurrent.futures.TimeoutError:
            return DiagnosticResult(
                request_id=make_request_id(),
                tool_name=tool_name,
                domain=kwargs.get("_domain", "unknown"),
                classification=kwargs.get("_classification", ToolClassification.READ_ONLY),
                simulated=True,
                status="timeout",
                summary=f"Simulated tool '{tool_name}' exceeded {timeout_sec}s timeout.",
                details={"timeout_seconds": timeout_sec, "simulated": True},
                timestamp=utc_now_iso(),
            )
