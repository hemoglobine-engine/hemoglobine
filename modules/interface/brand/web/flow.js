// The red field of the engine section: a lit, slowly flowing liquid, printed with the ordered dither and the cell size of the wordmark.
(() => {
  const print = document.querySelector('.print');
  const canvas = print.querySelector('canvas');
  const intro = print.querySelector('p');
  const gl = canvas.getContext('webgl', {alpha:false, antialias:false, depth:false, powerPreference:'low-power'});
  if (!gl) return;
  const vertex = 'attribute vec2 at; void main() { gl_Position = vec4(at,0.,1.); }';
  const fragment = `
precision highp float;
uniform vec2 size;
uniform float edge, time;
uniform vec4 calm;

float hash(vec2 p) {
  vec3 q = fract(vec3(p.xyx) * .1031);
  q += dot(q, q.yzx + 33.33);
  return fract((q.x + q.y) * q.z);
}
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3. - 2. * f);
  return mix(mix(hash(i), hash(i + vec2(1,0)), f.x), mix(hash(i + vec2(0,1)), hash(i + 1.), f.x), f.y);
}
float fbm(vec2 p) {
  float sum = 0., size = .5;
  for (int i = 0; i < 3; i++) { sum += size * noise(p); p = mat2(1.6,1.2,-1.2,1.6) * p + 7.3; size *= .5; }
  return sum;
}
// The height of the liquid. Each lookup is bent by the one before, which pulls the noise into folds.
float liquid(vec2 p) {
  vec2 q = vec2(fbm(p + vec2(0., -.10 * time)), fbm(p + vec2(5.2, 1.3 - .07 * time)));
  vec2 r = vec2(fbm(p + 2.6 * q + vec2(1.7, 9.2 + .05 * time)), fbm(p + 2.6 * q + vec2(8.3, 2.8)));
  return fbm(p + 2.4 * r);
}
float bayer2(vec2 a) { a = floor(a); return fract(a.x / 2. + a.y * a.y * .75); }
float bayer4(vec2 a) { return bayer2(.5 * a) * .25 + bayer2(a); }

void main() {
  vec2 cell = vec2(gl_FragCoord.x, size.y - gl_FragCoord.y);
  vec2 p = cell / vec2(104., 62.);
  float limit = bayer4(cell) + .03125;

  float h = liquid(p);
  vec2 slope = vec2(liquid(p + vec2(.04, 0.)) - h, liquid(p + vec2(0., .04)) - h) / .04;
  vec3 normal = normalize(vec3(-slope * 1.05, 1.));
  float lit = dot(normal, normalize(vec3(-.45, -.7, .62)));
  float shine = pow(max(dot(normal, normalize(vec3(-.25, -.52, .82))), 0.), 26.);

  // Behind the small text the field stays plain.
  vec2 away = max(calm.xy - cell, cell - calm.zw);
  float open = smoothstep(0., 16., max(away.x, away.y));
  float shade = clamp((.46 - lit) * 1.5, 0., 1.) * open;
  float gloss = clamp(shine * 1.5 - .62, 0., 1.) * mix(.35, 1., open);

  vec3 ink = vec3(1., .098, .055);
  if (shade > limit) ink = vec3(.76, .045, .03);
  if (gloss > limit) ink = vec3(1., .43, .30);

  // The lower edge runs down in uneven drips and breaks up into the page.
  float run = 5. * noise(vec2(cell.x * .045, .12 * time)) + 9. * pow(noise(vec2(cell.x * .16 + 40., .05 * time)), 3.);
  if ((edge + run - cell.y) / 9. < limit) ink = vec3(.0353, .0275, .0275);
  gl_FragColor = vec4(ink, 1.);
}`;
  const program = gl.createProgram();
  for (const [kind, source] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]]) {
    const shader = gl.createShader(kind);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) return console.error(gl.getShaderInfoLog(shader));
    gl.attachShader(program, shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return console.error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1,3,-1,-1,3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.bindAttribLocation(program, 0, 'at');
  gl.vertexAttribPointer(gl.getAttribLocation(program, 'at'), 2, gl.FLOAT, false, 0, 0);
  const at = name => gl.getUniformLocation(program, name);
  const [size, edge, time, calm] = ['size','edge','time','calm'].map(at);

  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const RUN = 64; // CSS pixels below the field for the drips
  let seconds = 20, last = null, frame = 0, visible = false;
  function draw() {
    gl.uniform1f(time, seconds);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  function resize() {
    const box = print.getBoundingClientRect(), text = intro.getBoundingClientRect();
    if (!box.width) return;
    // One canvas pixel is one cell, a whole number of screen pixels wide.
    const ratio = devicePixelRatio || 1;
    const cell = Math.max(2, Math.round(Math.max(3, box.width / 338) * ratio)) / ratio;
    const w = Math.ceil(box.width / cell), h = Math.ceil((box.height + RUN) / cell);
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    canvas.style.width = w * cell + 'px';
    canvas.style.height = h * cell + 'px';
    gl.viewport(0, 0, w, h);
    gl.uniform2f(size, w, h);
    gl.uniform1f(edge, box.height / cell);
    gl.uniform4f(calm, (text.left - box.left) / cell, (text.top - box.top) / cell, (text.right - box.left) / cell, (text.bottom - box.top) / cell);
    draw();
  }
  function tick(now) {
    frame = requestAnimationFrame(tick);
    if (last !== null && now - last < 30) return;
    if (last !== null) seconds += Math.min(now - last, 100) / 1000;
    last = now;
    draw();
  }
  function sync() {
    cancelAnimationFrame(frame);
    last = null;
    if (reduced.matches) draw();
    else if (visible && !document.hidden) frame = requestAnimationFrame(tick);
  }
  canvas.hidden = false;
  print.classList.add('flow');
  new ResizeObserver(resize).observe(print);
  new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; sync(); }).observe(print);
  document.addEventListener('visibilitychange', sync);
  reduced.addEventListener('change', sync);
  canvas.addEventListener('webglcontextlost', () => { cancelAnimationFrame(frame); canvas.hidden = true; print.classList.remove('flow'); });
  resize();
})();
