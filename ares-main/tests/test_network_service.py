"""
tests/test_network_service.py
Pruebas de la capa de servicios: red.
"""

from core.services.system_service import (
    get_connections,
    get_network_interfaces,
    get_network_io,
    get_network_io_per_interface,
    compute_network_rates,
)


def test_get_network_io_structure():
    sent, recv = get_network_io()
    assert isinstance(sent, int)
    assert isinstance(recv, int)
    assert sent >= 0
    assert recv >= 0


def test_get_connections_structure():
    connections = get_connections(kind="inet")
    assert isinstance(connections, list)
    for c in connections:
        assert "laddr"  in c
        assert "raddr"  in c
        assert "status" in c
        assert "pid"    in c


def test_get_network_interfaces_list():
    ifaces = get_network_interfaces()
    assert isinstance(ifaces, list)


def test_get_network_io_per_interface():
    data = get_network_io_per_interface()
    assert isinstance(data, dict)
    for iface, counters in data.items():
        assert isinstance(iface, str)
        assert "bytes_sent" in counters
        assert "bytes_recv" in counters
        assert counters["bytes_sent"] >= 0


def test_compute_network_rates_first_call():
    """Primera llamada (prev_time=None) devuelve ceros."""
    sent, recv = get_network_io()
    s, r, mbps, pct = compute_network_rates((sent, recv), None)
    assert s == 0.0
    assert r == 0.0
    assert mbps == 0.0
    assert pct == 0.0


def test_compute_network_rates_subsequent():
    """Segunda llamada con datos previos calcula tasas."""
    import time
    sent1, recv1 = get_network_io()
    t1 = time.perf_counter()
    time.sleep(0.1)  # pequeña pausa para que haya diferencia de tiempo
    s, r, mbps, pct = compute_network_rates((sent1, recv1), t1, wifi_max_mbps=100.0)
    assert isinstance(s, float)
    assert isinstance(r, float)
    assert mbps >= 0.0
    assert 0.0 <= pct <= 100.0
