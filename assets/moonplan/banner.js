// A banner-sized view of Moonplan's NASA LROC colour map and LOLA surface relief.
import { moonPhase } from './moonphase.js';

const sky = document.querySelector('.lunar-ad__sky');
const canvas = sky.querySelector('canvas');
const toggle = document.querySelector('.lunar-ad__toggle');
const motion = matchMedia('(prefers-reduced-motion: reduce)');
let paused = motion.matches;
let visible = false;
let started = false;
let render;
let frame = 0;
let elapsed = 0;
let previous = 0;

function updateButton() {
  toggle.textContent = paused ? '▶' : 'Ⅱ';
  toggle.setAttribute('aria-label', paused ? toggle.dataset.play : toggle.dataset.pause);
  toggle.title = toggle.getAttribute('aria-label');
}

function tick(now) {
  frame = 0;
  if (!visible || document.hidden || !render) return;
  if (!previous || now - previous >= 1000 / 30) {
    if (previous) elapsed += now - previous;
    previous = now;
    render(elapsed / 1000);
  }
  if (!paused) frame = requestAnimationFrame(tick);
}

function sync() {
  cancelAnimationFrame(frame);
  previous = 0;
  if (visible && !document.hidden && render) frame = requestAnimationFrame(tick);
}

function shader(gl, type, source) {
  const shader = gl.createShader(type);
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(shader));
  return shader;
}

async function texture(gl, unit, file) {
  const image = new Image();
  image.src = new URL(file, import.meta.url).href;
  await image.decode();
  gl.activeTexture(gl.TEXTURE0 + unit);
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, image);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.generateMipmap(gl.TEXTURE_2D);
}

async function init() {
  const gl = canvas.getContext('webgl', {alpha:true, powerPreference:'low-power'});
  if (!gl) return;
  const program = gl.createProgram();
  gl.attachShader(program, shader(gl, gl.VERTEX_SHADER,
    'attribute vec2 point; varying vec2 p; void main(){p=point;gl_Position=vec4(point,0.,1.);}'));
  gl.attachShader(program, shader(gl, gl.FRAGMENT_SHADER, `
    precision highp float;
    varying vec2 p;
    uniform sampler2D albedo, relief;
    uniform float rotation;
    uniform vec3 light;
    void main(){
      float rr=dot(p,p);
      if(rr>=1.) discard;
      vec3 n=vec3(p,sqrt(1.-rr));
      float lon=atan(n.x,n.z);
      vec2 uv=vec2(.5+(lon-rotation)/6.2831853,.5-asin(n.y)/3.1415927);
      vec3 tangent=vec3(cos(lon),0.,-sin(lon));
      vec3 bump=texture2D(relief,uv).rgb*2.-1.;
      vec3 normal=normalize(tangent*bump.x+cross(n,tangent)*bump.y+n*bump.z*1.6);
      float incidence=max(dot(normal,light),0.);
      float direct=mix(2.*incidence/(incidence+max(.02,n.z)),incidence,.25);
      direct*=smoothstep(-.06,.08,dot(n,light));
      vec3 colour=texture2D(albedo,uv).rgb*(1.18*direct+vec3(.022,.026,.035));
      gl_FragColor=vec4(colour,1.);
    }`));
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  const buffer = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1,3,-1,-1,3]), gl.STATIC_DRAW);
  const point = gl.getAttribLocation(program,'point');
  gl.enableVertexAttribArray(point);
  gl.vertexAttribPointer(point,2,gl.FLOAT,false,0,0);
  const map = gl.getParameter(gl.MAX_TEXTURE_SIZE) >= 4096 ? 'moon_4k.webp' : 'moon_2k.webp';
  await Promise.all([texture(gl,0,map),texture(gl,1,'normal_1k.webp')]);
  gl.uniform1i(gl.getUniformLocation(program,'albedo'),0);
  gl.uniform1i(gl.getUniformLocation(program,'relief'),1);
  const phase = moonPhase();
  const incidence = Math.acos(2*phase.fraction-1);
  gl.uniform3f(gl.getUniformLocation(program,'light'), (phase.waxing?1:-1)*Math.sin(incidence),0,Math.cos(incidence));
  const rotation = gl.getUniformLocation(program,'rotation');
  render = seconds => {
    const size = Math.max(1,Math.round(canvas.clientWidth*Math.min(devicePixelRatio,2)));
    if (canvas.width!==size || canvas.height!==size) {
      canvas.width=canvas.height=size;
      gl.viewport(0,0,size,size);
    }
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.uniform1f(rotation, seconds*.018);
    gl.drawArrays(gl.TRIANGLES,0,3);
  };
  sky.classList.add('ready');
  toggle.hidden=false;
  updateButton();
  new ResizeObserver(sync).observe(sky);
  sync();
}

new IntersectionObserver(([entry]) => {
  visible=entry.isIntersecting;
  if (visible && !started) {
    started=true;
    init().catch(() => sky.classList.remove('ready'));
  }
  sync();
}).observe(sky);
toggle.addEventListener('click',()=>{paused=!paused;updateButton();sync();});
motion.addEventListener('change',()=>{paused=motion.matches;updateButton();sync();});
document.addEventListener('visibilitychange',sync);
canvas.addEventListener('webglcontextlost',()=>{render=null;sky.classList.remove('ready');toggle.hidden=true;sync();});
