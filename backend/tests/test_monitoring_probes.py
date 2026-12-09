"""Unit and local loopback tests for NetGuard monitoring probes and metric math (TC-10, TC-11)."""

from __future__ import annotations

import asyncio
import socket

import pytest

from app.core.exceptions import ScopeNotAuthorizedError, ValidationDomainError
from app.monitoring.demo_probe import run_demo_probe
from app.monitoring.engine import MonitoringEngine
from app.monitoring.icmp_probe import (
    parse_posix_ping_output,
    parse_windows_ping_output,
    run_icmp_probe,
)
from app.monitoring.models import (
    calculate_availability_pct,
    calculate_latency_stats,
    calculate_packet_loss_pct,
    classify_probe_status,
)
from app.monitoring.tcp_probe import run_tcp_probe


def test_windows_and_posix_ping_output_parsers() -> None:
    """Windows and POSIX ping parsers handle <1ms, partial loss, 100% loss, and error output."""
    win_partial = """
    Pinging 10.0.0.1 with 32 bytes of data:
    Reply from 10.0.0.1: bytes=32 time<1ms TTL=64
    Reply from 10.0.0.1: bytes=32 time=12.5ms TTL=64
    Request timed out.
    Reply from 10.0.0.1: bytes=32 time=14ms TTL=64

    Ping statistics for 10.0.0.1:
        Packets: Sent = 4, Received = 3, Lost = 1 (25% loss),
    """
    sent, recv, samples = parse_windows_ping_output(win_partial, requested_count=4)
    assert (sent, recv) == (4, 3)
    assert samples == [0.5, 12.5, 14.0]

    win_all_lost = """
    Pinging 10.0.0.99 with 32 bytes of data:
    Request timed out.
    Request timed out.

    Ping statistics for 10.0.0.99:
        Packets: Sent = 4, Received = 0, Lost = 4 (100% loss),
    """
    sent_0, recv_0, samples_0 = parse_windows_ping_output(win_all_lost, requested_count=4)
    assert (sent_0, recv_0, samples_0) == (4, 0, [])

    posix_partial = """
    PING 10.0.0.1 (10.0.0.1) 56(84) bytes of data.
    64 bytes from 10.0.0.1: icmp_seq=1 ttl=64 time=1.25 ms
    64 bytes from 10.0.0.1: icmp_seq=2 ttl=64 time=2.75 ms
    64 bytes from 10.0.0.1: icmp_seq=4 ttl=64 time<1 ms

    --- 10.0.0.1 ping statistics ---
    4 packets transmitted, 3 received, 25% packet loss, time 3005ms
    """
    p_sent, p_recv, p_samples = parse_posix_ping_output(posix_partial, requested_count=4)
    assert (p_sent, p_recv) == (4, 3)
    assert p_samples == [1.25, 2.75, 0.5]

    err_sent, err_recv, err_samples = parse_posix_ping_output("ping: unknown host bad", 4)
    assert (err_sent, err_recv, err_samples) == (4, 0, [])


def test_tc10_packet_loss_and_latency_stats_calculations() -> None:
    """TC-10: Packet loss and latency/jitter statistics match expected formulas."""
    assert calculate_packet_loss_pct(4, 3) == 25.0
    assert calculate_packet_loss_pct(4, 0) == 100.0
    assert calculate_packet_loss_pct(4, 4) == 0.0
    assert calculate_packet_loss_pct(0, 0) == 100.0

    avg_ms, min_ms, max_ms, jitter_ms = calculate_latency_stats([10.0, 20.0, 14.0])
    assert (avg_ms, min_ms, max_ms, jitter_ms) == (14.67, 10.0, 20.0, 8.0)
    assert calculate_latency_stats([7.5]) == (7.5, 7.5, 7.5, 0.0)
    assert calculate_latency_stats([]) == (None, None, None, None)

    assert classify_probe_status(4, 4, 20.0, 0.0, 100.0, 5.0) == "online"
    assert classify_probe_status(4, 3, 20.0, 25.0, 100.0, 5.0) == "degraded"
    assert classify_probe_status(4, 4, 150.0, 0.0, 100.0, 5.0) == "degraded"
    assert classify_probe_status(4, 0, None, 100.0, 100.0, 5.0) == "offline"


