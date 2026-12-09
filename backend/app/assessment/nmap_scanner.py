"""Safe non-offensive Nmap XML parser and subprocess wrapper (shell=False)."""

from __future__ import annotations

import asyncio
import contextlib
import xml.etree.ElementTree as ET
from collections.abc import Sequence

from app.assessment.models import (
    PORT_SERVICE_MAP,
    DiscoveredHost,
    PortObservation,
    resolve_profile_ports,
    validate_host_ips,
)
from app.core.config import detect_nmap_path
from app.core.exceptions import (
    AssessmentTimeoutError,
    NetGuardError,
    ValidationDomainError,
)

NMAP_LIMITATIONS_NOTE: str = (
    "Nmap non-offensive TCP scan (-sT -sV -Pn): checks selected TCP ports only with "
    "service version detection; UDP ports and offensive NSE exploit/brute/vuln scripts are disabled."
)


def _resolve_nmap_binary(nmap_path: str | None = None) -> str:
    """Locate Nmap executable via explicit path or config.detect_nmap_path()."""
    resolved = nmap_path or detect_nmap_path()
    if not resolved:
        raise ValidationDomainError(
            "Nmap binary was not found on PATH or standard install locations.",
            code="NMAP_NOT_AVAILABLE",
        )
    return resolved


async def _terminate_subprocess(proc: asyncio.subprocess.Process) -> None:
    """Terminate and, if necessary, kill a still-running subprocess safely."""
    if proc.returncode is not None:
        return
    with contextlib.suppress(ProcessLookupError):
        proc.terminate()
    try:
        await asyncio.wait_for(proc.wait(), timeout=2.0)
    except (asyncio.TimeoutError, ProcessLookupError):
        with contextlib.suppress(ProcessLookupError):
            proc.kill()
        with contextlib.suppress(ProcessLookupError):
            await proc.wait()


