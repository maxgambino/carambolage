// Lumière en direct : la rue qui se reflète dans la peinture, les reflets sur la chaussée humide, l'ombre au contact des objets, les rayons du soleil, le ciel
import * as THREE from 'three';
import { Pass, FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { U, FOG, FOG_GLSL } from './lib.js';

const v3 = c => `vec3( ${c.toArray().map(v => v.toFixed(3))} )`;
/** couleur du ciel dans une direction, brume comprise ; sert à la coupole et au reflet de la mer */
export const CIEL_GLSL = `uniform sampler2D tCiel; vec3 cielVers( vec3 d, vec3 sd ) { float s = max( dot( d, sd ), 0. ); vec2 uv = vec2( atan( d.z, d.x ) * .15915494 + .5, clamp( asin( clamp( d.y, 0., 1. ) ) * .63661977, .002, .998 ) ); vec3 c = textureLod( tCiel, uv, 0. ).rgb; c = c * c * 3. + vec3( 1., .8, .55 ) * ( pow( s, 900. ) * 1.6 + pow( s, 60. ) * .22 ); return mix( c, mix( ${v3(FOG.color)} * 1.22, ${v3(FOG.sun)}, pow( s, 5. ) * .85 ), smoothstep( .13, -.015, d.y ) * .93 ); }`;
/** la coupole du ciel : nuages en volume rendus par Blender (demi-sphère haute, racine carrée sur 8 bits), disque du soleil et brume à l'horizon */
export function coupole(tex) {
  const m = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: true, uniforms: { tCiel: { value: tex }, uSunDir: U.uSunDir, uTime: U.uTime },
    vertexShader: 'varying vec3 vD; void main() { vD = position; vec4 p = projectionMatrix * vec4( mat3( viewMatrix ) * position, 1. ); gl_Position = p.xyww; }',
    fragmentShader: `uniform vec3 uSunDir; varying vec3 vD; ${CIEL_GLSL} void main() { vec3 d = normalize( vD ), c = cielVers( d, uSunDir ) + vec3( 30., 24., 17. ) * smoothstep( .99988, .99995, dot( d, uSunDir ) ) * step( 0., d.y ); gl_FragColor = vec4( c, 1. ); }` });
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
const LAMPES = 14;
export class Optique extends Pass {
  constructor(cam) {
    super(); this.cam = cam; this.niveau = 2; const h = { type: THREE.HalfFloatType, depthBuffer: false, count: 3 }; this.rt = new THREE.WebGLRenderTarget(4, 4, h); this.rt2 = new THREE.WebGLRenderTarget(4, 4, h); for (const t of [...this.rt.textures, ...this.rt2.textures]) { t.minFilter = t.magFilter = THREE.LinearFilter; t.generateMipmaps = false; }
    const u = this.u = { tC: { value: null }, tD: { value: null }, uZ: { value: new THREE.Vector4() }, iV: { value: new THREE.Matrix4() }, uPx: { value: new THREE.Vector2() }, uS: { value: new THREE.Vector3() }, uSv: { value: new THREE.Vector3() }, uN: { value: 0 }, uL: { value: Array.from({ length: LAMPES }, () => new THREE.Vector4()) }, uD: { value: Array.from({ length: LAMPES }, () => new THREE.Vector4()) }, uC: { value: Array.from({ length: LAMPES }, () => new THREE.Vector3()) } };
    this.a = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: u, defines: { PAS: 16, PRISES: 12, LAMPES }, depthTest: false, depthWrite: false, blending: THREE.NoBlending, vertexShader: V, fragmentShader: `precision highp float; in vec2 vUv; layout( location = 0 ) out vec4 oR; layout( location = 1 ) out vec4 oA; layout( location = 2 ) out vec4 oL; uniform sampler2D tC, tD; uniform mat4 iV; uniform vec4 uZ; uniform vec2 uPx; uniform vec3 uS, uSv; uniform int uN; uniform vec4 uL[LAMPES], uD[LAMPES]; uniform vec3 uC[LAMPES];
      vec2 cale( vec2 u ) { return ( floor( u / uPx ) + .5 ) * uPx; }
      // profondeur vers position sans matrice : la projection est symétrique
      vec3 pos( vec2 u ) { u = cale( u ); float z = uZ.x / ( textureLod( tD, u, 0. ).r * 2. - 1. + uZ.y ); return vec3( ( u * 2. - 1. ) * uZ.zw * z, - z ); }
      float ign( vec2 p ) { return fract( 52.9829189 * fract( dot( p, vec2( .06711056, .00583715 ) ) ) ); }
      void main() {
        vec2 vUv = ( floor( gl_FragCoord.xy ) * 2. + .5 ) * uPx; float d = textureLod( tD, vUv, 0. ).r, j = ign( gl_FragCoord.xy ); oR = vec4( 0. ); oL = vec4( 0., 0., 0., 1. ); float ray = 0.;
        // rayons : du pixel vers le soleil, on compte le ciel dégagé
        if ( uS.z > .01 ) { vec2 s = ( uS.xy - vUv ) / 14.; vec2 q = vUv + s * j; for ( int i = 0; i < 12; i++ ) { if ( q.x > 0. && q.x < 1. && q.y > 0. && q.y < 1. ) ray += step( .99999, textureLod( tD, q, 0. ).r ) * smoothstep( .75, .0, length( ( q - uS.xy ) * vec2( uPx.y / uPx.x, 1. ) ) ); q += s; } ray *= uS.z / 12.; }
        if ( d > .99999 ) { oA = vec4( 1., ray, 1e4, 1. ); return; }
        vec3 p = pos( vUv ), l = p - pos( vUv - vec2( uPx.x, 0. ) ), r = pos( vUv + vec2( uPx.x, 0. ) ) - p, b = p - pos( vUv - vec2( 0., uPx.y ) ), t = pos( vUv + vec2( 0., uPx.y ) ) - p; vec3 n = normalize( cross( abs( l.z ) < abs( r.z ) ? l : r, abs( b.z ) < abs( t.z ) ? b : t ) ); float z = - p.z;
        // occlusion et lumière rebondie : ce qui ferme le ciel assombrit ; ce qui brille ou prend le soleil déteint sur ses voisins
        float ml = 0., ao = 0., R = clamp( 2.4 / uZ.w * .5 / z, uPx.y * 4., .3 ), an = j * 6.2832; vec2 as = vec2( uPx.x / uPx.y, 1. );
        for ( int i = 0; i < PRISES; i++ ) { float k = ( float( i ) + .5 ) / float( PRISES ); vec2 o = vUv + vec2( cos( an ), sin( an ) ) * R * k * as; an += 2.39996; vec3 v = pos( o ) - p; float d2 = dot( v, v ), dn = max( 0., dot( v, n ) - .012 - z * .0016 ); ao += dn / ( d2 + .05 ) * ( .7 + .9 * k ); vec3 co = min( textureLod( tC, cale( o ), 0. ).rgb, vec3( 1.7 ) ); ml += dot( co, vec3( .3, .59, .11 ) ); oL.rgb += co * dn / sqrt( d2 + .01 ) / ( .5 + d2 ) * k; }
        oL.rgb *= 1.25 / float( PRISES ); ao = clamp( 1. - ao * 1.3 / float( PRISES ), 0., 1. );
        // ombre fine : un court trajet vers le soleil trouve ce que la carte d'ombre est trop grossière pour voir
        float om = 1.; if ( dot( n, uSv ) > .05 && z < 70. ) { float lg = .35 + z * .035; for ( int i = 0; i < 7; i++ ) { vec3 w = p + n * ( .01 + z * .0015 ) + uSv * lg * ( float( i ) + .3 + j * .7 ) / 7.; if ( w.z > -.2 ) break; float dz = pos( w.xy / ( uZ.zw * - w.z ) * .5 + .5 ).z - w.z; if ( dz > .012 + z * .002 && dz < .3 + z * .012 ) { om = float( i ) / 12.; break; } } om = mix( om, 1., smoothstep( 35., 70., z ) ); }
        // phares et lampadaires : nets à l'ombre et sous le tunnel, presque invisibles en plein soleil
        // la clarté se mesure sur le voisinage : un pneu noir au soleil n'est pas un pneu dans le noir
        float jo = 1. / ( 1. + 9. * max( ml / float( PRISES ), dot( textureLod( tC, vUv, 0. ).rgb, vec3( .3, .59, .11 ) ) ) ); jo *= jo;
        for ( int i = 0; i < LAMPES; i++ ) { if ( i >= uN ) break; vec3 v = uL[i].xyz - p; float q = length( v ); if ( q > uL[i].w ) continue; v /= q; float co = dot( - v, uD[i].xyz ), f = 1. - q / uL[i].w; oL.rgb += uC[i] * jo * smoothstep( uD[i].w, 1., co ) * max( dot( n, v ) + .12, 0. ) * f * f / ( .8 + q * q * .012 ); } ao = mix( ao, 1., smoothstep( 45., 110., z ) );
        // reflets : un rayon rebondit sur la chaussée et cherche ce qu'il touche à l'écran
        #if PAS > 0
        float pr = clamp( 1. - textureLod( tC, vUv, 0. ).a, 0., 1. );
        if ( pr > .02 && z < 140. ) { vec3 e = normalize( p ), m = normalize( ( vec4( 0., 1., 0., 0. ) * iV ).xyz ); m = dot( n, m ) > .9 ? normalize( mix( m, n, .5 ) ) : n; m = normalize( m + ( vec3( fract( j * 7.13 ), fract( j * 3.71 ), fract( j * 5.37 ) ) - .5 ) * mix( .07, .012, pr ) ); vec3 q = reflect( e, m ); float F = pr * ( .05 + .95 * pow( 1. - clamp( - dot( e, m ), 0., 1. ), 5. ) ), a = .25 + z * .01, k = a * j, k0 = 0.; vec2 hu = vec2( -1. ); 
          for ( int i = 0; i < PAS; i++ ) { k0 = k; k += a; a *= 1.3; vec3 w = p + q * k; if ( w.z > -.2 ) break; vec2 h = w.xy / ( uZ.zw * - w.z ) * .5 + .5; if ( h.x < 0. || h.x > 1. || h.y < 0. || h.y > 1. ) break; float dz = pos( h ).z - w.z; if ( dz > .02 && dz < ( k - k0 ) * 1.1 + .5 ) { float A = k0, B = k; for ( int g = 0; g < 4; g++ ) { float mi = ( A + B ) * .5; w = p + q * mi; h = w.xy / ( uZ.zw * - w.z ) * .5 + .5; if ( pos( h ).z - w.z > .02 ) B = mi; else A = mi; } hu = h; break; } }
          if ( hu.x >= 0. ) { vec2 f = smoothstep( vec2( 0. ), vec2( .08, .05 ), hu ) * smoothstep( vec2( 0. ), vec2( .08, .05 ), 1. - hu ); float w = F * f.x * f.y; oR = vec4( min( textureLod( tC, hu, 0. ).rgb, vec3( 6. ) ) * w, w ); } }
        #endif
        oA = vec4( ao, ray, z, om ); }` });
    // lissage à demi-définition : seize prises en croisillon, le grain disparaît et les bords restent nets
    const LIT = 'uniform sampler2D tR, tA, tL; uniform vec2 uH;', mr = { tR: { value: this.rt.textures[0] }, tA: { value: this.rt.textures[1] }, tL: { value: this.rt.textures[2] }, uH: { value: new THREE.Vector2() } }, P = { depthTest: false, depthWrite: false, blending: THREE.NoBlending, glslVersion: THREE.GLSL3, vertexShader: V };
    this.l = new THREE.ShaderMaterial({ ...P, uniforms: mr, fragmentShader: `precision highp float; in vec2 vUv; layout( location = 0 ) out vec4 oR; layout( location = 1 ) out vec4 oA; layout( location = 2 ) out vec4 oL; ${LIT}
      void main() { vec4 r = vec4( 0. ); vec3 li = vec3( 0. ); float om = 0.; float z = textureLod( tA, vUv, 0. ).z, s = 0., ao = 0., ray = 0.;
        for ( int i = 0; i < 4; i++ ) for ( int j = 0; j < 4; j++ ) { vec2 u = vUv + ( vec2( i, j ) - 1.5 ) * uH; vec4 a = textureLod( tA, u, 0. ); float w = 1. / ( .02 + abs( a.z - z ) / ( .04 * z + .02 ) ); s += w; ao += a.x * w; om += a.w * w; ray += a.y; if ( w > 1. ) { r += textureLod( tR, u, 0. ) * w; li += textureLod( tL, u, 0. ).rgb * w; } }
        oR = r / s; oL = vec4( li / s, 1. ); oA = vec4( ao / s, ray / 16., z, om / s ); }` });
    // recomposition en pleine définition : quatre prises guidées par la profondeur
    this.b = new THREE.ShaderMaterial({ ...P, uniforms: { tC: u.tC, tD: u.tD, uZ: u.uZ, uH: mr.uH, tR: { value: this.rt2.textures[0] }, tA: { value: this.rt2.textures[1] }, tL: { value: this.rt2.textures[2] }, uS: u.uS }, fragmentShader: `precision highp float; in vec2 vUv; out vec4 o; uniform sampler2D tC, tD; uniform vec4 uZ; uniform vec3 uS; ${LIT}
      void main() { vec3 c = textureLod( tC, vUv, 0. ).rgb; c = vec3( c.r > 0. ? min( c.r, 900. ) : 0., c.g > 0. ? min( c.g, 900. ) : 0., c.b > 0. ? min( c.b, 900. ) : 0. ); float z = min( uZ.x / ( textureLod( tD, vUv, 0. ).r * 2. - 1. + uZ.y ), 1e4 ), s = 0., ao = 0., ray = 0., om = 0.; vec4 r = vec4( 0. ); vec3 li = vec3( 0. );
        for ( int i = 0; i < 2; i++ ) for ( int j = 0; j < 2; j++ ) { vec2 u = vUv + ( vec2( i, j ) - .5 ) * uH; vec4 a = textureLod( tA, u, 0. ); float w = 1. / ( .02 + abs( a.z - z ) / ( .04 * z + .02 ) ); s += w; ao += a.x * w; om += a.w * w; r += textureLod( tR, u, 0. ) * w; li += textureLod( tL, u, 0. ).rgb * w; ray += a.y; }
        ao /= s; r /= s; li /= s; om /= s; float lu = dot( c, ${W3} ); vec3 al = clamp( c / ( max( c.r, max( c.g, c.b ) ) + .22 ), 0., 1. ); ao = mix( ao, 1., smoothstep( 1.4, 4., lu ) * .7 ); c *= mix( 1., om, smoothstep( .12, .5, lu ) * smoothstep( 6., 2.5, lu ) * .62 ); c *= mix( vec3( ao ), vec3( 1. ), ( 1. - ao ) * c / ( 1. + c ) * .5 ); c += al * li / ( 1. + lu * lu * 1.5 ); c = c * ( 1. - r.a ) + r.rgb + vec3( 1.25, .86, .5 ) * ray * .25;
        // éblouissement : le soleil visible voile l'image et laisse des reflets d'objectif
        if ( uS.z > .01 ) { float vi = 0.; for ( int i = 0; i < 4; i++ ) vi += step( 9e3, textureLod( tA, uS.xy + ( vec2( i & 1, i >> 1 ) - .5 ) * .012, 0. ).z ); vi *= .25 * step( abs( uS.x - .5 ), .5 ) * step( abs( uS.y - .5 ), .5 ); if ( vi > 0. ) { vec2 k = vec2( uH.y / uH.x, 1. ), q = ( vUv - uS.xy ) * k; float e = length( q ); vec3 g = vec3( 1., .78, .5 ) * ( .34 * exp( - e * 3.2 ) + .1 * exp( - abs( q.y ) * 60. - e * 1.6 ) ); for ( int i = 0; i < 4; i++ ) { float t = .55 + float( i ) * .42, h = length( ( vUv - mix( uS.xy, vec2( .5 ), t * 1.25 ) ) * k ), R = .02 + .022 * float( ( i * 3 ) % 4 ); g += .045 * smoothstep( R, R * .75, h ) * ( .5 + .5 * smoothstep( R * .3, R, h ) ) * ( i % 2 == 0 ? vec3( 1., .6, .25 ) : vec3( .35, .8, 1. ) ); } c += g * vi; } }
        o = vec4( c.r > 0. ? min( c.r, 900. ) : 0., c.g > 0. ? min( c.g, 900. ) : 0., c.b > 0. ? min( c.b, 900. ) : 0., 1. ); }` });
    this.q = new FullScreenQuad(this.a); this.needsSwap = true; this.s = new THREE.Vector4(); this.t = new THREE.Vector3();
  }
  setSize(w, h) { for (const t of [this.rt, this.rt2]) t.setSize(Math.max(2, w >> 1), Math.max(2, h >> 1)); this.u.uPx.value.set(1 / w, 1 / h); this.b.uniforms.uH.value.set(2 / w, 2 / h); }
  /** 2 : tout ; 1 : sans reflets de chaussée ni la moitié des prises ; 0 : passe éteinte */
  regle(n) { this.niveau = n; this.enabled = n > 0; this.a.defines.PAS = n > 1 ? 16 : 0; this.a.defines.PRISES = n > 1 ? 12 : 7; this.a.needsUpdate = true; }
  /** sources triées de la plus utile à la moins utile : { x y z, dx dy dz, cos (ouverture), R (portée), c (couleur), k (force) } */
  sources(L) {
    const u = this.u, m = this.cam.matrixWorldInverse, n = u.uN.value = Math.min(L.length, this.niveau > 1 ? LAMPES : 6); for (let i = 0; i < n; i++) { const s = L[i], q = this.t; q.set(s.x, s.y, s.z).applyMatrix4(m); u.uL.value[i].set(q.x, q.y, q.z, s.R); q.set(s.dx, s.dy, s.dz).transformDirection(m); u.uD.value[i].set(q.x, q.y, q.z, s.cos); u.uC.value[i].set(s.c[0] * s.k, s.c[1] * s.k, s.c[2] * s.k); }
  }
  render(r, write, read) {
    const c = this.cam, u = this.u; u.tC.value = read.texture; u.tD.value = read.depthTexture; { const e = c.projectionMatrix.elements; u.uZ.value.set(e[14], e[10], 1 / e[0], 1 / e[5]); } u.iV.value.copy(c.matrixWorld);
    const s = this.s.set(U.uSunDir.value.x, U.uSunDir.value.y, U.uSunDir.value.z, 0).applyMatrix4(c.matrixWorldInverse); u.uSv.value.set(s.x, s.y, s.z); if (s.z < 0) { const x = -s.x / s.z * c.projectionMatrix.elements[0] * .5 + .5, y = -s.y / s.z * c.projectionMatrix.elements[5] * .5 + .5, k = Math.max(0, 1 - Math.max(Math.abs(x - .5), Math.abs(y - .5)) / 1.3); u.uS.value.set(x, y, k * .85); } else u.uS.value.z = 0;
    this.q.material = this.a; r.setRenderTarget(this.rt); this.q.render(r); this.q.material = this.l; r.setRenderTarget(this.rt2); this.q.render(r); this.q.material = this.b; r.setRenderTarget(this.renderToScreen ? null : write); this.q.render(r);
  }
}
