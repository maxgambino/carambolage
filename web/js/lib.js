// Outils communs : matériaux éclairés, brouillard, fusion des modèles Blender
import * as THREE from 'three';
export const V3 = THREE.Vector3, Q4 = THREE.Quaternion, M4 = THREE.Matrix4;
export const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), lerp = (a, b, t) => a + (b - a) * t, rand = (a = 1, b) => b === undefined ? Math.random() * a : a + Math.random() * (b - a);
export function rng(seed) { let s = seed >>> 0; return () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
export const U = { tSunH: { value: null }, tTole: { value: null }, uSunH: { value: new THREE.Vector4(300, -40, 32, 0) }, uSunDir: { value: new V3(0, 1, 0) }, uTime: { value: 0 }, uNuage: { value: 0 }, tVif: { value: null }, uVif: { value: 0 } };
export const FOG = { color: new THREE.Color(.50, .53, .58), sun: new THREE.Color(1.35, .86, .47), density: .0021 };

// --- le soleil direct est masqué par la carte de hauteur d'ombre calculée dans Blender, partout et à toute distance
const C = THREE.ShaderChunk;
C.common += `
#ifdef STANDARD
varying vec3 vSunW; varying vec3 vSunN;
#endif`;
C.project_vertex += `
#ifdef STANDARD
{ vec4 wp = vec4( transformed, 1.0 ); vec3 wn = objectNormal;
#ifdef USE_INSTANCING
wp = instanceMatrix * wp; wn = mat3( instanceMatrix ) * wn;
#endif
vSunW = ( modelMatrix * wp ).xyz; vSunN = normalize( mat3( modelMatrix ) * wn ); }
#endif`;
C.lights_pars_begin += `
#ifdef STANDARD
uniform sampler2D tSunH; uniform vec4 uSunH; uniform float uNuage;
float nu_( vec2 p ) { vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3. - 2. * f ); vec4 h = fract( sin( mod( vec4( dot( i, vec2( 127.1, 311.7 ) ), dot( i + vec2( 1., 0. ), vec2( 127.1, 311.7 ) ), dot( i + vec2( 0., 1. ), vec2( 127.1, 311.7 ) ), dot( i + 1., vec2( 127.1, 311.7 ) ) ), 6.2831853 ) ) * 4375.5453 ); return mix( mix( h.x, h.y, f.x ), mix( h.z, h.w, f.x ), f.y ); }
/** ombre des nuages, qui glisse sur la ville avec le vent */
float nuage( vec3 w ) { vec2 q = ( w.xz + w.y * .9 ) / 78. + uNuage * vec2( .045, .02 ); return mix( .3, 1., smoothstep( .3, .5, nu_( q ) * .7 + nu_( q * 2.7 + 7. ) * .3 ) ); }
float sunVis( vec3 w ) { w += normalize( vSunN ) * .55; vec2 uv = vec2( w.x + uSunH.x, - w.z - uSunH.y + uSunH.x ) / ( 2. * uSunH.x ); float h = texture2D( tSunH, uv ).r * uSunH.z; return smoothstep( -.4, -.06, w.y - max( vSunN.y, 0. ) * .55 - h ); }
/** ouverture sur le ciel : 1 dehors, 0 au fond du tunnel */
float ciel( vec3 w ) { return uSunH.w < .5 ? 1. : texture2D( tSunH, vec2( w.x + uSunH.x, - w.z - uSunH.y + uSunH.x ) / ( 2. * uSunH.x ) ).g; }
#endif`;
C.lights_fragment_begin = C.lights_fragment_begin.replace('getDirectionalLightInfo( directionalLight, directLight );', `getDirectionalLightInfo( directionalLight, directLight );
#ifdef STANDARD
directLight.color *= sunVis( vSunW ) * nuage( vSunW );
#endif`);
export const FOG_GLSL = `vec3 applyFog( vec3 c, vec3 w, vec3 sd ) { vec3 d = w - cameraPosition; float l = length( d ); d /= max( l, 1e-3 ); float f = 1. - exp( - l * ${FOG.density.toFixed(5)} ); vec3 fc = mix( vec3( ${FOG.color.toArray().map(v => v.toFixed(3))} ), vec3( ${FOG.sun.toArray().map(v => v.toFixed(3))} ), pow( max( dot( d, sd ), 0. ), 5. ) * .85 ); return mix( c, fc, f ); }`;
const lightMapsBaked = C.lights_fragment_maps.replace(/iblIrradiance \+= getIBLIrradiance\( geometryNormal \);/, 'iblIrradiance += vec3( 0. );');

// dans le tunnel, voitures et mobilier perdent le ciel et prennent la lumière des rampes, qui défilent sur la carrosserie
const TUNNEL = `
{ float ci = ciel( vSunW ); if ( ci < .995 ) { iblIrradiance = iblIrradiance * ci + ( 1. - ci ) * vec3( .62, .54, .42 ) * ( .55 + .45 * vSunN.y ); vec3 R = reflect( normalize( vSunW - cameraPosition ), normalize( vSunN ) ); float t = ( 6.6 - vSunW.y ) / max( R.y, .05 ), q = dot( vSunW.xz + R.xz * t, vec2( .5237, .8519 ) ) / 7.; vec3 ra = vec3( .05, .045, .04 ) + vec3( 3., 2.7, 2.2 ) * smoothstep( .02, .3, R.y ) * smoothstep( .42, .1, abs( fract( q ) - .5 ) ) * exp( - t * .05 ); radiance = radiance * ci + ( 1. - ci ) * ra;
#ifdef USE_CLEARCOAT
clearcoatRadiance = clearcoatRadiance * ci + ( 1. - ci ) * ra;
#endif
} }`;
/** la rue filmée autour du joueur (voir lumiere.js) remplace le reflet fixe : elle défile dans le vernis et les vitres */
export const VIF = so => `
if ( uVif > .5 ) { float so_ = ${so};
#ifdef USE_CLEARCOAT
{ vec3 R = inverseTransformDirection( reflect( - geometryViewDir, geometryClearcoatNormal ), viewMatrix ); clearcoatRadiance = min( textureLod( tVif, R, .2 + material.clearcoatRoughness * 5. ).rgb, vec3( 9. ) ) * so_ * 1.7; }
#endif
{ vec3 R = inverseTransformDirection( reflect( - geometryViewDir, geometryNormal ), viewMatrix ); radiance = mix( radiance, min( textureLod( tVif, R, material.roughness * 6. ).rgb, vec3( 9. ) ) * so_ * 1.2, smoothstep( .75, .35, material.roughness ) ); } }`;
/** Prépare un matériau standard : soleil masqué, brouillard doré, lumière cuite optionnelle. */
export function lit(m, { baked = false, vert = '', vmain = '', frag = '', color = '', rough = '', metal = '', emissive = '', maps = '', apres = '', norm = '', out = '', fin = '', uniforms = {}, key = '' } = {}) {
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, U, uniforms);
    s.vertexShader = s.vertexShader.replace('void main() {', vert + '\nvoid main() {').replace('#include <begin_vertex>', '#include <begin_vertex>\n' + vmain);
    s.fragmentShader = s.fragmentShader.replace('void main() {', `uniform vec3 uSunDir; uniform float uTime;\n${FOG_GLSL}\n${frag}\nvoid main() {`)
      .replace('#include <map_fragment>', '#include <map_fragment>\n' + color)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n' + rough)
      .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\n' + metal)
      .replace('#include <clearcoat_normal_fragment_maps>', '#include <clearcoat_normal_fragment_maps>\n' + norm)
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' + emissive)
      .replace('#include <lights_fragment_maps>', (baked ? lightMapsBaked : '#include <lights_fragment_maps>') + '\n' + maps + (baked ? '' : TUNNEL) + apres)
      .replace('#include <opaque_fragment>', out + '\n#include <opaque_fragment>\ngl_FragColor.rgb = applyFog( gl_FragColor.rgb, vSunW, uSunDir );\n' + fin);
  };
  m.customProgramCacheKey = () => key || [baked, vert, vmain, frag, color, rough, metal, emissive, maps, apres, norm, out, fin].join('|');
  return m;
}

