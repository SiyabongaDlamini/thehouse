import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { Sky } from 'three/addons/objects/Sky.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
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
    interior: false,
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
    interior: false,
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
    interior: true,
  },
  lounge: {
    id: 'lounge',
    tag: 'FIRESIDE • ZONE 04',
    title: 'The Private Lounge',
    desc: 'Low-lit walnut-coffered fireside salon with tailored cognac leather club chairs, forged hearth grate, and dusk views onto the sunken courtyard.',
    stat: 'Fireside Intimacy • 2700K Hearth Anchor & Soft Shadows',
    pos: b2t(2.6, 2.3, 1.85),
    target: b2t(-2.4, 5.6, 1.35),
    walkPos: b2t(0.4, 2.4, 1.72),
    walkYaw: 0.35,
    floorZ: 0.0,
    interior: true,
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
    interior: true,
  },
  innovation: {
    id: 'innovation',
    tag: 'WEST SUITE • ZONE 06',
    title: 'Innovation & Collaboration Suite',
    desc: 'Stepped travertine stage showcasing the levitating chrome biometric crown visor under a glowing halo ring, backed by the obsidian Deal-Flow Masterplan wall.',
    stat: 'Chrome Biometric Crown Visor • Dark Obsidian Glass Display',
    pos: b2t(-6.1, -3.4, 1.92),
    target: b2t(-11.4, 0.35, 1.88),
    walkPos: b2t(-6.8, -2.5, 1.72),
    walkYaw: 1.15,
    floorZ: 0.0,
    interior: true,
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
    interior: false,
  },
  aerial: {
    id: 'aerial',
    tag: 'ESTATE OVERVIEW • ZONE 08',
    title: 'Aerial Estate Vista',
    desc: 'Full bird’s-eye perspective of the U-shaped neoclassical limestone estate, standing-seam zinc roofs, barrel dormers, reflecting pool, and mature oak woodland.',
    stat: 'Complete 3D Architectural Asset • Full 360° Free Exploration',
    pos: b2t(28.0, -44.0, 22.0),
    target: b2t(0.0, 4.0, 2.5),
    walkPos: b2t(0.0, 6.2, 6.37),
    walkYaw: Math.PI,
    floorZ: 4.65,
    interior: false,
  },
};

// Scripted entry sequence upon unlocking the Founding Access Key:
// Estate Gates -> glide past fountain & open Porte-Cochère -> Main Hall!
const ENTRY_GLIDE = [
  { pos: b2t(0.0, -48.0, 3.3), target: b2t(0.0, -9.0, 4.4), zone: 'gates', dur: 1.6 },
  { pos: b2t(0.0, -14.2, 2.15), target: b2t(0.0, 1.0, 2.3), zone: 'porte', dur: 2.3 },
  { pos: b2t(0.0, -5.6, 2.15), target: b2t(0.0, 4.8, 2.05), zone: 'mainhall', dur: 2.2 },
];

const TOUR_WAYPOINTS = [
  { pos: b2t(0.0, -54.0, 3.6), target: b2t(0.0, -10.0, 5.2), zone: 'gates', dur: 6.0 },
  { pos: b2t(4.2, -23.0, 2.4), target: b2t(0.0, -7.8, 3.3), zone: 'porte', dur: 6.0 },
  { pos: b2t(0.0, -11.5, 2.0), target: b2t(0.0, 1.5, 2.2), zone: 'porte', dur: 5.0 },
  { pos: b2t(0.0, -4.2, 2.1), target: b2t(0.0, 5.5, 1.9), zone: 'mainhall', dur: 5.5 },
  { pos: b2t(6.4, -3.2, 1.95), target: b2t(11.6, 0.3, 2.0), zone: 'investor', dur: 6.5 },
  { pos: b2t(-6.1, -3.4, 1.92), target: b2t(-11.4, 0.35, 1.88), zone: 'innovation', dur: 6.5 },
  { pos: b2t(2.6, 2.3, 1.85), target: b2t(-2.4, 5.6, 1.35), zone: 'lounge', dur: 6.0 },
  { pos: b2t(0.0, 8.8, 7.6), target: b2t(0.0, 20.5, -2.5), zone: 'courtyard', dur: 6.5 },
  { pos: b2t(0.0, 31.2, 3.5), target: b2t(0.0, 14.5, -1.6), zone: 'courtyard', dur: 6.5 },
  { pos: b2t(28.0, -42.0, 22.0), target: b2t(0.0, 4.0, 2.5), zone: 'aerial', dur: 7.0 },
];