async def _exec_nmap(
    nmap_bin: str,
    args: Sequence[str],
    timeout_seconds: int,
) -> str:
    """Run Nmap using create_subprocess_exec (shell=False) with strict timeout cleanup."""
    if timeout_seconds < 1:
        raise ValidationDomainError(
            "timeout_seconds must be at least 1 second.",
            code="INVALID_TIMEOUT",
        )

    proc = await asyncio.create_subprocess_exec(
        nmap_bin,
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout_bytes, stderr_bytes = await asyncio.wait_for(
            proc.communicate(),
            timeout=float(timeout_seconds),
        )
    except asyncio.TimeoutError as exc:
        await _terminate_subprocess(proc)
        raise AssessmentTimeoutError(
            f"Nmap execution exceeded timeout of {timeout_seconds} seconds.",
            details=[{"timeout_seconds": timeout_seconds}],
        ) from exc
    except asyncio.CancelledError:
        await _terminate_subprocess(proc)
        raise

    if proc.returncode != 0:
        stderr_text = stderr_bytes.decode("utf-8", errors="replace").strip()
        raise NetGuardError(
            code="NMAP_EXECUTION_FAILED",
            message=f"Nmap exited with non-zero status {proc.returncode}.",
            status_code=502,
            details=[{"returncode": proc.returncode, "stderr": stderr_text[:500]}],
        )

    return stdout_bytes.decode("utf-8", errors="replace")


def _extract_host_addresses(host_el: ET.Element) -> tuple[str | None, str | None]:
    """Extract IPv4 (or IPv6 fallback) address and MAC address from an Nmap <host> element."""
    ipv4_addr: str | None = None
    fallback_addr: str | None = None
    mac_addr: str | None = None

    for addr_el in host_el.findall("address"):
        addr = (addr_el.attrib.get("addr") or "").strip()
        addr_type = (addr_el.attrib.get("addrtype") or "").strip().lower()
        if not addr:
            continue
        if addr_type == "ipv4" and ipv4_addr is None:
            ipv4_addr = addr
        elif addr_type == "mac" and mac_addr is None:
            mac_addr = addr.upper()
        elif addr_type != "mac" and fallback_addr is None:
            fallback_addr = addr

    return (ipv4_addr or fallback_addr), mac_addr


def _extract_latency_ms(host_el: ET.Element) -> float | None:
    """Convert Nmap srtt (microseconds) to rounded milliseconds."""
    times_el = host_el.find("times")
    if times_el is None:
        return None
    srtt_raw = times_el.attrib.get("srtt")
    if not srtt_raw:
        return None
    try:
        return round(int(srtt_raw) / 1000.0, 2)
    except ValueError:
        return None


def parse_nmap_xml(xml_text: str) -> tuple[list[DiscoveredHost], list[PortObservation]]:
    """Parse Nmap `-oX -` XML output into DiscoveredHost and PortObservation lists."""
    if not isinstance(xml_text, str) or not xml_text.strip():
        raise ValidationDomainError(
            "Nmap XML output is empty.",
            code="NMAP_XML_PARSE_ERROR",
        )

    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise ValidationDomainError(
            "Malformed Nmap XML output.",
            code="NMAP_XML_PARSE_ERROR",
            details=[{"reason": str(exc)}],
        ) from exc

    discovered_hosts: list[DiscoveredHost] = []
    observations: list[PortObservation] = []

    for host_el in root.findall("host"):
        status_el = host_el.find("status")
        raw_state = (status_el.attrib.get("state") if status_el is not None else "up") or "up"
        if raw_state.strip().lower() == "down":
            continue

        ip_address, mac_address = _extract_host_addresses(host_el)
        if not ip_address:
            continue

        hostname: str | None = None
        hostnames_el = host_el.find("hostnames")
        if hostnames_el is not None:
            for hn_el in hostnames_el.findall("hostname"):
                candidate = (hn_el.attrib.get("name") or "").strip()
                if candidate:
                    hostname = candidate
                    break

        latency_ms = _extract_latency_ms(host_el)
        host_status = "online" if raw_state.strip().lower() == "up" else raw_state.strip().lower()
        discovered_hosts.append(
            DiscoveredHost(
                ip_address=ip_address,
                hostname=hostname,
                mac_address=mac_address,
                status=host_status,
                latency_ms=latency_ms,
            )
        )

        ports_el = host_el.find("ports")
        if ports_el is None:
            continue

        for port_el in ports_el.findall("port"):
            state_el = port_el.find("state")
            port_state = (state_el.attrib.get("state") if state_el is not None else "") or ""
            if port_state.strip().lower() != "open":
                continue

            port_raw = port_el.attrib.get("portid", "")
            try:
                port_num = int(port_raw)
            except ValueError:
                continue
            if not (1 <= port_num <= 65535):
                continue

            protocol = (port_el.attrib.get("protocol") or "tcp").strip().lower()
            service_el = port_el.find("service")
            service_name: str | None = None
            service_version: str | None = None
            if service_el is not None:
                raw_name = (service_el.attrib.get("name") or "").strip()
                service_name = raw_name or PORT_SERVICE_MAP.get(port_num)
                version_parts = [
                    (service_el.attrib.get(field) or "").strip()
                    for field in ("product", "version", "extrainfo")
                ]
                joined_version = " ".join(part for part in version_parts if part)
                service_version = joined_version or None
            else:
                service_name = PORT_SERVICE_MAP.get(port_num)

            banner: str | None = None
            for script_el in port_el.findall("script"):
                if script_el.attrib.get("id") == "banner":
                    output = (script_el.attrib.get("output") or "").strip()
                    if output:
                        banner = output
                        break

            observations.append(
                PortObservation(
                    host_ip=ip_address,
                    port=port_num,
                    protocol=protocol,
                    state="open",
                    service_name=service_name,
                    service_version=service_version,
                    banner=banner,
                    is_expected=False,
                )
            )

    return discovered_hosts, observations


async def run_nmap_discovery(
    hosts: Sequence[str],
    timeout_seconds: int = 30,
    nmap_path: str | None = None,
) -> list[DiscoveredHost]:
    """Run safe non-offensive Nmap host discovery (`-sn -oX -`) with shell=False."""
    validated_hosts = validate_host_ips(hosts)
    nmap_bin = _resolve_nmap_binary(nmap_path)
    args = ["-sn", "-oX", "-", *validated_hosts]
    xml_output = await _exec_nmap(nmap_bin, args, timeout_seconds=timeout_seconds)
    discovered_hosts, _ = parse_nmap_xml(xml_output)
    return discovered_hosts


async def run_nmap_port_scan(
    hosts: Sequence[str],
    profile: str = "top_ports",
    ports: Sequence[int] | None = None,
    timeout_seconds: int = 30,
    host_timeout_seconds: int | None = None,
    nmap_path: str | None = None,
) -> tuple[list[DiscoveredHost], list[PortObservation], str]:
    """Run safe non-offensive Nmap TCP connect + version scan (`-sT -sV -Pn`) with shell=False."""
    validated_hosts = validate_host_ips(hosts)
    selected_ports = resolve_profile_ports(profile, ports)
    nmap_bin = _resolve_nmap_binary(nmap_path)

    per_host_timeout = max(1, host_timeout_seconds or max(5, timeout_seconds - 2))
    port_spec = ",".join(str(p) for p in selected_ports)
    args = [
        "-sT",
        "-sV",
        "-Pn",
        "--host-timeout",
        f"{per_host_timeout}s",
        "-p",
        port_spec,
        "-oX",
        "-",
        *validated_hosts,
    ]
    xml_output = await _exec_nmap(nmap_bin, args, timeout_seconds=timeout_seconds)
    discovered_hosts, observations = parse_nmap_xml(xml_output)
    return discovered_hosts, observations, NMAP_LIMITATIONS_NOTE
