#!/usr/bin/env python3
"""Recorre el mundo rty2_world.sdf para construir el mapa con SLAM.
Waypoints en coordenadas del MUNDO; se convierten a 'map' restando el spawn (-3, 0).
Usa TF map->base_footprint (corregido por slam_toolbox)."""
import math, sys, time, rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from tf2_ros import Buffer, TransformListener

SPAWN = (-3.0, 0.0)
WORLD_WP = [(-3.2, 1.8), (-1.0, 2.4), (0.3, 1.8), (0.3, -0.5), (-0.6, -1.0),
            (-2.6, -0.9), (-3.3, -2.3), (-0.5, -2.5), (0.3, -0.5),
            (1.7, -0.5), (1.8, 1.0), (2.0, 2.5), (3.5, 2.5), (3.5, 0.3),
            (3.5, -1.2), (2.0, -2.3), (1.7, -0.5), (0.3, -0.5), (-3.0, 0.0)]
V, W = 0.18, 0.45

class Explorer(Node):
    def __init__(self):
        super().__init__('rty2_explorer', parameter_overrides=[
            rclpy.parameter.Parameter('use_sim_time', rclpy.Parameter.Type.BOOL, True)])
        self.pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.buf = Buffer(); self.tl = TransformListener(self.buf, self)
    def pose(self):
        t = self.buf.lookup_transform('map', 'base_footprint', rclpy.time.Time())
        q = t.transform.rotation
        return (t.transform.translation.x, t.transform.translation.y,
                math.atan2(2*(q.w*q.z + q.x*q.y), 1 - 2*(q.y*q.y + q.z*q.z)))
    def send(self, v, w):
        m = Twist(); m.linear.x = v; m.angular.z = w; self.pub.publish(m)

def main():
    rclpy.init(); n = Explorer(); t0 = time.time()
    while True:
        rclpy.spin_once(n, timeout_sec=0.1)
        try: n.pose(); break
        except Exception: pass
    for i, (wx, wy) in enumerate(WORLD_WP):
        gx, gy = wx - SPAWN[0], wy - SPAWN[1]
        print(f'[{time.time()-t0:5.0f}s] waypoint {i+1}/{len(WORLD_WP)} mundo=({wx},{wy}) map=({gx:.1f},{gy:.1f})', flush=True)
        start = time.time()
        while rclpy.ok():
            rclpy.spin_once(n, timeout_sec=0.05)
            try: x, y, th = n.pose()
            except Exception: continue
            d = math.hypot(gx - x, gy - y)
            if d < 0.12: break
            if time.time() - start > 90:
                print('  timeout en waypoint, sigo', flush=True); break
            e = math.atan2(math.sin(math.atan2(gy - y, gx - x) - th), math.cos(math.atan2(gy - y, gx - x) - th))
            if abs(e) > 0.35: n.send(0.0, math.copysign(W, e))
            else: n.send(min(V, 0.6 * d), max(-W, min(W, 1.5 * e)))
        n.send(0.0, 0.0)
    # vuelta completa al final para cerrar bien el mapa
    n.send(0.0, 0.0); time.sleep(0.5)
    x, y, th = n.pose()
    print(f'[{time.time()-t0:5.0f}s] fin. pose map=({x:.2f},{y:.2f},{th:.2f})', flush=True)
    n.send(0.0, 0.0); rclpy.shutdown()

if __name__ == '__main__':
    main()
