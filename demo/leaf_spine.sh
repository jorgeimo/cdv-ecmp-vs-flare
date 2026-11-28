#!/usr/bin/env bash
#
# La misma red leaf-spine de leaf_spine.py, pero sin Mininet:
# solo con los comandos que Mininet ejecuta por debajo (ip y ovs-vsctl).
#
#             S1     S2     S3     S4          <- spines (routers)
#               \     \     /     /
#                L1 ----------- L4             <- leaves (routers)
#                |               |
#               sw1             sw4            <- switches OVS del rack
#            /   |   \       /   |   \
#         srcA srcB srcC   dstA dstB dstC      <- servidores
#
# Cada nodo es un "network namespace": una copia aislada de la red de Linux,
# con sus propias interfaces y su propia tabla de rutas.
# Cada cable es un par veth: dos interfaces unidas, lo que entra por una sale por la otra.
#
# Uso:  sudo ./leaf_spine.sh          crea la red
#       sudo ./leaf_spine.sh borrar   la borra
#
# Para ejecutar un comando dentro de un nodo:
#       sudo ip netns exec srcA ping 10.0.4.9

SPINES="1 2 3 4"
SEMILLA=28  # semilla fija del hash: da los mismos caminos que la tabla del documento
NODOS="L1 L4 S1 S2 S3 S4 srcA srcB srcC dstA dstB dstC"


# ---------------------------------------------------------------- borrar
if [ "$1" = borrar ]
then
    for n in $NODOS
    do
        ip netns del $n 2>/dev/null
    done
    ovs-vsctl --if-exists del-br sw1
    ovs-vsctl --if-exists del-br sw4
    exit 0
fi

set -e  # detenerse si algún comando falla


# ---------------------------------------------------------------- nodos
for n in $NODOS
do
    ip netns add $n
    ip -n $n link set lo up
done

# Los leaves y los spines reenvían paquetes, como un router
for r in L1 L4 S1 S2 S3 S4
do
    ip netns exec $r sysctl -qw net.ipv4.ip_forward=1
done


# ---------------------------------------------------------------- enlaces
# Crea un cable entre dos nodos y le pone una IP a cada punta.
# enlace <nodo1> <interfaz1> <ip1> <nodo2> <interfaz2> <ip2>
enlace() {
    ip link add $2 netns $1 type veth peer name $5 netns $4
    ip -n $1 addr add $3 dev $2
    ip -n $4 addr add $6 dev $5
    ip -n $1 link set $2 up
    ip -n $4 link set $5 up
}

# Cada leaf se conecta con los cuatro spines
for s in $SPINES
do
    enlace L1 L1-S$s 10.1.$s.1/24   S$s S$s-L1 10.1.$s.2/24
    enlace L4 L4-S$s 10.4.$s.1/24   S$s S$s-L4 10.4.$s.2/24
done


# ---------------------------------------------------------------- racks
# Un switch OVS por rack. Sin controlador, OVS funciona como un switch normal que aprende MAC.
ovs-vsctl add-br sw1
ovs-vsctl add-br sw4

# Conecta un nodo a un switch: una punta del cable en el nodo, la otra en el switch.
# al_switch <switch> <nodo> <interfaz> <ip>
al_switch() {
    ip link add $3 netns $2 type veth peer name $1-$2
    ip -n $2 addr add $4 dev $3
    ip -n $2 link set $3 up
    ip link set $1-$2 up
    ovs-vsctl add-port $1 $1-$2
}

al_switch sw1 L1 L1-rack 10.0.1.1/24
al_switch sw4 L4 L4-rack 10.0.4.1/24

al_switch sw1 srcA eth0 10.0.1.5/24
al_switch sw1 srcB eth0 10.0.1.7/24
al_switch sw1 srcC eth0 10.0.1.8/24
al_switch sw4 dstA eth0 10.0.4.9/24
al_switch sw4 dstB eth0 10.0.4.2/24
al_switch sw4 dstC eth0 10.0.4.3/24


# ---------------------------------------------------------------- rutas
# Los servidores mandan todo a su leaf
for h in srcA srcB srcC
do
    ip -n $h route add default via 10.0.1.1
done
for h in dstA dstB dstC
do
    ip -n $h route add default via 10.0.4.1
done

# ECMP en los leaves: una sola ruta con un siguiente salto por spine
ip -n L1 route add 10.0.4.0/24 \
    nexthop via 10.1.1.2 \
    nexthop via 10.1.2.2 \
    nexthop via 10.1.3.2 \
    nexthop via 10.1.4.2

ip -n L4 route add 10.0.1.0/24 \
    nexthop via 10.4.1.2 \
    nexthop via 10.4.2.2 \
    nexthop via 10.4.3.2 \
    nexthop via 10.4.4.2

# Hash con los 5 campos del flujo: IP de origen y destino, protocolo,
# puerto de origen y destino (0x0037). Se usa la política 3 (campos a elegir)
# porque la 1 reutiliza un hash aleatorio de TCP cuando todo corre en una sola máquina.
# Qué significa cada bit de 0x0037:
# https://docs.kernel.org/networking/ip-sysctl.html (buscar fib_multipath_hash_fields)
for leaf in L1 L4
do
    ip netns exec $leaf sysctl -qw net.ipv4.fib_multipath_hash_policy=3
    ip netns exec $leaf sysctl -qw net.ipv4.fib_multipath_hash_fields=0x0037
    ip netns exec $leaf sysctl -qw net.ipv4.fib_multipath_hash_seed=$SEMILLA
done

# Cada spine solo tiene un camino hacia cada rack
for s in $SPINES
do
    ip -n S$s route add 10.0.1.0/24 via 10.1.$s.1
    ip -n S$s route add 10.0.4.0/24 via 10.4.$s.1
done

echo "Red creada. Prueba:  sudo ip netns exec srcA ping 10.0.4.9"

# Para simular que se cae S3:
#   sudo ip -n L1 link set L1-S3 down
#   sudo ip -n L4 link set L4-S3 down
