import { describe, expect, it } from 'vitest'
import {
  framingPose,
  orbitPoses,
  poseKey,
  poseLookAt,
  quatFromYawPitch,
  round,
  yawPitchFromQuat,
} from '../pose'

describe('pose math', () => {
  it('rounds to fixed digits', () => {
    expect(round(1.23456, 2)).toBe(1.23)
    expect(round(-1.235, 2)).toBe(-1.24)
  })

  it('round-trips yaw/pitch through quaternion', () => {
    for (const [yaw, pitch] of [[0, 0], [0.8, 0.3], [-2.1, -0.5]]) {
      const q = quatFromYawPitch(yaw, pitch)
      const back = yawPitchFromQuat(q)
      expect(back.yaw).toBeCloseTo(yaw, 4)
      expect(back.pitch).toBeCloseTo(pitch, 4)
    }
  })

  it('poseLookAt looks at target', () => {
    const pose = poseLookAt([5, 2, 5], [0, 0, 0])
    const { yaw, pitch } = yawPitchFromQuat(pose.quaternion)
    expect(yaw).toBeCloseTo(Math.atan2(-(-5), -(-5)), 3)
    expect(pitch).toBeLessThan(0)
  })

  it('framingPose keeps distance proportional to radius', () => {
    const near = framingPose([0, 0, 0], 1)
    const far = framingPose([0, 0, 0], 10)
    const dNear = Math.hypot(...near.position)
    const dFar = Math.hypot(...far.position)
    expect(dFar / dNear).toBeCloseTo(10, 3)
  })

  it('orbitPoses returns distinct poses around the center', () => {
    const poses = orbitPoses([1, 0, 2], 3, 8)
    expect(poses).toHaveLength(8)
    expect(new Set(poses.map(poseKey)).size).toBe(8)
  })
})
