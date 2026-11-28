# Guía de la demo de ECMP en Mininet

Esta guía reproduce el ejemplo de la presentación: L1 llega a L4 por cuatro _spines_ y, cuando se cae S3, solo cambia de camino el flujo B.

```
            S1     S2     S3     S4          <- spines (routers)
              \     \     /     /
               L1 ----------- L4             <- leaves (routers)
               |               |
              sw1             sw4            <- switches OVS del rack
           /   |   \       /   |   \
        srcA srcB srcC   dstA dstB dstC      <- servidores
```

| Flujo | Origen                | Destino             | Camino con 4 spines | Si se cae S3   |
| ----- | --------------------- | ------------------- | ------------------- | -------------- |
| A     | srcA `10.0.1.5:40001` | dstA `10.0.4.9:80`  | S1                  | S1 (no cambia) |
| B     | srcB `10.0.1.7:51200` | dstB `10.0.4.2:443` | S3                  | S2 (cambia)    |
| C     | srcC `10.0.1.8:33000` | dstC `10.0.4.3:22`  | S4                  | S4 (no cambia) |

## Crear la red

En una terminal de la VM, crear la red y abrir la consola `mininet>`, donde se escriben los comandos de los pasos 2 a 6 y 8 a 11.

```
sudo python3 leaf_spine.py
```

## Comprobar la conexión

Hacer ping entre los racks (Mininet cambia cada nombre de nodo por su IP).

```
srcA ping -c2 dstA
srcB ping -c2 dstB
srcC ping -c2 dstC
```

## Ver la ruta ECMP

Ver los cuatro siguientes saltos, uno por spine, que tiene L1 para llegar al rack de L4.

```bash
L1 ip route show 10.0.4.0/24
```

## Predecir el camino de cada flujo

Preguntarle a L1 qué spine elegiría para cada flujo sin enviar tráfico.

```bash
L1 ip route get 10.0.4.9 from 10.0.1.5 iif L1-rack ipproto tcp sport 40001 dport 80 # -> L1-S1
L1 ip route get 10.0.4.2 from 10.0.1.7 iif L1-rack ipproto tcp sport 51200 dport 443 # -> L1-S3
L1 ip route get 10.0.4.3 from 10.0.1.8 iif L1-rack ipproto tcp sport 33000 dport 22 # -> L1-S4
```

## Arrancar los servidores

Arrancar en segundo plano un servidor iperf3 en cada destino, con los puertos de la tabla.

```bash
dstA iperf3 -s -p 80 -D
dstB iperf3 -s -p 443 -D
dstC iperf3 -s -p 22 -D
```

## Capturar en cada spine

Borrar las capturas de la ronda anterior, porque Debian no deja que tcpdump las sobrescriba.

```bash
sh rm -f /tmp/S1.pcap /tmp/S2.pcap /tmp/S3.pcap /tmp/S4.pcap
```

Capturar en cada spine los datos que salen del rack de L1.

```bash
S1 tcpdump -i S1-L1 -n -w /tmp/S1.pcap src net 10.0.1.0/24 &
S2 tcpdump -i S2-L1 -n -w /tmp/S2.pcap src net 10.0.1.0/24 &
S3 tcpdump -i S3-L1 -n -w /tmp/S3.pcap src net 10.0.1.0/24 &
S4 tcpdump -i S4-L1 -n -w /tmp/S4.pcap src net 10.0.1.0/24 &
```

## Ver los spines en vivo

En la Mac, abrir una terminal por spine y ejecutar `inspect_spine.sh` con su número.

```bash
./inspect_spine.sh 1
./inspect_spine.sh 2
./inspect_spine.sh 3
./inspect_spine.sh 4
```

## Enviar los flujos

Enviar los tres flujos a la vez, a 10 Mbit/s durante 10 segundos.

```bash
srcA iperf3 -c dstA -p 80 --cport 40001 -b 10M -t 10 > /dev/null &
srcB iperf3 -c dstB -p 443 --cport 51200 -b 10M -t 10 > /dev/null &
srcC iperf3 -c dstC -p 22 --cport 33000 -b 10M -t 10
```

## Tumbar S3 y repetir

Bajar los dos enlaces de S3 para que ninguno de los leaves lo use.

```bash
link L1 S3 down
link L4 S3 down
```

Comprobar que el camino por S3 aparece como `dead linkdown`.

```bash
L1 ip route show 10.0.4.0/24
```

Esperar un minuto, para que Linux libere los puertos de la ronda anterior, y repetir el envío de los flujos.


## Salir

Detener los servidores iperf3, que siguen corriendo después de salir, y cerrar Mininet.

```
sh pkill -f "iperf3 -s"
exit
```

Si el script se cerró mal, limpiar en la VM antes de volver a ejecutarlo.

```
sudo mn -c
```
