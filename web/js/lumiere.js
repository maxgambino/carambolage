// Lumière en direct : la rue qui se reflète dans la peinture, les reflets sur la chaussée humide, l'ombre au contact des objets, les rayons du soleil, le ciel
import * as THREE from 'three';
import { Pass, FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { U, FOG, FOG_GLSL } from './lib.js';

/** la coupole du ciel : nuages en volume rendus par Blender (demi-sphère haute, racine carrée sur 8 bits), disque du soleil et brume à l'horizon */
export function coupole(tex) {
  const m = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: true, uniforms: { tCiel: { value: tex }, uSunDir: U.uSunDir, uTime: U.uTime },
    vertexShader: 'varying vec3 vD; void main() { vD = position; vec4 p = projectionMatrix * vec4( mat3( viewMatrix ) * position, 1. ); gl_Position = p.xyww; }',
    fragmentShader: `uniform sampler2D tCiel; uniform vec3 uSunDir; varying vec3 vD; void main() { vec3 d = normalize( vD ); float u = atan( d.z, d.x ) * .15915494 + .5, v = asin( clamp( d.y, 0., 1. ) ) * .63661977; vec2 uv = vec2( u, clamp( v, .002, .998 ) );
      vec3 c = textureGrad( tCiel, uv, vec2( .0002, 0. ), vec2( 0., .0004 ) ).rgb; c = c * c * 3.; float s = max( dot( d, uSunDir ), 0. );
      c += vec3( 1., .8, .55 ) * ( pow( s, 900. ) * 1.6 + pow( s, 60. ) * .22 ) + vec3( 30., 24., 17. ) * smoothstep( .99988, .99995, s );
      vec3 h = mix( vec3( ${FOG.color.toArray().map(v => v.toFixed(3))} ) * 1.22, vec3( ${FOG.sun.toArray().map(v => v.toFixed(3))} ), pow( s, 5. ) * .85 ); c = mix( c, h, smoothstep( .13, -.015, d.y ) * .93 ); gl_FragColor = vec4( c, 1. ); }` });
  const o = new THREE.Mesh(new THREE.IcosahedronGeometry(1, 4), m); o.frustumCulled = false; o.renderOrder = 50; o.layers.enable(1); return o;
}

/** la rue autour du joueur, filmée sur les six faces d'un cube, une face par image : elle défile sur les carrosseries */
export class Reflets {
  constructor(renderer, scene, n = 160) { this.soleil = { shadow: {} };
    this.r = renderer; this.scene = scene; this.f = 0; this.pas = 1; this.k = 0; this.rt = new THREE.WebGLCubeRenderTarget(n, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); this.c = new THREE.CubeCamera(.4, 260, this.rt); this.c.coordinateSystem = renderer.coordinateSystem; this.c.updateCoordinateSystem(); this.c.children.forEach(q => q.layers.set(1)); U.tVif.value = this.rt.texture;
  }
  /** p : centre des reflets. tout : les six faces d'un coup (changement de plan) */
  image(p, tout = false) {
    if (!this.actif || !this.soleil.shadow.map) { U.uVif.value = 0; return; } if (this.d && this.d.distanceToSquared(p) > 900) tout = true; (this.d ??= new THREE.Vector3()).copy(p); if (!tout && this.k++ % this.pas) return;
    const { r, c } = this, a = r.shadowMap.autoUpdate, t = r.getRenderTarget(); r.shadowMap.autoUpdate = false; c.position.set(p.x, p.y + 1.3, p.z); c.updateMatrixWorld();
    for (let i = 0; i < (tout ? 6 : 1); i++) { r.setRenderTarget(this.rt, this.f); r.clear(); r.render(this.scene, c.children[this.f]); this.f = (this.f + 1) % 6; } r.setRenderTarget(t); r.shadowMap.autoUpdate = a; U.uVif.value = 1;
  }
  get actif() { return this.pas > 0; }
}

const V = 'out vec2 vUv; void main() { vUv = uv; gl_Position = vec4( position.xy, 0., 1. ); }', W3 = 'vec3( .3, .59, .11 )';
/** passe d'image à demi-définition (occlusion au contact, reflets de la chaussée, rayons), puis recomposition guidée par la profondeur.
 *  Les matériaux de sol écrivent 1 - pouvoir réfléchissant dans l'alpha ; tout le reste vaut 1 */