// ============================================================================
// Lighting Mood Presets (Clamped Exposure <= 0.88, Balanced Twilight Ratios)
// ============================================================================
const MOODS = {
  golden: {
    sunElev: 17,
    sunAzim: -124,
    turbidity: 4.8,
    rayleigh: 2.0,
    mie: 0.006,
    mieG: 0.84,
    sunColor: 0xffc88a,
    sunIntensity: 3.1,
    hemiSky: 0x7aa2d4,
    hemiGround: 0x43382c,
    hemiIntensity: 0.42,
    hemiInterior: 0.22,
    envOutdoor: 0.62,
    envIndoor: 0.24,
    fogColor: 0xd0beaa,
    fogDensity: 0.0018,
    exposure: 0.84,
    practicalMult: 0.85,
    bloomStrength: 0.26,
  },
  twilight: {
    sunElev: 2.2,
    sunAzim: -135,
    turbidity: 7.5,
    rayleigh: 3.2,
    mie: 0.011,
    mieG: 0.86,
    sunColor: 0xff8d58,
    sunIntensity: 0.95,
    hemiSky: 0x1c283d,
    hemiGround: 0x12151c,
    hemiIntensity: 0.26,
    hemiInterior: 0.16,
    envOutdoor: 0.42,
    envIndoor: 0.18,
    fogColor: 0x161d2e,
    fogDensity: 0.0034,
    exposure: 0.85,
    practicalMult: 1.0, // Localized 2700K pools calibrated cleanly for twilight — zero blowout!
    bloomStrength: 0.32,
  },
  daylight: {
    sunElev: 44,
    sunAzim: -112,
    turbidity: 2.2,
    rayleigh: 1.1,
    mie: 0.003,
    mieG: 0.75,
    sunColor: 0xfff4e2,
    sunIntensity: 3.4,
    hemiSky: 0xa6caf5,
    hemiGround: 0x625a4c,
    hemiIntensity: 0.62,
    hemiInterior: 0.32,
    envOutdoor: 0.72,
    envIndoor: 0.30,
    fogColor: 0xd2e1ef,
    fogDensity: 0.0013,
    exposure: 0.87,
    practicalMult: 0.45,
    bloomStrength: 0.20,
  },
};

// ============================================================================
// Core Renderer, ACES Filmic Tone Mapping, GTAO Contact AO & Bloom (>1.15)
// ============================================================================
const container = document.getElementById('canvas-container');
const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(0x161d2e, 0.0034);

const camera = new THREE.PerspectiveCamera(48, window.innerWidth / window.innerHeight, 0.12, 420);
camera.position.copy(ZONES.gates.pos);

const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.85;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.xr.enabled = true;
container.appendChild(renderer.domElement);

// Post-processing pipeline: RenderPass -> GTAO Contact AO -> Strict HDR Bloom (>1.15) -> OutputPass
const composer = new EffectComposer(renderer);
const renderPass = new RenderPass(scene, camera);
composer.addPass(renderPass);

const gtaoPass = new GTAOPass(scene, camera, window.innerWidth, window.innerHeight);
gtaoPass.output = GTAOPass.OUTPUT.Default;
gtaoPass.updateGtaoMaterial({
  radius: 0.44,
  distanceExponent: 1.75,
  thickness: 1.0,
  scale: 1.18,
  samples: 12,
  distanceFallOff: 0.85,
});
gtaoPass.updatePdMaterial({
  lumaPhi: 8.0,
  depthPhi: 2.0,
  normalPhi: 3.0,
  radius: 4.0,
  samples: 8,
});
composer.addPass(gtaoPass);

