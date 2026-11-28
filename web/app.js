import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { Sky } from 'three/addons/objects/Sky.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

// ============================================================================
// Coordinate helper: Blender Z-up (bx, by, bz) -> glTF/Three.js Y-up (bx, bz, -by)
// ============================================================================
function b2t(bx, by, bz) {
  return new THREE.Vector3(bx, bz, -by);
}

// ============================================================================
// Showcase Zones (calibrated to THE HOUSE architectural coordinates)
// ============================================================================
const ZONES = {
  gates: {
    id: 'gates',
    tag: 'ARRIVAL • ZONE 01',
    title: 'Grand Estate Gates',
    desc: 'Materialize outside the monumental limestone piers and wrought-iron gates overlooking the cobblestone motor court and mature parkland oaks.',
    stat: 'Cryptographic Founding Pass Entry • 53.6m Classical Facade',
    pos: b2t(0.0, -54.0, 3.6),
    target: b2t(0.0, -10.0, 5.2),
    walkPos: b2t(0.0, -48.5, 1.72),
    walkYaw: 0,
    floorZ: 0.0,
  },
  porte: {
    id: 'porte',
    tag: 'ENTRANCE • ZONE 02',
    title: 'The Porte-Cochère',
    desc: 'Four towering fluted French limestone columns shelter the bronze "THE HOUSE" entrance portal behind the three-jet ballistic front fountain.',
    stat: 'Interactive Bronze Doors • Press O to Open / Close',
    pos: b2t(5.6, -24.5, 2.55),
    target: b2t(0.0, -7.8, 3.35),
    walkPos: b2t(0.0, -13.6, 1.72),
    walkYaw: 0,
    floorZ: 0.0,
  },
  mainhall: {
    id: 'mainhall',
    tag: 'SANCTUARY CORE • ZONE 03',
    title: 'The Main Hall',
    desc: 'Double-height Calacatta marble reception hall anchored by a Nero Marquina & brass compass medallion, mezzanine galleries, and arched portals to both wings.',
    stat: 'Central Gathering Rotunda • Open Arches to East & West Suites',
    pos: b2t(0.0, -6.1, 2.25),
    target: b2t(0.0, 4.5, 2.15),
    walkPos: b2t(0.0, -4.6, 1.72),
    walkYaw: 0,
    floorZ: 0.0,
  },
  lounge: {
    id: 'lounge',
    tag: 'FIRESIDE • ZONE 04',
    title: 'The Private Lounge',
    desc: 'Low-lit walnut-coffered fireside salon with bespoke cognac leather seating, curated library shelving, and panoramic views onto the sunken courtyard.',
    stat: 'Acoustic Intimacy • Flickering Hearth & Courtyard Vista',
    pos: b2t(2.6, 2.3, 1.85),
    target: b2t(-2.2, 5.8, 1.45),
    walkPos: b2t(0.4, 2.4, 1.72),
    walkYaw: 0.3,
    floorZ: 0.0,
  },
  investor: {
    id: 'investor',
    tag: 'EAST SUITE • ZONE 05',
    title: 'The Investor Room',
    desc: 'Acoustically isolated executive boardroom featuring a Nero Marquina inlaid walnut conference table, ten leather chairs, and live Pre-Seed Memorandum display.',
    stat: '$600K Pre-Seed SAFE • $1.45M Year 1 ARR • $7.80M+ Year 3 ARR',
    pos: b2t(6.2, -3.5, 1.95),
    target: b2t(11.6, 0.3, 2.0),
    walkPos: b2t(6.8, -2.5, 1.72),
    walkYaw: -1.15,
    floorZ: 0.0,
  },
  innovation: {
    id: 'innovation',
    tag: 'WEST SUITE • ZONE 06',
    title: 'Innovation & Collaboration Suite',
    desc: 'Stepped circular travertine showcase stage under a glowing halo ring, paired with the architectural deal-flow masterplan wall for live founder demos.',
    stat: 'Volumetric Product Showcase Stage • Spatial Deal-Structuring Wall',
    pos: b2t(-6.2, -3.5, 1.95),
    target: b2t(-11.6, 0.3, 1.95),
    walkPos: b2t(-6.8, -2.5, 1.72),
    walkYaw: 1.15,
    floorZ: 0.0,
  },
  courtyard: {
    id: 'courtyard',
    tag: 'GARDEN SANCTUARY • ZONE 07',
    title: 'Sunken Courtyard & Pool',
    desc: 'Cruciform turquoise reflecting pool with three Newtonian ballistic fountain jets, oiled teak sun-lounger decks, five-bay arched colonnades, and glass bridge.',
    stat: 'Real-Time GLSL Ripples & Caustics • 3,800+ Physics Droplets',
    pos: b2t(0.0, 31.2, 3.3),
    target: b2t(0.0, 14.5, -1.8),
    walkPos: b2t(-6.4, 14.0, -2.08),
    walkYaw: -2.4,
    floorZ: -3.8,
  },
  aerial: {
    id: 'aerial',
    tag: 'ESTATE OVERVIEW • ZONE 08',
    title: 'Aerial Estate Vista',
    desc: 'Full bird’s-eye perspective of the U-shaped neoclassical limestone estate, standing-seam zinc roofs, barrel dormers, reflecting pool, and surrounding woodland.',
    stat: 'Complete 3D Architectural Asset • Full 360° Free Exploration',
    pos: b2t(28.0, -44.0, 22.0),
    target: b2t(0.0, 4.0, 2.5),
    walkPos: b2t(0.0, 6.2, 6.37),
    walkYaw: Math.PI,
    floorZ: 4.65,
  },
};

const TOUR_WAYPOINTS = [
  { pos: b2t(0.0, -54.0, 3.6), target: b2t(0.0, -10.0, 5.2), zone: 'gates', dur: 6.0 },
  { pos: b2t(4.2, -23.0, 2.4), target: b2t(0.0, -7.8, 3.3), zone: 'porte', dur: 6.0 },
  { pos: b2t(0.0, -11.5, 2.0), target: b2t(0.0, 1.5, 2.2), zone: 'porte', dur: 5.0 },
  { pos: b2t(0.0, -4.2, 2.1), target: b2t(0.0, 5.5, 1.9), zone: 'mainhall', dur: 5.5 },
  { pos: b2t(6.4, -3.2, 1.95), target: b2t(11.6, 0.3, 2.0), zone: 'investor', dur: 6.5 },
  { pos: b2t(-6.4, -3.2, 1.95), target: b2t(-11.6, 0.3, 1.95), zone: 'innovation', dur: 6.5 },
  { pos: b2t(2.2, 2.6, 1.85), target: b2t(-2.2, 5.8, 1.45), zone: 'lounge', dur: 6.0 },
  { pos: b2t(0.0, 8.8, 7.6), target: b2t(0.0, 20.5, -2.5), zone: 'courtyard', dur: 6.5 },
  { pos: b2t(0.0, 31.2, 3.5), target: b2t(0.0, 14.5, -1.6), zone: 'courtyard', dur: 6.5 },
  { pos: b2t(28.0, -42.0, 22.0), target: b2t(0.0, 4.0, 2.5), zone: 'aerial', dur: 7.0 },
];

// ============================================================================
// Lighting Mood Presets
// ============================================================================
const MOODS = {
  golden: {
    sunElev: 17,
    sunAzim: -124,
    turbidity: 4.8,
    rayleigh: 2.0,
    mie: 0.006,
    mieG: 0.84,
    sunColor: 0xffc988,
    sunIntensity: 3.4,
    hemiSky: 0x8eb4df,
    hemiGround: 0x524536,
    hemiIntensity: 0.48,
    fogColor: 0xd6c4ac,
    fogDensity: 0.0020,
    exposure: 0.86,
    practicalMult: 1.15,
    bloomStrength: 0.22,
  },
  twilight: {
    sunElev: 2.0,
    sunAzim: -135,
    turbidity: 8.0,
    rayleigh: 3.4,
    mie: 0.012,
    mieG: 0.86,
    sunColor: 0xff8d54,
    sunIntensity: 1.15,
    hemiSky: 0x2a3b68,
    hemiGround: 0x1d1917,
    hemiIntensity: 0.45,
    fogColor: 0x192033,
    fogDensity: 0.0038,
    exposure: 0.92,
    practicalMult: 2.35,
    bloomStrength: 0.38,
  },
  daylight: {
    sunElev: 44,
    sunAzim: -112,
    turbidity: 2.2,
    rayleigh: 1.1,
    mie: 0.003,
    mieG: 0.75,
    sunColor: 0xfff5e4,
    sunIntensity: 4.1,
    hemiSky: 0xb7d8ff,
    hemiGround: 0x766c5a,
    hemiIntensity: 0.92,
    fogColor: 0xdce8f4,
    fogDensity: 0.0014,
    exposure: 1.06,
    practicalMult: 0.55,
    bloomStrength: 0.16,
  },
};

