#!/bin/sh
# TailShark: simulate an exit-node client in a temporary netns and check the exit path end to end.
set -u
ip netns add tsktest && ip link add tskv0 type veth peer name tskv1 && ip link set tskv1 netns tsktest
ip addr add 192.168.99.1/30 dev tskv0 && ip link set tskv0 up
ip -n tsktest addr add 192.168.99.2/30 dev tskv1 && ip -n tsktest link set tskv1 up && ip -n tsktest link set lo up
ip -n tsktest route add default via 192.168.99.1
ip rule add iif tskv0 lookup 100 priority 5001
echo "TCP :"; ip netns exec tsktest curl -s -m15 --resolve ipinfo.io:443:34.117.59.81 https://ipinfo.io/json | grep -E '"(ip|country|city)"'
echo "UDP :"; ip netns exec tsktest python3 -c "
import socket;s=socket.socket(2,2);s.settimeout(5)
s.sendto(bytes.fromhex('abcd01000001000000000000076578616d706c6503636f6d0000010001'),('1.1.1.1',53))
print('  DNS reply', len(s.recv(512)), 'bytes')" || echo "  FAILED"
echo "ICMP:"; ip netns exec tsktest ping -c2 -W3 1.1.1.1 | tail -1
ip rule del priority 5001; ip link del tskv0; ip netns del tsktest
