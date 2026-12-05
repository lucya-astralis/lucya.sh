/* @lucya/planet 0.1.0 (49adc3240a), from projects/planet (npm run vendor): do not edit here. three.js: the site's own, intro/vendor/three.bundle.min.js. */
import{AddEquation as e,AdditiveBlending as t,AgXToneMapping as n,BufferGeometry as r,ClampToEdgeWrapping as i,CustomBlending as a,DataTexture as o,DoubleSide as s,Float32BufferAttribute as c,GLSL3 as l,HalfFloatType as u,LinearFilter as d,LinearMipmapLinearFilter as f,Matrix3 as p,Mesh as m,NearestFilter as h,NeutralToneMapping as g,NoBlending as _,NoColorSpace as v,OneFactor as y,OneMinusSrcAlphaFactor as b,OrthographicCamera as x,PlaneGeometry as S,RGBAFormat as C,RawShaderMaterial as w,RepeatWrapping as T,SRGBColorSpace as ee,Scene as te,ShaderMaterial as ne,Texture as E,UnsignedByteType as D,WebGLRenderTarget as O,WebGLRenderer as re}from"../../intro/vendor/three.bundle.min.js?v=3500c89a37";var k=`
const float PI = 3.14159265;
const float TAU = 6.2831853;

float hash(vec3 p){
  p = fract(p * 0.3183099 + vec3(0.71, 0.113, 0.419));
  p *= 17.0;
  return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}
float noise(vec3 x){
  vec3 i = floor(x);
  vec3 f = fract(x);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(hash(i), hash(i + vec3(1,0,0)), f.x),
                 mix(hash(i + vec3(0,1,0)), hash(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(hash(i + vec3(0,0,1)), hash(i + vec3(1,0,1)), f.x),
                 mix(hash(i + vec3(0,1,1)), hash(i + vec3(1,1,1)), f.x), f.y), f.z);
}
// fbm with a fractional octave count: the last octave fades in, never pops
float fbm(vec3 p, float oct){
  float sum = 0.0, amp = 0.5, norm = 0.0;
  for (int i = 0; i < 16; i++){
    float w = clamp(oct - float(i), 0.0, 1.0);
    if (w <= 0.0) break;
    sum += amp * w * noise(p);
    norm += amp * w;
    p = p * 2.03 + vec3(1.7, 9.2, 3.1);
    amp *= 0.5;
  }
  return sum / max(norm, 1e-4);
}
// an equirectangular map read at a body-frame direction (z north), centred on
// longitude lon0, without the date line's mip seam
vec4 equiB(sampler2D t, vec3 nb, float lon0, float blur){
  float lon = atan(nb.y, nb.x), lat = asin(clamp(nb.z, -1.0, 1.0));
  vec2 uv = vec2(fract((lon - lon0) / TAU + 0.5), 0.5 - lat / PI);
  vec2 uv2 = vec2(fract(uv.x + 0.5), uv.y);
  vec2 dx = dFdx(uv), dy = dFdy(uv), dx2 = dFdx(uv2), dy2 = dFdy(uv2);
  if (dot(dx2, dx2) + dot(dy2, dy2) < dot(dx, dx) + dot(dy, dy)) { dx = dx2; dy = dy2; }
  return textureGrad(t, uv, dx * blur, dy * blur);
}
vec4 equi(sampler2D t, vec3 nb, float lon0){ return equiB(t, nb, lon0, 1.0); }
vec3 turnLon(vec3 n, float a){ float c = cos(a), s = sin(a); return vec3(c * n.x - s * n.y, s * n.x + c * n.y, n.z); }
`,A=`
// Henyey-Greenstein phase function (unnormalised): g > 0 scatters forward
float hgp(float g, float c){ float g2 = g * g, d = 1.0 + g2 - 2.0 * g * c; return (1.0 - g2) / (d * sqrt(d)); }
// what a ring plane (normal N) looks like from here, for the star at sun and a viewer toward v:
// (mu0, mu: the slant cosines of the light and the sight, the dust's phase function, 1 on the lit face).
// It is the same everywhere on a flat ring seen in parallel, so a vertex shader can compute it once.
vec4 ringGeo(vec3 sun, vec3 N, vec3 v){
  float cosT = dot(-sun, v);                                      // 1: looking toward the star through it
  float ph = 0.5 * (hgp(0.65, cosT) + hgp(-0.25, cosT));          // dust: a forward lobe, a mild back lobe
  return vec4(max(abs(dot(sun, N)), 0.02), max(abs(dot(v, N)), 0.02), ph, dot(sun, N) * dot(v, N) > 0.0 ? 1.0 : 0.0);
}
`,j=`
// A giant's weather as the Cassini and Juno cameras show one: mostly smooth, laminar zonal bands, each its
// own flat tone with a sharp edge and only a small step between neighbours; turbulence kept to a few narrow
// belts, where the edges ripple into thin festoons; a handful of small sharp ovals; a quiet darker pole.
// Noise is advected along the latitude circles (stretched many times longer than it is wide). Returns
// (brightness, warmth, pole, 0).
float zoneStep(float L, float n, float seed){
  float x = L * n;
  float id = floor(x), f = fract(x);
  float cur = hash(vec3(id, seed, 1.0)), prev = hash(vec3(id - 1.0, seed, 1.0));
  // flat inside a zone, a narrow ramp at its edge, a whisper of gradient across it
  return mix(prev, cur, smoothstep(0.0, 0.07, f)) + (f - 0.5) * 0.12 * (cur - 0.5);
}
float beltAt(float lat, float c, float w){ float d = (lat - c) / w; return exp(-d * d); }
vec4 gasWeather(vec3 p, float lat, float rpx, float time){
  float lon = atan(p.y, p.x);
  float fine = smoothstep(60.0, 150.0, rpx);
  // where the weather is: a few narrow belts
  float belts = max(max(beltAt(lat, 0.23, 0.05), beltAt(lat, -0.31, 0.045)), max(beltAt(lat, 0.50, 0.04), beltAt(lat, -0.66, 0.04)));
  // the edges ripple only in those belts: thin festoons
  float fest = belts * (0.012 * sin(lon * 13.0 + lat * 40.0) + 0.006 * sin(lon * 29.0 - lat * 70.0)) + 0.004 * sin(lon * 3.0 + lat * 5.0);
  float L = lat + fest;
  float t1 = zoneStep(L, 11.0, 1.0) - 0.5;             // the broad zones
  float t2 = zoneStep(L, 29.0, 2.0) - 0.5;             // finer ones, for a big disc
  float br = t1 * 0.30 + t2 * 0.12 * fine;
  float warm = t1 * 1.2;
  // noise advected along the latitude circles: long, thin, faint everywhere, stronger in the belts
  float adv = noise(vec3(p.x * 2.4, p.y * 2.4, p.z * 55.0)) - 0.5;
  float adv2 = noise(vec3(p.x * 6.0, p.y * 6.0, p.z * 130.0 + 7.0)) - 0.5;
  br += adv * 0.07 + belts * (adv * 0.22 + adv2 * 0.24 * fine);
  // thin bright and dark lines on the belts' edges
  float dl = L - 0.23 - 0.0;
  br += 0.22 * exp(-dl * dl / 0.00003) * fine - 0.12 * exp(-(dl + 0.018) * (dl + 0.018) / 0.00005) * fine;
  // a handful of small sharp ovals, in fixed places
  for (int i = 0; i < 7; i++) {
    float fi = float(i);
    float la = (hash(vec3(fi, 11.0, 0.0)) - 0.5) * 1.7;
    float lo = hash(vec3(fi, 12.0, 0.0)) * TAU;
    float rx = 0.022 + 0.035 * hash(vec3(fi, 13.0, 0.0));
    float dlo = lon - lo;
    dlo -= TAU * floor((dlo + PI) / TAU);
    vec2 q = vec2(dlo * cos(la) / rx, (lat - la) / (rx * 0.55));
    float r = length(q);
    float core = 1.0 - smoothstep(0.72, 1.0, r);
    float rim = smoothstep(0.85, 1.0, r) * (1.0 - smoothstep(1.0, 1.35, r));
    float sg = hash(vec3(fi, 14.0, 0.0)) > 0.45 ? 1.0 : -1.0;
    br += (core * sg * 0.30 - rim * sg * 0.12) * mix(0.5, 1.0, fine);
    warm += core * -sg * 0.3;
  }
  // the pole: a quiet, darker cap with a little structure
  float pol = smoothstep(0.95, 1.22, abs(lat));
  if (pol > 0.0) {
    float ch = noise(vec3(p.x * 5.0, p.y * 5.0, p.z * 5.0) + 3.0) - 0.5;
    br = mix(br, ch * 0.25 - 0.1, pol);
  }
  return vec4(br, warm, pol, 0.0);
}
`,M=`
uniform sampler2D uTrans;     // transmittance: (mu, r)
uniform sampler2D uMs;        // multiple scattering: (mu_s, r)
uniform sampler2D uIrr;       // the sky's light on the ground: (mu_s)
uniform vec4 uAtmR;           // Rayleigh scattering at the ground (per radius); its scale height
uniform vec4 uAtmM;           // Mie scattering, Mie extinction (per radius), scale height, asymmetry g
uniform vec4 uAtmO;           // ozone absorption at its peak (per radius); the peak's height
uniform vec4 uAtmT;           // the air's top (radius), the ozone layer's half-width, the ground's albedo, 1 if there is air

struct Medium { vec3 sR; float sM; vec3 ext; };
Medium airAt(float h){
  Medium m;
  float rR = exp(-h / uAtmR.w), rM = exp(-h / uAtmM.z);
  float rO = max(0.0, 1.0 - abs(h - uAtmO.w) / uAtmT.y);
  m.sR = uAtmR.rgb * rR;
  m.sM = uAtmM.x * rM;
  m.ext = m.sR + uAtmM.y * rM + uAtmO.rgb * rO;
  return m;
}
float phaseR(float c){ return 0.0596831 * (1.0 + c * c); }                     // 3 / (16 pi)
float phaseM(float c){                                                          // Cornette-Shanks
  float g = uAtmM.w, g2 = g * g, d = 1.0 + g2 - 2.0 * g * c;
  return 0.1193662 * (1.0 - g2) * (1.0 + c * c) / ((2.0 + g2) * d * sqrt(d));
}
// where a ray meets a sphere about the centre: (near, far), or (1e9, -1e9) if it misses
vec2 sphereHit(vec3 ro, vec3 rd, float R){
  float b = dot(ro, rd), d = b * b - dot(ro, ro) + R * R;
  if (d < 0.0) return vec2(1e9, -1e9);
  float s = sqrt(d);
  return vec2(-b - s, -b + s);
}

// table coordinates (Bruneton 2017): texel centres at the ends, the horizon resolved where it matters
float unitToTex(float x, float n){ return 0.5 / n + x * (1.0 - 1.0 / n); }
float texToUnit(float u, float n){ return (u - 0.5 / n) / (1.0 - 1.0 / n); }
vec2 transUV(float r, float mu){
  float top = uAtmT.x;
  float H = sqrt(max(top * top - 1.0, 1e-9));
  float rho = sqrt(max(r * r - 1.0, 0.0));
  float d = max(0.0, -r * mu + sqrt(max(r * r * (mu * mu - 1.0) + top * top, 0.0)));
  float dmin = top - r, dmax = rho + H;
  float xmu = clamp((d - dmin) / max(dmax - dmin, 1e-9), 0.0, 1.0);
  return vec2(unitToTex(xmu, 256.0), unitToTex(clamp(rho / H, 0.0, 1.0), 64.0));
}
vec3 transmittance(float r, float mu){ return texture(uTrans, transUV(r, mu)).rgb; }
// the star's light at radius r, the star at cos zenith mu: the air's transmittance and the planet's shadow,
// softened over the star's own disc
vec3 sunTrans(float r, float mu){
  float muH = -sqrt(max(1.0 - 1.0 / (r * r), 0.0));
  float lit = smoothstep(muH - 0.008, muH + 0.008, mu);
  if (uAtmT.w < 0.5) return vec3(lit);
  return transmittance(r, mu) * lit;
}
vec3 msAt(float r, float mu){
  vec2 uv = vec2(unitToTex(clamp(mu * 0.5 + 0.5, 0.0, 1.0), 32.0), unitToTex(clamp((r - 1.0) / (uAtmT.x - 1.0), 0.0, 1.0), 32.0));
  return texture(uMs, uv).rgb;
}
vec3 skyIrr(float mu){
  if (uAtmT.w < 0.5) return vec3(0.0);
  return texture(uIrr, vec2(unitToTex(clamp((mu + 0.35) / 1.35, 0.0, 1.0), 64.0), 0.5)).rgb;
}

// The air along ro + t rd from tA to tB, rd the way the eye looks: Hillaire's march, each step integrated
// in closed form (so a thin step and a thick one both keep the energy). Returns the light it adds, per unit
// of starlight; T: what it lets through. rc: a radius (the cloud tops); La, Ta: the same for the part of
// the ray above it, for what lies there.
const int AIR_N = 10;           // steps each side of the ray's lowest point
vec3 airMarch(vec3 ro, vec3 rd, float tA, float tB, vec3 sun, float rc, out vec3 T, out vec3 La, out vec3 Ta){
  T = vec3(1.0); La = vec3(0.0); Ta = vec3(1.0);
  vec3 L = vec3(0.0);
  if (tB <= tA) return L;
  float tc = clamp(-dot(ro, rd), tA, tB);         // the lowest point: the steps crowd toward it
  float c = dot(rd, sun);
  float pR = phaseR(c), pM = phaseM(c);
  bool above = true;
  float n = float(AIR_N);
  float t0 = tA;
  for (int i = 0; i < 2 * AIR_N; i++) {
    float t1;
    if (i < AIR_N) { float x = 1.0 - float(i + 1) / n; t1 = tc + (tA - tc) * x * x; }
    else { float x = float(i - AIR_N + 1) / n; t1 = tc + (tB - tc) * x * x; }
    float dt = t1 - t0;
    float tm = t0 + 0.5 * dt;
    t0 = t1;
    if (dt <= 1e-9) continue;
    vec3 P = ro + rd * tm;
    float r = length(P);
    if (above && r < rc) { above = false; La = L; Ta = T; }
    Medium m = airAt(max(r - 1.0, 0.0));
    float mus = dot(P, sun) / r;
    vec3 S = (m.sR * pR + m.sM * pM) * sunTrans(r, mus) + (m.sR + m.sM) * msAt(r, mus);
    vec3 Ts = exp(-m.ext * dt);
    L += T * (S - S * Ts) / max(m.ext, vec3(1e-9));
    T *= Ts;
  }
  if (above) { La = L; Ta = T; }
  return L;
}

// The air along a view ray (ro near the body, rd the way the eye looks; tHit where it meets the ground, a
// large number if it misses), in this unit (pi x radiance). Returns the light it adds and, in a, what it
// dims behind it; T: what comes through; La, Ta: the same above radius rc.
vec4 orkAir(vec3 ro, vec3 rd, float tHit, vec3 sun, float amount, float rc, out vec3 T, out vec3 La, out vec3 Ta){
  T = vec3(1.0); La = vec3(0.0); Ta = vec3(1.0);
  if (uAtmT.w < 0.5) return vec4(0.0);
  vec2 sp = sphereHit(ro, rd, uAtmT.x);
  vec3 L = airMarch(ro, rd, sp.x, min(sp.y, tHit), sun, rc, T, La, Ta) * (PI * amount);
  La *= PI * amount;
  return vec4(L, 1.0 - dot(T, vec3(1.0 / 3.0)));
}
// the sky as it is seen from the ground at P looking along R (what a sea mirrors), in this unit
vec3 orkSky(vec3 P, vec3 R, vec3 sun){
  if (uAtmT.w < 0.5) return vec3(0.0);
  vec2 sp = sphereHit(P, R, uAtmT.x);
  vec3 T, La, Ta;
  return airMarch(P, R, 0.0, sp.y, sun, 0.0, T, La, Ta) * PI;
}
`,N=`
precision highp float;
const float PI = 3.14159265;
const float TAU = 6.2831853;
`,P=`${N}${M}
uniform vec2 uSize;
out vec4 frag;
void main(){
  float xmu = texToUnit(gl_FragCoord.x / uSize.x, uSize.x), xr = texToUnit(gl_FragCoord.y / uSize.y, uSize.y);
  float top = uAtmT.x;
  float H = sqrt(top * top - 1.0);
  float rho = H * xr;
  float r = sqrt(rho * rho + 1.0);
  float dmin = top - r, dmax = rho + H;
  float d = dmin + xmu * (dmax - dmin);
  float mu = d <= 0.0 ? 1.0 : clamp((H * H - rho * rho - d * d) / (2.0 * r * d), -1.0, 1.0);
  vec3 P = vec3(0.0, 0.0, r), rd = vec3(sqrt(max(1.0 - mu * mu, 0.0)), 0.0, mu);
  float tTop = max(sphereHit(P, rd, top).y, 0.0);
  vec3 od = vec3(0.0);
  for (int i = 0; i < 40; i++) {
    float t = (float(i) + 0.5) / 40.0 * tTop;
    od += airAt(max(length(P + rd * t) - 1.0, 0.0)).ext;
  }
  frag = vec4(exp(-od * tTop / 40.0), 1.0);
}`,F=`${N}${M}
uniform vec2 uSize;
out vec4 frag;
void main(){
  float mus = texToUnit(gl_FragCoord.x / uSize.x, uSize.x) * 2.0 - 1.0;
  float r = mix(1.0 + 1e-5, uAtmT.x - 1e-5, texToUnit(gl_FragCoord.y / uSize.y, uSize.y));
  vec3 P = vec3(0.0, 0.0, r);
  vec3 sun = vec3(sqrt(max(1.0 - mus * mus, 0.0)), 0.0, mus);
  vec3 Lsum = vec3(0.0), Fsum = vec3(0.0);
  for (int j = 0; j < 8; j++)
  for (int i = 0; i < 8; i++) {
    float ct = 1.0 - 2.0 * (float(j) + 0.5) / 8.0;
    float st = sqrt(max(1.0 - ct * ct, 0.0));
    float ph = TAU * (float(i) + 0.5) / 8.0;
    vec3 rd = vec3(st * cos(ph), st * sin(ph), ct);
    vec2 g = sphereHit(P, rd, 1.0);
    bool ground = g.x > 0.0;
    float tMax = ground ? g.x : max(sphereHit(P, rd, uAtmT.x).y, 0.0);
    float dt = tMax / 20.0;
    vec3 T = vec3(1.0), L = vec3(0.0), F = vec3(0.0);
    for (int k = 0; k < 20; k++) {
      vec3 Q = P + rd * ((float(k) + 0.5) * dt);
      float rq = length(Q);
      Medium m = airAt(max(rq - 1.0, 0.0));
      vec3 sc = m.sR + m.sM;
      vec3 S = sc * (0.25 / PI) * sunTrans(rq, dot(Q, sun) / rq);
      vec3 Ts = exp(-m.ext * dt);
      vec3 inv = 1.0 / max(m.ext, vec3(1e-9));
      L += T * (S - S * Ts) * inv;
      F += T * (sc - sc * Ts) * inv;
      T *= Ts;
    }
    if (ground) {
      vec3 G = normalize(P + rd * tMax);
      float mg = dot(G, sun);
      L += T * sunTrans(1.0, mg) * max(mg, 0.0) * uAtmT.z / PI;
    }
    Lsum += L;
    Fsum += F;
  }
  frag = vec4(Lsum / 64.0 / (1.0 - Fsum / 64.0), 1.0);
}`,I=`${N}${M}
uniform vec2 uSize;
out vec4 frag;
void main(){
  float mus = texToUnit(gl_FragCoord.x / uSize.x, uSize.x) * 1.35 - 0.35;
  vec3 P = vec3(0.0, 0.0, 1.0);
  vec3 sun = vec3(sqrt(max(1.0 - mus * mus, 0.0)), 0.0, mus);
  vec3 E = vec3(0.0);
  for (int j = 0; j < 8; j++)
  for (int i = 0; i < 8; i++) {
    float ct = sqrt(1.0 - (float(j) + 0.5) / 8.0);
    float st = sqrt(max(1.0 - ct * ct, 0.0));
    float ph = TAU * (float(i) + 0.5) / 8.0 + float(j) * 0.7;
    vec3 rd = vec3(st * cos(ph), st * sin(ph), ct);
    vec3 T, La, Ta;
    E += airMarch(P, rd, 0.0, sphereHit(P, rd, uAtmT.x).y, sun, 0.0, T, La, Ta);
  }
  frag = vec4(E * PI / 64.0, 1.0);
}`,L=`
// the maps and the recipe's own colours are authored for display: sRGB to linear
vec3 lin(vec3 c){
  c = max(c, 0.0);
  return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c));
}

// ---- the sea ---------------------------------------------------------------------------
// A sea seen from orbit is a statistical surface: wave facets far below a pixel, their slopes
// Gaussian with a variance set by the wind (Cox & Munk 1954: 0.003 + 0.00512 per m/s, both axes).
// Bruneton, Neyret & Holzschuch 2010 give the BRDF with Smith's masking, and the mean Fresnel
// of the sky it mirrors.
float erfcA(float x){ return 2.0 * exp(-x * x) / (2.319 * x + sqrt(4.0 + 1.52 * x * x)); }
float smithL(float cosT, float sig2){
  float v = cosT / sqrt(max(1.0 - cosT * cosT, 1e-6) * 2.0 * sig2);
  return max(0.0, (exp(-v * v) - v * 1.7724539 * erfcA(v)) / (2.0 * v * 1.7724539));
}
// the star's glint, radiance per unit irradiance; sig2: the slopes' variance along one axis
float seaGlint(vec3 L, vec3 V, vec3 N, float sig2){
  if (dot(L, N) <= 0.0) return 0.0;
  vec3 Hh = normalize(L + V);
  float zL = max(dot(L, N), 0.01), zV = max(dot(V, N), 0.01), zH = max(dot(Hh, N), 1e-3);
  float zH2 = zH * zH;
  float tan2 = (1.0 - zH2) / zH2;
  float p = exp(-0.5 * tan2 / sig2) / (2.0 * PI * sig2);
  float F = 0.02 + 0.98 * pow(1.0 - max(dot(V, Hh), 0.0), 5.0);
  return F * p / ((1.0 + smithL(zL, sig2) + smithL(zV, sig2)) * zV * zH2 * zH2 * 4.0);
}
// the share of the sky a rough sea mirrors, seen at cos theta = cosV
float seaFresnel(float cosV, float sigma){
  return 0.02 + 0.98 * pow(1.0 - cosV, 5.0 * exp(-2.69 * sigma)) / (1.0 + 22.7 * pow(sigma, 1.5));
}

// The same sea, anisotropic: the slopes are rougher along the wind than across it (Cox & Munk: 0.00316 per m/s
// upwind, 0.003 + 0.00192 per m/s crosswind), so the glint is drawn out along the wind. Tx: the wind's way
// along the surface, Ty across it; s2: the two variances (Bruneton, Neyret & Holzschuch 2010).
float seaGlintA(vec3 L, vec3 V, vec3 N, vec3 Tx, vec3 Ty, vec2 s2){
  float zL = dot(L, N);
  if (zL <= 0.0) return 0.0;
  vec3 Hh = normalize(L + V);
  float zV = max(dot(V, N), 0.01), zH = max(dot(Hh, N), 1e-3);
  float zx = dot(Hh, Tx) / zH, zy = dot(Hh, Ty) / zH;
  float p = exp(-0.5 * (zx * zx / s2.x + zy * zy / s2.y)) / (2.0 * PI * sqrt(s2.x * s2.y));
  float cL = cos(atan(dot(L, Ty), dot(L, Tx))), cV = cos(atan(dot(V, Ty), dot(V, Tx)));
  float sL2 = mix(s2.y, s2.x, cL * cL), sV2 = mix(s2.y, s2.x, cV * cV);
  float F = 0.02 + 0.98 * pow(1.0 - max(dot(V, Hh), 0.0), 5.0);
  float zH2 = zH * zH;
  return F * p / ((1.0 + smithL(max(zL, 0.01), sL2) + smithL(zV, sV2)) * zV * zH2 * zH2 * 4.0);
}

// The sea's state at a point: the wind's way along the surface (view space, unit), its speed (m/s, after
// the islands' lee) and how much of the surface a film has calmed (0..1).
struct Sea { vec3 dir; float U; float slick; };

// ---- the bodies ------------------------------------------------------------------------
// The ground of a world with air (its cloud is lit apart, in body.js, and laid over it under the air).
// n: the smooth normal, nl: the one the ground's relief gives the light; v: toward the viewer; albedo:
// linear. wet: how much of the point is open water; shadow: what the cloud toward the star lets through
// (1: none). gl3: the glints of glass and rooftops (spark, sheen, glass); lights: what the night side
// emits here (linear), before the evening's own fade; S: the sea's state; cover: the cloud over this point
// (its share, its reflectance). shL, shD: the light a parent body reflects onto this one, and its direction.
vec3 orkGround(vec3 albedo, vec3 n, vec3 nl, vec3 sun, vec3 v, float wet, float shadow, vec3 gl3, vec3 lights,
               Sea S, vec2 cover, vec3 shL, vec3 shD){
  float day = dot(n, sun);
  vec3 sunT = sunTrans(1.0, day);
  vec3 sky = skyIrr(day) * mix(0.6, 1.0, shadow);   // under cloud the sky is the cloud's grey underside
  float lam = max(dot(nl, sun), 0.0) * smoothstep(-0.02, 0.05, day);
  vec3 col = albedo * (lam * sunT * shadow + sky);
  // open water: the water's own colour (the map's: deep, shelf, lagoon) under what the surface lets in, the sky
  // it mirrors, the glint, the foam
  if (wet > 0.002 && day > -0.15) {
    // the slopes' variances, upwind and crosswind; a film takes the short waves away
    vec2 s2 = vec2(0.0015 + 0.00316 * S.U, 0.0015 + 0.00192 * S.U) * (1.0 - 0.7 * S.slick);
    vec3 Tx = S.dir - n * dot(S.dir, n);
    Tx = dot(Tx, Tx) > 1e-8 ? normalize(Tx) : normalize(cross(n, vec3(0.0, 1.0, 0.0)));
    vec3 Ty = cross(n, Tx);
    float cV = cos(atan(dot(v, Ty), dot(v, Tx)));
    float F = seaFresnel(max(dot(n, v), 0.0), sqrt(mix(s2.y, s2.x, cV * cV)));
    vec3 skyR = orkSky(n, reflect(-v, n), sun);
    // under broken cloud the sea mirrors the cloud's grey underside as much as the sky (cover: the cloud's
    // share here, and what it reflects up, which it does not send down)
    skyR = mix(skyR, 0.3 * (sunT * max(day, 0.0) * (1.0 - cover.y) + sky), cover.x * 0.8);
    vec3 glint = PI * sunT * seaGlintA(sun, v, n, Tx, Ty, s2) * shadow;
    vec3 sea = col * (1.0 - F) + F * skyR + glint;
    // whitecaps (Monahan & O'Muircheartaigh 1980): the share of the sea that is foam, ~1% at 10 m/s, a fifth in a hurricane
    float foam = clamp(3.84e-6 * pow(S.U, 3.41), 0.0, 0.3);
    sea = mix(sea, 0.45 * (lam * sunT * shadow + sky), foam);
    col = mix(col, sea, wet);
  }
  // glints of glass and rooftops: small mirrors, in points
  if (gl3.x + gl3.y + gl3.z > 0.0) {
    float rv = max(dot(reflect(-sun, n), v), 0.0);
    vec3 g = vec3(1.0, 0.97, 0.9) * gl3.x * pow(rv, 5.0) * 2.5
           + vec3(0.85, 0.88, 0.95) * gl3.y * pow(rv, 14.0) * 0.06
           + vec3(0.9, 0.92, 1.0) * gl3.z * pow(rv, 90.0) * 0.8;
    col += g * sunT * shadow * smoothstep(0.0, 0.1, day);
  }
  // the lights come on in the evening, while the star is still low, not at the edge of the dark
  col += lights * (1.0 - smoothstep(-0.04, 0.25, day));
  col += albedo * shL * max(dot(nl, shD), 0.0);      // the parent's light, on the night side too
  return col;
}

// Rock without air: the Moon's own law, not Lambert. Lommel-Seeliger keeps the disc flat out to
// the limb, and it brightens toward opposition. The terminator is knife-sharp. What the ground
// emits (lava, linear) glows through the night; glow is how much of it shows by day.
vec3 orkRock(vec3 albedo, vec3 emit, float glow, vec3 n, vec3 nl, vec3 sun, vec3 v, vec3 shL, vec3 shD){
  float day = dot(n, sun);
  float mu = max(dot(n, v), 0.0);
  float mu0 = max(dot(nl, sun), 0.0) * smoothstep(0.0, 0.02, day);
  float ls = 2.0 * mu0 / (mu0 + mu + 0.04);
  float g = acos(clamp(dot(sun, v), -1.0, 1.0));               // the phase angle
  float surge = 1.0 + 0.4 * exp(-g * 8.0);
  float L = mix(mu0, ls, 0.75) * surge;
  return albedo * (L + shL * max(dot(nl, shD), 0.0)) + emit * (glow + (1.0 - glow) * (1.0 - smoothstep(-0.1, 0.25, day)));
}

// A giant: Lambert under heavy limb darkening, a touch soft over the terminator (the deck is
// deep), the rings' shadow (shade) across the bands.
vec3 orkGas(vec3 albedo, vec3 n, vec3 sun, vec3 v, float shade, vec3 air, float airK){
  float day = dot(n, sun);
  float mu = max(dot(n, v), 0.0);
  float lam = max((day + 0.04) / 1.04, 0.0);
  return albedo * lam * pow(mu, 0.35) * shade;
}

// A star's disc: its own light, far brighter than anything it lights, darker toward the limb. gain: its
// brightness against a white face in full sunlight (STAR_GAIN for a photograph exposed for the planets: a
// blown-out disc; a chart that wants the photosphere's spots and limb gives a gain near 1).
const float STAR_GAIN = 40.0;
vec3 orkStar(vec3 albedo, vec3 n, vec3 v, float gain){
  float om = 1.0 - max(dot(n, v), 0.0);
  return albedo * (1.0 - 0.32 * om - 0.28 * om * om) * gain;
}
// and a little glow outside the disc (the bloom does the rest); x: past the limb in radii
vec4 orkStarGlow(float x){
  float a = exp(-x * 9.0) * 0.9 + exp(-x * 2.2) * 0.25;
  return vec4(vec3(1.0, 0.96, 0.9) * a * 2.0, a);
}

// A ring sample, lit (premultiplied, rgb linear). rgb, alpha: the particles' albedo and the ring's
// opacity face-on; g: ringGeo's (mu0, mu, phase, lit face); P: the point in the plane, in the
// planet's radii. The planet's shadow is cast along the ray to the star, blurred by its disc.
vec4 orkRingG(vec3 rgb, float alpha, vec4 g, vec3 sun, vec3 P, float gain){
  float tau = -log(1.0 - min(alpha, 0.97)) * 0.6;       // the ring map's opacity is for a thicker sheet than these
  float mu0 = g.x, mu = g.y, ph = g.z;
  float e0 = exp(-tau / mu0), e1 = exp(-tau / mu);
  float I;
  if (g.w > 0.5) {
    I = 0.38 * mu0 / (mu0 + mu) * (1.0 - e0 * e1) * ph;  // single scattering 0.25, a dense ring's multiple scattering the rest
  } else {
    float d = mu0 - mu;
    float tr = abs(d) < 1e-3 ? tau / mu0 * e0 : mu0 / d * (e0 - e1);
    I = 0.38 * tr * ph;
  }
  float t = -dot(P, sun);
  float dmin = t > 0.0 ? length(P + sun * t) : length(P);
  float w = 0.03 * max(t, 0.0) + 0.012;
  float sh = mix(0.06, 1.0, smoothstep(1.0 - w, 1.0 + w, dmin));
  sh *= 1.0 + 0.05 * cos(2.0 * atan(P.y, P.x) + 0.7);
  // I/F to this unit: a Lambert surface of albedo A shows A mu0 and returns I/F = A mu0 / pi
  return vec4(rgb * 0.9 * I * PI * gain * sh, 1.0 - e1);
}
vec4 orkRing(vec3 rgb, float alpha, vec3 sun, vec3 N, vec3 v, vec3 P, float gain){
  return orkRingG(rgb, alpha, ringGeo(sun, N, v), sun, P, gain);
}
`,R=`
uniform vec4 uRingP;          // the ring plane's normal (view), on/off
uniform vec4 uRingR;          // inner, outer (radii), gain, 1 once the ring map is in
uniform sampler2D uRing;
vec4 ringAt(float rr){
  float t = (rr - uRingR.x) / (uRingR.y - uRingR.x);
  return texture(uRing, vec2(t, 0.5));
}
`,ie=`
uniform int uKind;            // 0 star, 1 rock, 2 terrestrial, 3 gas
uniform vec3 uAir;            // the limb colour; 0 for none
uniform vec3 uAirP;           // the air: scale height (radii), amount (1: physical), column (1: an Earth's)
uniform vec3 uFlat;           // the colour until the map arrives
uniform float uTex;           // 1 once the day map is in
uniform float uNightOn;       // 1 once the night map is in
uniform float uCloudMode;     // 0 none, 1 the cloud map (streaming), 2 procedural
uniform float uTime;          // the visitor's seconds: the weather's own clock
uniform float uMie;           // the haze's vertical optical depth
uniform float uGlint;         // how much of the ground is open water, 0: none, 1: from the map
uniform float uNightGain;     // the night map's brightness
uniform float uGlow;          // emissive rock: the share that shows by day; a star: its halo's strength
uniform float uProc;          // procedural surface: -1 none, 0 grey rock, 1 sulphur and lava, 2 ice, 3 dark, 4 bands
uniform float uSeed;
uniform float uDetail;        // 1: the data map and its fine detail (shores, cities)
uniform float uVeil;          // how much a photograph carries the capital now
uniform float uDpr;           // device px per CSS px: lines are sized in CSS px
uniform float uLon0;          // the maps' centre longitude, radians
uniform vec3 uCapB;           // the capital, Orikaia's body frame (y north, z east)
uniform vec3 uAerE;           // the photograph's east and north on the world, same frame
uniform vec3 uAerN;
uniform vec3 uAerial;         // its span (radians), and the dome in it (x, y as fractions)
uniform vec4 uStorm;          // a giant's great storm: longitude, latitude, width, height (0: none)
uniform vec4 uShine;          // planetshine: toward the parent (view), strength
uniform vec3 uShineCol;       // and its colour
uniform vec4 uOvals;          // a string of white ovals: first longitude, latitude, spacing, count
uniform vec3 uBand1, uBand2, uBand3;
uniform mat3 uToBody;         // view → the body's frame
uniform sampler2D uDay, uNight, uClouds, uData, uMask, uWeather, uCloudDetail, uZonal;
uniform float uZonalOn;       // 1 once the giant's zonal-mean colours are in
uniform float uWeatherOn;     // 1 once the weather map is baked
uniform float uCloudDetail1;  // how much of the baked cloud detail a world's clouds take, 0..1
uniform float uCalm;          // 1: an ice giant, smooth and hazy
uniform vec4 uShallow;        // a sea's shallow colour, and how far it shows toward the shores
uniform float uWind;          // the wind over the sea, m/s: how wide the star's glint spreads
uniform float uLights;        // the night's lights, as a long exposure gathers them (see layer.js)
uniform float uEmit;          // what glowing rock emits, against the day's light; a star: its brightness
uniform float uCloudTop;      // the highest cloud tops, in radii
uniform float uCloudW;        // the cloud map's width, texels
uniform float uCloudK;        // how much of the cloud map's cloud there is now (1: all of it)
uniform sampler2D uSea, uLee; // the sea state (wind east/north, films; moves with the weather) and the islands' lee
uniform float uSeaOn;         // 1 once the sea state is baked

// What lies over the ground: the cloud's light (premultiplied) and how much of the ground it hides.
// shadeTerrestrial sets it; the layer lays it over the ground under the air, the air above the tops in front.
vec4 gCloud = vec4(0.0);

// the winds, as radians of longitude a second of the visitor's time: + eastward
float winds(float lat){
  float l = abs(lat);
  return -0.0035 * exp(-pow(l / 0.38, 2.0)) + 0.0055 * exp(-pow((l - 0.82) / 0.26, 2.0)) - 0.002 * smoothstep(1.05, 1.35, l);
}
// How far the weather has been carried round at a latitude. A map carried by winds that differ from latitude to
// latitude is drawn out further every second, and within minutes the cloud lies in rings round the poles (real
// cloud forms and dissolves on its way, a painted map cannot). So the whole of it turns with the mean wind, for
// as long as the page is open, and each latitude's own wind against that carries it only so far before easing
// it back: the first minute is the jets as they are, the cloud never sheared further than after that minute.
const float WIND0 = 0.0015;   // the mean wind, rad/s
const float SHEAR_S = 60.0;   // how long a latitude's own wind carries it, s
float drift(float lat, float time){ return WIND0 * time + (winds(lat) - WIND0) * SHEAR_S * sin(time / SHEAR_S); }
// a giant's jets: the bands slide against each other
float jets(float lat){ return 0.0022 * sin(lat * 9.0) * cos(lat * 0.5) + 0.0012 * exp(-pow(lat / 0.2, 2.0)); }

// The cloud map (full resolution; softer only toward the limb, where it is squeezed and would streak).
// cloudDir: where on the map this point reads, carried by the winds (drift) and a slow wandering warp.
vec3 cloudDir(vec3 nb, float time, out vec3 m, out vec3 w){
  float lat = asin(clamp(nb.z, -1.0, 1.0));
  m = turnLon(nb, -drift(lat, time));
  w = vec3(sin(time * 0.031 + nb.z * 11.0 + nb.y * 5.0), cos(time * 0.027 + nb.x * 9.0 - nb.z * 4.0), 0.0) * 0.006;
  return normalize(m + w);
}

// ---- cloud ------------------------------------------------------------------------------
// the cloud map at a map direction: density, top height (0..1), cirrus. A plain coverage map (a body's
// own) has only R: its tops follow its density and it has no cirrus.
vec3 cloudTap(vec3 q, float blur){
  vec3 f = equiB(uClouds, q, 0.0, blur).rgb;
  return uCloudMode > 1.5 ? vec3(f.r * uCloudK, f.g, f.b * uCloudK) : vec3(f.r * uCloudK, f.r, 0.0);
}
// the baked tile (R fbm, G billows, B fine), scale tiles round the world (an integer: it wraps), without
// the date line's mip seam
vec4 cloudTile(vec3 q, float scale){
  float lon = atan(q.y, q.x), lat = asin(clamp(q.z, -1.0, 1.0));
  vec2 uv = vec2(lon / TAU * scale, lat / TAU * scale);
  vec2 uv2 = vec2((lon < 0.0 ? lon + TAU : lon) / TAU * scale, uv.y);
  vec2 dx = dFdx(uv), dy = dFdy(uv), dx2 = dFdx(uv2), dy2 = dFdy(uv2);
  if (dot(dx2, dx2) + dot(dy2, dy2) < dot(dx, dx) + dot(dy, dy)) { dx = dx2; dy = dy2; }
  return textureGrad(uCloudDetail, uv, dx, dy);
}
// what share of the light a cloud layer of optical depth tau sends back (two-stream, conservative, g ~ 0.85):
// a veil a fifth, a thick deck four fifths and more, a little more when the light comes in low
float cloudR(float tau, float mu0){ float t = 0.15 * tau; return t / (t + 0.75 + 0.75 * mu0); }

struct Cloud { float tau; float a; float top; float ctau; float ca; float lit; float shadow; float relief; };

// The cloud over a point: its optical depth (the map's, broken into billows and wisps by the tile where
// the map's texels would show), how much of the ground it hides, how high its tops stand, the cirrus over
// it; how much of the star reaches its tops past the cloud toward the star (towers shade their lee, and
// near the terminator the shadows run long); and how much of the star gets through to the ground here:
// the cloud where the star's ray crosses the layer, not the cloud overhead, so the shadow falls beside it.
Cloud cloudAt(vec3 nb, vec3 lb, vec3 n, vec3 sun, float day, float mu, float rpx){
  Cloud C;
  C.lit = 1.0; C.shadow = 1.0; C.relief = 1.0;
  vec3 cm, cw;
  vec3 q = cloudDir(nb, uTime, cm, cw);
  float lat = asin(clamp(nb.z, -1.0, 1.0));
  float blur = mix(1.0, 6.0, pow(1.0 - mu, 3.0));          // squeezed toward the limb: softer there, not streaked
  vec3 f = cloudTap(q, blur);
  float dens = f.x;
  // the finer cloud, at three scales, each as the screen resolves it (sampled everywhere: derivatives):
  // the masses' billows, then the cells in them, then single cumulus a few km across
  float texPx = rpx * TAU / uCloudW * mu;                 // screen px per map texel here
  float amt = smoothstep(0.8, 3.0, texPx) * (1.0 - smoothstep(1.0, 1.3, abs(lat))) * uCloudDetail1;
  float amt2 = smoothstep(3.0, 12.0, texPx) * amt;
  float amt3 = smoothstep(12.0, 48.0, texPx) * amt;
  vec4 t1 = cloudTile(q, 24.0), t2 = cloudTile(q, 128.0), t3 = cloudTile(q, 640.0);
  float det = 0.45 * t1.g + 0.3 * t1.r + 0.25 * t1.b;
  det = mix(det, 0.35 * det + 0.65 * (0.6 * t2.g + 0.4 * t2.b), amt2 * 0.7);
  det = mix(det, det * (0.85 + 0.3 * t3.g), amt3);       // the finest scale shapes the tops, it does not shred them
  float edge = 1.0 - smoothstep(0.05, 0.7, dens);
  dens = max(dens * mix(1.0, 0.35 + 1.3 * det, amt) - edge * (1.0 - det) * 0.45 * amt, 0.0);
  // the tops' relief, felt by the light: the billows as a height field over the deck (a few hundred
  // metres to a km or two), its slope from the screen's own derivatives; the lee of each billow turns
  // from the star, and the gaps between them sink into shade
  // (the round billows only: the fine fbm would read as plaster, and light diffused through the cloud
  // softens every slope, so the relief shows at well under its full contrast)
  float billow = mix(t1.g, mix(t2.g, t3.g, amt3 * 0.6), amt2 * 0.8);
  float hb = billow * 0.2 * uCloudTop * smoothstep(0.05, 0.4, dens);
  float pxs = 1.0 / max(rpx, 1.0);                        // radii per pixel
  vec3 tx = normalize(vec3(1.0, 0.0, 0.0) - n * n.x), ty = normalize(vec3(0.0, 1.0, 0.0) - n * n.y);
  vec3 nc = normalize(n - (tx * dFdx(hb) + ty * dFdy(hb)) / pxs);
  float flat0 = max(dot(n, sun), 0.06);
  C.relief = mix(1.0, clamp(max(dot(nc, sun), 0.0) / flat0, 0.0, 2.0), 0.45 * amt2) * mix(1.0, 0.8 + 0.2 * smoothstep(0.15, 0.7, billow), amt);

  C.tau = 50.0 * pow(dens, 1.5);
  float slant = 1.0 / max(mu, 0.12);                       // toward the limb a cloud is seen through its side
  C.a = cloudR(C.tau * sqrt(slant), 0.6);
  C.top = mix(0.25, 1.0, f.y) * uCloudTop;
  C.ctau = 2.5 * f.z;
  C.ca = cloudR(C.ctau * sqrt(slant), 0.6);

  // the star's way along the map from here (the map turns with the winds: at this point by the same angle)
  vec3 lt = lb - nb * dot(lb, nb);
  float ll = length(lt);
  if (ll > 1e-4 && day > -0.12) {
    vec3 lq = turnLon(lt / ll, -drift(lat, uTime));
    float tanE = max(day, 0.0) / ll;                       // the star's height over the horizon, as a slope
    // its own relief: walk toward the star and see whether taller cloud stands in the way
    float occ = 0.0;
    float z0 = C.top * mix(0.55, 0.95, min(dens * 1.5, 1.0));
    float s = 2.0 * TAU / uCloudW;
    for (int i = 0; i < 4; i++) {
      vec3 fk = cloudTap(normalize(q + lq * s), blur * 1.5);
      float topk = mix(0.25, 1.0, fk.y) * uCloudTop * smoothstep(0.02, 0.08, fk.x);
      occ += smoothstep(0.0, 0.3 * uCloudTop, topk - (z0 + s * tanE)) * min(fk.x * 2.0, 1.0);
      s *= 2.2;
    }
    C.lit = exp(-1.2 * occ);
    // the ground: the cloud where the star's ray crosses the layer, half way up
    float off = min(0.5 * uCloudTop / max(tanE, 0.03), 0.08);
    vec3 fg = cloudTap(normalize(q + lq * off), blur * 2.0);
    C.shadow = clamp(1.0 - 0.95 * cloudR(50.0 * pow(fg.x, 1.5), max(day, 0.05)) - 0.3 * cloudR(2.5 * fg.z, 0.5), 0.0, 1.0);
  }
  return C;
}

// The cloud as light: premultiplied, in this unit (a: what of the ground it hides), the cumulus under the
// cirrus. Its tops stand above most of the air, so the star reaches them whiter, and a little past the
// ground's terminator, reddened through the long low path: the orange and pink tops of dusk. Lit by the
// two-stream reflectance of its depth, its relief's shadows, the sky's light, and the forward-scattered
// glow of thin edges against the star (the silver lining); at night by the parent's light, and by the
// cities' glow coming up through it.
vec4 orkCloud(Cloud C, vec3 n, vec3 sun, vec3 v, vec3 glow, vec3 shL, vec3 shD){
  float day = dot(n, sun);
  float cosT = dot(-v, sun);                                // 1: looking toward the star through it
  vec3 sky = skyIrr(day);
  float shine = max(dot(n, shD), 0.0);
  // a top sees the star until it is some sqrt(2h) below the horizon, lit on its side there
  float w = sqrt(2.0 * C.top) + 0.015;
  float muL = max((day + w) / (1.0 + w), 0.0);
  vec3 Ts = sunTrans(1.0 + C.top, day);
  float R = cloudR(C.tau, max(day, 0.05));
  float edge = (1.0 - exp(-0.25 * C.tau)) * exp(-0.06 * C.tau);   // thin enough to glow through
  float fwd = hgp(0.75, cosT) * 0.0795775 * PI * edge;           // the forward lobe, normalised, in this unit
  vec3 cu = Ts * C.lit * muL * (R * C.relief + fwd) + sky * R * 0.9 * mix(1.0, C.relief, 0.3) + shL * shine * R
          + glow * (1.0 - exp(-0.15 * C.tau)) * 0.4;
  // cirrus: ice, higher still, thin and strongly forward-scattering
  float w2 = sqrt(2.0 * uCloudTop) + 0.015;
  float muC = max((day + w2) / (1.0 + w2), 0.0);
  vec3 Tc = sunTrans(1.0 + uCloudTop, day);
  float Rc = cloudR(C.ctau, max(day, 0.05));
  float fc = hgp(0.8, cosT) * 0.0795775 * PI * (1.0 - exp(-C.ctau)) * 0.5;
  vec3 ci = Tc * muC * (Rc + fc) + sky * Rc * 0.9 + shL * shine * Rc;
  return vec4(ci + (1.0 - C.ca) * cu, 1.0 - (1.0 - C.ca) * (1.0 - C.a));
}

// ---- the sea's state --------------------------------------------------------------------
// The wind here and the films on the water: the sea map moves with the weather (its storms are the cloud's
// storms), the lee is fixed to the islands. Finer than the map, gusts and filaments from the baked tile, so
// the glint has the texture of a real one. Without the maps: the body's wind, from the west.
Sea seaAt(vec3 nb, float rpx, float mu){
  Sea S;
  vec3 eb = vec3(-nb.y, nb.x, 0.0);
  eb = dot(eb, eb) > 1e-8 ? normalize(eb) : vec3(0.0, 1.0, 0.0);
  vec3 nN = cross(nb, eb);
  mat3 toView = transpose(uToBody);
  S.dir = toView * eb;
  S.U = uWind;
  S.slick = 0.0;
  vec4 t = cloudTile(nb, 96.0);                    // (sampled everywhere: derivatives)
  if (uSeaOn < 0.5) return S;
  vec3 cm, cw;
  vec3 q = cloudDir(nb, uTime, cm, cw);
  vec4 sm = equiB(uSea, q, 0.0, 1.0);
  vec2 w = (sm.rg - 0.5) * 120.0;                  // east, north, m/s (local east and north survive the zonal drift)
  float lee = equiB(uLee, nb, 0.0, 2.5).r;            // (soft: a wake's edge is a gradient of wind)
  float fine = smoothstep(0.5, 3.0, rpx * TAU / 2048.0 * mu);   // once the map's texels show
  float U = length(w) * (1.0 - 0.8 * lee) * (uWind / 7.0) * mix(1.0, 0.75 + 0.5 * t.b, fine);
  S.U = U;
  if (dot(w, w) > 0.01) S.dir = normalize(toView * (eb * w.x + nN * w.y));
  // the finer filaments only inside the fields the map's films mark (read soft, for their surroundings)
  float ridge = 1.0 - abs(2.0 * t.r - 1.0);
  float field = smoothstep(0.02, 0.15, equiB(uSea, q, 0.0, 10.0).b);
  S.slick = max(sm.b, fine * field * smoothstep(0.9, 0.985, ridge) * smoothstep(6.5, 2.5, U) * 0.8);
  return S;
}

// one cell of a street web: (distance to the nearest street in px, cell tone, distance to the knot in px)
vec3 web(vec2 x, float cellPx){
  vec2 ci = floor(x);
  vec2 f = fract(x);
  float f1 = 8.0, f2 = 8.0;
  vec2 c1 = ci;
  for (int yy = -1; yy <= 1; yy++)
  for (int xx = -1; xx <= 1; xx++) {
    vec2 g = vec2(float(xx), float(yy));
    vec2 cc = mod(ci + g, 1024.0);
    vec2 o = vec2(hash(vec3(cc, 1.0)), hash(vec3(cc, 7.0)));
    vec2 r = g + 0.1 + 0.8 * o - f;
    float dd = dot(r, r);
    if (dd < f1) { f2 = f1; f1 = dd; c1 = cc; } else if (dd < f2) { f2 = dd; }
  }
  return vec3((sqrt(f2) - sqrt(f1)) * 0.5 * cellPx, hash(vec3(c1, 3.0)), sqrt(f1) * cellPx);
}

// ---- a caller's own ground ----------------------------------------------------------
// A world whose ground is the caller's (layer.define's surface: a world that changes as a page scrolls, say)
// gets it from surface(), compiled in here: b and bsun in the detail frame (y north, z east), pxr a pixel in
// radii. Each field starts as the package's own; the light, the air, the cloud and the sea stay the package's.
struct Surface {
  vec3 albedo;    // the ground's colour, display-referred (as a day map holds it)
  vec3 normal;    // the ground's normal for the light, detail frame (b itself: flat)
  float wet;      // open water, 0..1: its sky and its glint
  vec3 lights;    // what glows at night, display-referred (as a night map holds it)
};
/*SURFACE*/

// ---- a world with air -------------------------------------------------------------
// The ground comes from the day map (and, where a data map is given, from its
// shores, built-up land and causeways, carried below the map's resolution by
// noise: coasts keep breaking into finer bays, cities resolve into street webs
// lit white and sodium-orange). The light is orkGround's, the cloud's orkCloud's.
vec3 shadeTerrestrial(vec3 n, vec3 sun, vec3 v, vec3 nb, vec3 lb, float pxr){
  float day = dot(n, sun);
  float oct = clamp(log2(1.0 / (pxr * uDpr) / 3.0), 3.0, 14.0);   // octaves this zoom needs
  float pxPerUnit = 1.0 / (pxr * uDpr);
  vec3 b = vec3(nb.x, nb.z, nb.y);                // the frame the detail is written in: y north, z east
  vec3 bsun = vec3(lb.x, lb.z, lb.y);
  float lon = atan(b.z, b.x);
  float lat = asin(clamp(b.y, -1.0, 1.0));
  vec2 fuv = vec2(lon * cos(lat), lat);
  vec3 dayTex = uTex > 0.5 ? equi(uDay, nb, uLon0).rgb : uFlat;

  float land = 1.0, built = 0.0, lines = 0.0, sub = 0.0, patchW = 0.0, plat = 0.0, core = 0.0;
  float tone = 0.5, street = 0.0, lit = 0.0, sodiumW = 0.0, cv = 0.5;
  vec3 data = vec3(0.0);
  vec3 albedo = dayTex;
  vec3 gl3 = vec3(0.0);

#ifdef DETAIL
  if (uDetail > 0.5) {
    data = equi(uData, nb, uLon0).rgb;               // R ground (0.25 at the shore), G built, B causeways
    // the ground: the map's shore, carried below its resolution by noise
    float texel = TAU / 2048.0;
    sub = clamp(texel / max(pxr, 1e-6) * 0.5, 0.0, 1.0);
    float h = data.r + (fbm(b * 520.0, max(oct - 7.0, 1.0)) - 0.5) * 0.2 * sub;
    land = smoothstep(0.25 - 0.02, 0.25 + 0.02, h);
    built = data.g;
    lines = data.b;

    // the capital's own islands, from the photograph, when the camera is that close
    {
      float cz = dot(b, uCapB);
      vec2 t = vec2(dot(b, uAerE), dot(b, uAerN)) / max(cz, 1e-3);
      vec2 a = vec2(uAerial.y + t.x / uAerial.x, uAerial.z - t.y / uAerial.x * 1.5);
      vec2 e = vec2((a.x - 0.48) / 0.46, (a.y - 0.44) / 0.48);
      patchW = cz > 0.5 ? clamp((1.0 - length(e)) / 0.35, 0.0, 1.0) : 0.0;
      if (patchW > 0.0) {
        float m = texture(uMask, clamp(a, 0.0, 1.0)).r;
        land = mix(land, smoothstep(0.35, 0.65, m), patchW);
        built = mix(built, 0.95 * land, patchW);
        lines *= 1.0 - patchW;
      }
    }
    // a city is not a carpet: parks, water, yards and dark districts break it up
    if (built > 0.0) {
      // the heights stay dark; the towns keep to the coasts and the valleys
      built *= 1.0 - 0.85 * smoothstep(0.62, 0.9, data.r);
      built *= mix(0.25, 1.1, smoothstep(0.36, 0.6, fbm(b * 380.0, clamp(oct - 6.0, 2.0, 5.0))));
    }
    // the capital burns white from orbit; close in, it is streets like any other
    core = smoothstep(0.012, 0.0, distance(b, uCapB)) * smoothstep(1.0 / 6000.0, 1.0 / 1200.0, pxr);

    // blocks and streets, at the finest scales the screen resolves
    float sc = 600.0;
    for (int i = 0; i < 6; i++) {
      float cellPx = pxPerUnit / sc;
      float resolve = smoothstep(2.0, 5.0, cellPx);
      float need = 0.15 + 0.12 * float(i);
      float here = smoothstep(need, need + 0.4, built);
      float avg = here * (0.1 - 0.01 * float(i));
      float line = 0.0;
      if (resolve > 0.0 && here > 0.0 && cellPx < 900.0) {
        vec2 x = fuv * sc + float(i) * 13.1;
        x += 0.4 * vec2(noise(vec3(x * 0.35, 1.0)), noise(vec3(x * 0.35, 5.0))) - 0.2;
        vec3 w = web(x, cellPx);
        float wpx = 0.55 + 0.25 * step(float(i), 1.0);
        float kept = step(0.3, w.y);
        line = exp(-w.x * w.x / (wpx * wpx)) * (0.35 + 0.65 * kept) * 0.8;
        line += exp(-w.z * w.z / 0.8) * 0.5 * w.y;
        // a coarse web on its own reads as crazed glaze: it shows once finer webs are there too
        line *= here * (1.0 - 0.75 * smoothstep(9.0, 30.0, cellPx) * (1.0 - smoothstep(30.0, 120.0, cellPx)));
        tone = mix(tone, w.y, resolve * here);
        street = max(street, line * resolve);
      }
      float contrib = mix(avg, line, resolve);
      lit += contrib;
      if (i < 2) sodiumW += contrib;
      sc *= 3.0;
    }

    // the day: the map's colour, the cities included (their districts are painted
    // there). Only the capital's photographed islands are the shader's own.
    cv = fbm(b * 300.0, max(oct - 6.0, 2.0));
    vec3 concrete = mix(vec3(0.26, 0.26, 0.27), vec3(0.42, 0.41, 0.39), tone);
    vec3 green = mix(vec3(0.06, 0.11, 0.05), vec3(0.1, 0.15, 0.07), cv);
    vec3 ground = mix(green, concrete, clamp(built * 1.15, 0.0, 0.95));
    albedo = mix(dayTex, ground, land * patchW);
    // below the map's resolution: roof to roof the blocks vary, the streets run dark
    float close = sub * smoothstep(0.05, 0.2, built);
    albedo *= mix(1.0, 0.78 + 0.44 * tone, close);
    albedo *= 1.0 - 0.45 * street;
    // the platforms over the sea, close in: decks with seams between them
    plat = (1.0 - land) * smoothstep(0.08, 0.2, built);
    vec2 pg = fract(fuv * 2400.0);
    float seam = smoothstep(0.0, 2.0, min(min(pg.x, 1.0 - pg.x), min(pg.y, 1.0 - pg.y)) * pxPerUnit / 2400.0);
    albedo *= mix(1.0, mix(0.7, 1.0, seam), plat * sub);
    albedo = mix(albedo, vec3(0.6, 0.6, 0.6), lines * 0.75);    // causeways, corridors, the rings
  } else
#endif
#ifdef SURFACE
  {}
#else
  if (uGlint > 0.0) {
    // no data map: the sea is the map's dark blue
    float luma = dot(dayTex, vec3(0.3, 0.55, 0.15));
    land = 1.0 - smoothstep(0.0, 0.07, dayTex.b - max(dayTex.r, dayTex.g)) * (1.0 - smoothstep(0.4, 0.7, luma));
    if (uShallow.w > 0.0 && uTex > 0.5) {
      // a sea is deep in the middle and pale toward its shores: the map's own sea, blurred, says how far from one
      vec3 bl = equiB(uDay, nb, uLon0, 14.0).rgb;
      float seaB = smoothstep(0.0, 0.07, bl.b - max(bl.r, bl.g)) * (1.0 - smoothstep(0.4, 0.7, dot(bl, vec3(0.3, 0.55, 0.15))));
      albedo = mix(dayTex, uShallow.rgb, (1.0 - land) * (1.0 - seaB) * uShallow.w);
    }
  }
#endif
  float wet = (1.0 - land) * (1.0 - plat);

  // relief, felt by the light, on the land only
  vec3 nl = n;
#ifdef SURFACE
  Surface sf = Surface(albedo, b, wet, vec3(0.0));
  surface(b, bsun, pxr, sf);
  albedo = sf.albedo;
  wet = sf.wet;
  vec3 sn = normalize(sf.normal);
  nl = normalize(transpose(uToBody) * vec3(sn.x, sn.z, sn.y));
#else
  if (land > 0.0 && day > -0.2 && (uDetail > 0.5 || pxPerUnit > 90.0)) {      // too small to show relief: not worth the noise
    vec3 t1 = normalize(cross(n, vec3(0.0, 1.0, 0.0)));
    vec3 t2 = cross(n, t1);
    float eps = max(pxr * 1.5, 0.0004);
    float o2 = max(oct - 2.0, 3.0);
    vec3 bx = uToBody * (n + t1 * eps), by = uToBody * (n + t2 * eps);
    float h0 = fbm(b * 40.0, o2);
    float hx = fbm(vec3(bx.x, bx.z, bx.y) * 40.0, o2);
    float hy = fbm(vec3(by.x, by.z, by.y) * 40.0, o2);
    vec2 grad = vec2(hx - h0, hy - h0) / eps;
    nl = normalize(n - (t1 * grad.x + t2 * grad.y) * 0.0025 * (1.0 - built * 0.6));
  }
#endif

  // cloud: what lies over the ground, and how much of the star it lets through to it
  Cloud C;
  C.tau = 0.0; C.a = 0.0; C.top = 0.5 * uCloudTop; C.ctau = 0.0; C.ca = 0.0; C.lit = 1.0; C.shadow = 1.0; C.relief = 1.0;
  if (uCloudMode > 0.5) C = cloudAt(nb, lb, n, sun, day, max(dot(n, v), 0.0), 1.0 / pxr);

  // glints of glass and rooftop water, a point here and there. Each is a soft point
  // in a cell a few pixels across: at one pixel the turning world would land it on a
  // different pixel every frame, and whole districts would sparkle
#ifdef DETAIL
  if (uDetail > 0.5) {
    float cell = max(pxPerUnit / 3.5, 40.0);
    vec3 gg = b * cell;
    vec3 gc = floor(gg);
    float gh = hash(mod(gc, 1024.0) + 3.0);
    vec3 gp = gc + 0.2 + 0.6 * vec3(hash(mod(gc, 1024.0) + 13.0), hash(mod(gc, 1024.0) + 17.0), hash(mod(gc, 1024.0) + 19.0));
    float gd = length(gg - gp) * pxPerUnit / cell;      // px to the point
    // (a glint is one building's glass: it shows only once a pixel is a few hundred metres, not from orbit)
    float spark = step(0.8, gh) * exp(-gd * gd / 1.2) * smoothstep(0.12, 0.45, built) * (1.0 - wet * (1.0 - plat))
                * smoothstep(4000.0, 16000.0, pxPerUnit);
    gl3 = vec3(spark * (0.5 + 0.8 * hash(mod(gc, 1024.0) + 9.0)), smoothstep(0.1, 0.5, built), (1.0 - wet) * step(0.8, tone));
  }
#endif

  // the night: every island lit, the platforms, the causeways as threads. The lights
  // come on in the evening, while the star is still low over the horizon, not at the
  // edge of the dark: full by the terminator, already glowing well before it.
  float night = 1.0 - smoothstep(-0.02, 0.3, day);
  vec3 lights = vec3(0.0);
  if (night > 0.0) {
    vec3 mapLights = uNightOn > 0.5 ? equi(uNight, nb, uLon0).rgb * uNightGain : vec3(0.0);
#ifdef DETAIL
    if (uDetail > 0.5) {
      vec3 sodium = vec3(1.0, 0.68, 0.34);
      vec3 led = vec3(0.88, 0.95, 0.86);
      vec3 webCol = mix(sodium, led, smoothstep(0.55, 0.95, built));
      vec3 l = webCol * (lit - sodiumW) * 0.7 + sodium * sodiumW * 0.8;
      l *= land;
      // platforms close up: lit as blocks, the way a harbour is, some bright, most dim
      float blocks = 0.0;
      float psc = 1600.0;
      for (int j = 0; j < 4; j++) {
        float cellPx = pxPerUnit / psc;
        float res = smoothstep(3.0, 8.0, cellPx) * (1.0 - smoothstep(80.0, 200.0, cellPx));
        if (res > 0.0) {
          vec2 cc = floor(fuv * psc);
          float hb = hash(vec3(mod(cc, 1024.0), 5.0 + float(j)));
          vec2 fc = fract(fuv * psc);
          float rim = min(min(fc.x, 1.0 - fc.x), min(fc.y, 1.0 - fc.y)) * cellPx;
          float inner = smoothstep(0.5, 1.5, rim);
          blocks += res * inner * (step(0.86, hb) * 0.13 + step(0.5, hb) * 0.02);
        }
        psc *= 3.0;
      }
      l += sodium * plat * (0.015 + blocks);
      l += vec3(1.0, 0.6, 0.22) * lines * 0.9;
      l += mix(sodium, vec3(1.0, 0.9, 0.7), core) * 0.25 * core * (0.5 + 0.5 * land);
      l = l * l * 2.2 + l * 0.15;

      // The middle distance, as the station photographs show a lit coast from a few
      // hundred kilometres up: not streets yet, a speckle of point lights thickening
      // into the cities, sodium at the edges, white at the cores. One candidate light
      // per cell; the cells come in fixed sizes, each faded in and out by how large
      // it shows, so the points stay sharp and never swim.
      vec3 speck = vec3(0.0);
      {
        float dens = max(land * built, plat * 0.45);
        float sc2 = 300.0;
        for (int i = 0; i < 7; i++) {
          float k = pxPerUnit / sc2;                 // one cell, in CSS px
          if (k < 2.5) break;
          float w = smoothstep(2.5, 6.0, k) * (1.0 - smoothstep(22.0, 70.0, k));
          if (w > 0.0) {
            vec3 g = b * sc2 + float(i) * 17.0;
            vec3 ci = floor(g);
            vec3 cm = mod(ci, 1024.0);
            vec3 pt = ci + 0.15 + 0.7 * vec3(hash(cm), hash(cm + 11.0), hash(cm + 23.0));
            float dd = length(g - pt) * k;          // px to the candidate
            float keep = step(1.0 - min(dens * 1.3, 0.95), hash(cm + 5.0));
            float size = 1.15 + 0.9 * hash(cm + 7.0);        // under a pixel, a light flickers as it turns
            float bright = exp(-dd * dd / (size * size)) * keep * (0.35 + 0.65 * hash(cm + 31.0));
            vec3 hue = mix(sodium, led, step(0.62, hash(cm + 41.0)) * smoothstep(0.5, 0.9, dens));
            speck += hue * bright * w * 2.6;
          }
          sc2 *= 3.0;
        }
        // the glow of the many lights too small to see one by one
        speck += mix(sodium, vec3(1.0, 0.88, 0.7), smoothstep(0.6, 0.95, dens)) * dens * dens * 0.16;
      }
      // far: the map's own lights; middle: the speckle; close: the street webs
      float texelPx = pxPerUnit * TAU / 2048.0;
      float mapK = 1.0 - smoothstep(2.0, 6.0, texelPx);
      float webK = smoothstep(45.0, 110.0, texelPx);
      l = mix(speck, l, webK);
      l = mix(l, mapLights, mapK);
      // under the photograph, its lights are the capital's: the shader's step back
      l *= 1.0 - uVeil * 0.9 * patchW;
      lights = l;
    } else
#endif
    {
      lights = mapLights;
    }
#ifdef SURFACE
    lights += sf.lights;
#endif
  }
  // linear from here on: the ground as it reflects, the lights as they emit, the cloud over them
  vec3 lightsLin = lin(lights) * uLights;
  vec3 shL = uShineCol * uShine.w;
  float eve = 1.0 - smoothstep(-0.04, 0.25, day);
  if (uCloudMode > 0.5) gCloud = orkCloud(C, n, sun, v, lightsLin * eve, shL, uShine.xyz);
  Sea S = seaAt(nb, 1.0 / pxr, max(dot(n, v), 0.0));
  vec2 cover = vec2(C.a, cloudR(C.tau, 0.5));
  return orkGround(lin(albedo), n, nl, sun, v, wet * uGlint, C.shadow, gl3, lightsLin, S, cover, shL, uShine.xyz);
}

// ---- rock and ice -----------------------------------------------------------------
// Procedural kinds, each its own sort of world: 0 airless grey rock and craters;
// 1 sulphur and lava lakes glowing through the night; 2 ice cut by rust-red
// cracks; 3 a dark moonlet. Or the day map (and a night map of what glows).
vec3 shadeRock(vec3 n, vec3 sun, vec3 v, vec3 nb, float pxr){
  vec3 alb = uFlat;
  vec3 emit = vec3(0.0);
  if (uProc > -0.5) {
    vec3 pv = vec3(nb.y, -nb.z, nb.x);
    vec3 p = pv * 2.6 + vec3(uSeed * 11.0, uSeed * 3.0, 0.0);
    float f = fbm(p, 5.0);
    float f2 = fbm(p * 4.0 + 7.0, 4.0);
    if (uProc < 0.5) {
      alb = mix(vec3(0.30, 0.29, 0.28), vec3(0.56, 0.55, 0.53), f);
      float rim = smoothstep(0.6, 0.63, f2) * (1.0 - smoothstep(0.66, 0.72, f2));
      alb = alb * (1.0 - 0.3 * smoothstep(0.63, 0.7, f2)) + rim * 0.12;
    } else if (uProc < 1.5) {
      alb = mix(vec3(0.62, 0.47, 0.15), vec3(0.88, 0.78, 0.40), f);
      float dark = smoothstep(0.58, 0.68, f2);
      alb = mix(alb, vec3(0.22, 0.12, 0.05), dark * 0.75);
      emit = vec3(1.0, 0.33, 0.06) * smoothstep(0.7, 0.76, f2) * 1.4;
    } else if (uProc < 2.5) {
      alb = mix(vec3(0.76, 0.80, 0.85), vec3(0.94, 0.95, 0.97), f);
      float crack = 1.0 - smoothstep(0.0, 0.035, abs(fbm(p * 1.6 + 3.0, 4.0) - 0.5));
      alb = mix(alb, vec3(0.58, 0.40, 0.30), crack * 0.55);
    } else {
      alb = vec3(0.34, 0.32, 0.29) * (0.7 + 0.6 * f);
    }
  } else {
    if (uTex > 0.5) alb = equi(uDay, nb, uLon0).rgb;
    if (uNightOn > 0.5) emit = equi(uNight, nb, uLon0).rgb * uNightGain;
  }
  // relief: the ground's own bumps, felt by the light (not worth it on a disc a few dozen px wide)
  vec3 nl = n;
  if (pxr < 1.0 / 50.0 && dot(n, sun) > -0.15) {
    vec3 t1 = normalize(cross(n, vec3(0.0, 1.0, 0.0)));
    vec3 t2 = cross(n, t1);
    float eps = 0.004;
    vec3 b1 = uToBody * (n + t1 * eps), b2 = uToBody * (n + t2 * eps);
    vec3 q0 = vec3(nb.y, -nb.z, nb.x) * 24.0, q1 = vec3(b1.y, -b1.z, b1.x) * 24.0, q2 = vec3(b2.y, -b2.z, b2.x) * 24.0;
    float h0 = fbm(q0, 5.0);
    vec2 grad = vec2(fbm(q1, 5.0) - h0, fbm(q2, 5.0) - h0) / eps;
    nl = normalize(n - (t1 * grad.x + t2 * grad.y) * 0.006 * smoothstep(0.0, 0.35, n.z));   // not at the limb, where it only frizzes
  }
  return orkRock(lin(alb), lin(emit) * uEmit, uGlow, n, nl, sun, v, uShineCol * uShine.w, uShine.xyz);
}

// ---- a giant ----------------------------------------------------------------------
vec3 shadeGas(vec3 n, vec3 sun, vec3 v, vec3 nb, float shade, float pxr){
  vec3 alb = uFlat;
  float glat = asin(clamp(nb.z, -1.0, 1.0));
  float jv = jets(glat);
  vec3 nd = nb;
  if (uProc > 3.5) {
    // bands along the equator, stirred; the cloud deck turns about the pole
    vec3 gs = vec3(nb.y, -nb.z, nb.x);
    float lat = gs.y;
    float lon = atan(gs.x, gs.z);
    float storm = 0.0;
    float turb;
    if (uStorm.z > 0.0) {
      // the great oval storm in the south, and its swirl
      float dLon = lon - uStorm.x;
      dLon -= TAU * floor((dLon + PI) / TAU);
      vec2 so = vec2(dLon / uStorm.z, (lat - uStorm.y) / uStorm.w);
      storm = exp(-dot(so, so) * 1.6);
      float swirl = atan(so.y, so.x) + length(so) * 3.0;
      turb = fbm(vec3(gs.x * 2.0, gs.y * 16.0, gs.z * 2.0) + vec3(cos(swirl), sin(swirl), 0.0) * storm * 0.5, 4.0);
    } else {
      turb = fbm(vec3(gs.x * 2.0, gs.y * 16.0, gs.z * 2.0), 4.0);
    }
    float bb = lat * 7.0 + (turb - 0.5) * 0.9;
    alb = mix(uBand1, uBand2, smoothstep(0.25, 0.75, 0.5 + 0.5 * sin(bb * 3.1)));
    alb = mix(alb, uBand3, smoothstep(0.55, 0.9, sin(bb * 1.3 + 1.0)) * 0.6);
    if (uStorm.z > 0.0) {
      alb = mix(alb, vec3(0.30, 0.40, 0.66), smoothstep(0.25, 0.8, storm) * 0.75);
      alb = mix(alb, vec3(0.88, 0.91, 0.97), smoothstep(0.08, 0.25, storm) * (1.0 - smoothstep(0.25, 0.5, storm)) * 0.6);
    }
    if (uOvals.w > 0.5) {
      // and a string of white ovals
      float ovals = 0.0;
      for (int i = 0; i < 8; i++) {
        if (float(i) >= uOvals.w) break;
        float ol = lon - (uOvals.x + float(i) * uOvals.z);
        ol -= TAU * floor((ol + PI) / TAU);
        vec2 od = vec2(ol / 0.07, (lat - uOvals.y) / 0.035);
        ovals += exp(-dot(od, od) * 1.2);
      }
      alb = mix(alb, vec3(0.94, 0.95, 0.98), clamp(ovals, 0.0, 1.0) * 0.8);
    }
  } else if (uTex > 0.5) {
    // the bands stream against each other, as jets do
    nd = turnLon(nb, -uTime * jv * (1.0 - 0.9 * uCalm));
    // the band map is painted, and mottled along every band: low-pass it along the latitude circles (its mean colour at this
    // latitude, taken once at load) so that the bands stay and the mottling goes; a little of the local colour is kept
    vec3 loc = equiB(uDay, nd, uLon0, 2.2).rgb;
    vec3 zm = uZonalOn > 0.5 ? texture(uZonal, vec2(0.5, 0.5 - glat / PI)).rgb : loc;
    alb = mix(zm, loc, 0.2);
    if (uCalm > 0.5) {
      // the map, blurred, and pulled toward its own mean: a hazy, almost uniform ball
      vec3 soft = equiB(uDay, nd, uLon0, 7.0).rgb, mean = equiB(uDay, nd, uLon0, 90.0).rgb;
      alb = mix(mean, soft, 0.45);
    }
  }
  float rpx = 1.0 / pxr;
  if (rpx > 28.0) {
    // the weather map, drifted by this latitude's own rate; it is stored as (brightness, warmth, pole) * 0.8 + 0.5
    vec3 wm = equi(uWeather, turnLon(nb, -uTime * jv * 4.0), 0.0).rgb;
    float amt = smoothstep(28.0, 70.0, rpx) * uWeatherOn;
    float wx = (wm.r - 0.5) * 1.25, wy = (wm.g - 0.5) * 1.25;
    amt *= mix(1.0, 0.18, uCalm);                           // an ice giant is nearly featureless
    alb *= 1.0 + wx * amt * 0.8;
    alb += vec3(0.04, 0.015, -0.05) * wy * amt * 0.5;
    alb = mix(alb, alb * vec3(0.7, 0.78, 0.92), wm.b * amt);
  }
  vec3 gas = orkGas(lin(alb), n, sun, v, shade, uAir, uAirP.z * (1.0 + uCalm));
  if (uCalm > 0.5) {
    // methane haze: heavy limb darkening and a haze over the limb
    float hz = pow(1.0 - max(dot(n, v), 0.0), 2.4);
    gas = mix(gas * (1.0 - 0.35 * hz), lin(uAir) * 0.5 * max(dot(n, sun) + 0.05, 0.0), hz * 0.5);
  }
  return gas;
}

// ---- the entry point ----------------------------------------------------------------
// One world's light at one point of its disc (scene-linear, alpha 1).
// n: the surface normal in view space; sun: toward the star, view; v: toward the
// viewer; nb: the normal in the body's frame; pxr: one device px, in radii, here;
// shade: other shadows on it (the rings').
vec3 planetColor(vec3 n, vec3 sun, vec3 v, vec3 nb, float pxr, float shade){
  // KIND, when defined, is the one kind this program draws: the others are not compiled in
  // (a software or mobile GPU runs both sides of a branch it cannot prove uniform)
  vec3 lb = normalize(uToBody * sun);
#if !defined(KIND) || KIND == 0
  if (uKind == 0) return orkStar(lin(uTex > 0.5 ? equi(uDay, nb, uLon0).rgb : uFlat), n, v, uEmit);
#endif
#if !defined(KIND) || KIND == 1
  if (uKind == 1) return shadeRock(n, sun, v, nb, pxr) * shade;
#endif
#if !defined(KIND) || KIND == 2
  if (uKind == 2) return shadeTerrestrial(n, sun, v, nb, lb, pxr) * shade;
#endif
#if !defined(KIND) || KIND == 3
  return shadeGas(n, sun, v, nb, shade, pxr);
#else
  return vec3(0.0);
#endif
}

// How much of the planet's light a ring in the planet's own plane takes: 1 where
// nothing shades it. p: a point on the ball, in radii, view space; sun: toward the star.
float ringTauAt(float rr){ return (rr > uRingR.x && rr < uRingR.y) ? ringAt(rr).a : 0.0; }
float ringShadow(vec3 p, vec3 sun, float pxr_inv){
  if (uRingP.w < 0.5) return 1.0;
  float den = dot(sun, uRingP.xyz);
  if (abs(den) < 1e-4) return 1.0;
  float s = -dot(p, uRingP.xyz) / den;               // along the ray to the star, to the ring's plane
  if (s <= 0.0) return 1.0;
  float rr = length(p + sun * s);
  float w = 0.03 * s + 0.01;                         // the star's disc blurs the shadow's edge, radially
  float a = w * pxr_inv > 1.5 ? 0.5 * (ringTauAt(rr - 0.5 * w) + ringTauAt(rr + 0.5 * w)) : ringTauAt(rr);   // blur only where the blur spans pixels
  return max(pow(1.0 - min(a, 0.97), 1.0 / max(abs(den), 0.05)), 0.08);   // the light that gets through, on the slant
}
`,z=k+A+M+L,ae=z+R,oe=ae+ie,se=`
precision highp float;
${A}
in vec3 position;           // the quad's corners, -1..1
uniform vec2 uRes;          // the target, device px
uniform vec3 uDisc;         // centre x, y (device px, y down), radius (device px)
uniform float uFrame;       // the quad's half-size, in radii (rings and air reach past the disc)
uniform vec3 uSun;
uniform vec4 uRingP;
out vec2 vP;                // in radii, y down
flat out vec4 vG;           // the ring's light, once
void main(){
  vG = ringGeo(normalize(uSun), uRingP.xyz, vec3(0.0, 0.0, 1.0));
  vP = position.xy * uFrame;
  vec2 px = uDisc.xy + vP * uDisc.z;
  gl_Position = vec4(px.x / uRes.x * 2.0 - 1.0, 1.0 - px.y / uRes.y * 2.0, 0.0, 1.0);
}`,ce=`
precision highp float;
precision highp int;
in vec2 vP;
flat in vec4 vG;
uniform vec3 uDisc;
uniform vec3 uSun;          // toward the star, view
uniform float uAlpha;
${oe}
out vec4 frag;
void main(){
  float d2 = dot(vP, vP);
  float d = sqrt(d2);
  float pxr = 1.0 / uDisc.z;                    // a pixel, in radii
  vec3 sun = normalize(uSun);
  vec3 v = vec3(0.0, 0.0, 1.0);
  float edge = smoothstep(1.0, 1.0 - 1.5 * pxr, d);
  // the ball, anti-aliased over what is behind it: the air beyond the limb, and the ring behind it
  vec4 ball = vec4(0.0);
  if (d < 1.0) {
    vec3 n = vec3(vP, sqrt(max(1.0 - d2, 0.0)));
    vec3 nb = uToBody * n;
#if !defined(KIND) || KIND == 3
    float shade = ringShadow(n, sun, 1.0 / pxr);
#else
    float shade = 1.0;
#endif
    vec3 ground = planetColor(n, sun, v, nb, pxr, shade);
    vec4 cl = gCloud;                            // the cloud over it (premultiplied; a world with air)
    vec3 col;
    if (uKind >= 2 && uAirP.y > 0.0 && uAtmT.w > 0.5) {
      // the air dims the ground and adds its own light; the cloud sees only the air above its tops
      vec3 T, La, Ta;
      vec4 air = orkAir(vec3(vP, 0.0), -v, -n.z, sun, uAirP.y, 1.0 + 0.7 * uCloudTop, T, La, Ta);
      col = (air.rgb + T * ground) * (1.0 - cl.a) + La * cl.a + Ta * cl.rgb;
    } else col = ground * (1.0 - cl.a) + cl.rgb;
    ball = vec4(col, 1.0) * edge;
  }
  vec4 under = vec4(0.0);
  if (uKind >= 2 && uAirP.y > 0.0 && uAtmT.w > 0.5 && d > 1.0 - 1.5 * pxr) {
    // the air past the limb (and under the limb's own anti-aliased edge)
    vec3 T, La, Ta;
    under = orkAir(vec3(vP * max(d, 1.0) / max(d, 1e-4), 0.0), -v, 1e6, sun, uAirP.y, 0.0, T, La, Ta);
  }
#if !defined(KIND) || KIND == 0
  if (uKind == 0 && uGlow > 0.0 && d > 1.0 - 1.5 * pxr) {
    // a star's halo, as a lens scatters it round a disc it cannot hold (light only: it hides nothing)
    vec4 g = orkStarGlow(max(d - 1.0, 0.0));
    under = vec4(g.rgb * uGlow * uEmit * 0.5, 0.0);
  }
#endif
  vec4 front = vec4(0.0);
#if !defined(KIND) || KIND == 3
  if (uRingP.w > 0.5 && abs(uRingP.z) > 1e-3) {
    float zr = -(vP.x * uRingP.x + vP.y * uRingP.y) / uRingP.z;
    vec3 P = vec3(vP, zr);
    float rr = length(P);
    float zb = sqrt(max(1.0 - d2, 0.0));
    if (rr > uRingR.x && rr < uRingR.y) {
      vec4 s = ringAt(rr);
      vec4 r = orkRingG(lin(s.rgb), s.a, vG, sun, P, uRingR.z);
      if (d >= 1.0 || zr > zb) front = r;                  // beside the ball, or in front of it
      else under = r + under * (1.0 - r.a);                // behind it: the ball's soft edge lets it show
    }
  }
#endif
  vec4 outc = ball + under * (1.0 - ball.a);
  outc = front + outc * (1.0 - front.a);
  if (outc.a <= 0.0005 && dot(outc.rgb, vec3(1.0)) <= 1e-6) discard;
  frag = outc * uAlpha;
}`,B=`
precision highp float;
in vec3 position;           // a triangle that covers the screen
out vec2 vUv;
void main(){ vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }`,le=`
precision highp float;
in vec2 vUv;
uniform sampler2D tSrc;
uniform vec2 uTexel;        // one texel of the source
uniform float uKaris;
out vec4 frag;
vec3 tap(vec2 o){ return texture(tSrc, vUv + o * uTexel).rgb; }
float kw(vec3 c){ return 1.0 / (1.0 + dot(c, vec3(0.2126, 0.7152, 0.0722))); }
void main(){
  vec3 a = tap(vec2(-2.0, 2.0)), b = tap(vec2(0.0, 2.0)), c = tap(vec2(2.0, 2.0));
  vec3 d = tap(vec2(-2.0, 0.0)), e = tap(vec2(0.0, 0.0)), f = tap(vec2(2.0, 0.0));
  vec3 g = tap(vec2(-2.0, -2.0)), h = tap(vec2(0.0, -2.0)), i = tap(vec2(2.0, -2.0));
  vec3 j = tap(vec2(-1.0, 1.0)), k = tap(vec2(1.0, 1.0)), l = tap(vec2(-1.0, -1.0)), m = tap(vec2(1.0, -1.0));
  vec3 col;
  if (uKaris > 0.5) {
    vec3 g0 = (j + k + l + m) * 0.25, g1 = (a + b + d + e) * 0.25, g2 = (b + c + e + f) * 0.25;
    vec3 g3 = (d + e + g + h) * 0.25, g4 = (e + f + h + i) * 0.25;
    float w0 = kw(g0) * 0.5, w1 = kw(g1) * 0.125, w2 = kw(g2) * 0.125, w3 = kw(g3) * 0.125, w4 = kw(g4) * 0.125;
    col = (g0 * w0 + g1 * w1 + g2 * w2 + g3 * w3 + g4 * w4) / (w0 + w1 + w2 + w3 + w4);
  } else {
    col = e * 0.125 + (a + c + g + i) * 0.03125 + (b + d + f + h) * 0.0625 + (j + k + l + m) * 0.125;
  }
  frag = vec4(max(col, 0.0), 1.0);
}`,ue=`
precision highp float;
in vec2 vUv;
uniform sampler2D tSrc;
uniform vec2 uTexel;
out vec4 frag;
vec3 tap(vec2 o){ return texture(tSrc, vUv + o * uTexel).rgb; }
void main(){
  vec3 s = tap(vec2(0.0)) * 4.0;
  s += (tap(vec2(-1.0, 0.0)) + tap(vec2(1.0, 0.0)) + tap(vec2(0.0, -1.0)) + tap(vec2(0.0, 1.0))) * 2.0;
  s += tap(vec2(-1.0, -1.0)) + tap(vec2(1.0, -1.0)) + tap(vec2(-1.0, 1.0)) + tap(vec2(1.0, 1.0));
  frag = vec4(s / 16.0, 1.0);
}`,de=`
varying vec2 vUv;
void main(){ vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }`,fe=`
#include <common>
#include <dithering_pars_fragment>
uniform sampler2D tHdr;
uniform sampler2D tBloom;
uniform float uBloom;       // the share of light the lens scatters
uniform float uLevels;      // the bloom's levels, each a full copy of the light
varying vec2 vUv;
void main(){
  vec4 h = texture2D(tHdr, vUv);
  vec3 b = uLevels > 0.0 ? texture2D(tBloom, vUv).rgb / uLevels : h.rgb;
  gl_FragColor = vec4(mix(h.rgb, b, uBloom), clamp(h.a, 0.0, 1.0));
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  #include <dithering_fragment>
}`,V=`
vec3 dirOf(float lat, float lon){ return vec3(cos(lat) * cos(lon), cos(lat) * sin(lon), sin(lat)); }
// value noise sits on an axis-aligned lattice, which on a sphere shows as meridians and parallels wherever a
// field is thresholded: masks read it turned off every axis
vec3 tilt(vec3 p){ return mat3(0.8, 0.36, -0.48, -0.6, 0.48, -0.64, 0.0, 0.8, 0.6) * p; }
// The i-th storm of a weather (16 in all; the first three tropical): its centre, radius (rad), hemisphere
// (+1 north), how hard it winds the cloud, and a number of its own.
void stormAt(int i, float seed, out vec3 c, out float R, out float hemi, out bool tropical, out float K, out float h){
  float fi = float(i) + seed * 17.0;
  tropical = i < 3;
  hemi = hash(vec3(fi, 1.0, 2.0)) < 0.5 ? -1.0 : 1.0;
  float la = hemi * (tropical ? mix(0.2, 0.36, hash(vec3(fi, 3.0, 1.0))) : mix(0.66, 1.1, hash(vec3(fi, 3.0, 1.0))));
  c = dirOf(la, hash(vec3(fi, 5.0, 1.0)) * TAU);
  R = tropical ? mix(0.05, 0.08, hash(vec3(fi, 7.0, 1.0))) : mix(0.18, 0.32, hash(vec3(fi, 7.0, 1.0)));
  h = hash(vec3(fi, 9.0, 1.0));
  K = (tropical ? 6.0 : 2.1) * mix(0.75, 1.2, h);
}
// The general circulation at a latitude, (east, north) in m/s: the trades blowing toward the equator, the
// doldrums and the calm of the subtropical highs between, the westerlies, the polar easterlies.
vec2 circulation(float lat){
  float a = abs(lat), s = sign(lat);
  float u = -8.0 * exp(-pow((a - 0.24) / 0.13, 2.0)) + 10.0 * exp(-pow((a - 0.86) / 0.2, 2.0)) - 4.0 * smoothstep(1.1, 1.35, a);
  float v = -s * 2.5 * exp(-pow((a - 0.22) / 0.14, 2.0)) + s * 1.5 * exp(-pow((a - 0.8) / 0.2, 2.0));
  return vec2(u, v);
}
`,pe=`
precision highp float;
${k}
${V}
uniform vec2 uSize;
uniform float uSeed;
out vec4 frag;

// (the cells need a better hash than the core's, which degenerates into a lattice over whole regions; Dave
// Hoskins' hash without sine. The core's stays as it is for everything placed on the ground.)
vec3 hash3(vec3 p){
  p = fract(p * vec3(0.1031, 0.1030, 0.0973));
  p += dot(p, p.yxz + 33.33);
  return fract((p.xxy + p.yxx) * p.zyx);
}
// distance to the nearest of a jittered lattice of points: cells and billows
float worley(vec3 p){
  vec3 i = floor(p), f = fract(p);
  float d = 8.0;
  for (int z = -1; z <= 1; z++)
  for (int y = -1; y <= 1; y++)
  for (int x = -1; x <= 1; x++) {
    vec3 g = vec3(float(x), float(y), float(z));
    vec3 r = g + hash3(i + g) - f;
    d = min(d, dot(r, r));
  }
  return sqrt(d);
}
float billows(vec3 p){ return 0.6 * (1.0 - worley(p)) + 0.3 * (1.0 - worley(p * 2.03)) + 0.1 * (1.0 - worley(p * 4.07)); }
vec3 rotAround(vec3 p, vec3 a, float ang){ float c = cos(ang), s = sin(ang); return p * c + cross(a, p) * s + a * dot(a, p) * (1.0 - c); }

void main(){
  vec2 uv = gl_FragCoord.xy / uSize;
  float lon = (uv.x - 0.5) * TAU, lat = (0.5 - uv.y) * PI;
  vec3 p = dirOf(lat, lon);
  vec3 sd = vec3(uSeed * 7.31, uSeed * 3.17, uSeed * 5.53);

  // ---- the storms: each turns the air about its centre, the more the nearer the centre, so the cloud winds
  // into spiral arms. Lows turn counter-clockwise in the north, clockwise in the south (the pattern turns with
  // the air: the domain the other way). The first three are tropical: small, tight, with an eye.
  vec3 q = p;
  float storm = 0.0, eye = 0.0, wall = 0.0;
  for (int i = 0; i < 16; i++) {
    vec3 c; float R, hemi, K, hs; bool tropical;
    stormAt(i, uSeed, c, R, hemi, tropical, K, hs);
    float x = acos(clamp(dot(q, c), -1.0, 1.0)) / R;
    q = rotAround(q, c, -hemi * K * exp(-x * x));
    float xp = acos(clamp(dot(p, c), -1.0, 1.0)) / R;
    storm = max(storm, exp(-xp * xp * 1.3) * (tropical ? 1.0 : 0.85));
    if (tropical) {
      eye = max(eye, exp(-pow(xp / 0.07, 2.0)));
      wall = max(wall, exp(-pow((xp - 0.13) / 0.05, 2.0)));
    }
  }

  // ---- the climate: how much of the sky is cloud, by latitude (the zones meander: the jets wave)
  vec3 pt = tilt(p);
  vec3 wr = vec3(fbm(pt * 1.3 + sd + 40.0, 3.0), fbm(pt * 1.3 + sd + 47.0, 3.0), fbm(pt * 1.3 + sd + 53.0, 3.0)) - 0.5;
  float lw = lat + wr.x * 0.22 + 0.05 * sin(lon * 3.0 + wr.y * 4.0);
  float itcz = exp(-pow((lw - 0.09) / 0.075, 2.0));
  float subtrop = exp(-pow((abs(lw) - 0.43) / 0.12, 2.0));
  float track = exp(-pow((abs(lw) - 0.93) / 0.17, 2.0));
  float polar = smoothstep(1.15, 1.45, abs(lat));
  float regional = fbm(pt * 1.7 + wr * 1.2 + sd + 3.0, 4.0) - 0.5;
  float cov = 0.50 + 0.28 * itcz - 0.28 * subtrop + 0.22 * track + 0.10 * polar + 0.36 * storm + 0.38 * regional;

  // ---- the shapes: drawn out east-west by the winds, warped like flow, billowy
  vec3 zq = vec3(q.xy, q.z * 2.3);
  vec3 zt = tilt(zq);
  vec3 w = vec3(fbm(zt * 2.2 + sd, 4.0), fbm(zt * 2.2 + sd + 17.3, 4.0), fbm(zt * 2.2 + sd + 31.7, 4.0)) - 0.5;
  vec3 b = zq * 3.4 + w * 1.0 + sd;
  float shape = fbm(b, 7.0);
  // the billows wound less than the masses: a storm turns its cloud shield, not every cell in it
  vec3 bq = vec3(mix(p, q, 0.45).xy, mix(p, q, 0.45).z * 2.3) * 3.4 + w * 1.0 + sd;
  float bill = billows(bq * 7.0 + w * 2.0);
  float n = clamp((shape - (bill * 0.32 - 0.06)) / (1.0 - (bill * 0.32 - 0.06)), 0.0, 1.0);    // Perlin-Worley
  float dens = clamp((n - (1.0 - cov)) / 0.32, 0.0, 1.0);
  // thicker toward the middle of a mass, broken at its edges
  dens = dens * dens * (3.0 - 2.0 * dens);
  dens *= mix(0.55, 1.15, fbm(b * 3.1 + 7.0, 4.0));

  // ---- the subtropical decks: low stratocumulus, from afar a grey-white sheet; its cells (closed: a little
  // brighter in each; open: rings round clear centres) show as texture here, as single cells only close in
  float deck = subtrop * smoothstep(0.48, 0.68, fbm(pt * 2.4 + wr * 1.5 + sd + 9.0, 5.0));
  float F1 = worley(p * 70.0 + sd + w * 3.0);
  float openCells = smoothstep(0.5, 0.68, fbm(pt * 5.0 + wr * 2.0 + sd + 21.0, 4.0));
  float closedSheet = 0.30 + 0.14 * (1.0 - smoothstep(0.2, 0.75, F1));
  float openSheet = 0.26 * smoothstep(0.25, 0.65, F1);
  float sheet = mix(closedSheet, openSheet, openCells) * (0.75 + 0.5 * fbm(pt * 18.0 + sd + 2.0, 4.0));
  float deckK = smoothstep(0.03, 0.55, deck);
  dens = mix(dens, max(dens, sheet * deckK), deckK);

  // ---- convection: the towers of the intertropical band, round bright clusters
  float conv = itcz * smoothstep(0.6, 0.74, fbm(q * 20.0 + sd + 5.0, 5.0));
  dens = max(dens, conv * 1.05);

  // ---- the tropical cyclones: a clear eye in a wall of the thickest cloud
  dens = max(dens * (1.0 - eye), wall * 1.0);

  // ---- how high: decks low, the masses mid, towers and storm cores high
  float top = clamp(0.18 + 0.42 * dens + 0.4 * max(conv, max(wall, storm * dens)), 0.0, 1.0);
  top = mix(top, 0.12, deck * (1.0 - dens) * 0.8);

  // ---- cirrus: thin ice drawn far out along the jets, over the storm tracks and spreading from the towers
  vec3 cq = vec3(q.xy, q.z * 7.0);
  float ci = fbm(cq * 4.2 + w * 2.4 + sd + 50.0, 6.0);
  float cirrus = smoothstep(0.55, 0.8, ci) * (0.25 + 0.6 * track + 0.5 * itcz + 0.6 * storm);
  cirrus = max(cirrus, conv * 0.7);
  frag = vec4(clamp(dens, 0.0, 1.0), top, clamp(cirrus, 0.0, 1.0), 1.0);
}`,me=`
precision highp float;
${k}
${V}
uniform vec2 uSize;
uniform float uSeed;
out vec4 frag;
void main(){
  vec2 uv = gl_FragCoord.xy / uSize;
  float lon = (uv.x - 0.5) * TAU, lat = (0.5 - uv.y) * PI;
  vec3 p = dirOf(lat, lon);
  vec3 east = vec3(-sin(lon), cos(lon), 0.0);
  vec3 north = cross(p, east);
  vec3 sd = vec3(uSeed * 7.31, uSeed * 3.17, uSeed * 5.53);
  vec3 pt = tilt(p);

  vec2 ci = circulation(lat);
  vec3 wind = east * ci.x + north * ci.y;
  // gusts and fronts: a wandering wind of a few m/s over the mean, and its strength in patches
  vec3 g = vec3(fbm(pt * 3.0 + sd, 4.0), fbm(pt * 3.0 + sd + 11.0, 4.0), fbm(pt * 3.0 + sd + 23.0, 4.0)) - 0.5;
  wind += (g - p * dot(g, p)) * 9.0;
  wind *= 0.6 + 0.8 * fbm(pt * 7.0 + sd + 31.0, 5.0);

  // the storms' own winds: strongest at the radius of maximum wind, calm in a tropical eye
  for (int i = 0; i < 16; i++) {
    vec3 c; float R, hemi, K, h; bool tropical;
    stormAt(i, uSeed, c, R, hemi, tropical, K, h);
    float x = acos(clamp(dot(p, c), -1.0, 1.0)) / R;
    if (x > 4.0) continue;
    vec3 t = cross(c, p);
    float tl = length(t);
    if (tl < 1e-6) continue;
    t /= tl;
    vec3 inward = normalize(c - p * dot(c, p));
    float rm = tropical ? 0.15 : 0.5;
    float vmax = tropical ? mix(35.0, 55.0, h) : mix(14.0, 22.0, h);
    float prof = (x / rm) * exp(1.0 - x / rm);
    wind += hemi * vmax * prof * t + vmax * prof * 0.3 * inward;
  }
  float U = length(wind);

  // the films: filaments drawn out by the flow, only where the wind is too light to break them
  vec3 sw = vec3(fbm(pt * 8.0 + sd + 5.0, 4.0), fbm(pt * 8.0 + sd + 9.0, 4.0), fbm(pt * 8.0 + sd + 13.0, 4.0)) - 0.5;
  float ridge = 1.0 - abs(2.0 * fbm(pt * 20.0 + sw * 3.5 + sd + 61.0, 5.0) - 1.0);
  // (films come in fields, not everywhere the wind is light: a few percent of the sea)
  float field = smoothstep(0.55, 0.7, fbm(pt * 4.0 + sw * 1.5 + sd + 71.0, 4.0));
  float slick = smoothstep(0.86, 0.97, ridge) * smoothstep(6.5, 2.5, U) * field;
  frag = vec4(dot(wind, east) / 120.0 + 0.5, dot(wind, north) / 120.0 + 0.5, slick, 1.0);
}`,he=`
precision highp float;
${k}
${V}
uniform vec2 uSize;
uniform sampler2D uLand;      // the body's data map: R the ground, 0.25 at the shore
uniform float uLon0;          // its centre longitude
out vec4 frag;
float landAt(vec3 q){
  float lon = atan(q.y, q.x), lat = asin(clamp(q.z, -1.0, 1.0));
  return smoothstep(0.2, 0.3, textureLod(uLand, vec2(fract((lon - uLon0) / TAU + 0.5), 0.5 - lat / PI), 0.0).r);
}
void main(){
  vec2 uv = gl_FragCoord.xy / uSize;
  float lon = (uv.x - 0.5) * TAU, lat = (0.5 - uv.y) * PI;
  vec3 p = dirOf(lat, lon);
  vec3 east = vec3(-sin(lon), cos(lon), 0.0);
  vec3 north = cross(p, east);
  vec2 ci = circulation(lat);
  vec3 w = east * ci.x + north * ci.y;
  w = length(w) > 0.5 ? normalize(w) : east;
  vec3 side = cross(p, w);
  // walk upwind: the nearer the land, the calmer; the wake widens as it runs out (some 12 degrees each side)
  // and fills in again from its edges
  float lee = 0.0;
  for (int k = 1; k <= 18; k++) {
    float fk = float(k);
    float d = 0.0025 * pow(fk, 1.4);
    float fall = 1.0 - (fk - 1.0) / 18.0;
    vec3 q = normalize(p - w * d);
    float l = landAt(q);
    for (int j = 1; j <= 3; j++) {
      float o = d * 0.07 * float(j);
      float wj = 1.0 - 0.25 * float(j);
      l = max(l, wj * max(landAt(normalize(q + side * o)), landAt(normalize(q - side * o))));
    }
    lee = max(lee, l * fall * fall);
  }
  frag = vec4(lee, landAt(p), 0.0, 1.0);
}`,H=e=>typeof document<`u`&&document.hidden?setTimeout(()=>e(performance.now()),0):requestAnimationFrame(e),U=e=>typeof document<`u`&&document.hidden?e:2;function W(){let e=new r;return e.setAttribute(`position`,new c([-1,-1,0,3,-1,0,-1,3,0],3)),e}function G(e,t,n,{repeat:r=!1}={}){let a=new o(e,t,n,C,D);return a.colorSpace=v,a.wrapS=a.wrapT=r?T:i,a.magFilter=d,a.minFilter=f,a.generateMipmaps=!0,a.needsUpdate=!0,a}function ge(e){let t=2048,n=1024,r=new O(t,n,{type:D,depthBuffer:!1,generateMipmaps:!0,minFilter:f,magFilter:d,wrapS:T,wrapT:i});r.texture.colorSpace=v;let a=new w({glslVersion:l,vertexShader:B,fragmentShader:`
precision highp float;
${k}
${j}
uniform vec2 uSize;
out vec4 frag;
void main(){
  vec2 uv = gl_FragCoord.xy / uSize;
  float lon = (uv.x - 0.5) * TAU, lat = (0.5 - uv.y) * PI;
  vec3 p = vec3(cos(lat) * cos(lon), cos(lat) * sin(lon), sin(lat));
  vec4 w = gasWeather(p, lat, 200.0, 0.0);
  frag = vec4(clamp(w.x * 0.8 + 0.5, 0.0, 1.0), clamp(w.y * 0.8 + 0.5, 0.0, 1.0), clamp(w.z, 0.0, 1.0), 1.0);
}`,uniforms:{uSize:{value:[t,n]}},depthTest:!1,depthWrite:!1}),o=new m(W(),a);o.frustumCulled=!1;let s=e.getRenderTarget();return e.setRenderTarget(r),e.render(o,new x),e.setRenderTarget(s),a.dispose(),o.geometry.dispose(),r.texture}function _e(){let e=4096,t=new Uint8Array(e*4),n=e=>{let t=Math.sin(e*127.1+311.7)*43758.5453;return t-Math.floor(t)},r=(e,t)=>{let r=Math.floor(e),i=e-r,a=i*i*(3-2*i);return n(r+t)*(1-a)+n(r+1+t)*a},i=(e,t,n)=>{let r=Math.min(Math.max((n-e)/(t-e),0),1);return r*r*(3-2*r)};for(let n=0;n<e;n++){let a=(n+.5)/e,o=.5*r(a*140,1)+.3*r(a*420,7)+.2*r(a*1300,13),s,c;if(a<.2)s=.1+.2*o+.06*r(a*60,3),c=[.62,.6,.58];else if(a<.57){let e=(a-.2)/.37;s=.7+.28*(o-.2)+.08*Math.sin(e*40),c=[.99,.96,.91],s*=1-.7*Math.exp(-(((a-.37)/.004)**2))-.6*Math.exp(-(((a-.47)/.003)**2))}else a<.63?(s=.05+.05*o+.25*Math.exp(-(((a-.597)/.004)**2)),c=[.6,.58,.56]):(s=.52+.3*(o-.2)+.1*r(a*900,21),c=[.92,.91,.9],s*=1-.95*Math.exp(-(((a-.865)/.009)**2))-.9*Math.exp(-(((a-.945)/.003)**2)));let l=.5*r(a*1500,41)+.3*r(a*2600,47)+.2*r(a*420,53)-.5;s*=1+.35*l,c=c.map(e=>e*(1+.1*l)),s*=i(0,.012,a)*(1-i(.975,1,a)),s=Math.min(Math.max(s,0),.97),t.set([c[0],c[1],c[2],s].map(e=>Math.min(Math.max(e*255,0),255)),n*4)}return G(t,e,1)}function ve(){let e=/* @__PURE__ */ new Uint8Array(1048576),t=(e,t,n)=>{let r=Math.sin(e*127.1+t*311.7+n*74.7)*43758.5453;return r-Math.floor(r)},n=(e,t)=>(e%t+t)%t,r=(e,r,i,a)=>{let o=e*i,s=r*i,c=Math.floor(o),l=Math.floor(s),u=o-c,d=s-l,f=u*u*(3-2*u),p=d*d*(3-2*d),m=t(n(c,i),n(l,i),a),h=t(n(c+1,i),n(l,i),a),g=t(n(c,i),n(l+1,i),a),_=t(n(c+1,i),n(l+1,i),a);return(m*(1-f)+h*f)*(1-p)+(g*(1-f)+_*f)*p},i=(e,t,n,i,a)=>{let o=0,s=.5,c=0,l=n;for(let n=0;n<i;n++)o+=s*r(e,t,l,a+n),c+=s,s*=.5,l*=2;return o/c},a=(e,r,i,a)=>{let o=e*i,s=r*i,c=Math.floor(o),l=Math.floor(s),u=9;for(let e=-1;e<=1;e++)for(let r=-1;r<=1;r++){let d=n(c+r,i),f=n(l+e,i),p=c+r+t(d,f,a),m=l+e+t(d,f,a+5);u=Math.min(u,Math.hypot(p-o,m-s))}return Math.min(u,1)};for(let t=0;t<512;t++)for(let n=0;n<512;n++){let r=(n+.5)/512,o=(t+.5)/512,s=(t*512+n)*4,c=i(r,o,6,5,1),l=.15*(1-a(r,o,22,3))+.85*i(r,o,10,4,9),u=i(r,o,28,4,21);e[s]=c*255,e[s+1]=Math.min(Math.max((l-.15)*1.5,0),1)*255,e[s+2]=u*255,e[s+3]=255}return G(e,512,512,{repeat:!0})}function ye(e,t=()=>{}){let n=G(new Uint8Array([0,0,0,255]),1,1);n.generateMipmaps=!1,n.minFilter=d;let r=/* @__PURE__ */ new Map,a=/* @__PURE__ */ new Map,o=(t,n,r,a,o,s,c=()=>!0)=>{let u=new O(r,a,{type:D,depthBuffer:!1,generateMipmaps:!0,minFilter:f,magFilter:d,wrapS:T,wrapT:i});u.texture.colorSpace=v;let h=new w({glslVersion:l,vertexShader:B,fragmentShader:n,uniforms:{uSize:{value:[r,a]},...o},depthTest:!1,depthWrite:!1}),g=new m(W(),h);g.frustumCulled=!1;let _=new x,y=a/s,b=0,S=()=>{if(!c()){H(S);return}let n=e.getRenderTarget();for(let t=0,n=U(s);t<n&&b<s;t++,b++)u.viewport.set(0,b*y,r,y),u.scissor.set(0,b*y,r,y),u.scissorTest=!0,e.setRenderTarget(u),e.render(g,_);e.setRenderTarget(n);let i=e.properties.get(h).currentProgram?.diagnostics;i&&!i.runnable?(console.warn(`[planet] bake failed`,i.fragmentShader?.log||i.programLog),h.dispose(),g.geometry.dispose(),u.dispose(),t.failed=!0,t.ready=!0,p.onLoad()):b<s?H(S):(u.viewport.set(0,0,r,a),u.scissorTest=!1,h.dispose(),g.geometry.dispose(),t.dropped?u.dispose():(t.tex=u.texture,t.target=u,t.ready=!0,p.onLoad()))};return H(S),t},s,c,u,p={black:n,onLoad:t,cloudDetail(){return u??(u=ve())},ring(){return c??(c=_e())},weather(){if(s===void 0)try{s=ge(e)}catch(e){console.warn(`[planet] no weather map`,e),s=null}return s},get weatherReady(){return!!s},sea(e=0,t=2048){let r=`sea:${e}:${t}`;if(a.has(r))return a.get(r);let i={tex:n,ready:!1,key:r};return a.set(r,i),o(i,me,t,t/2,{uSeed:{value:e}},4)},release(e){e?.key&&a.get(e.key)===e&&(a.delete(e.key),e.ready?(e.target?.dispose(),e.tex=n,e.ready=!1):e.dropped=!0)},lee(e,t=0,r=1024){let i=`lee:${e?.url??``}:${t}:${r}`;if(a.has(i))return a.get(i);let s={tex:n,ready:!1};return a.set(i,s),o(s,he,r,r/2,{uLand:{get value(){return e.tex}},uLon0:{value:t}},4,()=>e.ready)},clouds(t=0,r=4096){let o=`${t}:${r}`;if(a.has(o))return a.get(o);let s={tex:n,ready:!1,key:o};a.set(o,s);let c=r,u=r/2,h=u/16,g=new O(c,u,{type:D,depthBuffer:!1,generateMipmaps:!0,minFilter:f,magFilter:d,wrapS:T,wrapT:i});g.texture.colorSpace=v,g.texture.anisotropy=Math.min(4,e.capabilities.getMaxAnisotropy());let _=new w({glslVersion:l,vertexShader:B,fragmentShader:pe,uniforms:{uSize:{value:[c,u]},uSeed:{value:t}},depthTest:!1,depthWrite:!1}),y=new m(W(),_);y.frustumCulled=!1;let b=new x,S=0,C=()=>{let t=e.getRenderTarget();for(let t=0,n=U(16);t<n&&S<16;t++,S++)g.viewport.set(0,S*h,c,h),g.scissor.set(0,S*h,c,h),g.scissorTest=!0,e.setRenderTarget(g),e.render(y,b);e.setRenderTarget(t);let n=e.properties.get(_).currentProgram?.diagnostics;n&&!n.runnable?(console.warn(`[planet] cloud bake failed`,n.fragmentShader?.log||n.programLog),_.dispose(),y.geometry.dispose(),g.dispose(),s.failed=!0,s.ready=!0,p.onLoad()):S<16?H(C):(g.viewport.set(0,0,c,u),g.scissorTest=!1,_.dispose(),y.geometry.dispose(),s.dropped?g.dispose():(s.tex=g.texture,s.target=g,s.ready=!0,p.onLoad()))};return H(C),s},get(t,{mip:a=!0,clamp:o=!1,aniso:s=0,zonal:c=!1,nearest:l=!1}={}){if(!t)return null;if(r.has(t))return r.get(t);let u={tex:n,ready:!1,url:t};r.set(t,u);let m=new Image;return m.decoding=`async`,m.onload=()=>{let t=new E(m);if(t.flipY=!1,t.colorSpace=v,t.premultiplyAlpha=!1,t.wrapS=o?i:T,t.wrapT=i,t.magFilter=l?h:d,t.minFilter=l?h:a?f:d,t.generateMipmaps=a&&!l,t.anisotropy=Math.min(s||1,e.capabilities.getMaxAnisotropy()),t.needsUpdate=!0,c)try{let e=document.createElement(`canvas`);e.width=m.naturalWidth,e.height=m.naturalHeight;let t=e.getContext(`2d`,{willReadFrequently:!0});t.drawImage(m,0,0);let n=t.getImageData(0,0,e.width,e.height).data,r=new Uint8Array(e.height*4);for(let t=0;t<e.height;t++){let i=0,a=0,o=0;for(let r=0;r<e.width;r++){let s=(t*e.width+r)*4;i+=n[s],a+=n[s+1],o+=n[s+2]}r.set([i/e.width,a/e.width,o/e.width,255],t*4)}let i=G(r,1,e.height);i.generateMipmaps=!1,i.minFilter=d,u.zonal=i}catch(e){console.warn(`[planet] no zonal mean`,e)}e.initTexture(t),u.tex=t,u.ready=!0,p.onLoad()},m.onerror=()=>console.warn(`[planet] map missing`,t),m.src=t,u}};return p}var K=Math.PI/180,q=e=>{let t=Math.hypot(e[0],e[1],e[2])||1;return[e[0]/t,e[1]/t,e[2]/t]},J=(e,t)=>[e[1]*t[2]-e[2]*t[1],e[2]*t[0]-e[0]*t[2],e[0]*t[1]-e[1]*t[0]],Y=(e,t)=>e[0]*t[0]+e[1]*t[1]+e[2]*t[2];function be(e,t,n=0,r=0){let i=e*K,a=t*K-r,o=[Math.cos(i)*Math.cos(a),Math.cos(i)*Math.sin(a),Math.sin(i)],s=[-Math.sin(a),Math.cos(a),0],c=J(o,s),l=n*K,u=Math.cos(l),d=Math.sin(l),f=[0,1,2].map(e=>u*s[e]-d*c[e]),p=[0,1,2].map(e=>-d*s[e]-u*c[e]);return[...f,...p,...o]}var xe=e=>[e[2],e[5],e[8]];function Se(e,t,n,r){let i=e*K,a=[-Math.sin(i),Math.cos(i)],o=Math.sqrt(1-t*t),s=q([o*a[0],o*a[1],-t]),c=q([1-s[0]*s[0],-s[0]*s[1],-s[0]*s[2]]),l=J(s,c),u=[Y(c,r),Y(l,r),Y(s,r)],d=Math.atan2(u[1],u[0])-n[1]*K,f=Math.cos(d),p=Math.sin(d),m=[c[0]*f+l[0]*p,c[1]*f+l[1]*p,c[2]*f+l[2]*p],h=[-c[0]*p+l[0]*f,-c[1]*p+l[1]*f,-c[2]*p+l[2]*f],g=s;return[m[0],h[0],g[0],m[1],h[1],g[1],m[2],h[2],g[2]]}function Ce(e,t){let n=e*K,r=Math.sqrt(1-t*t);return q([-r*Math.sin(n),r*Math.cos(n),-t])}var we=e=>[0,1,2].flatMap(t=>[e[t*3],e[t*3+2],e[t*3+1]]);function X(e,t,n){return 2/3*e*t*n*n}var Te=[.175,.41,1],Ee=[.35,.6,1],De=.265,Oe=[.0195,.025,.0025];function ke(e){let{H:t,k:n}=e.atm;if(!(n>0)||!(t>0))return null;let r=Math.max(...e.air,1e-4),i=e.air.map((e,t)=>e/r/Ee[t]),a=Te.map((e,t)=>e*i[t]*i[t]),o=Math.max(...a),s=t*.15,c=t*15/8,l=e.mie*n/s;return{R:[...a.map(e=>e/o*De*n/t),t],M:[l,l/.9,s,.8],O:[...Oe.map(t=>t*e.ozone*n/c),t*25/8],T:[1+t*12.5,c,e.groundAlbedo,1]}}var Ae=(e,t)=>new O(e,t,{type:u,format:C,depthBuffer:!1,stencilBuffer:!1,generateMipmaps:!1,minFilter:d,magFilter:d,wrapS:i,wrapT:i}),je=/* @__PURE__ */ new WeakMap;function Me(e,t,n){let r=je.get(e);r||(r=/* @__PURE__ */ new Map,je.set(e,r));let i=JSON.stringify(t);if(r.has(i))return r.get(i);let a={uAtmR:{value:t.R},uAtmM:{value:t.M},uAtmO:{value:t.O},uAtmT:{value:t.T},uTrans:{value:n},uMs:{value:n},uIrr:{value:n},uSize:{value:[1,1]}},o=new m(W());o.frustumCulled=!1;let s=new x,c=e.getRenderTarget(),u=(t,n,r)=>{let i=Ae(n,r);return o.material=new w({glslVersion:l,vertexShader:B,fragmentShader:t,uniforms:a,depthTest:!1,depthWrite:!1,blending:_}),a.uSize.value=[n,r],e.setRenderTarget(i),e.render(o,s),o.material.dispose(),i.texture},d=u(P,256,64);a.uTrans.value=d;let f=u(F,32,32);a.uMs.value=f;let p=u(I,64,1);e.setRenderTarget(c),o.geometry.dispose();let h={trans:d,ms:f,irr:p};return r.set(i,h),h}var Ne={star:0,rock:1,terrestrial:2,gas:3},Pe={rock:0,lava:1,ice:2,dark:3,bands:4},Fe={terrestrial:{col:[.35,.6,1],H:8.5/6371,k:1,mie:.03},gas:{col:[.35,.55,1],H:.004,k:1,mie:0},rock:{col:[0,0,0],H:.002,k:0,mie:0},star:{col:[0,0,0],H:.002,k:0,mie:0}};function Ie(e){let t=e.kind??`terrestrial`,n=Fe[t]??Fe.rock,r=e.atm??{},i=e.air===null?[0,0,0]:e.air??n.col,a=r.H??(e.radiusKm?(r.scaleKm??8.5)/e.radiusKm:r.thick?r.thick*.32:n.H),o=r.k??n.k;i[0]+i[1]+i[2]===0&&(o=0);let s=t===`terrestrial`&&Math.abs(i[0]-.35)+Math.abs(i[1]-.6)+Math.abs(i[2]-1)<.05,c=e.radiusKm?(e.cloudTopKm??12)/e.radiusKm:a*1.5;return{kind:t,k:Ne[t],mie:e.mie??n.mie,maps:e.maps??{},flat:e.flat??[.3,.3,.3],air:i,atm:{H:a,k:o,amount:r.amount??1},ozone:e.ozone??+!!s,groundAlbedo:e.groundAlbedo??.1,cloudTop:c,cloudSeed:e.cloudSeed??e.seed??0,cloudRes:e.cloudRes??4096,proc:e.proc?Pe[e.proc]:-1,seed:e.seed??0,cloud:!!e.cloud,albedo:e.albedo??.45,shine:e.shine??[.62,.72,.92],cloudDetail:e.cloudDetail??1,calm:+!!e.calm,shallow:e.shallow??[0,0,0,0],glint:e.glint??1,nightGain:e.nightGain??1.9,glow:e.glow??0,emit:e.emit??(t===`star`?40:4),wind:e.wind??7,frame:e.frame??null,storm:e.storm??[0,0,0,0],ovals:e.ovals??[0,0,0,0],bands:e.bands??[[.58,.68,.86],[.8,.84,.92],[.36,.46,.68]],rings:e.rings??null,surface:e.surface??null}}function Le(){let e=e=>({value:e});return{uRes:e([1,1]),uDisc:e([0,0,1]),uFrame:e(1),uSun:e([0,0,1]),uAlpha:e(1),uRingP:e([0,0,1,0]),uRingR:e([1,2,1,0]),uRing:e(null),uKind:e(2),uAir:e([0,0,0]),uAirP:e([.001,1,0]),uFlat:e([.3,.3,.3]),uTex:e(0),uNightOn:e(0),uCloudMode:e(0),uTime:e(0),uMie:e(0),uGlint:e(1),uNightGain:e(1.9),uGlow:e(0),uProc:e(-1),uSeed:e(0),uDetail:e(0),uVeil:e(0),uDpr:e(1),uLon0:e(0),uCapB:e([0,0,1]),uAerE:e([1,0,0]),uAerN:e([0,1,0]),uAerial:e([1,.5,.5]),uStorm:e([0,0,0,0]),uShine:e([0,0,1,0]),uShineCol:e([0,0,0]),uOvals:e([0,0,0,0]),uBand1:e([0,0,0]),uBand2:e([0,0,0]),uBand3:e([0,0,0]),uToBody:e(new p),uDay:e(null),uNight:e(null),uClouds:e(null),uData:e(null),uMask:e(null),uWeather:e(null),uCloudDetail:e(null),uZonal:e(null),uZonalOn:e(0),uWeatherOn:e(0),uCloudDetail1:e(1),uCalm:e(0),uShallow:e([0,0,0,0]),uWind:e(7),uLights:e(1),uEmit:e(4),uCloudTop:e(.002),uCloudW:e(4096),uCloudK:e(1),uTrans:e(null),uMs:e(null),uIrr:e(null),uSea:e(null),uLee:e(null),uSeaOn:e(0),uAtmR:e([0,0,0,1]),uAtmM:e([0,0,1,.8]),uAtmO:e([0,0,0,0]),uAtmT:e([1.02,1,.1,0])}}function Re(t,n,r=null){let i=Le();if(r){for(let[e,t]of Object.entries(r.uniforms??{}))i[e]={value:t};for(let e of Object.keys(r.maps??{}))i[e]={value:null}}return new w({glslVersion:l,vertexShader:se,fragmentShader:r?ce.replace(`/*SURFACE*/`,r.glsl):ce,defines:{KIND:t,...n?{DETAIL:1}:{},...r?{SURFACE:1}:{}},uniforms:i,transparent:!0,depthTest:!1,depthWrite:!1,side:s,blending:a,blendEquation:e,blendSrc:y,blendDst:b,blendSrcAlpha:y,blendDstAlpha:b})}function Z(e,t,n=4){if(t.tex)return t.tex;let r=t.maps;return t.tex={day:e.get(r.day,{aniso:n,zonal:t.k===3}),night:e.get(r.night,{aniso:n}),clouds:r.clouds?e.get(r.clouds):t.cloud?e.clouds(t.cloudSeed,t.cloudRes):null,data:e.get(r.data),mask:e.get(r.mask,{mip:!1,clamp:!0}),detail:r.clouds||t.cloud||t.k===2&&t.glint>0?{tex:e.cloudDetail(),ready:!0}:null,ring:r.ring??t.rings?.tex?e.get(r.ring??t.rings?.tex):t.rings?{tex:e.ring(),ready:!0}:null},t.k===2&&t.glint>0&&(t.tex.sea=e.sea(t.cloudSeed),t.tex.lee=t.tex.data?e.lee(t.tex.data,t.frame?t.frame.lon0*K:0):null),t.surfTex=Object.entries(t.surface?.maps??{}).map(([t,r])=>{let i=typeof r==`string`?{url:r}:r;return[t,e.get(i.url,{aniso:n,nearest:!!i.nearest})]}),t.tex}function ze(e,t,n,r,i){let a=Z(t,n),o=e=>+!!e?.ready,s=n.frame;e.uKind.value=n.k,e.uAir.value=n.air,e.uAirP.value=[n.atm.H,n.atm.amount,n.atm.k],e.uFlat.value=n.flat,e.uTex.value=o(a.day),e.uNightOn.value=o(a.night),e.uCloudMode.value=a.clouds?.ready&&!a.clouds.failed?n.maps.clouds?1:2:0,e.uCloudW.value=a.clouds?.tex?.image?.width||2048,e.uCloudK.value=r.clouds??1,e.uCloudTop.value=n.cloudTop;let c=n.airP,l=n.airTables;e.uAtmR.value=c?.R??[0,0,0,1],e.uAtmM.value=c?.M??[0,0,1,.8],e.uAtmO.value=c?.O??[0,0,0,0],e.uAtmT.value=c?.T??[1.02,1,.1,0],e.uTrans.value=l?.trans??t.black,e.uMs.value=l?.ms??t.black,e.uIrr.value=l?.irr??t.black,e.uSea.value=a.sea?.tex??t.black,e.uLee.value=a.lee?.tex??t.black,e.uSeaOn.value=a.sea?.ready&&!a.sea.failed?1:0,e.uTime.value=i.time,e.uMie.value=n.mie,e.uCalm.value=n.calm,e.uCloudDetail1.value=n.cloudDetail,e.uShallow.value=n.shallow;let u=i.shine;e.uShine.value=u?[...u.dir,u.k]:[0,0,1,0],e.uShineCol.value=u?.col??[0,0,0],e.uGlint.value=n.glint,e.uNightGain.value=n.nightGain,e.uGlow.value=n.glow,e.uEmit.value=n.emit,e.uWind.value=n.wind,e.uLights.value=i.lights,e.uProc.value=n.proc,e.uSeed.value=n.seed,e.uDetail.value=a.data&&s?1:0,e.uVeil.value=r.veil??0,e.uDpr.value=r.dpr??1,e.uLon0.value=s?s.lon0*K:0,e.uCapB.value=s?.capB??[0,0,1],e.uAerE.value=s?.aerE??[1,0,0],e.uAerN.value=s?.aerN??[0,1,0],e.uAerial.value=s?.aerial??[1,.5,.5],e.uStorm.value=n.storm,e.uOvals.value=n.ovals,e.uBand1.value=n.bands[0],e.uBand2.value=n.bands[1],e.uBand3.value=n.bands[2],e.uToBody.value.fromArray(r.toBody);let d=n.rings;d&&r.ring?(e.uRingP.value=[...q(r.ring),1],e.uRingR.value=[d.inner,d.outer,d.gain??1,1]):e.uRingP.value=[0,0,1,0],e.uZonal.value=a.day?.zonal??t.black,e.uZonalOn.value=+!!a.day?.zonal,e.uCloudDetail.value=a.detail?.tex??t.black;let f=n.k===3&&t.weatherReady?t.weather():null;e.uWeather.value=f??t.black,e.uWeatherOn.value=+!!f,e.uDay.value=a.day?.tex??t.black,e.uNight.value=a.night?.tex??t.black,e.uClouds.value=a.clouds?.tex??t.black,e.uData.value=a.data?.tex??t.black,e.uMask.value=a.mask?.tex??t.black,e.uRing.value=a.ring?.tex??t.black;for(let[t,r]of n.surfTex)e[t].value=r.tex;if(n.surface&&r.surface)for(let[t,n]of Object.entries(r.surface))e[t]&&(e[t].value=n);e.uDisc.value=[r.cx,r.cy,r.r],e.uSun.value=q(r.sun),e.uAlpha.value=r.alpha??1;let p=!!(r.ring&&n.rings);e.uFrame.value=p?Math.max(n.rings.outer*1.02,1.15):c?Math.max(c.T[0]+n.atm.H,1.02):n.k===0&&n.glow>0?3.2:1.02}var Q=(e,t)=>new O(e,t,{type:u,format:C,depthBuffer:!1,stencilBuffer:!1,minFilter:d,magFilter:d,wrapS:i,wrapT:i,generateMipmaps:!1});function Be(e,{exposure:r=1.6,bloom:i=.05,lights:a=.3,tone:o=`neutral`}={}){let s;try{s=new re({canvas:e,alpha:!0,premultipliedAlpha:!0,antialias:!1,depth:!1,stencil:!1,powerPreference:`high-performance`})}catch{return null}let c=s.getContext();if(!s.extensions.has(`EXT_color_buffer_float`)&&!s.extensions.has(`EXT_color_buffer_half_float`))return s.dispose(),null;let u=!1;s.debug.onShaderError=(e,t,n,r)=>{u=!0,console.warn(`[planet] no planet shader`,e.getShaderInfoLog(r)||e.getShaderInfoLog(n)||e.getProgramInfoLog(t))},s.setPixelRatio(1),s.setClearColor(0,0),s.autoClear=!1,s.toneMapping=o===`agx`?n:g,s.outputColorSpace=ee;let d=new x(-1,1,1,-1,0,1),f=new S(2,2),p=W(),h=new te,v=()=>{},y=ye(s,()=>v()),b=/* @__PURE__ */ new Map,C=/* @__PURE__ */ new Map;{let e=new m(f,Re(2,!1));e.frustumCulled=!1;let t=Q(1,1);if(s.setRenderTarget(t),s.render(e,d),s.setRenderTarget(null),t.dispose(),e.material.dispose(),u)return s.dispose(),null}let T=1,E=1,D=Q(1,1),O=[],k=new w({glslVersion:l,vertexShader:B,fragmentShader:le,uniforms:{tSrc:{value:null},uTexel:{value:[1,1]},uKaris:{value:0}},depthTest:!1,depthWrite:!1,blending:_}),A=new w({glslVersion:l,vertexShader:B,fragmentShader:ue,uniforms:{tSrc:{value:null},uTexel:{value:[1,1]}},depthTest:!1,depthWrite:!1,blending:t,transparent:!0}),j=new ne({vertexShader:de,fragmentShader:fe,uniforms:{tHdr:{value:null},tBloom:{value:null},uBloom:{value:i},uLevels:{value:0}},depthTest:!1,depthWrite:!1,blending:_,toneMapped:!0,dithering:!0}),M=new m(p,k);M.frustumCulled=!1;let N=(e,t)=>{M.material=e,s.setRenderTarget(t),s.render(M,d)},P=()=>{D.setSize(T,E),O.forEach(e=>e.dispose()),O=[];let e=T>>1,t=E>>1;for(;O.length<6&&Math.min(e,t)>=8;)O.push(Q(e,t)),e>>=1,t>>=1},F=(e,t)=>{if(!e.parent)return null;let n=t.find(t=>t.id===e.parent),r=n&&b.get(n.id);if(!r)return null;let i=n.cx-e.cx,a=n.cy-e.cy,o=e.parentZ??n.r*2,s=Math.hypot(i,a,o)||1,c=[i/s,a/s,o/s],l=q(e.sun),u=.5*(1-(c[0]*l[0]+c[1]*l[1]+c[2]*l[2])),d=Math.min(n.r/s,.35);return{dir:c,k:X(r.albedo,u,d),col:r.shine}},I=e=>{e.airP===void 0&&(e.airP=ke(e),e.airTables=e.airP?Me(s,e.airP,y.black):null)},L=e=>window.requestIdleCallback?requestIdleCallback(e,{timeout:500}):setTimeout(e,50),R={exposure:r,bloom:i,lights:a,tone:o,get gl(){return c},get renderer(){return s},get targets(){return{hdr:D,mips:O,scene:h,camera:d,meshes:C,bodies:b,tc:y}},set onLoad(e){v=e},define(e,t){let n=Ie(t);n.detail=!!(n.maps.data&&n.frame),b.set(e,n);let r=C.get(e);r&&r.material.dispose();let i=new m(f,Re(n.k,n.detail,n.k===2?n.surface:null));i.frustumCulled=!1,C.set(e,i)},setAir(e,{air:t,k:n,H:r,mie:i}={}){let a=b.get(e);if(!a)return;t&&(a.air=t),n!==void 0&&(a.atm.k=a.air[0]+a.air[1]+a.air[2]>0?n:0),r!==void 0&&(a.atm.H=r),i!==void 0&&(a.mie=i);let o=ke(a);JSON.stringify(o)!==JSON.stringify(a.airP)&&(a.airP=o,a.airTables=o?Me(s,o,y.black):null)},forget(e){let t=b.get(e);t?.tex&&(t.maps.clouds||y.release(t.tex.clouds),y.release(t.tex.sea))},prepare(e){let t=e.map(e=>[e,b.get(e)]).filter(([,e])=>e),n=[];t.forEach(([,e])=>n.push(()=>{Z(y,e),I(e)})),t.some(([,e])=>e.k===3)&&n.push(()=>y.weather()),t.forEach(([e,t])=>n.push(()=>{let n=C.get(e);if(!n)return;ze(n.material.uniforms,y,t,{cx:.5,cy:.5,r:4,sun:[0,0,1],toBody:[1,0,0,0,1,0,0,0,1],ring:t.rings?[0,1,0]:null},{time:0,lights:R.lights,shine:null}),n.material.uniforms.uRes.value=[1,1];let r=Q(1,1);s.setRenderTarget(r),s.render(n,d),s.setRenderTarget(null),r.dispose()}));let r=()=>{let e=n.shift();e&&(e(),L(r))};L(r)},ready(e){let t=b.get(e);if(!t)return!1;let n=Z(y,t);return(!t.maps.day||n.day.ready)&&t.surfTex.every(([,e])=>e?.ready)},allReady(e){let t=b.get(e);return t?Object.values(Z(y,t)).every(e=>!e||e.ready)&&t.surfTex.every(([,e])=>e?.ready):!1},resize(e,t,n){let r=Math.max(1,Math.round(e*n)),i=Math.max(1,Math.round(t*n));r===T&&i===E&&O.length||(T=r,E=i,s.setSize(T,E,!1),P())},clear(){s.setRenderTarget(null),s.clear()},draw(e,t=0){e.some(e=>b.get(e.id)?.k===3)&&y.weather(),h.clear(),e.forEach((n,r)=>{let i=b.get(n.id),a=C.get(n.id);!i||!a||(n.alpha??1)<=.002||(I(i),ze(a.material.uniforms,y,i,n,{time:t,lights:R.lights,shine:n.shine===void 0?F(n,e):n.shine}),a.material.uniforms.uRes.value=[T,E],a.renderOrder=r,h.add(a))}),s.setRenderTarget(D),s.clear(),s.render(h,d);let r=R.bloom>0?O.length:0,i=D;for(let e=0;e<r;e++)k.uniforms.tSrc.value=i.texture,k.uniforms.uTexel.value=[1/i.width,1/i.height],k.uniforms.uKaris.value=+(e===0),N(k,O[e]),i=O[e];for(let e=r-1;e>0;e--)A.uniforms.tSrc.value=O[e].texture,A.uniforms.uTexel.value=[1/O[e].width,1/O[e].height],N(A,O[e-1]);s.toneMappingExposure=R.exposure;let a=R.tone===`agx`?n:g;s.toneMapping!==a&&(s.toneMapping=a,j.needsUpdate=!0),j.uniforms.tHdr.value=D.texture,j.uniforms.tBloom.value=r?O[0].texture:D.texture,j.uniforms.uBloom.value=r?R.bloom:0,j.uniforms.uLevels.value=r,s.setRenderTarget(null),s.clear(),N(j,null)}};return R}var $=Math.PI/180,Ve=Object.freeze({kind:`terrestrial`,flat:[5/255,14/255,33/255],radiusKm:5e3,atm:{scaleKm:10},cloud:!0,cloudSeed:18,frame:{lon0:139.7,capB:((e,t)=>[Math.cos(e*$)*Math.cos(t*$),Math.sin(e*$),Math.cos(e*$)*Math.sin(t*$)])(35.6,139.7),aerE:[-.64679,0,-.762668],aerN:[.443967,.813101,-.376511],aerial:[.012,740/1536,.421875]}}),He=(e,t={})=>({...Ve,maps:e,...t});export{Ve as ORIKAIA_PRIME,oe as PLANET_BODY_GLSL,z as PLANET_LIGHT_GLSL,ae as PLANET_RING_GLSL,Be as createPlanetLayer,be as faceMatrix,Se as giantMatrix,xe as northInView,X as planetshine,He as primeSpec,Ie as resolveBody,Ce as ringNormal,we as yNorth};