// ============================================================================
// Core State
// ============================================================================
const container = document.getElementById('canvas-container');
const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(0xd9cbb8, 0.0022);

const camera = new THREE.PerspectiveCamera(48, window.innerWidth / window.innerHeight, 0.12, 420);
camera.position.copy(ZONES.gates.pos);

const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.02;
renderer.outputColorSpace = THREE.SRGBColorSpace;
container.appendChild(renderer.domElement);

// Post-processing with subtle cinema bloom
const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
const bloomPass = new UnrealBloomPass(
  new THREE.Vector2(window.innerWidth, window.innerHeight),
  0.22,
  0.55,
  0.92
);
composer.addPass(bloomPass);
composer.addPass(new OutputPass());

// Orbit Controls
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.065;
controls.maxDistance = 125;
controls.minDistance = 0.8;
controls.maxPolarAngle = Math.PI * 0.495;
controls.target.copy(ZONES.gates.target);
controls.update();

// Dynamic Sky + PMREM environment
const sky = new Sky();
sky.scale.setScalar(450);
scene.add(sky);
const pmremGenerator = new THREE.PMREMGenerator(renderer);
let envRT = null;

// Primary Sun + Hemisphere + Architectural Practicals
const sunLight = new THREE.DirectionalLight(0xffd7a4, 3.8);
sunLight.castShadow = true;
sunLight.shadow.mapSize.set(2048, 2048);
sunLight.shadow.camera.near = 5;
sunLight.shadow.camera.far = 175;
const sd = 48;
sunLight.shadow.camera.left = -sd;
sunLight.shadow.camera.right = sd;
sunLight.shadow.camera.top = sd;
sunLight.shadow.camera.bottom = -sd;
sunLight.shadow.bias = -0.00045;
sunLight.shadow.normalBias = 0.03;
scene.add(sunLight);
scene.add(sunLight.target);

const hemiLight = new THREE.HemisphereLight(0x9ec0e8, 0x5c4f3d, 0.72);
scene.add(hemiLight);

const practicalLights = [];
let fireplaceLight = null;
let doorPivotL = null;
let doorPivotR = null;

const state = {
  entered: false,
  mode: 'orbit', // 'orbit' | 'walk' | 'tour'
  mood: 'golden',
  zone: 'gates',
  doorsOpen: true,
  doorAngle: 0.0,
  fountainsOn: true,
  transition: null,
  tourIdx: 0,
  tourT: 0,
  walk: {
    yaw: 0,
    pitch: -0.04,
    dragging: false,
    lastX: 0,
    lastY: 0,
    floorZ: 0.0,
    keys: new Set(),
    touch: new Set(),
  },
};

const waterUniformsList = [];
const fountainSystems = [];
const windShaders = [];

// ============================================================================
// Lighting & Sky Setup
// ============================================================================
function applyMood(moodKey) {
  const m = MOODS[moodKey] || MOODS.golden;
  state.mood = moodKey;

  const phi = THREE.MathUtils.degToRad(90 - m.sunElev);
  const theta = THREE.MathUtils.degToRad(m.sunAzim);
  const sunDir = new THREE.Vector3().setFromSphericalCoords(1, phi, theta);

  const skyUniforms = sky.material.uniforms;
  skyUniforms.turbidity.value = m.turbidity;
  skyUniforms.rayleigh.value = m.rayleigh;
  skyUniforms.mieCoefficient.value = m.mie;
  skyUniforms.mieDirectionalG.value = m.mieG;
  skyUniforms.sunPosition.value.copy(sunDir);

  if (envRT) envRT.dispose();
  envRT = pmremGenerator.fromScene(sky);
  scene.environment = envRT.texture;
  scene.environmentIntensity = moodKey === 'twilight' ? 0.55 : 0.82;

  sunLight.position.copy(sunDir).multiplyScalar(85);
  sunLight.color.setHex(m.sunColor);
  sunLight.intensity = m.sunIntensity;

  hemiLight.color.setHex(m.hemiSky);
  hemiLight.groundColor.setHex(m.hemiGround);
  hemiLight.intensity = m.hemiIntensity;

  scene.fog.color.setHex(m.fogColor);
  scene.fog.density = m.fogDensity;
  renderer.toneMappingExposure = m.exposure;
  bloomPass.strength = m.bloomStrength;

  for (const pl of practicalLights) {
    pl.light.intensity = pl.base * m.practicalMult;
  }
  for (const u of waterUniformsList) {
    u.uSunDir.value.copy(sunDir).normalize();
    u.uSkyColor.value.setHex(m.hemiSky);
  }

  document.querySelectorAll('[data-mood]').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.mood === moodKey);
  });
}

function setupArchitecturalLights() {
  const specs = [
    // Porte-Cochère & Front Gates
    { pos: b2t(0.0, -9.65, 5.45), color: 0xffc478, base: 14, dist: 18 },
    { pos: b2t(-7.2, -46.8, 4.35), color: 0xffc070, base: 10, dist: 16 },
    { pos: b2t(7.2, -46.8, 4.35), color: 0xffc070, base: 10, dist: 16 },
    // Main Hall Chandelier
    { pos: b2t(0.0, -2.5, 5.5), color: 0xffdfb0, base: 26, dist: 24 },
    { pos: b2t(0.0, 3.8, 7.2), color: 0xffdcb0, base: 14, dist: 18 },
    // Private Lounge + Fireplace
    { pos: b2t(0.0, 5.4, 3.8), color: 0xffcc88, base: 16, dist: 15 },
    { pos: b2t(-4.2, 5.4, 0.9), color: 0xff6e24, base: 14, dist: 11, fire: true },
    // East Wing: Investor Room
    { pos: b2t(9.1, 0.3, 2.9), color: 0xffe4bc, base: 22, dist: 16 },
    { pos: b2t(7.6, -1.8, 2.7), color: 0xffd194, base: 10, dist: 12 },
    // West Wing: Innovation & Collaboration Suite
    { pos: b2t(-8.9, 0.5, 3.0), color: 0xfff0da, base: 24, dist: 16 },
    { pos: b2t(-10.8, 0.3, 2.6), color: 0xffe6c4, base: 11, dist: 12 },
    // Sunken Courtyard Pool Caustic Bounce & Rear Portal
    { pos: b2t(0.0, 14.2, -2.6), color: 0x45d8f0, base: 11, dist: 14 },
    { pos: b2t(0.0, 19.9, -2.6), color: 0x45d8f0, base: 13, dist: 15 },
    { pos: b2t(0.0, 25.6, -2.6), color: 0x45d8f0, base: 11, dist: 14 },
    { pos: b2t(0.0, 10.2, -1.2), color: 0xffc67d, base: 11, dist: 14 },
  ];

  for (const s of specs) {
    const light = new THREE.PointLight(s.color, s.base, s.dist, 1.55);
    light.position.copy(s.pos);
    scene.add(light);
    const entry = { light, base: s.base };
    practicalLights.push(entry);
    if (s.fire) fireplaceLight = entry;
  }
}

