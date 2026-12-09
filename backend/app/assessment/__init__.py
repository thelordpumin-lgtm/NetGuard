"""NetGuard non-offensive security assessment engine package exports."""

from app.assessment.demo_scanner import (
    DEMO_LIMITATIONS_NOTE,
    run_demo_discovery,
    run_demo_port_scan,
)
from app.assessment.discovery import (
    discover_authorized_hosts,
    run_fallback_discovery,
)
from app.assessment.engine import AssessmentEngine
from app.assessment.models import (
    COMMON_WEB_PORTS,
    DEFAULT_ASSESSMENT_RISK_NOTE,
    MAX_CUSTOM_PORTS,
    PORT_SERVICE_MAP,
    TOP_PORTS,
    VALID_ASSESSMENT_ENGINES,
    VALID_ASSESSMENT_PROFILES,
    AssessmentRunOutput,
    ClassifiedFinding,
    DiscoveredHost,
    PortObservation,
    resolve_profile_ports,
    validate_custom_ports,
    validate_host_ips,
)
from app.assessment.nmap_scanner import (
    NMAP_LIMITATIONS_NOTE,
    parse_nmap_xml,
    run_nmap_discovery,
    run_nmap_port_scan,
)
from app.assessment.rate_limiter import AssessmentRateLimiter
from app.assessment.risk_rules import (
    classify_observations,
    is_observation_expected,
    mark_expected_observations,
)
from app.assessment.tcp_scanner import (
    TCP_FALLBACK_LIMITATIONS_NOTE,
    TCP_SCANNER_CONCURRENCY,
    run_tcp_port_scan,
)

__all__ = [
    "AssessmentEngine",
    "AssessmentRateLimiter",
    "AssessmentRunOutput",
    "COMMON_WEB_PORTS",
    "ClassifiedFinding",
    "DEFAULT_ASSESSMENT_RISK_NOTE",
    "DEMO_LIMITATIONS_NOTE",
    "DiscoveredHost",
    "MAX_CUSTOM_PORTS",
    "NMAP_LIMITATIONS_NOTE",
    "PORT_SERVICE_MAP",
    "PortObservation",
    "TCP_FALLBACK_LIMITATIONS_NOTE",
    "TCP_SCANNER_CONCURRENCY",
    "TOP_PORTS",
    "VALID_ASSESSMENT_ENGINES",
    "VALID_ASSESSMENT_PROFILES",
    "classify_observations",
    "discover_authorized_hosts",
    "is_observation_expected",
    "mark_expected_observations",
    "parse_nmap_xml",
    "resolve_profile_ports",
    "run_demo_discovery",
    "run_demo_port_scan",
    "run_fallback_discovery",
    "run_nmap_discovery",
    "run_nmap_port_scan",
    "run_tcp_port_scan",
    "validate_custom_ports",
    "validate_host_ips",
]
