#!/usr/bin/env python3
r"""
Red leaf-spine para ver ECMP en Mininet.

            S1     S2     S3     S4          <- spines (routers)
              \     \     /     /
               L1 ----------- L4             <- leaves (routers)
               |               |
              sw1             sw4            <- switches OVS del rack
           /   |   \       /   |   \
        srcA srcB srcC   dstA dstB dstC      <- servidores

L1 y L4 están conectados a los cuatro spines, así que para ir de un rack
al otro hay 4 caminos del mismo costo. Cada leaf tiene una ruta con
4 siguientes saltos y el kernel de Linux elige uno con hash-threshold.

Uso:  sudo python3 leaf_spine.py
"""

from mininet.cli import CLI
from mininet.log import setLogLevel
from mininet.net import Mininet
from mininet.node import Node, OVSBridge

SPINES = [1, 2, 3, 4]
SEMILLA = 28


class Router(Node):
    """Un nodo de Mininet que reenvía paquetes IP, como un router."""

    def config(self, **params):
        super().config(**params)
        self.cmd("sysctl -w net.ipv4.ip_forward=1")


def crear_red():
    net = Mininet(switch=OVSBridge, controller=None)

    # Leaves y spines
    L1 = net.addHost("L1", cls=Router, ip=None)
    L4 = net.addHost("L4", cls=Router, ip=None)
    for s in SPINES:
        S = net.addHost(f"S{s}", cls=Router, ip=None)
        # Enlace L1 <-> Ss en la red 10.1.s.0/24 (L1 = .1, spine = .2)
        net.addLink(
            L1,
            S,
            intfName1=f"L1-S{s}",
            intfName2=f"S{s}-L1",
            params1={"ip": f"10.1.{s}.1/24"},
            params2={"ip": f"10.1.{s}.2/24"},
        )
        # Enlace L4 <-> Ss en la red 10.4.s.0/24 (L4 = .1, spine = .2)
        net.addLink(
            L4,
            S,
            intfName1=f"L4-S{s}",
            intfName2=f"S{s}-L4",
            params1={"ip": f"10.4.{s}.1/24"},
            params2={"ip": f"10.4.{s}.2/24"},
        )

    # Rack de L1 (10.0.1.0/24) y rack de L4 (10.0.4.0/24), con las IP del documento
    sw1 = net.addSwitch("sw1")
    sw4 = net.addSwitch("sw4")
    net.addLink(L1, sw1, intfName1="L1-rack", params1={"ip": "10.0.1.1/24"})
    net.addLink(L4, sw4, intfName1="L4-rack", params1={"ip": "10.0.4.1/24"})

    for nombre, ip in [
        ("srcA", "10.0.1.5"),
        ("srcB", "10.0.1.7"),
        ("srcC", "10.0.1.8"),
    ]:
        h = net.addHost(nombre, ip=f"{ip}/24", defaultRoute="via 10.0.1.1")
        net.addLink(h, sw1)
    for nombre, ip in [
        ("dstA", "10.0.4.9"),
        ("dstB", "10.0.4.2"),
        ("dstC", "10.0.4.3"),
    ]:
        h = net.addHost(nombre, ip=f"{ip}/24", defaultRoute="via 10.0.4.1")
        net.addLink(h, sw4)

    return net


def configurar_rutas(net):
    L1, L4 = net["L1"], net["L4"]

    # ECMP en los leaves: una sola ruta con un siguiente salto por spine
    L1.cmd(
        "ip route add 10.0.4.0/24 "
        + " ".join(f"nexthop via 10.1.{s}.2" for s in SPINES)
    )
    L4.cmd(
        "ip route add 10.0.1.0/24 "
        + " ".join(f"nexthop via 10.4.{s}.2" for s in SPINES)
    )

    for leaf in (L1, L4):
        # Hash con los 5 campos del flujo: IP de origen y destino, protocolo,
        # puerto de origen y destino (0x0037). Se usa la política 3 (campos a elegir)
        # porque la 1 reutiliza un hash aleatorio de TCP cuando todo corre en una sola máquina.
        # https://docs.kernel.org/networking/ip-sysctl.html (buscar fib_multipath_hash_fields)
        leaf.cmd("sysctl -w net.ipv4.fib_multipath_hash_policy=3")
        leaf.cmd("sysctl -w net.ipv4.fib_multipath_hash_fields=0x0037")
        leaf.cmd(f"sysctl -w net.ipv4.fib_multipath_hash_seed={SEMILLA}")

    # Cada spine solo tiene un camino hacia cada rack
    for s in SPINES:
        S = net[f"S{s}"]
        S.cmd(f"ip route add 10.0.1.0/24 via 10.1.{s}.1")
        S.cmd(f"ip route add 10.0.4.0/24 via 10.4.{s}.1")


if __name__ == "__main__":
    setLogLevel("info")
    net = crear_red()
    net.start()
    configurar_rutas(net)
    CLI(net)
    net.stop()