// ============================================================================
// Real-Time GLSL Water with Ocean Ripples, Splash Rings & Caustics
// ============================================================================
function createWaterMaterial(jetPositions) {
  const jets = [];
  for (let i = 0; i < 3; i++) {
    jets.push(jetPositions[i] ? jetPositions[i].clone() : new THREE.Vector3(999, 0, 999));
  }
  const uniforms = {
    uTime: { value: 0 },
    uSunDir: { value: new THREE.Vector3(0.5, 0.4, 0.7).normalize() },
    uSkyColor: { value: new THREE.Color(0x9ec0e8) },
    uDeepColor: { value: new THREE.Color(0x0b5870) },
    uShallowColor: { value: new THREE.Color(0x289bb3) },
    uJets: { value: jets },
    uFountainsOn: { value: 1.0 },
  };
  waterUniformsList.push(uniforms);

  return new THREE.ShaderMaterial({
    transparent: true,
    side: THREE.DoubleSide,
    uniforms,
    vertexShader: /* glsl */ `
      uniform float uTime;
      uniform vec3 uJets[3];
      uniform float uFountainsOn;
      varying vec3 vWorldPos;
      varying float vWaveH;

      void main() {
        vec4 wp = modelMatrix * vec4(position, 1.0);
        float w = 0.0;
        // Wind capillary waves
        w += sin(wp.x * 2.1 + uTime * 2.2) * 0.014;
        w += cos(wp.z * 2.5 - uTime * 1.9) * 0.012;
        w += sin((wp.x + wp.z) * 4.2 + uTime * 3.1) * 0.006;

        // Concentric fountain splash ripples
        if (uFountainsOn > 0.5) {
          for (int i = 0; i < 3; i++) {
            float d = length(wp.xz - uJets[i].xz);
            float atten = exp(-d * 0.55);
            w += sin(d * 10.5 - uTime * 8.2) * 0.022 * atten;
          }
        }
        wp.y += w;
        vWorldPos = wp.xyz;
        vWaveH = w;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uTime;
      uniform vec3 uSunDir;
      uniform vec3 uSkyColor;
      uniform vec3 uDeepColor;
      uniform vec3 uShallowColor;
      uniform vec3 uJets[3];
      uniform float uFountainsOn;
      varying vec3 vWorldPos;
      varying float vWaveH;

      float hash(vec2 p) {
        return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
      }
      float noise(vec2 p) {
        vec2 i = floor(p);
        vec2 f = fract(p);
        vec2 u = f * f * (3.0 - 2.0 * f);
        return mix(
          mix(hash(i + vec2(0.0, 0.0)), hash(i + vec2(1.0, 0.0)), u.x),
          mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x),
          u.y
        );
      }

      void main() {
        vec2 uv = vWorldPos.xz;
        // Analytical high-frequency micro-ripple normal
        float n1 = noise(uv * 3.8 + vec2(uTime * 0.45, -uTime * 0.32));
        float n2 = noise(uv * 8.5 + vec2(-uTime * 0.62, uTime * 0.51));
        float nx = (n1 - 0.5) * 0.24 + (n2 - 0.5) * 0.14;
        float nz = (n2 - 0.5) * 0.24 - (n1 - 0.5) * 0.14;

        float foam = 0.0;
        if (uFountainsOn > 0.5) {
          for (int i = 0; i < 3; i++) {
            vec2 dv = uv - uJets[i].xz;
            float d = length(dv) + 0.001;
            float ring = cos(d * 11.0 - uTime * 8.2) * exp(-d * 0.65);
            nx += (dv.x / d) * ring * 0.26;
            nz += (dv.y / d) * ring * 0.26;
            // Aerated white splash ring around jet base
            foam += smoothstep(0.95, 0.12, d) * (0.55 + 0.45 * n2);
          }
        }

        vec3 N = normalize(vec3(nx, 1.0, nz));
        vec3 V = normalize(cameraPosition - vWorldPos);
        float fresnel = pow(1.0 - max(dot(N, V), 0.0), 3.6);
        fresnel = clamp(0.14 + 0.86 * fresnel, 0.0, 1.0);

        // Animated underwater caustics shimmer
        float c1 = abs(sin((uv.x * 2.4 + n1 * 2.2) + uTime * 0.9));
        float c2 = abs(cos((uv.y * 2.6 + n2 * 2.0) - uTime * 0.7));
        float caustic = pow(1.0 - min(c1, c2), 5.0) * 0.35;

        vec3 waterCol = mix(uDeepColor, uShallowColor, 0.45 + vWaveH * 8.0) + vec3(0.28, 0.78, 0.88) * caustic;
        vec3 reflCol = mix(uSkyColor * 0.85, vec3(1.0, 0.96, 0.88), 0.22);

        // Crisp sun specular sparkle
        vec3 H = normalize(uSunDir + V);
        float spec = pow(max(dot(N, H), 0.0), 190.0) * 2.6;

        vec3 col = mix(waterCol, reflCol, fresnel) + vec3(1.0, 0.94, 0.82) * spec;
        col = mix(col, vec3(0.95, 0.98, 1.0), clamp(foam * 0.82, 0.0, 0.92));

        float alpha = clamp(0.76 + fresnel * 0.2 + foam * 0.25, 0.76, 0.96);
        gl_FragColor = vec4(col, alpha);
      }
    `,
  });
}

function buildWaterAndFountains(manifest) {
  const frontJets = manifest.fountains.filter((f) => f.zone === 'front').map((f) => b2t(...f.pos));
  const courtJets = manifest.fountains.filter((f) => f.zone === 'courtyard').map((f) => b2t(...f.pos));

  for (const p of manifest.pools) {
    if (p.shape === 'rect') {
      const w = p.x1 - p.x0;
      const d = p.y1 - p.y0;
      const geo = new THREE.PlaneGeometry(w, d, 48, 24);
      geo.rotateX(-Math.PI / 2);
      const mesh = new THREE.Mesh(geo, createWaterMaterial(frontJets));
      mesh.position.copy(b2t(0.5 * (p.x0 + p.x1), 0.5 * (p.y0 + p.y1), p.z));
      scene.add(mesh);
    } else if (p.shape === 'cruciform') {
      // Build exact cruciform shape subdivided on a fine grid for smooth ripples
      const mat = createWaterMaterial(courtJets);
      for (const [idx, r] of p.rects.entries()) {
        const w = r[1] - r[0];
        const d = r[3] - r[2];
        const geo = new THREE.PlaneGeometry(w, d, 42, 72);
        geo.rotateX(-Math.PI / 2);
        const mesh = new THREE.Mesh(geo, mat);
        // Tiny 2mm vertical offset on cross arm to prevent z-fighting
        mesh.position.copy(b2t(0.5 * (r[0] + r[1]), 0.5 * (r[2] + r[3]), p.z + idx * 0.002));
        scene.add(mesh);
      }
    }
  }

  // Build GPU-accelerated Newtonian g=9.81 m/s^2 ballistic droplet fountains!
  const dropGeo = new THREE.BufferGeometry();
  const positions = [];
  const seeds = [];
  const params = [];

  for (const fj of manifest.fountains) {
    const origin = b2t(...fj.pos);
    const v0y = Math.sqrt(2.0 * 9.81 * fj.height);
    for (let i = 0; i < fj.count; i++) {
      positions.push(origin.x, origin.y, origin.z);
      seeds.push(Math.random(), Math.random(), Math.random());
      params.push(v0y, fj.spread, fj.height);
    }
  }

  dropGeo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  dropGeo.setAttribute('aSeed', new THREE.Float32BufferAttribute(seeds, 3));
  dropGeo.setAttribute('aParam', new THREE.Float32BufferAttribute(params, 3));

  const dropUniforms = {
    uTime: { value: 0 },
    uPixelRatio: { value: renderer.getPixelRatio() },
  };

  const dropMat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms: dropUniforms,
    vertexShader: /* glsl */ `
      attribute vec3 aSeed;
      attribute vec3 aParam;
      uniform float uTime;
      uniform float uPixelRatio;
      varying float vAlpha;

      void main() {
        float v0 = aParam.x * (0.76 + 0.34 * aSeed.y);
        float spread = aParam.y;
        float flightT = (2.0 * v0) / 9.81;
        float t = fract(uTime / flightT + aSeed.x) * flightT;

        float angle = aSeed.z * 6.2831853;
        float rVel = spread * (0.15 + 0.85 * pow(aSeed.y, 1.4));

        vec3 p = position;
        p.x += cos(angle) * rVel * t;
        p.z += sin(angle) * rVel * t;
        p.y += v0 * t - 0.5 * 9.81 * t * t;

        // Slight misty expansion near apex
        float life = t / flightT;
        vAlpha = smoothstep(0.0, 0.06, life) * smoothstep(1.0, 0.86, life) * (0.45 + 0.35 * (1.0 - life));

        vec4 mvPos = modelViewMatrix * vec4(p, 1.0);
        gl_PointSize = clamp((38.0 * uPixelRatio) / max(-mvPos.z, 1.5), 1.8, 11.0);
        gl_Position = projectionMatrix * mvPos;
      }
    `,
    fragmentShader: /* glsl */ `
      varying float vAlpha;
      void main() {
        float d = length(gl_PointCoord - vec2(0.5));
        if (d > 0.5) discard;
        float soft = smoothstep(0.5, 0.08, d);
        gl_FragColor = vec4(0.92, 0.97, 1.0, soft * vAlpha * 0.72);
      }
    `,
  });

  const points = new THREE.Points(dropGeo, dropMat);
  points.frustumCulled = false;
  scene.add(points);
  fountainSystems.push({ mesh: points, uniforms: dropUniforms });
}

