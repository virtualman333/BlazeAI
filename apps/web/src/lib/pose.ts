/**
 * 机位（pose）换算：世界模型约定的位姿是「位置 + 四元数 + 垂直 FOV」，
 * 与 Three.js 相机一致（右手系，相机看向 -Z），可直接互转。
 */

import * as THREE from 'three'
import type { WorldPose } from '@/types/world'

export type Vec3 = [number, number, number]
export type Quat = [number, number, number, number]

export function poseKey(p: WorldPose): string {
  return `${p.position.map((v) => v.toFixed(2)).join(',')}|${p.quaternion.map((v) => v.toFixed(3)).join(',')}|${p.fov.toFixed(1)}`
}

/** 「机位 → 注视点」转四元数：先算 yaw/pitch，再按 yaw*pitch 合成。 */
export function poseLookAt(position: Vec3, target: Vec3, fov = 58): WorldPose {
  const dx = target[0] - position[0]
  const dy = target[1] - position[1]
  const dz = target[2] - position[2]
  const len = Math.hypot(dx, dy, dz) || 1
  const nx = dx / len
  const ny = dy / len
  const nz = dz / len
  const pitch = Math.asin(Math.max(-1, Math.min(1, ny)))
  const yaw = Math.atan2(-nx, -nz)
  return {
    position,
    quaternion: quatFromYawPitch(yaw, pitch),
    fov,
  }
}

export function quatFromYawPitch(yaw: number, pitch: number): Quat {
  const cy = Math.cos(yaw / 2)
  const sy = Math.sin(yaw / 2)
  const cp = Math.cos(pitch / 2)
  const sp = Math.sin(pitch / 2)
  // q = qYaw * qPitch
  return [cy * sp, sy * cp, -sy * sp, cy * cp]
}

export function yawPitchFromQuat(q: Quat): { yaw: number; pitch: number } {
  const [x, y, z, w] = q
  const forward = new THREE.Vector3(0, 0, -1).applyQuaternion(new THREE.Quaternion(x, y, z, w))
  const yaw = Math.atan2(-forward.x, -forward.z)
  const pitch = Math.asin(Math.max(-1, Math.min(1, forward.y)))
  return { yaw, pitch }
}

export function applyPoseToCamera(camera: THREE.PerspectiveCamera, pose: WorldPose): void {
  camera.position.set(...pose.position)
  camera.quaternion.set(...pose.quaternion)
  camera.fov = pose.fov
  camera.updateProjectionMatrix()
  camera.updateMatrixWorld(true)
}

export function poseFromCamera(camera: THREE.PerspectiveCamera): WorldPose {
  return {
    position: [round(camera.position.x, 4), round(camera.position.y, 4), round(camera.position.z, 4)],
    quaternion: [
      round(camera.quaternion.x, 5),
      round(camera.quaternion.y, 5),
      round(camera.quaternion.z, 5),
      round(camera.quaternion.w, 5),
    ],
    fov: round(camera.fov, 1),
  }
}

export function round(v: number, digits: number): number {
  const p = 10 ** digits
  return Math.round(v * p) / p
}

/** 视锥 8 个角点（世界坐标），用于画线框和判断覆盖范围。 */
export function frustumCorners(pose: WorldPose, aspect: number, near = 0.08, far = 12): Vec3[] {
  const camera = new THREE.PerspectiveCamera(pose.fov, aspect, near, far)
  applyPoseToCamera(camera, pose)
  const out: Vec3[] = []
  for (const d of [near, far]) {
    const h = Math.tan((pose.fov * Math.PI) / 360) * d
    const w = h * aspect
    for (const [sx, sy] of [
      [-1, -1],
      [1, -1],
      [1, 1],
      [-1, 1],
    ]) {
      const v = new THREE.Vector3(sx * w, sy * h, -d).applyMatrix4(camera.matrixWorld)
      out.push([v.x, v.y, v.z])
    }
  }
  return out
}

/** 视锥 12 条棱，供 LineSegments 使用。 */
export function frustumEdges(points: Vec3[]): number[] {
  const idx = [
    [0, 1],
    [1, 2],
    [2, 3],
    [3, 0],
    [4, 5],
    [5, 6],
    [6, 7],
    [7, 4],
    [0, 4],
    [1, 5],
    [2, 6],
    [3, 7],
  ]
  const out: number[] = []
  for (const [a, b] of idx) {
    out.push(...points[a], ...points[b])
  }
  return out
}

/** 点是否在某机位视锥内：先转相机坐标，再比较视场角。按 10 万点级别做的快速版。 */
export function countInFrustum(
  positions: Float32Array,
  pose: WorldPose,
  aspect: number,
  stride = 1,
): number {
  const camera = new THREE.PerspectiveCamera(pose.fov, aspect, 0.05, 200)
  applyPoseToCamera(camera, pose)
  const inv = camera.matrixWorldInverse.copy(camera.matrixWorld).invert()
  const tanY = Math.tan((pose.fov * Math.PI) / 360)
  const tanX = tanY * aspect
  const v = new THREE.Vector3()
  let hit = 0
  for (let i = 0; i < positions.length; i += 3 * stride) {
    v.set(positions[i], positions[i + 1], positions[i + 2]).applyMatrix4(inv)
    if (v.z > -0.05) continue
    const depth = -v.z
    if (Math.abs(v.x) <= tanX * depth && Math.abs(v.y) <= tanY * depth) hit += 1
  }
  return hit
}

/** 从包围盒推一个「能框住整个场景」的机位。 */
export function framingPose(
  center: Vec3,
  radius: number,
  fov = 58,
  direction: Vec3 = [0.72, 0.5, 0.86],
): WorldPose {
  const dist = radius / Math.tan((fov * Math.PI) / 360) / 1.35
  const len = Math.hypot(...direction) || 1
  const position: Vec3 = [
    center[0] + (direction[0] / len) * dist,
    center[1] + (direction[1] / len) * dist,
    center[2] + (direction[2] / len) * dist,
  ]
  return poseLookAt(position, center, fov)
}

/** 环绕机位：绕中心一圈，稍微抬高，全部看向中心。 */
export function orbitPoses(center: Vec3, radius: number, count: number, fov = 58): WorldPose[] {
  const dist = radius * 1.6
  const out: WorldPose[] = []
  for (let i = 0; i < count; i += 1) {
    const ang = (2 * Math.PI * i) / count
    out.push(
      poseLookAt(
        [center[0] + Math.sin(ang) * dist, center[1] + radius * 0.35, center[2] + Math.cos(ang) * dist],
        center,
        fov,
      ),
    )
  }
  return out
}