// Strict luminanceThreshold = 1.15 so ONLY true HDR emissive bulbs/embers/halo bloom!
const bloomPass = new UnrealBloomPass(
  new THREE.Vector2(window.innerWidth, window.innerHeight),
  0.32,
  0.38,
  1.15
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

// Primary Sun + Cool Twilight Hemisphere
const sunLight = new THREE.DirectionalLight(0xff8d58, 0.95);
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

const hemiLight = new THREE.HemisphereLight(0x1c283d, 0x12151c, 0.26);
scene.add(hemiLight);

const practicalLights = [];
let fireplaceLight = null;
let doorPivotL = null;
let doorPivotR = null;
let visorPivot = null;
let visorBaseY = 1.72;

const state = {
  entered: false,
  mode: 'orbit', // 'orbit' | 'walk' | 'tour'
  mood: 'twilight',
  zone: 'gates',
  doorsOpen: false,
  doorAngle: 0.0,
  fountainsOn: true,
  transition: null,
  entryQueue: [],
  tourIdx: 0,
  tourT: 0,
  isInteriorCam: false,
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
// Lighting & Sky Setup (with Interior vs Exterior Ambient Balance)
// ============================================================================
function isCameraIndoors(p) {
  // Main mansion interior footprint in Three.js Y-up (bx = p.x, by = -p.z, bz = p.y)
  const bx = p.x;
  const by = -p.z;
  const bz = p.y;
  return bx > -13.2 && bx < 13.2 && by > -7.2 && by < 9.2 && bz > -0.2 && bz < 8.9;
}

function applyMood(moodKey) {
  const m = MOODS[moodKey] || MOODS.twilight;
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
  scene.environmentIntensity = state.isInteriorCam ? m.envIndoor : m.envOutdoor;

  sunLight.position.copy(sunDir).multiplyScalar(85);
  sunLight.color.setHex(m.sunColor);
  sunLight.intensity = m.sunIntensity;

  hemiLight.color.setHex(m.hemiSky);
  hemiLight.groundColor.setHex(m.hemiGround);
  hemiLight.intensity = state.isInteriorCam ? m.hemiInterior : m.hemiIntensity;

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
  // Physically calibrated localized 2700K (#ff9e5e) PointLights with decay = 2.0
  // and realistic distance cutoffs. Primary interior fixtures cast soft shadows!
  const specs = [
    // Exterior Porte-Cochère & Estate Entry Gates
    { pos: b2t(0.0, -9.65, 5.35), color: 0xffa860, base: 18.0, dist: 16, shadow: false },
    { pos: b2t(-7.2, -46.8, 4.35), color: 0xffa258, base: 11.0, dist: 14, shadow: false },
    { pos: b2t(7.2, -46.8, 4.35), color: 0xffa258, base: 11.0, dist: 14, shadow: false },

    // Main Hall Chandelier (warm architectural pool casting grounded shadows)
    { pos: b2t(0.0, -2.50, 5.45), color: 0xffad6c, base: 16.5, dist: 15, shadow: true },
    { pos: b2t(0.0, 3.40, 7.10), color: 0xffa664, base: 7.5, dist: 12, shadow: false },

    // Private Lounge: Fireside Intimacy (Fireplace is the warm visual anchor!)
    { pos: b2t(-4.15, 5.40, 0.85), color: 0xff7f36, base: 11.0, dist: 10.5, shadow: true, fire: true },
    { pos: b2t(2.55, 3.75, 1.75), color: 0xff9e5e, base: 2.8, dist: 6.5, shadow: false },
    { pos: b2t(2.55, 7.05, 1.75), color: 0xff9e5e, base: 2.8, dist: 6.5, shadow: false },

    // East Wing: The Investor Room (executive pool over table, zero washout on screen)
    { pos: b2t(9.10, 0.30, 2.85), color: 0xffb87c, base: 10.5, dist: 11.5, shadow: true },
    { pos: b2t(7.40, -2.20, 2.65), color: 0xffa060, base: 3.2, dist: 7.5, shadow: false },

    // West Wing: Innovation & Collaboration Suite (halo pool + crisp pedestal accent)
    { pos: b2t(-8.90, 0.50, 2.95), color: 0xffd2a4, base: 9.5, dist: 11.0, shadow: true },
    { pos: b2t(-8.90, 0.50, 2.35), color: 0xdbeaff, base: 2.6, dist: 4.5, shadow: false }, // Cool highlight on Chrome Visor

    // Sunken Courtyard Pool Caustic Bounce & Rear Portal
    { pos: b2t(0.0, 13.6, -2.5), color: 0x38cde6, base: 9.5, dist: 12, shadow: false },
    { pos: b2t(0.0, 19.9, -2.5), color: 0x38cde6, base: 11.0, dist: 13, shadow: false },
    { pos: b2t(0.0, 26.2, -2.5), color: 0x38cde6, base: 9.5, dist: 12, shadow: false },
    { pos: b2t(0.0, 10.2, -1.2), color: 0xffa860, base: 10.0, dist: 13, shadow: false },
  ];

  for (const s of specs) {
    const light = new THREE.PointLight(s.color, s.base, s.dist, 2.0);
    light.position.copy(s.pos);
    if (s.shadow) {
      light.castShadow = true;
      light.shadow.mapSize.set(512, 512);
      light.shadow.bias = -0.0022;
      light.shadow.normalBias = 0.025;
      light.shadow.radius = 3.0;
    }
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
    uSkyColor: { value: new THREE.Color(0x1c283d) },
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
        w += sin(wp.x * 2.1 + uTime * 2.2) * 0.014;
        w += cos(wp.z * 2.5 - uTime * 1.9) * 0.012;
        w += sin((wp.x + wp.z) * 4.2 + uTime * 3.1) * 0.006;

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
            foam += smoothstep(0.95, 0.12, d) * (0.55 + 0.45 * n2);
          }
        }

        vec3 N = normalize(vec3(nx, 1.0, nz));
        vec3 V = normalize(cameraPosition - vWorldPos);
        float fresnel = pow(1.0 - max(dot(N, V), 0.0), 3.6);
        fresnel = clamp(0.14 + 0.86 * fresnel, 0.0, 1.0);

        float c1 = abs(sin((uv.x * 2.4 + n1 * 2.2) + uTime * 0.9));
        float c2 = abs(cos((uv.y * 2.6 + n2 * 2.0) - uTime * 0.7));
        float caustic = pow(1.0 - min(c1, c2), 5.0) * 0.32;

        vec3 waterCol = mix(uDeepColor, uShallowColor, 0.45 + vWaveH * 8.0) + vec3(0.24, 0.72, 0.84) * caustic;
        vec3 reflCol = mix(uSkyColor * 0.95, vec3(0.92, 0.88, 0.80), 0.18);

        vec3 H = normalize(uSunDir + V);
        float spec = pow(max(dot(N, H), 0.0), 190.0) * 1.8;

        vec3 col = mix(waterCol, reflCol, fresnel) + vec3(1.0, 0.92, 0.80) * spec;
        col = mix(col, vec3(0.90, 0.95, 0.98), clamp(foam * 0.78, 0.0, 0.88));

        float alpha = clamp(0.76 + fresnel * 0.2 + foam * 0.22, 0.76, 0.95);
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
      const mat = createWaterMaterial(courtJets);
      for (const [idx, r] of p.rects.entries()) {
        const w = r[1] - r[0];
        const d = r[3] - r[2];
        const geo = new THREE.PlaneGeometry(w, d, 42, 72);
        geo.rotateX(-Math.PI / 2);
        const mesh = new THREE.Mesh(geo, mat);
        mesh.position.copy(b2t(0.5 * (r[0] + r[1]), 0.5 * (r[2] + r[3]), p.z + idx * 0.002));
        scene.add(mesh);
      }
    }
  }

  // GPU-accelerated Newtonian g=9.81 m/s^2 ballistic droplet fountains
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

        float life = t / flightT;
        vAlpha = smoothstep(0.0, 0.06, life) * smoothstep(1.0, 0.86, life) * (0.42 + 0.30 * (1.0 - life));

        vec4 mvPos = modelViewMatrix * vec4(p, 1.0);
        gl_PointSize = clamp((34.0 * uPixelRatio) / max(-mvPos.z, 1.5), 1.6, 9.5);
        gl_Position = projectionMatrix * mvPos;
      }
    `,
    fragmentShader: /* glsl */ `
      varying float vAlpha;
      void main() {
        float d = length(gl_PointCoord - vec2(0.5));
        if (d > 0.5) discard;
        float soft = smoothstep(0.5, 0.08, d);
        gl_FragColor = vec4(0.88, 0.94, 0.99, soft * vAlpha * 0.65);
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
      n.copy(v).add(new THREE.Vector3(0, h * 0.38, 0)).normalize();
      norm.push(n.x, n.y, n.z);
      uvs.push(gu.getX(i), gu.getY(i));
    }
    const gi = g.index;
    for (let i = 0; i < gi.count; i++) idx.push(gi.getX(i) + offset);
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
  const S = 512;
  const c = document.createElement('canvas');
  c.width = S;
  c.height = S;
  const ctx = c.getContext('2d');
  ctx.clearRect(0, 0, S, S);

  let seed = 1337;
  const rand = () => {
    seed = (seed * 16807) % 2147483647;
    return (seed - 1) / 2147483646;
  };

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
    ctx.bezierCurveTo(wid * 0.65, len * 0.34, wid * 0.95, len * 0.10, wid * 0.62, -len * 0.04);
    ctx.bezierCurveTo(wid * 1.02, -len * 0.16, wid * 0.72, -len * 0.38, wid * 0.28, -len * 0.42);
    ctx.quadraticCurveTo(wid * 0.14, -len * 0.52, 0, -len * 0.56);
    ctx.quadraticCurveTo(-wid * 0.14, -len * 0.52, -wid * 0.30, -len * 0.40);
    ctx.bezierCurveTo(-wid * 0.76, -len * 0.36, -wid * 1.00, -len * 0.14, -wid * 0.60, -len * 0.02);
    ctx.bezierCurveTo(-wid * 0.92, len * 0.12, -wid * 0.62, len * 0.34, 0, len * 0.52);
    ctx.closePath();
    ctx.fill();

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

  for (let i = 0; i < 34; i++) {
    const a = rand() * Math.PI * 2;
    const rad = Math.pow(rand(), 0.62) * 185;
    drawLeaf(256 + Math.cos(a) * rad, 252 + Math.sin(a) * rad * 0.94, 62 + rand() * 36, 26 + rand() * 14, a + (rand() - 0.5) * 1.3, 0.08 + rand() * 0.32);
  }
  for (let i = 0; i < 36; i++) {
    const a = rand() * Math.PI * 2;
    const rad = Math.pow(rand(), 0.58) * 198;
    drawLeaf(256 + Math.cos(a) * rad, 248 + Math.sin(a) * rad * 0.92, 58 + rand() * 34, 24 + rand() * 13, a + (rand() - 0.5) * 1.2, 0.35 + rand() * 0.40);
  }
  for (let i = 0; i < 20; i++) {
    const a = rand() * Math.PI * 2;
    const rad = Math.pow(rand(), 0.55) * 175;
    drawLeaf(256 + Math.cos(a) * rad, 236 + Math.sin(a) * rad * 0.88, 52 + rand() * 28, 22 + rand() * 11, a + (rand() - 0.5) * 1.1, 0.68 + rand() * 0.32);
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
    const t = rand();
    ctx.save();
    ctx.translate(128 + Math.cos(a) * rad, 128 + Math.sin(a) * rad);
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
    roughness: 0.78,
    metalness: 0.0,
    side: THREE.DoubleSide,
  });
  attachWindSway(boughMat, 0.085, 1.35);

  const depthMat = new THREE.MeshDepthMaterial({
    depthPacking: THREE.RGBADepthPacking,
    map: oakTex,
    alphaTest: 0.42,
  });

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
    const treeWarmShift = (rand() - 0.5) * 0.16;
    const targetList = tc.far ? farClusters : heroClusters;

    for (const lobe of lobes) {
      const [bx, by, bz, rxy, rz] = lobe;
      const lobeCenter = b2t(bx, by, bz);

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
      dummy.rotation.set((rand() - 0.5) * 0.9, rand() * Math.PI * 2, (rand() - 0.5) * 0.9);
      dummy.scale.set(
        t.sc * (0.88 + rand() * 0.24),
        t.sc * (0.82 + rand() * 0.28),
        t.sc * (0.88 + rand() * 0.24)
      );
      dummy.updateMatrix();
      inst.setMatrixAt(i, dummy.matrix);
      col.setRGB(
        THREE.MathUtils.clamp(t.ao * (0.94 + t.warm), 0.25, 1.15),
        THREE.MathUtils.clamp(t.ao * (1.00 + t.warm * 0.4), 0.30, 1.15),
        THREE.MathUtils.clamp(t.ao * (0.76 - t.warm * 0.25), 0.20, 0.98)
      );
      inst.setColorAt(i, col);
    }
    inst.instanceMatrix.needsUpdate = true;
    inst.instanceColor.needsUpdate = true;
    scene.add(inst);
  }

  spawnTreeInstMesh(heroClusters, true);
  spawnTreeInstMesh(farClusters, false);

  // Boxwood Hedges micro-leaf sprigs
  const boxTex = makeBoxwoodSprigTexture();
  const boxGeo = createCrossedLeafGeometry(0.36, 0.34);
  const boxMat = new THREE.MeshStandardMaterial({
    map: boxTex,
    alphaTest: 0.38,
    roughness: 0.80,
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

  // Real 3D Meadow Grass Clumps
  const grassTex = makeGrassBladeTexture();
  const grassGeo = createCrossedLeafGeometry(0.42, 0.32);
  grassGeo.translate(0, 0.14, 0);
  const grassMat = new THREE.MeshStandardMaterial({
    map: grassTex,
    alphaTest: 0.35,
    roughness: 0.78,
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
// Load Draco-Compressed Estate GLB + Albedo Cap + Wood UV Calibration
// ============================================================================
async function loadEstate() {
  const progressFill = document.getElementById('progress-fill');
  const progressLabel = document.getElementById('progress-label');

  const CACHE_BUST = 'v=5';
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
        const calibratedMats = new Set();

        root.traverse((obj) => {
          if (obj.name === 'MainDoor_Pivot_L') doorPivotL = obj;
          if (obj.name === 'MainDoor_Pivot_R') doorPivotR = obj;
          if (obj.name === 'Innovation_Visor_Pivot') {
            visorPivot = obj;
            visorBaseY = obj.position.y;
          }
          if (obj.name.startsWith('Tree_') && obj.name.includes('Canopy')) {
            obj.visible = false;
            return;
          }

          if (obj.isMesh && obj.material) {
            const mat = obj.material;
            const mName = mat.name || '';
            const isGlass = mName.includes('Glass');
            const isGlow = mName.includes('Lantern_Glow') || mName.includes('Fire_Ember');
            const isScreen = mName.includes('Investor_Display') || mName.includes('Innovation_Board');
            const isFloorLampShade = obj.name.includes('FloorLamp_Shade');

            obj.castShadow = !isGlass && !isGlow && !obj.name.startsWith('Ground_') && !obj.name.includes('Driveway') && !obj.name.includes('Floor');
            obj.receiveShadow = !isGlow;

            // Lampshades: warm translucent linen glow WITHOUT triggering HDR bloom!
            if (isFloorLampShade) {
              const shadeMat = mat.clone();
              shadeMat.toneMapped = true;
              shadeMat.color.setHex(0xdfd3be);
              shadeMat.emissive.setHex(0xffb56e);
              shadeMat.emissiveIntensity = 0.65;
              shadeMat.roughness = 0.85;
              obj.material = shadeMat;
              return;
            }

            // Properly tile walnut wood textures proportionally to each mesh's physical size
            if (mName.includes('Walnut_Wood') && mat.map) {
              const wMat = mat.clone();
              wMat.color.setHex(0xd4c8bc);
              wMat.roughness = 0.36;
              wMat.envMapIntensity = 0.45;
              obj.geometry.computeBoundingBox();
              const bb = obj.geometry.boundingBox;
              const sz = new THREE.Vector3();
              bb.getSize(sz);
              const spanMax = Math.max(sz.x, sz.y, sz.z, 1.0);
              const rep = THREE.MathUtils.clamp(spanMax / 2.6, 1.0, 3.2);
              const cloneTex = (t) => {
                const ct = t.clone();
                ct.wrapS = THREE.RepeatWrapping;
                ct.wrapT = THREE.RepeatWrapping;
                ct.repeat.set(rep, rep);
                ct.needsUpdate = true;
                return ct;
              };
              wMat.map = cloneTex(mat.map);
              if (mat.normalMap) wMat.normalMap = cloneTex(mat.normalMap);
              obj.material = wMat;
              return;
            }

            if (calibratedMats.has(mat)) return;
            calibratedMats.add(mat);

            // 1. Glass: realistic reflections without over-glare
            if (isGlass) {
              mat.transparent = true;
              mat.opacity = mName.includes('Balustrade') ? 0.42 : 0.32;
              mat.roughness = 0.06;
              mat.metalness = 0.15;
              mat.envMapIntensity = 1.35;
              mat.depthWrite = false;
            }
            // 2. TRUE HDR LIGHT EMITTERS ONLY: toneMapped = false, emissiveIntensity 1.6-2.2 (>1.15 bloom threshold)
            else if (isGlow) {
              mat.toneMapped = false;
              mat.emissiveIntensity = mName.includes('Fire') ? 2.2 : 1.75;
            }
            // 3. PRESENTATION SCREENS: crisp high-contrast dark obsidian glass, STRICTLY ZERO BLOOM!
            else if (isScreen) {
              mat.toneMapped = true;
              mat.color.setHex(0xe8e8e8);
              mat.emissiveIntensity = mName.includes('Investor') ? 0.88 : 0.92;
              mat.roughness = 0.65;
              mat.metalness = 0.05;
              mat.envMapIntensity = 0.22;
            }
            // 4. CAP BRIGHT LIMESTONE / PLASTER / PAVER ALBEDOS (#c8c4bc–#d4d0c8) & RAISE WALL ROUGHNESS (0.78-0.84)
            else if (mName.includes('Limestone') || mName.includes('Terrace_Paver')) {
              mat.color.setHex(0xcbc7bf);
              mat.roughness = Math.max(mat.roughness || 0.75, 0.82);
              mat.envMapIntensity = 0.32;
            }
            // 5. CALACATTA MARBLE FLOORS: cap albedo to #c8c4bc, refined satin roughness 0.24
            else if (mName.includes('Marble_Floor')) {
              mat.color.setHex(0xc8c4bc);
              mat.roughness = 0.24;
              mat.envMapIntensity = 0.42;
            }
            // 6. NERO MARQUINA MARBLE: rich glossy black obsidian vein contrast
            else if (mName.includes('Nero_Marble')) {
              mat.roughness = 0.18;
              mat.envMapIntensity = 0.65;
            }
            // 7. CREAM LINEN SOFA / DRAPES: cap albedo below pure white so it never clips
            else if (mName.includes('Linen_Cream')) {
              mat.color.setHex(0xc6c1b7);
              mat.roughness = 0.88;
              mat.envMapIntensity = 0.20;
            }
            // 8. LIQUID MIRROR CHROME BIOMETRIC CROWN VISOR
            else if (mName.includes('Chrome_Liquid')) {
              mat.color.setHex(0xe8eef8);
              mat.metalness = 1.0;
              mat.roughness = 0.06;
              mat.envMapIntensity = 1.85;
            }
          }
        });

        scene.add(root);
        setupArchitecturalLights();
        buildWaterAndFountains(manifest);
        buildBotanicalFoliage(manifest);
        applyMood('twilight');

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
// Smooth Camera Transitions, Scripted Entry Glide, Walk Mode, Tour & WebXR
// ============================================================================
function showToast(msg, ms = 3600) {
  const el = document.getElementById('toast');
  if (!el) return;
  el.textContent = msg;
  el.classList.remove('hidden');
  clearTimeout(showToast._tid);
  showToast._tid = setTimeout(() => el.classList.add('hidden'), ms);
}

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
  state.entryQueue = [];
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

function startScriptedEntryGlide() {
  state.entryQueue = ENTRY_GLIDE.map((step) => ({
    pos: step.pos.clone(),
    target: step.target.clone(),
    zone: step.zone,
    dur: step.dur,
  }));
  advanceEntryQueue();
}

function advanceEntryQueue() {
  if (!state.entryQueue.length) {
    state.transition = null;
    return;
  }
  const nxt = state.entryQueue.shift();
  updateZoneUI(nxt.zone);
  state.transition = {
    t: 0,
    dur: nxt.dur,
    startPos: camera.position.clone(),
    endPos: nxt.pos,
    startTarget: controls.target.clone(),
    endTarget: nxt.target,
    isEntryStep: true,
  };
}

function setMode(mode) {
  state.mode = mode;
  state.transition = null;
  state.entryQueue = [];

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

    const dir = new THREE.Vector3();
    camera.getWorldDirection(dir);
    state.walk.yaw = Math.atan2(-dir.x, -dir.z);
    state.walk.pitch = THREE.MathUtils.clamp(Math.asin(dir.y), -1.1, 1.1);

    if (camera.position.y > 10.5 || camera.position.length() > 62) {
      const z = ZONES[state.zone] || ZONES.porte;
      camera.position.copy(z.walkPos);
      state.walk.floorZ = z.floorZ;
      state.walk.yaw = z.walkYaw;
      state.walk.pitch = -0.02;
    } else {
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

// WebXR Spatial Bridge (instant headset immersion on Vision Pro / Quest / PCVR)
let currentXRSession = null;
async function toggleWebXR() {
  const btn = document.getElementById('btn-vr');
  if (currentXRSession) {
    await currentXRSession.end();
    return;
  }
  if (!('xr' in navigator)) {
    showToast('WebXR Ready — Open this URL in Apple Vision Pro, Meta Quest, or a WebXR headset to enter VR.');
    return;
  }
  try {
    const supported = await navigator.xr.isSessionSupported('immersive-vr');
    if (!supported) {
      showToast('WebXR Enabled — Connect a VR headset or open on Quest / Vision Pro to enter immersive scale.');
      return;
    }
    const session = await navigator.xr.requestSession('immersive-vr', {
      optionalFeatures: ['local-floor', 'bounded-floor', 'hand-tracking'],
    });
    currentXRSession = session;
    btn.classList.add('active');
    btn.textContent = 'Exit VR';
    session.addEventListener('end', () => {
      currentXRSession = null;
      btn.classList.remove('active');
      btn.textContent = 'Enter VR';
    });
    await renderer.xr.setSession(session);
  } catch (err) {
    showToast(`WebXR session unavailable: ${err.message}`);
  }
}

// ============================================================================
// Input Listeners
// ============================================================================
function wireInteractions() {
  const dom = renderer.domElement;

  dom.addEventListener('pointerdown', (e) => {
    state.entryQueue = [];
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
      const order = ['twilight', 'golden', 'daylight'];
      applyMood(order[(order.indexOf(state.mood) + 1) % order.length]);
    }
  });

  window.addEventListener('keyup', (e) => {
    state.walk.keys.delete(e.key.toLowerCase());
  });

  // Founding Access Key Unlock -> opens bronze doors & glides from Estate Gates through Porte-Cochère into Main Hall!
  document.getElementById('gate-form').addEventListener('submit', (e) => {
    e.preventDefault();
    const code = (document.getElementById('pass-code').value || '').trim();
    if (code.length < 4) {
      showToast('Enter your 6-digit Founding Access Key (demo pass: 202601).');
      return;
    }
    state.entered = true;
    document.getElementById('access-gate').classList.add('hidden');
    document.getElementById('hud').classList.remove('hidden');
    toggleDoors(true);
    startScriptedEntryGlide();
  });

  document.querySelectorAll('[data-mode]').forEach((btn) => {
    btn.addEventListener('click', () => setMode(btn.dataset.mode));
  });
  document.getElementById('btn-vr')?.addEventListener('click', () => toggleWebXR());

  document.querySelectorAll('[data-mood]').forEach((btn) => {
    btn.addEventListener('click', () => applyMood(btn.dataset.mood));
  });

  document.querySelectorAll('.dock-btn').forEach((btn) => {
    btn.addEventListener('click', () => goToZone(btn.dataset.zone));
  });

  document.querySelectorAll('.floor-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.walk.floorZ = parseFloat(btn.dataset.elevation);
      camera.position.y = state.walk.floorZ + 1.72;
      syncFloorPills();
    });
  });

  document.querySelectorAll('#touch-pad button').forEach((btn) => {
    const dir = btn.dataset.dir;
    btn.addEventListener('pointerdown', (e) => {
      e.stopPropagation();
      state.walk.touch.add(dir);
    });
    btn.addEventListener('pointerup', () => state.walk.touch.delete(dir));
    btn.addEventListener('pointerleave', () => state.walk.touch.delete(dir));
  });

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
    gtaoPass.setSize(window.innerWidth, window.innerHeight);
  });
}

// ============================================================================
// Main Render & Physics Animation Loop (WebXR + Desktop 60 FPS)
// ============================================================================
const clock = new THREE.Clock();
const eulerWalk = new THREE.Euler(0, 0, 0, 'YXZ');
const moveVec = new THREE.Vector3();
const forwardVec = new THREE.Vector3();
const rightVec = new THREE.Vector3();

function animate() {
  const dt = Math.min(clock.getDelta(), 0.05);
  const elapsed = clock.elapsedTime;

  // 1. Update GLSL Water Ripples, Fountain Physics & Wind Sway
  for (const u of waterUniformsList) u.uTime.value = elapsed;
  for (const fs of fountainSystems) fs.uniforms.uTime.value = elapsed;
  for (const ws of windShaders) ws.uniforms.uWindTime.value = elapsed;

  // 2. Smoothly animate Bronze Entrance Doors (MainDoor_Pivot_L / R)
  const targetDoorAngle = state.doorsOpen ? THREE.MathUtils.degToRad(92) : 0.0;
  state.doorAngle = THREE.MathUtils.lerp(state.doorAngle, targetDoorAngle, Math.min(1, dt * 3.0));
  if (doorPivotL) doorPivotL.rotation.y = state.doorAngle;
  if (doorPivotR) doorPivotR.rotation.y = -state.doorAngle;

  // 3. Levitate & Rotate the Chrome Biometric Crown Visor above Innovation Suite Pedestal
  if (visorPivot) {
    visorPivot.rotation.y = elapsed * 0.55;
    visorPivot.rotation.z = Math.sin(elapsed * 0.9) * 0.06;
    visorPivot.position.y = visorBaseY + Math.sin(elapsed * 1.6) * 0.045;
  }

  // 4. Flicker Fireplace Light realistically
  if (fireplaceLight) {
    const moodMult = (MOODS[state.mood] || MOODS.twilight).practicalMult;
    const flick = 1.0 + 0.16 * Math.sin(elapsed * 7.2) + 0.09 * Math.cos(elapsed * 12.8);
    fireplaceLight.light.intensity = fireplaceLight.base * moodMult * flick;
  }

  // 5. Smooth Interior vs Exterior Ambient Fill Ratio (Fireside Intimacy!)
  const indoors = isCameraIndoors(camera.position);
  state.isInteriorCam = indoors;
  const moodCfg = MOODS[state.mood] || MOODS.twilight;
  const targetHemi = indoors ? moodCfg.hemiInterior : moodCfg.hemiIntensity;
  const targetEnv = indoors ? moodCfg.envIndoor : moodCfg.envOutdoor;
  hemiLight.intensity = THREE.MathUtils.lerp(hemiLight.intensity, targetHemi, Math.min(1, dt * 3.5));
  scene.environmentIntensity = THREE.MathUtils.lerp(scene.environmentIntensity, targetEnv, Math.min(1, dt * 3.5));

  // 6. Camera Motion (skipped when inside WebXR headset)
  if (!renderer.xr.isPresenting) {
    if (!state.entered) {
      const swayX = Math.sin(elapsed * 0.20) * 4.2;
      camera.position.set(swayX, 3.6 + Math.sin(elapsed * 0.35) * 0.18, 54.0);
      camera.lookAt(ZONES.gates.target);
    } else if (state.mode === 'orbit') {
      if (state.transition) {
        const tr = state.transition;
        tr.t += dt / tr.dur;
        const k = tr.t >= 1 ? 1 : (tr.isEntryStep ? tr.t * tr.t * (3 - 2 * tr.t) : 1 - Math.pow(1 - tr.t, 3));
        camera.position.lerpVectors(tr.startPos, tr.endPos, k);
        controls.target.lerpVectors(tr.startTarget, tr.endTarget, k);
        if (tr.t >= 1) {
          if (state.entryQueue.length > 0) advanceEntryQueue();
          else state.transition = null;
        }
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
        const s = state.tourT * state.tourT * (3 - 2 * state.tourT);
        camera.position.lerpVectors(cur.pos, nxt.pos, s);
        controls.target.lerpVectors(cur.target, nxt.target, s);
        camera.lookAt(controls.target);
      }
    }
    composer.render();
  } else {
    renderer.render(scene, camera);
  }
}

// ============================================================================
// Boot
// ============================================================================
wireInteractions();
loadEstate().then(() => {
  document.getElementById('loader').classList.add('hidden');
  document.getElementById('access-gate').classList.remove('hidden');
  renderer.setAnimationLoop(animate);
});