// ============================================================================
// GPU-Instanced Photoreal SpeedTree-Style Botanical Trees, Boxwoods & Grass
// ============================================================================
function createBotanicalBoughGeometry(w, h) {
  // 4 organically angled & slightly arched foliage cards with spherical-outward
  // normals (Unreal Engine / SpeedTree shading technique — zero harsh flat planes!)
  const cards = [
    { rx: 0.18, ry: 0.0, rz: 0.12, ox: 0.0, oy: 0.0, oz: 0.0 },
    { rx: -0.22, ry: Math.PI * 0.36, rz: -0.15, ox: 0.08, oy: 0.05, oz: -0.05 },
    { rx: 0.25, ry: Math.PI * 0.72, rz: 0.14, ox: -0.07, oy: -0.04, oz: 0.06 },
    { rx: Math.PI * 0.42, ry: 0.45, rz: 0.0, ox: 0.0, oy: 0.12, oz: 0.0 },
  ];

  const pos = [];
  const norm = [];
  const uvs = [];
  const idx = [];
  let offset = 0;

  const mat = new THREE.Matrix4();
  const euler = new THREE.Euler();
  const v = new THREE.Vector3();
  const n = new THREE.Vector3();

  for (const c of cards) {
    const g = new THREE.PlaneGeometry(w, h, 2, 2);
    // Gentle organic cup/arch so cards never look paper-flat
    const gp = g.attributes.position;
    for (let i = 0; i < gp.count; i++) {
      const px = gp.getX(i);
      const py = gp.getY(i);
      const cup = -0.14 * ((px / (w * 0.5)) ** 2 + (py / (h * 0.5)) ** 2);
      gp.setZ(i, cup);
    }

    euler.set(c.rx, c.ry, c.rz);
    mat.makeRotationFromEuler(euler);
    mat.setPosition(c.ox * w, c.oy * h, c.oz * w);

    const gu = g.attributes.uv;
    for (let i = 0; i < gp.count; i++) {
      v.set(gp.getX(i), gp.getY(i), gp.getZ(i)).applyMatrix4(mat);
      pos.push(v.x, v.y, v.z);
      // Spherical-outward foliage normal (biased slightly upward for realistic sky bounce)
      n.copy(v).add(new THREE.Vector3(0, h * 0.38, 0)).normalize();
      norm.push(n.x, n.y, n.z);
      uvs.push(gu.getX(i), gu.getY(i));
    }
    const gi = g.index;
    for (let i = 0; i < gi.count; i++) {
      idx.push(gi.getX(i) + offset);
    }
    offset += gp.count;
  }

  const merged = new THREE.BufferGeometry();
  merged.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  merged.setAttribute('normal', new THREE.Float32BufferAttribute(norm, 3));
  merged.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  merged.setIndex(idx);
  return merged;
}

function createCrossedLeafGeometry(w, h) {
  const g1 = new THREE.PlaneGeometry(w, h);
  const g2 = new THREE.PlaneGeometry(w, h);
  g2.rotateY(Math.PI * 0.5);
  const geos = [g1, g2];
  const pos = [];
  const norm = [];
  const uvs = [];
  const idx = [];
  let offset = 0;
  for (const g of geos) {
    const p = g.attributes.position;
    const n = g.attributes.normal;
    const u = g.attributes.uv;
    for (let i = 0; i < p.count; i++) {
      pos.push(p.getX(i), p.getY(i), p.getZ(i));
      norm.push(0, 1, 0);
      uvs.push(u.getX(i), u.getY(i));
    }
    const gi = g.index;
    for (let i = 0; i < gi.count; i++) idx.push(gi.getX(i) + offset);
    offset += p.count;
  }
  const merged = new THREE.BufferGeometry();
  merged.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  merged.setAttribute('normal', new THREE.Float32BufferAttribute(norm, 3));
  merged.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  merged.setIndex(idx);
  return merged;
}

function makePhotorealOakBoughTexture() {
  // 512x512 high-detail botanical deciduous oak bough atlas (~72 layered lobed leaves + woody twigs)
  const S = 512;
  const c = document.createElement('canvas');
  c.width = S;
  c.height = S;
  const ctx = c.getContext('2d');
  ctx.clearRect(0, 0, S, S);

  // Deterministic PRNG for crisp repeatable foliage
  let seed = 1337;
  const rand = () => {
    seed = (seed * 16807) % 2147483647;
    return (seed - 1) / 2147483646;
  };

  // 1. Draw woody branching twig skeleton
  ctx.strokeStyle = '#3b2b1d';
  ctx.lineCap = 'round';
  const twigs = [
    [256, 470, 256, 280, 7],
    [256, 360, 145, 250, 5],
    [256, 355, 365, 245, 5],
    [256, 285, 185, 130, 4],
    [256, 285, 330, 135, 4],
    [145, 250, 88, 175, 3],
    [365, 245, 425, 170, 3],
    [256, 260, 256, 95, 3.5],
  ];
  for (const [x0, y0, x1, y1, lw] of twigs) {
    ctx.lineWidth = lw;
    ctx.beginPath();
    ctx.moveTo(x0, y0);
    ctx.quadraticCurveTo((x0 + x1) * 0.5 + (rand() - 0.5) * 24, (y0 + y1) * 0.5, x1, y1);
    ctx.stroke();
  }

  // Helper to paint one realistic lobed deciduous leaf with central vein & tonal shading
  function drawLeaf(x, y, len, wid, ang, tone) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(ang);

    const r = Math.round(52 + tone * 58);
    const g = Math.round(78 + tone * 68);
    const b = Math.round(24 + tone * 26);
    const grad = ctx.createLinearGradient(0, len * 0.5, 0, -len * 0.5);
    grad.addColorStop(0, `rgb(${Math.round(r * 0.65)}, ${Math.round(g * 0.68)}, ${Math.round(b * 0.65)})`);
    grad.addColorStop(0.55, `rgb(${r}, ${g}, ${b})`);
    grad.addColorStop(1, `rgb(${Math.min(255, Math.round(r * 1.24))}, ${Math.min(255, Math.round(g * 1.20))}, ${Math.round(b * 1.12)})`);

    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.moveTo(0, len * 0.52);
    // Lobed organic leaf margin (right side)
    ctx.bezierCurveTo(wid * 0.65, len * 0.34, wid * 0.95, len * 0.10, wid * 0.62, -len * 0.04);
    ctx.bezierCurveTo(wid * 1.02, -len * 0.16, wid * 0.72, -len * 0.38, wid * 0.28, -len * 0.42);
    ctx.quadraticCurveTo(wid * 0.14, -len * 0.52, 0, -len * 0.56);
    // Left side mirrored with slight organic asymmetry
    ctx.quadraticCurveTo(-wid * 0.14, -len * 0.52, -wid * 0.30, -len * 0.40);
    ctx.bezierCurveTo(-wid * 0.76, -len * 0.36, -wid * 1.00, -len * 0.14, -wid * 0.60, -len * 0.02);
    ctx.bezierCurveTo(-wid * 0.92, len * 0.12, -wid * 0.62, len * 0.34, 0, len * 0.52);
    ctx.closePath();
    ctx.fill();

    // Subtle dark edge AO + central midrib vein
    ctx.strokeStyle = 'rgba(20, 32, 10, 0.35)';
    ctx.lineWidth = 1.2;
    ctx.stroke();

    ctx.strokeStyle = 'rgba(145, 175, 82, 0.36)';
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.moveTo(0, len * 0.46);
    ctx.lineTo(0, -len * 0.42);
    ctx.stroke();

    ctx.restore();
  }

  // 2. Back shadow leaf layer (deep forest green)
  for (let i = 0; i < 34; i++) {
    const a = rand() * Math.PI * 2;
    const rad = Math.pow(rand(), 0.62) * 185;
    const lx = 256 + Math.cos(a) * rad;
    const ly = 252 + Math.sin(a) * rad * 0.94;
    drawLeaf(lx, ly, 62 + rand() * 36, 26 + rand() * 14, a + (rand() - 0.5) * 1.3, 0.08 + rand() * 0.32);
  }
  // 3. Mid-canopy chlorophyll leaf layer
  for (let i = 0; i < 36; i++) {
    const a = rand() * Math.PI * 2;
    const rad = Math.pow(rand(), 0.58) * 198;
    const lx = 256 + Math.cos(a) * rad;
    const ly = 248 + Math.sin(a) * rad * 0.92;
    drawLeaf(lx, ly, 58 + rand() * 34, 24 + rand() * 13, a + (rand() - 0.5) * 1.2, 0.35 + rand() * 0.40);
  }
  // 4. Sunlit outer tip leaves (warm golden-olive highlights)
  for (let i = 0; i < 20; i++) {
    const a = rand() * Math.PI * 2;
    const rad = Math.pow(rand(), 0.55) * 175;
    const lx = 256 + Math.cos(a) * rad;
    const ly = 236 + Math.sin(a) * rad * 0.88;
    drawLeaf(lx, ly, 52 + rand() * 28, 22 + rand() * 11, a + (rand() - 0.5) * 1.1, 0.68 + rand() * 0.32);
  }

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  tex.needsUpdate = true;
  return tex;
}

