from __future__ import annotations

import socket
from dataclasses import dataclass


@dataclass(frozen=True)
class NetworkEndpoint:
    ip: str
    url: str
    is_primary: bool
    is_virtual: bool = False
    label: str = "LAN"


class NetworkInfoProvider:
    """Discovers local LAN IPv4 addresses for accessing the server from other devices."""

    def get_endpoints(self, port: int) -> list[NetworkEndpoint]:
        primary_ip = self._detect_primary_lan_ip()
        discovered = self._discover_all_lan_ips(primary_ip)

        endpoints: list[NetworkEndpoint] = []
        for ip in discovered:
            is_virtual = self._is_likely_virtual_ip(ip)
            is_primary = ip == primary_ip and not is_virtual
            if ip == "127.0.0.1":
                label = "Lokal PC"
            elif is_primary:
                label = "LAN Utama"
            elif is_virtual:
                label = "Virtual / VM"
            else:
                label = "Jaringan Lain"

            endpoints.append(
                NetworkEndpoint(
                    ip=ip,
                    url=f"http://{ip}:{port}",
                    is_primary=is_primary,
                    is_virtual=is_virtual,
                    label=label,
                )
            )

        # Keep primary LAN first, then other physical LANs, then virtual, then localhost.
        endpoints.sort(key=lambda ep: (not ep.is_primary, ep.ip == "127.0.0.1", ep.is_virtual))
        return endpoints

    @staticmethod
    def _is_likely_virtual_ip(ip: str) -> bool:
        # Common VirtualBox Host-Only default (192.168.56.x)
        if ip.startswith("192.168.56."):
            return True
        return False

    @staticmethod
    def _detect_primary_lan_ip() -> str:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            # Does not transmit packets; asks OS routing table for preferred outbound interface.
            sock.connect(("10.255.255.255", 1))
            ip = sock.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
        except OSError:
            pass
        finally:
            sock.close()
        return "127.0.0.1"

    @staticmethod
    def _discover_all_lan_ips(primary_ip: str) -> list[str]:
        ips: list[str] = []
        if primary_ip:
            ips.append(primary_ip)

        try:
            hostname = socket.gethostname()
            for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
                candidate = str(info[4][0])
                if candidate not in ips and not candidate.startswith("127.") and not candidate.startswith("169.254."):
                    ips.append(candidate)
        except OSError:
            pass

        if "127.0.0.1" not in ips:
            ips.append("127.0.0.1")
        return ips