/** Fusionne une liste de Mesh en une géométrie unique ; les matériaux deviennent des attributs de sommet.
 *  aCol = albédo (racine) + émission/6 ; aMat = rugosité, métal, peinture (bit haut) + ombre des recoins, usure */
export function merge(meshes) {
  let nv = 0, ni = 0; for (const m of meshes) { nv += m.geometry.attributes.position.count; ni += m.geometry.index.count; }
  const pos = new Float32Array(nv * 3), nor = new Float32Array(nv * 3), col = new Uint8Array(nv * 4), mat = new Uint8Array(nv * 4), idx = new Uint32Array(ni), parts = [], CH = ['_cf', '_cr', '_cl', '_cd', '_ct'], cr = meshes.some(m => m.geometry.attributes._cf) ? CH.map(() => new Int8Array(nv * 3)) : null; let v = 0, i = 0;
  for (const m of meshes) {
    const g = m.geometry, p = g.attributes.position, n = g.attributes.normal, ao = g.attributes._ao, k = m.material, c = k.color; m.updateWorldMatrix(true, false);
    const e = k.emissive ? Math.max(k.emissive.r, k.emissive.g, k.emissive.b) * (k.emissiveIntensity ?? 1) : 0, paint = k.name === 'paint' ? 255 : 0;
    for (let q = 0; q < p.count; q++) {
      const a = (v + q) * 3; pos[a] = p.getX(q); pos[a + 1] = p.getY(q); pos[a + 2] = p.getZ(q); nor[a] = n.getX(q); nor[a + 1] = n.getY(q); nor[a + 2] = n.getZ(q);
      const b = (v + q) * 4; col[b] = Math.sqrt(c.r) * 255; col[b + 1] = Math.sqrt(c.g) * 255; col[b + 2] = Math.sqrt(c.b) * 255; col[b + 3] = clamp(e / 6, 0, 1) * 255;
      mat[b] = k.roughness * 255; mat[b + 1] = k.metalness * 255; mat[b + 2] = (paint ? 128 : 0) + Math.round((ao ? clamp(ao.getX(q), 0, 1) : 1) * 127); mat[b + 3] = 0;
    }
    if (cr) CH.forEach((c, h) => { const a = g.attributes[c]; if (a) for (let q = 0; q < p.count; q++) { const b = (v + q) * 3; cr[h][b] = a.getX(q); cr[h][b + 1] = a.getY(q); cr[h][b + 2] = a.getZ(q); } });
    const gi = g.index; for (let q = 0; q < gi.count; q++) idx[i + q] = gi.getX(q) + v;
    let part = m.userData.part || m.name, last = parts[parts.length - 1]; if (last && last.name === part) { last.i1 = i + gi.count; last.v1 = v + p.count; } else parts.push({ name: part, i0: i, i1: i + gi.count, v0: v, v1: v + p.count });
    v += p.count; i += gi.count;
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
  g.setAttribute('aCol', new THREE.BufferAttribute(col, 4, true)); g.setAttribute('aMat', new THREE.BufferAttribute(mat, 4, true)); g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeBoundingBox(); g.computeBoundingSphere(); g.userData.parts = parts; g.userData.ecrase = cr; return g;
}
const uberV = 'attribute vec4 aCol; attribute vec4 aMat; varying vec4 vCol; varying vec4 vMat; varying vec3 vObj;', uberVM = 'vCol = aCol; vMat = aMat; vObj = position;';
export const noise = `float h31( vec3 p ) { p = fract( p * vec3( .1031, .1030, .0973 ) ); p += dot( p, p.yxz + 33.33 ); return fract( ( p.x + p.y ) * p.z ); }
float vn( vec3 p ) { vec3 i = floor( p ), f = fract( p ); f = f * f * ( 3. - 2. * f ); return mix( mix( mix( h31( i ), h31( i + vec3( 1, 0, 0 ) ), f.x ), mix( h31( i + vec3( 0, 1, 0 ) ), h31( i + vec3( 1, 1, 0 ) ), f.x ), f.y ), mix( mix( h31( i + vec3( 0, 0, 1 ) ), h31( i + vec3( 1, 0, 1 ) ), f.x ), mix( h31( i + vec3( 0, 1, 1 ) ), h31( i + vec3( 1 ) ), f.x ), f.y ), f.z ); }`;
/** relief de tôle froissée (texture issue de Blender) projeté selon les trois axes : pente en repère véhicule, z = arête */
const tole = `uniform sampler2D tTole; vec3 froisse( vec3 p, out vec3 g ) { vec3 dx = dFdx( p ), dy = dFdy( p ), w = abs( cross( dx, dy ) ); w = pow( w / max( max( w.x, w.y ), w.z ), vec3( 4. ) ); w /= w.x + w.y + w.z; float s = 1.05;
  vec3 a = textureGrad( tTole, p.zy * s, dx.zy * s, dy.zy * s ).rgb, b = textureGrad( tTole, p.xz * s + .37, dx.xz * s, dy.xz * s ).rgb, c = textureGrad( tTole, p.xy * s + .71, dx.xy * s, dy.xy * s ).rgb; vec2 A = ( a.xy - .5 ) * 3.2, B = ( b.xy - .5 ) * 3.2, C = ( c.xy - .5 ) * 3.2;
  g = vec3( 0., -A.y, A.x ) * w.x + vec3( B.x, 0., -B.y ) * w.y + vec3( C.x, -C.y, 0. ) * w.z; return vec3( 0., 0., a.z * w.x + b.z * w.y + c.z * w.z ); }`;
/** Matériau « tout-en-un » pour véhicules et mobilier. */
export function uber(paint = 0xffffff, o = {}) {
  const u = { uPaint: { value: new THREE.Color(paint) }, uBurn: { value: 0 }, uLamp: { value: 1 }, uTail: { value: 1 }, uBlink: { value: new THREE.Vector2() }, uDirt: { value: o.dirt ?? .12 } };
  const m = lit(o.car ? new THREE.MeshPhysicalMaterial({ roughness: 1, metalness: 1, clearcoat: 1, clearcoatRoughness: .05, side: o.side ?? THREE.DoubleSide }) : new THREE.MeshStandardMaterial({ roughness: 1, metalness: 1, side: o.side ?? THREE.FrontSide }), {
    uniforms: u, key: 'uber' + !!o.car, vert: uberV, vmain: uberVM, frag: `varying vec4 vCol; varying vec4 vMat; varying vec3 vObj; uniform vec3 uPaint; uniform float uBurn, uLamp, uTail, uDirt; uniform vec2 uBlink; uniform samplerCube tVif; uniform float uVif;\n${noise}\nfloat gWear, gBurn, gPaint, gAO, gBack, gCre; vec3 gG;\n${o.car ? tole : ''}`,
    color: `{ gPaint = step( .5, vMat.z ); gAO = clamp( ( vMat.z - gPaint * .50196 ) * 2.008, 0., 1. ); gBack = gl_FrontFacing ? 0. : 1.;
      vec3 a = vCol.rgb * vCol.rgb; a = mix( a, uPaint, gPaint ); ${o.car ? `{ float nv = clamp( abs( dot( normalize( vViewPosition ), normalize( vNormal ) ) ), 0., 1. ); a = mix( a, a * mix( vec3( .42, .42, .5 ), vec3( 1.18, 1.17, 1.14 ), sqrt( nv ) ), gPaint ); }` : ''} float n = vn( vObj * 7. ), n2 = vn( vObj * vec3( 38., 38., 30. ) );
      gG = vec3( 0. ); gCre = 0.; ${o.car ? `if ( vMat.w > .015 ) { float k = smoothstep( .01, .45, vMat.w ); vec3 t = froisse( vObj, gG ); gCre = t.z * k; gG *= k; }
      // peinture : tient sur les facettes, éclate sur les arêtes ; rayures et traces de frottement dans le sens du choc
      float ray = vn( vObj * vec3( 5., 140., 9. ) + 3.1 ) * vn( vObj * vec3( 9., 60., 5. ) );
      gWear = clamp( smoothstep( .34, .62, gCre * ( .75 + n2 * .6 ) ) + smoothstep( .5, .62, ray + vMat.w * .16 ) * smoothstep( .12, .5, vMat.w ) * .8, 0., 1. );` : 'gWear = 0.;'}
      float dirt = uDirt * ( .35 + n ) * smoothstep( 1.1, .1, vObj.y ); a = mix( a, vec3( .13, .11, .085 ), clamp( dirt, 0., .6 ) );
      a = mix( a, mix( vec3( .16, .155, .15 ), vec3( .42, .41, .4 ), n ), gWear * gPaint * .9 ); a *= 1. - .35 * smoothstep( .2, .8, vMat.w ) * ( 1. - gCre ) * n;
      a = mix( a, vec3( .05, .048, .046 ), gBack * gPaint );
      gBurn = clamp( uBurn * 1.5 - n * .5, 0., 1. ); a = mix( a, mix( vec3( .012 ), vec3( .075, .05, .035 ), n * n2 ), gBurn ); diffuseColor.rgb = a * mix( .55, 1., gAO ); }`,
    rough: 'roughnessFactor = mix( mix( vMat.x, .42, gWear * gPaint ), .92, max( gBurn, gBack * gPaint ) );', metal: 'metalnessFactor = mix( mix( vMat.y, .75, gWear * gPaint ), .1, gBurn );',
    norm: o.car ? `if ( gPaint > .5 ) { float kp = smoothstep( 6., 1.5, length( vViewPosition ) ) * ( 1. - gWear ); if ( kp > 0. ) { vec3 cp = floor( vObj * 430. ); normal = normalize( normal + ( vec3( h31( cp ), h31( cp + 7.1 ), h31( cp + 13.7 ) ) - .5 ) * .07 * kp ); } }
      if ( vMat.w > .015 ) { vec3 sx = dFdx( - vViewPosition ), sy = dFdy( - vViewPosition ), ox = dFdx( vObj ), oy = dFdy( vObj ), fn = normalize( cross( sx, sy ) ); if ( dot( fn, normal ) < 0. ) fn = - fn; float k = smoothstep( .05, .6, vMat.w ); vec3 N = normalize( mix( normal, fn, k * .3 ) ), r1 = cross( sy, N ), r2 = cross( N, sx ); float dt = dot( sx, r1 ); vec3 g = sign( dt ) * ( dot( gG, ox ) * r1 + dot( gG, oy ) * r2 ); normal = normalize( abs( dt ) * N - g * .85 );
      #ifdef USE_CLEARCOAT
      clearcoatNormal = normal;
      #endif
 }` : '',
    emissive: `{ vec3 c = vCol.rgb * vCol.rgb; float e = vCol.a * 6.; totalEmissiveRadiance = c * e * ( c.r > c.g * 5. ? uTail * 5. : uLamp * 2.6 ) * ( 1. - gBurn ); totalEmissiveRadiance = mix( totalEmissiveRadiance, vec3( 1., .3, .015 ) * 5.5, step( .05, e ) * step( c.r * .2, c.g ) * step( c.g, c.r * .5 ) * step( .3, abs( vObj.x ) ) * ( vObj.x < 0. ? uBlink.x : uBlink.y ) * ( 1. - gBurn ) ); totalEmissiveRadiance += vec3( 1., .22, .03 ) * smoothstep( .62, .9, vn( vObj * 9. + uTime * .25 ) ) * max( 0., gBurn * ( 2. - uBurn ) ) * .0; }`,
    maps: `{ float up = smoothstep( -.1, 1.1, vSunW.y + ( vSunN.y * ( gl_FrontFacing ? 1. : -1. ) ) * .7 ); iblIrradiance *= gAO * mix( ${o.car ? '.42' : '1.'}, 1., up ); float so = clamp( gAO * 1.5 - .2, 0., 1. ); radiance *= so;
      #ifdef USE_CLEARCOAT
      clearcoatRadiance *= so; material.clearcoat = gPaint * ( 1. - gWear ) * ( 1. - gBurn ) * ( 1. - gBack );
      #endif
 }`, apres: o.car ? VIF('clamp( gAO * 1.5 - .2, 0., 1. )') : ''
  });
  m.userData.u = u; return m;
}
export function patchShadowSide(m) { m.shadowSide = THREE.FrontSide; return m; }