function makeBoxwoodSprigTexture() {
  const S = 256;
  const c = document.createElement('canvas');
  c.width = S;
  c.height = S;
  const ctx = c.getContext('2d');
  ctx.clearRect(0, 0, S, S);
  let seed = 9001;
  const rand = () => {
    seed = (seed * 16807) % 2147483647;
    return (seed - 1) / 2147483646;
  };
  for (let i = 0; i < 90; i++) {
    const a = rand() * Math.PI * 2;
    const rad = Math.pow(rand(), 0.6) * 102;
    const x = 128 + Math.cos(a) * rad;
    const y = 128 + Math.sin(a) * rad;
    const t = rand();
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(rand() * Math.PI * 2);
    ctx.fillStyle = `rgb(${Math.round(36 + t * 44)}, ${Math.round(68 + t * 56)}, ${Math.round(18 + t * 20)})`;
    ctx.beginPath();
    ctx.ellipse(0, 0, 9 + rand() * 6, 14 + rand() * 8, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function makeGrassBladeTexture() {
  const c = document.createElement('canvas');
  c.width = 64;
  c.height = 128;
  const ctx = c.getContext('2d');
  ctx.clearRect(0, 0, 64, 128);
  const blades = [
    [8, 128, 3, 28, 14, 128],
    [18, 128, 15, 12, 26, 128],
    [29, 128, 30, 8, 38, 128],
    [39, 128, 44, 18, 48, 128],
    [49, 128, 59, 30, 58, 128],
  ];
  for (const [x0, y0, tx, ty, x1, y1] of blades) {
    const grad = ctx.createLinearGradient(0, 128, 0, ty);
    grad.addColorStop(0, '#244015');
    grad.addColorStop(0.55, '#476e24');
    grad.addColorStop(1, '#7c9f3f');
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.moveTo(x0, y0);
    ctx.quadraticCurveTo(tx, (y0 + ty) * 0.5, tx, ty);
    ctx.quadraticCurveTo(tx + 3, (y1 + ty) * 0.5, x1, y1);
    ctx.closePath();
    ctx.fill();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function attachWindSway(mat, amp = 0.08, speed = 1.6) {
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uWindTime = { value: 0 };
    windShaders.push(shader);
    shader.vertexShader = shader.vertexShader.replace(
      '#include <common>',
      `#include <common>\nuniform float uWindTime;`
    );
    shader.vertexShader = shader.vertexShader.replace(
      '#include <begin_vertex>',
      `#include <begin_vertex>
       vec4 wInst = instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0);
       float phase = uWindTime * ${speed.toFixed(2)} + wInst.x * 0.28 + wInst.z * 0.22;
       float sway = (sin(phase) + 0.4 * cos(phase * 1.9)) * ${amp.toFixed(3)};
       transformed.x += sway * max(0.0, position.y + 0.45);
       transformed.z += sway * 0.6 * max(0.0, position.y + 0.45);`
    );
  };
}

function buildBotanicalFoliage(manifest) {
  const oakTex = makePhotorealOakBoughTexture();
  const boughGeo = createBotanicalBoughGeometry(1.55, 1.55);
  const boughMat = new THREE.MeshStandardMaterial({
    map: oakTex,
    alphaTest: 0.42,
    roughness: 0.72,
    metalness: 0.0,
    side: THREE.DoubleSide,
  });
  attachWindSway(boughMat, 0.085, 1.35);

  const depthMat = new THREE.MeshDepthMaterial({
    depthPacking: THREE.RGBADepthPacking,
    map: oakTex,
    alphaTest: 0.42,
  });

  // Deterministic PRNG so trees look sculpted & consistent
  let seed = 4242;
  const rand = () => {
    seed = (seed * 16807) % 2147483647;
    return (seed - 1) / 2147483646;
  };

  const heroClusters = [];
  const farClusters = [];
  const dummy = new THREE.Object3D();
  const col = new THREE.Color();

  for (const tc of manifest.tree_canopies) {
    const lobes = tc.lobes && tc.lobes.length > 0
      ? tc.lobes
      : [[tc.center[0], tc.center[1], tc.center[2], tc.size[0] * 0.45, tc.size[2] * 0.42]];

    const minY = tc.min_z ?? (tc.center[2] - tc.size[2] * 0.5);
    const maxY = tc.max_z ?? (tc.center[2] + tc.size[2] * 0.5);
    const hSpan = Math.max(2.0, maxY - minY);
    const treeWarmShift = (rand() - 0.5) * 0.16; // Natural species/age color diversity per tree!
    const targetList = tc.far ? farClusters : heroClusters;

    for (const lobe of lobes) {
      const [bx, by, bz, rxy, rz] = lobe;
      const lobeCenter = b2t(bx, by, bz);

      // A. Dense inner shadow heart at each branch tip (eliminates gaps, creates deep canopy volume!)
      const nCore = tc.far ? 2 : 3;
      for (let k = 0; k < nCore; k++) {
        const jx = (rand() - 0.5) * rxy * 0.55;
        const jy = (rand() - 0.5) * rz * 0.45;
        const jz = (rand() - 0.5) * rxy * 0.55;
        const sc = (tc.far ? 1.55 : 1.15) * (0.85 + rand() * 0.40) * Math.max(0.75, rxy / 1.35);
        targetList.push({
          x: lobeCenter.x + jx,
          y: lobeCenter.y + jy,
          z: lobeCenter.z + jz,
          sc,
          ao: 0.42 + rand() * 0.16,
          warm: treeWarmShift,
        });
      }

      // B. Outer feathered sunlit branch-tip leaf clusters
      const nOuter = tc.far ? 4 : 7;
      for (let k = 0; k < nOuter; k++) {
        const u = rand();
        const v = rand();
        const theta = u * 2.0 * Math.PI;
        const phi = Math.acos(2.0 * v - 1.0);
        const rad = 0.52 + rand() * 0.58;
        const ox = Math.sin(phi) * Math.cos(theta) * rxy * rad;
        const oy = Math.cos(phi) * rz * rad;
        const oz = Math.sin(phi) * Math.sin(theta) * rxy * rad;

        const ly = lobeCenter.y + oy;
        const heightNorm = THREE.MathUtils.clamp((ly - minY) / hSpan, 0.0, 1.0);
        // Realistic canopy ambient occlusion: deep shadowed underside -> rich sunlit golden-olive crown!
        const ao = 0.56 + 0.52 * Math.pow(heightNorm, 0.85) + (rand() - 0.5) * 0.14;
        const sc = (tc.far ? 1.50 : 1.05) * (0.72 + rand() * 0.58) * Math.max(0.72, rxy / 1.40);

        targetList.push({
          x: lobeCenter.x + ox,
          y: ly,
          z: lobeCenter.z + oz,
          sc,
          ao,
          warm: treeWarmShift + heightNorm * 0.14,
        });
      }
    }
  }

  function spawnTreeInstMesh(list, castShadows) {
    if (!list.length) return;
    const inst = new THREE.InstancedMesh(boughGeo, boughMat, list.length);
    inst.castShadow = castShadows;
    inst.receiveShadow = true;
    if (castShadows) inst.customDepthMaterial = depthMat;

    for (let i = 0; i < list.length; i++) {
      const t = list[i];
      dummy.position.set(t.x, t.y, t.z);
      dummy.rotation.set(
        (rand() - 0.5) * 0.9,
        rand() * Math.PI * 2,
        (rand() - 0.5) * 0.9
      );
      dummy.scale.set(
        t.sc * (0.88 + rand() * 0.24),
        t.sc * (0.82 + rand() * 0.28),
        t.sc * (0.88 + rand() * 0.24)
      );
      dummy.updateMatrix();
      inst.setMatrixAt(i, dummy.matrix);
      col.setRGB(
        THREE.MathUtils.clamp(t.ao * (0.94 + t.warm), 0.25, 1.25),
        THREE.MathUtils.clamp(t.ao * (1.00 + t.warm * 0.4), 0.30, 1.25),
        THREE.MathUtils.clamp(t.ao * (0.76 - t.warm * 0.25), 0.20, 1.05)
      );
      inst.setColorAt(i, col);
    }
    inst.instanceMatrix.needsUpdate = true;
    inst.instanceColor.needsUpdate = true;
    scene.add(inst);
  }

  // Hero trees cast real dappled alpha-tested leaf shadows; distant woodland skips shadow pass for 60 FPS!
  spawnTreeInstMesh(heroClusters, true);
  spawnTreeInstMesh(farClusters, false);

  // 2. Boxwood Hedges: fine manicured micro-leaf sprigs along hedge tops & edges
  const boxTex = makeBoxwoodSprigTexture();
  const boxGeo = createCrossedLeafGeometry(0.36, 0.34);
  const boxMat = new THREE.MeshStandardMaterial({
    map: boxTex,
    alphaTest: 0.38,
    roughness: 0.78,
    side: THREE.DoubleSide,
  });
  const boxPts = [];
  for (const h of manifest.hedges) {
    const pMin = b2t(h.min[0], h.max[1], h.min[2]);
    const pMax = b2t(h.max[0], h.min[1], h.max[2]);
    const area = (pMax.x - pMin.x) * (pMax.z - pMin.z);
    const n = Math.min(85, Math.max(10, Math.floor(area * 9)));
    for (let i = 0; i < n; i++) {
      boxPts.push({
        x: THREE.MathUtils.lerp(pMin.x, pMax.x, rand()),
        y: THREE.MathUtils.lerp(pMin.y + 0.14, pMax.y + 0.03, 0.3 + rand() * 0.7),
        z: THREE.MathUtils.lerp(pMin.z, pMax.z, rand()),
        sc: 0.75 + rand() * 0.45,
        shade: 0.68 + rand() * 0.35,
      });
    }
  }
  if (boxPts.length > 0) {
    const bInst = new THREE.InstancedMesh(boxGeo, boxMat, boxPts.length);
    bInst.receiveShadow = true;
    for (let i = 0; i < boxPts.length; i++) {
      const b = boxPts[i];
      dummy.position.set(b.x, b.y, b.z);
      dummy.rotation.set((rand() - 0.5) * 0.6, rand() * Math.PI * 2, (rand() - 0.5) * 0.6);
      dummy.scale.setScalar(b.sc);
      dummy.updateMatrix();
      bInst.setMatrixAt(i, dummy.matrix);
      col.setRGB(b.shade * 0.85, b.shade * 0.96, b.shade * 0.75);
      bInst.setColorAt(i, col);
    }
    bInst.instanceMatrix.needsUpdate = true;
    bInst.instanceColor.needsUpdate = true;
    scene.add(bInst);
  }

  // 3. Real 3D Meadow Grass Clumps across foreground estate lawns
  const grassTex = makeGrassBladeTexture();
  const grassGeo = createCrossedLeafGeometry(0.42, 0.32);
  grassGeo.translate(0, 0.14, 0);
  const grassMat = new THREE.MeshStandardMaterial({
    map: grassTex,
    alphaTest: 0.35,
    roughness: 0.74,
    side: THREE.DoubleSide,
  });
  attachWindSway(grassMat, 0.06, 2.2);

  const grassPts = [];
  for (const gp of manifest.lawn_patches) {
    for (let i = 0; i < gp.count; i++) {
      const bx = THREE.MathUtils.lerp(gp.x0, gp.x1, rand());
      const by = THREE.MathUtils.lerp(gp.y0, gp.y1, rand());
      grassPts.push({ p: b2t(bx, by, gp.z), sc: 0.72 + rand() * 0.72 });
    }
  }
  if (grassPts.length > 0) {
    const gInst = new THREE.InstancedMesh(grassGeo, grassMat, grassPts.length);
    gInst.receiveShadow = true;
    for (let i = 0; i < grassPts.length; i++) {
      const g = grassPts[i];
      dummy.position.copy(g.p);
      dummy.rotation.set(0, rand() * Math.PI * 2, 0);
      dummy.scale.set(g.sc, g.sc * (0.8 + rand() * 0.45), g.sc);
      dummy.updateMatrix();
      gInst.setMatrixAt(i, dummy.matrix);
      const s = 0.76 + rand() * 0.32;
      col.setRGB(s * 0.90, s, s * 0.82);
      gInst.setColorAt(i, col);
    }
    gInst.instanceMatrix.needsUpdate = true;
    gInst.instanceColor.needsUpdate = true;
    scene.add(gInst);
  }
}

// ============================================================================
// Load Draco-Compressed Estate GLB + Scene Manifest
// ============================================================================
async function loadEstate() {
  const progressFill = document.getElementById('progress-fill');
  const progressLabel = document.getElementById('progress-label');

  const CACHE_BUST = 'v=4';
  const manifestRes = await fetch(`./assets/scene_manifest.json?${CACHE_BUST}`);
  const manifest = await manifestRes.json();

  const draco = new DRACOLoader();
  draco.setDecoderPath('https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/libs/draco/gltf/');

  const loader = new GLTFLoader();
  loader.setDRACOLoader(draco);

  return new Promise((resolve, reject) => {
    loader.load(
      `./assets/the_house.glb?${CACHE_BUST}`,
      (gltf) => {
        const root = gltf.scene;
        root.traverse((obj) => {
          if (obj.name === 'MainDoor_Pivot_L') doorPivotL = obj;
          if (obj.name === 'MainDoor_Pivot_R') doorPivotR = obj;
          // Safety guard: never display any raw canopy emitter mesh if present
          if (obj.name.startsWith('Tree_') && obj.name.includes('Canopy')) {
            obj.visible = false;
            return;
          }

          if (obj.isMesh) {
            const mat = obj.material;
            const mName = mat?.name || '';
            const isGlass = mName.includes('Glass');
            const isGlow = mName.includes('Lantern_Glow') || mName.includes('Fire_Ember');
            const isScreen = mName.includes('Investor_Display') || mName.includes('Innovation_Board');

            obj.castShadow = !isGlass && !obj.name.startsWith('Ground_') && !obj.name.includes('Driveway');
            obj.receiveShadow = !isGlow;

            if (isGlass && mat) {
              mat.transparent = true;
              mat.opacity = mName.includes('Balustrade') ? 0.42 : 0.30;
              mat.roughness = 0.05;
              mat.metalness = 0.15;
              mat.envMapIntensity = 1.65;
              mat.depthWrite = false;
            }
            if (isGlow && mat) {
              mat.emissiveIntensity = mName.includes('Fire') ? 3.2 : 2.6;
            }
            if (isScreen && mat) {
              mat.emissiveIntensity = mName.includes('Investor') ? 1.10 : 0.14;
              mat.roughness = 0.62;
              mat.metalness = 0.0;
            }
            if (mName.includes('Tree_Foliage') && mat) {
              // Subtle dark inner canopy core beneath 3D instanced leaves
              mat.color.setHex(0x2d471d);
              mat.roughness = 0.92;
            }
          }
        });

        scene.add(root);
        setupArchitecturalLights();
        buildWaterAndFountains(manifest);
        buildBotanicalFoliage(manifest);
        applyMood('golden');

        progressFill.style.width = '100%';
        progressLabel.textContent = 'Sanctuary ready.';
        resolve();
      },
      (xhr) => {
        if (xhr.total > 0) {
          const pct = Math.min(99, Math.round((xhr.loaded / xhr.total) * 100));
          progressFill.style.width = `${pct}%`;
          progressLabel.textContent = `Loading architecture & PBR textures… ${pct}%`;
        }
      },
      (err) => {
        progressLabel.textContent = `Load error: ${err.message}`;
        reject(err);
      }
    );
  });
}

// ============================================================================
// Smooth Camera Transitions, Walk Mode & Guided Tour
// ============================================================================
function updateZoneUI(zoneKey) {
  const z = ZONES[zoneKey];
  if (!z) return;
  state.zone = zoneKey;
  document.getElementById('hud-zone-label').textContent = z.title.toUpperCase();
  document.getElementById('zone-tag').textContent = z.tag;
  document.getElementById('zone-title').textContent = z.title;
  document.getElementById('zone-desc').textContent = z.desc;
  document.getElementById('zone-stat').textContent = z.stat;
  document.querySelectorAll('.dock-btn').forEach((b) => {
    b.classList.toggle('active', b.dataset.zone === zoneKey);
  });
}

function goToZone(zoneKey, duration = 1.55) {
  const z = ZONES[zoneKey];
  if (!z) return;
  updateZoneUI(zoneKey);

  if (state.mode === 'tour') {
    setMode('orbit');
  }

  if (state.mode === 'walk') {
    state.walk.floorZ = z.floorZ;
    state.walk.yaw = z.walkYaw;
    state.walk.pitch = -0.02;
    camera.position.copy(z.walkPos);
    syncFloorPills();
    return;
  }

  state.transition = {
    t: 0,
    dur: duration,
    startPos: camera.position.clone(),
    endPos: z.pos.clone(),
    startTarget: controls.target.clone(),
    endTarget: z.target.clone(),
  };
}

function setMode(mode) {
  state.mode = mode;
  state.transition = null;

  document.querySelectorAll('[data-mode]').forEach((b) => {
    b.classList.toggle('active', b.dataset.mode === mode);
  });

  const walkBar = document.getElementById('walk-bar');
  const touchPad = document.getElementById('touch-pad');
  const isTouch = 'ontouchstart' in window || navigator.maxTouchPoints > 0;

  if (mode === 'walk') {
    controls.enabled = false;
    walkBar.classList.remove('hidden');
    if (isTouch) touchPad.classList.remove('hidden');

    // Initialize first-person orientation from current camera look direction
    const dir = new THREE.Vector3();
    camera.getWorldDirection(dir);
    state.walk.yaw = Math.atan2(-dir.x, -dir.z);
    state.walk.pitch = THREE.MathUtils.clamp(Math.asin(dir.y), -1.1, 1.1);

    // If camera is high in aerial orbit, drop cleanly into the current zone's walk position
    if (camera.position.y > 10.5 || camera.position.length() > 62) {
      const z = ZONES[state.zone] || ZONES.porte;
      camera.position.copy(z.walkPos);
      state.walk.floorZ = z.floorZ;
      state.walk.yaw = z.walkYaw;
      state.walk.pitch = -0.02;
    } else {
      // Snap floor elevation to closest architectural level
      const cy = camera.position.y;
      if (cy < -1.0) state.walk.floorZ = -3.8;
      else if (cy > 3.6) state.walk.floorZ = 4.65;
      else state.walk.floorZ = 0.0;
      camera.position.y = state.walk.floorZ + 1.72;
    }
    syncFloorPills();
  } else if (mode === 'tour') {
    controls.enabled = false;
    walkBar.classList.add('hidden');
    touchPad.classList.add('hidden');
    state.tourIdx = 0;
    state.tourT = 0;
    camera.position.copy(TOUR_WAYPOINTS[0].pos);
    controls.target.copy(TOUR_WAYPOINTS[0].target);
    camera.lookAt(controls.target);
    updateZoneUI(TOUR_WAYPOINTS[0].zone);
  } else {
    controls.enabled = true;
    walkBar.classList.add('hidden');
    touchPad.classList.add('hidden');
    // Put orbit target 8m ahead of current view so orbit feels seamless
    const forward = new THREE.Vector3();
    camera.getWorldDirection(forward);
    controls.target.copy(camera.position).addScaledVector(forward, 8.0);
    controls.update();
  }
}

function syncFloorPills() {
  document.querySelectorAll('.floor-btn').forEach((b) => {
    const val = parseFloat(b.dataset.elevation);
    b.classList.toggle('active', Math.abs(val - state.walk.floorZ) < 0.25);
  });
}

function toggleDoors(forceState) {
  state.doorsOpen = typeof forceState === 'boolean' ? forceState : !state.doorsOpen;
  const btn = document.getElementById('btn-doors');
  btn.textContent = state.doorsOpen ? 'Doors: Open' : 'Doors: Closed';
  btn.classList.toggle('active', state.doorsOpen);
}

function toggleFountains(forceState) {
  state.fountainsOn = typeof forceState === 'boolean' ? forceState : !state.fountainsOn;
  const btn = document.getElementById('btn-fountains');
  btn.textContent = state.fountainsOn ? 'Water: On' : 'Water: Off';
  btn.classList.toggle('active', state.fountainsOn);
  for (const fs of fountainSystems) fs.mesh.visible = state.fountainsOn;
  for (const u of waterUniformsList) u.uFountainsOn.value = state.fountainsOn ? 1.0 : 0.0;
}

// ============================================================================
// Input Listeners (Mouse Look in Walk Mode, Keyboard, UI Buttons)
// ============================================================================
function wireInteractions() {
  const dom = renderer.domElement;

  // Interrupt Guided Tour immediately on manual user interaction
  dom.addEventListener('pointerdown', (e) => {
    if (state.mode === 'tour') {
      setMode('orbit');
      return;
    }
    if (state.mode === 'walk') {
      state.walk.dragging = true;
      state.walk.lastX = e.clientX;
      state.walk.lastY = e.clientY;
    } else {
      state.transition = null;
    }
  });

  window.addEventListener('pointermove', (e) => {
    if (state.mode === 'walk' && state.walk.dragging) {
      const dx = e.clientX - state.walk.lastX;
      const dy = e.clientY - state.walk.lastY;
      state.walk.lastX = e.clientX;
      state.walk.lastY = e.clientY;
      state.walk.yaw -= dx * 0.0038;
      state.walk.pitch = THREE.MathUtils.clamp(state.walk.pitch - dy * 0.0034, -1.25, 1.25);
    }
  });

  window.addEventListener('pointerup', () => {
    state.walk.dragging = false;
  });

  // Keyboard shortcuts & WASD walking
  const zoneKeys = ['gates', 'porte', 'mainhall', 'lounge', 'investor', 'innovation', 'courtyard', 'aerial'];
  window.addEventListener('keydown', (e) => {
    if (document.activeElement && document.activeElement.tagName === 'INPUT') return;
    const k = e.key.toLowerCase();
    state.walk.keys.add(k);

    if (['w', 'a', 's', 'd', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright'].includes(k)) {
      if (state.entered && state.mode !== 'walk') {
        setMode('walk');
      }
    }
    if (!state.entered) return;

    if (k >= '1' && k <= '8') {
      goToZone(zoneKeys[parseInt(k, 10) - 1]);
    } else if (k === 'o') {
      toggleDoors();
    } else if (k === 'f') {
      toggleFountains();
    } else if (k === 'l') {
      const order = ['golden', 'twilight', 'daylight'];
      applyMood(order[(order.indexOf(state.mood) + 1) % order.length]);
    }
  });

  window.addEventListener('keyup', (e) => {
    state.walk.keys.delete(e.key.toLowerCase());
  });

  // Access Gate Form
  document.getElementById('gate-form').addEventListener('submit', (e) => {
    e.preventDefault();
    state.entered = true;
    document.getElementById('access-gate').classList.add('hidden');
    document.getElementById('hud').classList.remove('hidden');
    toggleDoors(true);
    goToZone('porte', 2.2);
  });

  // Mode buttons
  document.querySelectorAll('[data-mode]').forEach((btn) => {
    btn.addEventListener('click', () => setMode(btn.dataset.mode));
  });

  // Mood buttons
  document.querySelectorAll('[data-mood]').forEach((btn) => {
    btn.addEventListener('click', () => applyMood(btn.dataset.mood));
  });

  // Zone dock buttons
  document.querySelectorAll('.dock-btn').forEach((btn) => {
    btn.addEventListener('click', () => goToZone(btn.dataset.zone));
  });

  // Floor height pills in walk mode
  document.querySelectorAll('.floor-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.walk.floorZ = parseFloat(btn.dataset.elevation);
      camera.position.y = state.walk.floorZ + 1.72;
      syncFloorPills();
    });
  });

  // Touch D-Pad
  document.querySelectorAll('#touch-pad button').forEach((btn) => {
    const dir = btn.dataset.dir;
    btn.addEventListener('pointerdown', (e) => {
      e.stopPropagation();
      state.walk.touch.add(dir);
    });
    btn.addEventListener('pointerup', () => state.walk.touch.delete(dir));
    btn.addEventListener('pointerleave', () => state.walk.touch.delete(dir));
  });

  // Utility HUD buttons
  document.getElementById('btn-doors').addEventListener('click', () => toggleDoors());
  document.getElementById('btn-fountains').addEventListener('click', () => toggleFountains());
  document.getElementById('btn-card-toggle').addEventListener('click', () => {
    const card = document.getElementById('zone-card');
    card.classList.toggle('minimized');
    document.getElementById('btn-card-toggle').textContent = card.classList.contains('minimized') ? '+' : '−';
  });

  const memoDrawer = document.getElementById('memo-drawer');
  document.getElementById('btn-memo').addEventListener('click', () => memoDrawer.classList.remove('hidden'));
  document.getElementById('btn-memo-close').addEventListener('click', () => memoDrawer.classList.add('hidden'));
  document.getElementById('memo-backdrop').addEventListener('click', () => memoDrawer.classList.add('hidden'));

  const helpModal = document.getElementById('help-modal');
  document.getElementById('btn-help').addEventListener('click', () => helpModal.classList.remove('hidden'));
  document.getElementById('btn-help-close').addEventListener('click', () => helpModal.classList.add('hidden'));
  helpModal.addEventListener('click', (e) => {
    if (e.target === helpModal) helpModal.classList.add('hidden');
  });

  document.getElementById('btn-fullscreen').addEventListener('click', () => {
    if (!document.fullscreenElement) document.documentElement.requestFullscreen?.();
    else document.exitFullscreen?.();
  });

  window.addEventListener('resize', () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
    composer.setSize(window.innerWidth, window.innerHeight);
  });
}

// ============================================================================
// Main Render & Physics Animation Loop (60 FPS)
// ============================================================================
const clock = new THREE.Clock();
const eulerWalk = new THREE.Euler(0, 0, 0, 'YXZ');
const moveVec = new THREE.Vector3();
const forwardVec = new THREE.Vector3();
const rightVec = new THREE.Vector3();

function animate() {
  requestAnimationFrame(animate);
  const dt = Math.min(clock.getDelta(), 0.05);
  const elapsed = clock.elapsedTime;

  // 1. Update GLSL Water Ripples, Fountain Physics & Wind Sway
  for (const u of waterUniformsList) u.uTime.value = elapsed;
  for (const fs of fountainSystems) fs.uniforms.uTime.value = elapsed;
  for (const ws of windShaders) ws.uniforms.uWindTime.value = elapsed;

  // 2. Smoothly animate Bronze Entrance Doors (MainDoor_Pivot_L / R)
  const targetDoorAngle = state.doorsOpen ? THREE.MathUtils.degToRad(92) : 0.0;
  state.doorAngle = THREE.MathUtils.lerp(state.doorAngle, targetDoorAngle, Math.min(1, dt * 3.2));
  if (doorPivotL) doorPivotL.rotation.y = state.doorAngle;
  if (doorPivotR) doorPivotR.rotation.y = -state.doorAngle;

  // 3. Flicker Fireplace Light realistically
  if (fireplaceLight) {
    const moodMult = (MOODS[state.mood] || MOODS.golden).practicalMult;
    const flick = 1.0 + 0.18 * Math.sin(elapsed * 7.4) + 0.10 * Math.cos(elapsed * 13.2);
    fireplaceLight.light.intensity = fireplaceLight.base * moodMult * flick;
  }

  // 4. Pre-Entry slow gentle cinematic sway outside Estate Gates
  if (!state.entered) {
    const swayX = Math.sin(elapsed * 0.22) * 4.5;
    camera.position.set(swayX, 3.6 + Math.sin(elapsed * 0.35) * 0.2, 54.0);
    camera.lookAt(ZONES.gates.target);
  } else if (state.mode === 'orbit') {
    if (state.transition) {
      const tr = state.transition;
      tr.t += dt / tr.dur;
      const k = tr.t >= 1 ? 1 : 1 - Math.pow(1 - tr.t, 3); // Ease-out cubic
      camera.position.lerpVectors(tr.startPos, tr.endPos, k);
      controls.target.lerpVectors(tr.startTarget, tr.endTarget, k);
      if (tr.t >= 1) state.transition = null;
    }
    controls.update();
  } else if (state.mode === 'walk') {
    eulerWalk.set(state.walk.pitch, state.walk.yaw, 0);
    camera.quaternion.setFromEuler(eulerWalk);

    const k = state.walk.keys;
    const tc = state.walk.touch;
    const speed = (k.has('shift') ? 8.5 : 4.2) * dt;

    forwardVec.set(-Math.sin(state.walk.yaw), 0, -Math.cos(state.walk.yaw));
    rightVec.set(Math.cos(state.walk.yaw), 0, -Math.sin(state.walk.yaw));
    moveVec.set(0, 0, 0);

    if (k.has('w') || k.has('arrowup') || tc.has('forward')) moveVec.add(forwardVec);
    if (k.has('s') || k.has('arrowdown') || tc.has('backward')) moveVec.sub(forwardVec);
    if (k.has('d') || k.has('arrowright') || tc.has('right')) moveVec.add(rightVec);
    if (k.has('a') || k.has('arrowleft') || tc.has('left')) moveVec.sub(rightVec);

    if (moveVec.lengthSq() > 0) {
      moveVec.normalize().multiplyScalar(speed);
      camera.position.add(moveVec);
    }
    if (k.has('e')) state.walk.floorZ = Math.min(12.0, state.walk.floorZ + 3.2 * dt);
    if (k.has('q')) state.walk.floorZ = Math.max(-3.8, state.walk.floorZ - 3.2 * dt);

    // Keep within estate grounds
    camera.position.x = THREE.MathUtils.clamp(camera.position.x, -48, 48);
    camera.position.z = THREE.MathUtils.clamp(camera.position.z, -48, 64);
    camera.position.y = THREE.MathUtils.lerp(camera.position.y, state.walk.floorZ + 1.72, Math.min(1, dt * 8));
  } else if (state.mode === 'tour') {
    const cur = TOUR_WAYPOINTS[state.tourIdx];
    const nxt = TOUR_WAYPOINTS[(state.tourIdx + 1) % TOUR_WAYPOINTS.length];
    state.tourT += dt / cur.dur;
    if (state.tourT >= 1.0) {
      state.tourT = 0;
      state.tourIdx = (state.tourIdx + 1) % TOUR_WAYPOINTS.length;
      updateZoneUI(TOUR_WAYPOINTS[state.tourIdx].zone);
    } else {
      const s = state.tourT * state.tourT * (3 - 2 * state.tourT); // Smoothstep
      camera.position.lerpVectors(cur.pos, nxt.pos, s);
      controls.target.lerpVectors(cur.target, nxt.target, s);
      camera.lookAt(controls.target);
    }
  }

  composer.render();
}

// ============================================================================
// Boot
// ============================================================================
wireInteractions();
loadEstate().then(() => {
  document.getElementById('loader').classList.add('hidden');
  document.getElementById('access-gate').classList.remove('hidden');
  animate();
});
