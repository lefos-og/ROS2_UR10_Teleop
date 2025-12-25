#!/usr/bin/env bash
set -e

echo "[servo_sync] Starting..."

# Περιμένουμε να υπάρχει το /servo_node
while ! ros2 node list 2>/dev/null | grep -q "/servo_node"; do
  echo "[servo_sync] Waiting for /servo_node..."
  sleep 1
done

# Περιμένουμε να είναι έτοιμο το /move_group και να έχει robot_description
while ! ros2 param get --hide-type /move_group robot_description >/tmp/urdf.txt 2>/dev/null; do
  echo "[servo_sync] Waiting for /move_group robot_description..."
  sleep 1
done

URDF=$(cat /tmp/urdf.txt)
ros2 param set /servo_node robot_description "$URDF"

# robot_description_semantic
while ! ros2 param get --hide-type /move_group robot_description_semantic >/tmp/srdf.txt 2>/dev/null; do
  echo "[servo_sync] Waiting for /move_group robot_description_semantic..."
  sleep 1
done

SRDF=$(cat /tmp/srdf.txt)
ros2 param set /servo_node robot_description_semantic "$SRDF"

echo "[servo_sync] Synced robot_description & robot_description_semantic to /servo_node"