export class Optique extends Pass {
  constructor(cam) {
    super(); this.cam = cam; this.niveau = 2; const h = { type: THREE.HalfFloatType, depthBuffer: false, count: 2 }; this.rt = new THREE.WebGLRenderTarget(4, 4, h); for (const t of this.rt.textures) { t.minFilter = t.magFilter = THREE.LinearFilter; t.generateMipmaps = false; }
    const u = this.u = { tC: { value: null }, tD: { value: null }, P: { value: new THREE.Matrix4() }, iP: { value: new THREE.Matrix4() }, iV: { value: new THREE.Matrix4() }, uPx: { value: new THREE.Vector2() }, uS: { value: new THREE.Vector3() }, uT: { value: 0 } };
    this.a = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: u, defines: { PAS: 16, PRISES: 9 }, depthTest: false, depthWrite: false, blending: THREE.NoBlending, vertexShader: V, fragmentShader: `precision highp float; in vec2 vUv; layout( location = 0 ) out vec4 oR; layout( location = 1 ) out vec4 oA; uniform sampler2D tC, tD; uniform mat4 P, iP, iV; uniform vec2 uPx; uniform vec3 uS; uniform float uT;
      vec2 cale( vec2 u ) { return ( floor( u / uPx ) + .5 ) * uPx; }
      vec3 pos( vec2 u ) { u = cale( u ); vec4 p = iP * vec4( vec3( u, textureLod( tD, u, 0. ).r ) * 2. - 1., 1. ); return p.xyz / p.w; }
      float ign( vec2 p ) { return fract( 52.9829189 * fract( dot( p, vec2( .06711056, .00583715 ) ) ) ); }
      void main() {
        vec2 vUv = ( floor( gl_FragCoord.xy ) * 2. + .5 ) * uPx; float d = textureLod( tD, vUv, 0. ).r, j = ign( gl_FragCoord.xy ); oR = vec4( 0. ); float ray = 0.;
        // rayons : du pixel vers le soleil, on compte le ciel dégagé
        if ( uS.z > .01 ) { vec2 s = ( uS.xy - vUv ) / 14.; vec2 q = vUv + s * j; for ( int i = 0; i < 12; i++ ) { if ( q.x > 0. && q.x < 1. && q.y > 0. && q.y < 1. ) ray += step( .99999, textureLod( tD, q, 0. ).r ) * smoothstep( .75, .0, length( ( q - uS.xy ) * vec2( uPx.y / uPx.x, 1. ) ) ); q += s; } ray *= uS.z / 12.; }
        if ( d > .99999 ) { oA = vec4( 1., ray, 1e4, 1. ); return; }
        vec3 p = pos( vUv ), l = p - pos( vUv - vec2( uPx.x, 0. ) ), r = pos( vUv + vec2( uPx.x, 0. ) ) - p, b = p - pos( vUv - vec2( 0., uPx.y ) ), t = pos( vUv + vec2( 0., uPx.y ) ) - p; vec3 n = normalize( cross( abs( l.z ) < abs( r.z ) ? l : r, abs( b.z ) < abs( t.z ) ? b : t ) ); float z = - p.z;
        // occlusion : ce qui ferme le ciel à moins d'un mètre assombrit
        float ao = 0., R = clamp( .85 * P[1][1] * .5 / z, uPx.y * 3., .16 ), an = j * 6.2832; vec2 as = vec2( uPx.x / uPx.y, 1. );
        for ( int i = 0; i < PRISES; i++ ) { float k = ( float( i ) + .5 ) / float( PRISES ); vec2 o = vec2( cos( an ), sin( an ) ) * R * sqrt( k ) * as; an += 2.39996; vec3 v = pos( vUv + o ) - p; ao += max( 0., dot( v, n ) - .012 - z * .0016 ) / ( dot( v, v ) + .06 ); }
        ao = clamp( 1. - ao * 1.15 / float( PRISES ), 0., 1. ); ao = mix( ao, 1., smoothstep( 45., 110., z ) );
        // reflets : un rayon rebondit sur la chaussée et cherche ce qu'il touche à l'écran
        #if PAS > 0
        float pr = clamp( 1. - textureLod( tC, vUv, 0. ).a, 0., 1. );
        if ( pr > .02 && z < 140. ) { vec3 e = normalize( p ), m = normalize( ( vec4( 0., 1., 0., 0. ) * iV ).xyz ); m = dot( n, m ) > .9 ? normalize( mix( m, n, .5 ) ) : n; m = normalize( m + ( vec3( fract( j * 7.13 ), fract( j * 3.71 ), fract( j * 5.37 ) ) - .5 ) * mix( .07, .012, pr ) ); vec3 q = reflect( e, m ); float F = pr * ( .05 + .95 * pow( 1. - clamp( - dot( e, m ), 0., 1. ), 5. ) ), a = .25 + z * .01, k = a * j, k0 = 0.; vec2 hu = vec2( -1. ); 
          for ( int i = 0; i < PAS; i++ ) { k0 = k; k += a; a *= 1.3; vec3 w = p + q * k; if ( w.z > -.2 ) break; vec4 c = P * vec4( w, 1. ); vec2 h = c.xy / c.w * .5 + .5; if ( h.x < 0. || h.x > 1. || h.y < 0. || h.y > 1. ) break; float dz = pos( h ).z - w.z; if ( dz > .02 && dz < ( k - k0 ) * 1.1 + .5 ) { float A = k0, B = k; for ( int g = 0; g < 4; g++ ) { float mi = ( A + B ) * .5; w = p + q * mi; c = P * vec4( w, 1. ); h = c.xy / c.w * .5 + .5; if ( pos( h ).z - w.z > .02 ) B = mi; else A = mi; } hu = h; break; } }
          if ( hu.x >= 0. ) { vec2 f = smoothstep( vec2( 0. ), vec2( .08, .05 ), hu ) * smoothstep( vec2( 0. ), vec2( .08, .05 ), 1. - hu ); float w = F * f.x * f.y; oR = vec4( min( textureLod( tC, hu, 0. ).rgb, vec3( 6. ) ) * w, w ); } }
        #endif
        oA = vec4( ao, ray, z, 1. ); }` });
    this.b = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: { ...u, tR: { value: this.rt.textures[0] }, tA: { value: this.rt.textures[1] }, uH: { value: new THREE.Vector2() } }, depthTest: false, depthWrite: false, blending: THREE.NoBlending, vertexShader: V, fragmentShader: `precision highp float; in vec2 vUv; out vec4 o; uniform sampler2D tC, tD, tR, tA; uniform mat4 iP; uniform vec2 uH;
      void main() { vec4 c = textureLod( tC, vUv, 0. ); vec4 q = iP * vec4( vec3( vUv, textureLod( tD, vUv, 0. ).r ) * 2. - 1., 1. ); float z = min( - q.z / q.w, 1e4 ), s = 0., ao = 0., ray = 0.; vec4 r = vec4( 0. );
        // seize prises en croisillon : le grain disparaît, les bords restent nets
        for ( int i = 0; i < 4; i++ ) for ( int j = 0; j < 4; j++ ) { vec2 u = vUv + ( vec2( i, j ) - 1.5 ) * uH; vec3 a = textureLod( tA, u, 0. ).xyz; float w = 1. / ( .02 + abs( a.z - z ) / ( .04 * z + .02 ) ); s += w; ao += a.x * w; r += textureLod( tR, u, 0. ) * w; ray += a.y; }
        ao /= s; r /= s; float L = dot( c.rgb, ${W3} ); ao = mix( ao, 1., smoothstep( 1.4, 4., L ) * .7 ); c.rgb *= mix( vec3( ao ), vec3( 1. ), ( 1. - ao ) * c.rgb / ( 1. + c.rgb ) * .5 ); c.rgb = c.rgb * ( 1. - r.a ) + r.rgb; c.rgb += vec3( 1.25, .86, .5 ) * ray / 16.; o = vec4( c.rgb, 1. ); }` });
    this.q = new FullScreenQuad(this.a); this.needsSwap = true; this.s = new THREE.Vector4();
  }
  setSize(w, h) { this.rt.setSize(Math.max(2, w >> 1), Math.max(2, h >> 1)); this.u.uPx.value.set(1 / w, 1 / h); this.b.uniforms.uH.value.set(2 / w, 2 / h); }
  /** 2 : tout ; 1 : sans reflets de chaussée ni la moitié des prises ; 0 : passe éteinte */
  regle(n) { this.niveau = n; this.enabled = n > 0; this.a.defines.PAS = n > 1 ? 16 : 0; this.a.defines.PRISES = n > 1 ? 9 : 6; this.a.needsUpdate = true; }
  render(r, write, read) {
    const c = this.cam, u = this.u; u.tC.value = read.texture; u.tD.value = read.depthTexture; u.P.value.copy(c.projectionMatrix); u.iP.value.copy(c.projectionMatrixInverse); u.iV.value.copy(c.matrixWorld);
    const s = this.s.set(U.uSunDir.value.x, U.uSunDir.value.y, U.uSunDir.value.z, 0).applyMatrix4(c.matrixWorldInverse); if (s.z < 0) { const x = -s.x / s.z * c.projectionMatrix.elements[0] * .5 + .5, y = -s.y / s.z * c.projectionMatrix.elements[5] * .5 + .5, k = Math.max(0, 1 - Math.max(Math.abs(x - .5), Math.abs(y - .5)) / 1.3); u.uS.value.set(x, y, k * .85); } else u.uS.value.z = 0;
    this.q.material = this.a; r.setRenderTarget(this.rt); this.q.render(r); this.q.material = this.b; r.setRenderTarget(this.renderToScreen ? null : write); this.q.render(r);
  }
}
