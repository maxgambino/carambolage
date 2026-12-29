// Sensation de vitesse : poussières et filets d'air fixes dans le décor, que la voiture traverse
import * as THREE from 'three';
import { clamp, rand } from './lib.js';
const N = 200;
export class Filets {
  constructor(scene) {
    const g = this.g = new THREE.BufferGeometry(); this.P = new Float32Array(N * 6); this.A = new Float32Array(N * 2); this.o = [...Array(N)].map(() => ({ x: 0, y: -99, z: 0, a: 0 }));
    g.setAttribute('position', new THREE.BufferAttribute(this.P, 3).setUsage(THREE.DynamicDrawUsage)); g.setAttribute('a', new THREE.BufferAttribute(this.A, 1).setUsage(THREE.DynamicDrawUsage));
    this.m = new THREE.LineSegments(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, vertexShader: 'attribute float a; varying float vA; void main() { vA = a; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1. ); }', fragmentShader: 'varying float vA; void main() { gl_FragColor = vec4( vec3( 1.25, 1.2, 1.1 ), vA ); }' })); this.m.frustumCulled = false; this.m.visible = false; scene.add(this.m);
  }
  /** v : vitesse du joueur, force : 0 à 1 */
  update(cam, v, force, dt) {
    if (!(this.m.visible = force > .02)) return; const s = Math.hypot(v.x, v.z) || 1, fx = v.x / s, fz = v.z / s, l = s * .028, c = cam.position;
    this.o.forEach((o, i) => {
      const dx = o.x - c.x, dz = o.z - c.z, d = dx * fx + dz * fz; if (d < .5 || d > 90 || Math.abs(dx * fz - dz * fx) > 22 || o.y < -50) { const e = o.y < -50 ? rand(2, 80) : rand(45, 85), t = rand(1.6, 13) * (Math.random() < .5 ? -1 : 1); o.x = c.x + fx * e - fz * t; o.z = c.z + fz * e + fx * t; o.y = c.y + rand(-1.35, 3.6); o.a = 0; } o.a = Math.min(1, o.a + dt * 5);
      const j = i * 6, P = this.P; P[j] = o.x; P[j + 1] = P[j + 4] = o.y; P[j + 2] = o.z; P[j + 3] = o.x + fx * l; P[j + 5] = o.z + fz * l; const a = force * o.a * .5 * clamp(1.15 - d / 70, 0, 1); this.A[i * 2] = a; this.A[i * 2 + 1] = 0;
    }); this.g.attributes.position.needsUpdate = this.g.attributes.a.needsUpdate = true;
  }
}