def test_tc11_availability_excludes_monitoring_failed_and_unknown() -> None:
    """TC-11: Uptime/availability excludes monitoring_failed & unknown, returning None when 0 observable."""
    statuses = ["online"] * 8 + ["offline"] * 2 + ["monitoring_failed", "unknown"]
    assert calculate_availability_pct(statuses) == 80.0
    assert calculate_availability_pct(["online", "degraded", "monitoring_failed"]) == 100.0
    assert calculate_availability_pct(["monitoring_failed", "unknown"]) is None
    assert calculate_availability_pct([]) is None


def test_local_loopback_tcp_probe_open_and_closed_ports() -> None:
    """Real TCP probe against ephemeral 127.0.0.1 server returns online; closed port returns offline."""

    async def _run() -> None:
        async def _noop_client(_reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
            writer.close()
            await writer.wait_closed()

        server = await asyncio.start_server(_noop_client, "127.0.0.1", 0)
        try:
            open_port = server.sockets[0].getsockname()[1]
            online_res = await run_tcp_probe("127.0.0.1", port=open_port, count=2, timeout_seconds=2)
            assert online_res.status == "online"
            assert online_res.probe_method == "tcp"
            assert online_res.packets_sent == 2
            assert online_res.packets_received == 2
            assert online_res.packet_loss_pct == 0.0
            assert online_res.latency_ms is not None and online_res.latency_ms >= 0.0
            assert online_res.is_demo is False
        finally:
            server.close()
            await server.wait_closed()

        # Find an unused ephemeral port guaranteed to refuse connections after socket closes.
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(("127.0.0.1", 0))
            closed_port = sock.getsockname()[1]

        offline_res = await run_tcp_probe("127.0.0.1", port=closed_port, count=2, timeout_seconds=1)
        assert offline_res.status == "offline"
        assert offline_res.packets_sent == 2
        assert offline_res.packets_received == 0
        assert offline_res.packet_loss_pct == 100.0
        assert offline_res.latency_ms is None

    asyncio.run(_run())


def test_icmp_probe_handles_missing_binary_as_monitoring_failed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """ICMP probe maps OS/binary launch failures to monitoring_failed instead of offline."""

    async def _raise_not_found(*_args: object, **_kwargs: object) -> object:
        raise FileNotFoundError("ping executable missing")

    monkeypatch.setattr(asyncio, "create_subprocess_exec", _raise_not_found)
    result = asyncio.run(run_icmp_probe("127.0.0.1", count=2, timeout_seconds=1))
    assert result.status == "monitoring_failed"
    assert result.probe_method == "icmp"
    assert result.packets_received == 0
    assert result.error_message and "ping" in result.error_message.lower()


def test_demo_probe_scenarios_and_monitoring_engine_scope_guard() -> None:
    """Demo probe scenarios produce deterministic results and MonitoringEngine enforces ScopeGuard."""

    async def _run() -> None:
        online = await run_demo_probe("192.0.2.1", count=4, scenario="online")
        assert online.status == "online"
        assert online.is_demo is True
        assert online.packet_loss_pct == 0.0

        offline = await run_demo_probe("192.0.2.1", count=4, scenario="offline")
        assert offline.status == "offline"
        assert offline.packets_received == 0
        assert offline.packet_loss_pct == 100.0

        high_lat = await run_demo_probe("192.0.2.1", count=4, scenario="high_latency")
        assert high_lat.status == "degraded"
        assert high_lat.latency_ms is not None and high_lat.latency_ms > 100.0

        pkt_loss = await run_demo_probe("192.0.2.1", count=4, scenario="packet_loss")
        assert pkt_loss.status == "degraded"
        assert pkt_loss.packet_loss_pct == 50.0

        failed = await run_demo_probe("192.0.2.1", count=4, scenario="monitoring_failed")
        assert failed.status == "monitoring_failed"
        assert failed.latency_ms is None

        engine = MonitoringEngine()
        scopes = [
            {
                "id": 1,
                "cidr": "192.0.2.0/24",
                "max_hosts": 64,
                "is_active": True,
                "is_demo_scope": True,
            },
            {
                "id": 2,
                "cidr": "10.10.0.0/24",
                "max_hosts": 64,
                "is_active": True,
                "is_demo_scope": False,
            },
        ]

        with pytest.raises(ScopeNotAuthorizedError):
            await engine.probe_target("8.8.8.8", "icmp", scopes, demo_mode=False)

        with pytest.raises(ScopeNotAuthorizedError):
            await engine.probe_target("192.168.50.1", "icmp", scopes, demo_mode=False)

        with pytest.raises(ValidationDomainError):
            await engine.probe_target("10.10.0.1", "invalid_proto", scopes, demo_mode=False)

    asyncio.run(_run())
