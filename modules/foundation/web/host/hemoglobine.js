// The browser side of the module `web`. Blood calls the functions in `createImports`; nothing here knows a game.
//
//   <script type="module" src="snake/hemoglobine.js"></script>
//   <hemoglobine-game src="snake/"></hemoglobine-game>
//
// `startGame(canvas, {base})` does the same for a canvas of your own.

const SCREEN = 0xffffffff;
const MISSING = 0xffffffff;
const FORMATS = [null, 'rgba16float', 'depth32float', 'rgba8unorm', 'r8unorm'];
const BYTES_PER_PIXEL = [4, 8, 4, 4, 1];
const COMPARE = [null, 'never', 'less', 'equal', 'less-equal', 'greater', 'not-equal', 'greater-equal', 'always'];
const CULL = ['none', 'front', 'back'];
const PRIMITIVES = ['point-list', 'line-list', 'line-strip', 'triangle-list', 'triangle-strip'];
const add = (srcFactor, dstFactor) => ({operation: 'add', srcFactor, dstFactor});
const BLENDS = [
  undefined,
  {color: add('src-alpha', 'one-minus-src-alpha'), alpha: add('one', 'one-minus-src-alpha')},
  {color: add('one', 'one-minus-src-alpha'), alpha: add('one', 'one-minus-src-alpha')},
  {color: add('one', 'one'), alpha: add('one', 'one')},
  {color: add('dst', 'zero'), alpha: add('dst-alpha', 'zero')},
];
const EVENT = {keyDown: 1, keyUp: 2, move: 3, down: 4, up: 5, wheel: 6, focus: 7, inside: 8, padButton: 9, padAxis: 10, padConnected: 11};

// `KeyboardEvent.code` to the key codes of `platform.Key`.
const KEYS = {
  KeyA: 0, KeyS: 1, KeyD: 2, KeyF: 3, KeyH: 4, KeyG: 5, KeyZ: 6, KeyX: 7, KeyC: 8, KeyV: 9, KeyB: 11, KeyQ: 12, KeyW: 13, KeyE: 14, KeyR: 15, KeyY: 16, KeyT: 17,
  Digit1: 18, Digit2: 19, Digit3: 20, Digit4: 21, Digit6: 22, Digit5: 23, Equal: 24, Digit9: 25, Digit7: 26, Minus: 27, Digit8: 28, Digit0: 29, BracketRight: 30,
  KeyO: 31, KeyU: 32, BracketLeft: 33, KeyI: 34, KeyP: 35, Enter: 36, KeyL: 37, KeyJ: 38, Quote: 39, KeyK: 40, Semicolon: 41, Backslash: 42, Comma: 43, Slash: 44,
  KeyN: 45, KeyM: 46, Period: 47, Tab: 48, Space: 49, Backquote: 50, Backspace: 51, Escape: 53, MetaLeft: 55, MetaRight: 55, ShiftLeft: 56, ShiftRight: 56,
  AltLeft: 58, AltRight: 58, ControlLeft: 59, ControlRight: 59, NumpadAdd: 69, NumpadEnter: 76, NumpadSubtract: 78, F5: 96, F6: 97, F7: 98, F3: 99, F8: 100,
  F9: 101, F11: 103, F10: 109, F12: 111, Home: 115, PageUp: 116, Delete: 117, F4: 118, End: 119, F2: 120, PageDown: 121, F1: 122,
  ArrowLeft: 123, ArrowRight: 124, ArrowDown: 125, ArrowUp: 126,
};
const LEFT_TO_THE_BROWSER = /^(Tab|F\d+|Meta.*|Control.*|Alt.*)$/;
const UNIFORM_ALIGNMENT = 256;
const MAX_PIXEL_RATIO = 2;
const EVENT_LIMIT = 256;

const utf8 = new TextDecoder();

// Objects that Blood knows only by number. 0 means none.
class Table {
  items = [null];
  free = [];
  add(item) {
    const id = this.free.pop() ?? this.items.length;
    this.items[id] = item;
    return id;
  }
  get(id) { return this.items[id >>> 0]; }
  take(id) {
    const item = this.items[id];
    if (item) { this.items[id] = null; this.free.push(id); }
    return item;
  }
}

class Graphics {
  buffers = new Table(); textures = new Table(); libraries = new Table(); pipelines = new Table();
  uniforms = new Uint8Array(1 << 16); uniformSize = 0; uniformBuffer = null;
  bindGroups = new Map();
  encoder = null; pass = null; pipeline = null; bindings = [];

  constructor(device, context, format, fail) {
    Object.assign(this, {device, context, format, fail});
    const linear = {magFilter: 'linear', minFilter: 'linear', mipmapFilter: 'linear'};
    this.samplers = [
      device.createSampler(linear),
      device.createSampler({}),
      device.createSampler({...linear, addressModeU: 'repeat', addressModeV: 'repeat'}),
      device.createSampler({...linear, compare: 'greater-equal'}),
    ];
  }

  beginFrame() {
    this.encoder = this.device.createCommandEncoder();
    this.screenView = null;
    this.uniformSize = 0;
    this.commands = [];
  }

  // Values for shaders are collected while the game draws, so the passes are recorded at the end of the frame.
  endFrame() {
    if (!this.uniformBuffer || this.uniformBuffer.size < this.uniforms.length) {
      this.uniformBuffer?.destroy();
      this.uniformBuffer = this.device.createBuffer({size: this.uniforms.length, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST});
      this.bindGroups.clear();
    }
    if (this.uniformSize) this.device.queue.writeBuffer(this.uniformBuffer, 0, this.uniforms, 0, this.uniformSize);
    let pass = null;
    for (const command of this.commands) {
      if (command.begin) pass = this.encoder.beginRenderPass(command.begin);
      else if (command.end) pass.end();
      else {
        pass.setPipeline(command.pipeline);
        const group = this.bindGroup(command);
        if (group) pass.setBindGroup(0, group);
        pass.draw(command.count, command.instances, command.first);
      }
    }
    this.device.queue.submit([this.encoder.finish()]);
    this.encoder = null;
    if (this.bindGroups.size > 512) this.bindGroups.clear();
  }

  bindGroup({pipeline, bindings}) {
    if (!bindings.length) return null;
    const key = pipeline.label + bindings.map(({at, kind, id, offset}) => `|${at}${kind}${id}:${offset ?? ''}`).join('');
    let group = this.bindGroups.get(key);
    if (!group) {
      const entries = bindings.map(({at, resource, offset, size}) => ({binding: at, resource: offset === undefined ? resource : {buffer: this.uniformBuffer, offset, size}}));
      group = this.device.createBindGroup({layout: pipeline.getBindGroupLayout(0), entries});
      this.bindGroups.set(key, group);
    }
    return group;
  }

  view(id) {
    if (id >>> 0 === SCREEN) return this.screenView ??= this.context.getCurrentTexture().createView();
    return this.textures.get(id).view;
  }

  bind(at, binding) {
    this.bindings = this.bindings.filter(other => other.at !== at);
    this.bindings.push({at, ...binding});
  }

  // Numbers of the tables are used again, so a freed object must not live on in a cached group.
  release(table, id) {
    table.take(id)?.gpu.destroy();
    this.bindGroups.clear();
  }

  imports(memory) {
    const {device} = this;
    return {
      web_create_buffer: size => this.buffers.add({gpu: device.createBuffer({size: Math.max(16, (size + 3) & ~3), usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST})}),
      web_write_buffer: (id, at, data, count) => device.queue.writeBuffer(this.buffers.get(id).gpu, at, memory().buffer, data >>> 0, count * 4),
      web_free_buffer: id => this.release(this.buffers, id),
      web_create_texture: (format, width, height, sampleCount, isTarget) => {
        const usage = GPUTextureUsage.TEXTURE_BINDING | (isTarget ? GPUTextureUsage.RENDER_ATTACHMENT : 0) | (sampleCount > 1 || FORMATS[format] === 'depth32float' ? 0 : GPUTextureUsage.COPY_DST);
        const gpu = device.createTexture({size: [width, height], format: FORMATS[format] ?? this.format, sampleCount, usage});
        return this.textures.add({gpu, view: gpu.createView(), width, height, bytesPerPixel: BYTES_PER_PIXEL[format]});
      },
      web_write_texture: (id, data, size) => {
        const {gpu, width, height, bytesPerPixel} = this.textures.get(id);
        device.queue.writeTexture({texture: gpu}, new Uint8Array(memory().buffer, data >>> 0, size), {bytesPerRow: width * bytesPerPixel}, [width, height]);
      },
      web_free_texture: id => this.release(this.textures, id),
      web_compile_library: (data, size) => {
        const code = utf8.decode(new Uint8Array(memory().buffer, data >>> 0, size));
        const module = device.createShaderModule({code});
        module.getCompilationInfo().then(({messages}) => {
          const lines = code.split('\n');
          const errors = messages.filter(({type}) => type === 'error').map(({lineNum, message}) => `${message}\n  line ${lineNum}: ${lines[lineNum - 1]?.trim()}`);
          if (errors.length) this.fail(Error(`A shader does not compile.\n${errors.join('\n')}`));
        });
        return this.libraries.add(module);
      },
      web_create_pipeline: (library, vertexName, vertexSize, fragmentName, fragmentSize, format, blend, depthCompare, writesDepth, cull, primitive, count) => {
        const text = (data, size) => utf8.decode(new Uint8Array(memory().buffer, data >>> 0, size));
        const module = this.libraries.get(library);
        const label = `${text(vertexName, vertexSize)}+${text(fragmentName, fragmentSize)}#${this.pipelines.items.length}`;
        const pipeline = device.createRenderPipeline({
          label, layout: 'auto', vertex: {module, entryPoint: text(vertexName, vertexSize)},
          fragment: fragmentSize ? {module, entryPoint: text(fragmentName, fragmentSize), targets: [{format: FORMATS[format] ?? this.format, blend: BLENDS[blend]}]} : undefined,
          depthStencil: depthCompare ? {format: 'depth32float', depthCompare: COMPARE[depthCompare], depthWriteEnabled: !!writesDepth} : undefined,
          primitive: {topology: PRIMITIVES[primitive], cullMode: CULL[cull]}, multisample: {count},
        });
        return this.pipelines.add(pipeline);
      },
      web_begin_pass: (color, resolve, depth, clearsColor, r, g, b, a, clearsDepth, depthClear) => {
        const colorAttachments = color ? [{
          view: this.view(color), resolveTarget: resolve ? this.view(resolve) : undefined, clearValue: {r, g, b, a}, loadOp: clearsColor ? 'clear' : 'load', storeOp: resolve ? 'discard' : 'store',
        }] : [];
        const depthStencilAttachment = depth ? {view: this.view(depth), depthClearValue: depthClear, depthLoadOp: clearsDepth ? 'clear' : 'load', depthStoreOp: 'store'} : undefined;
        this.commands.push({begin: {colorAttachments, depthStencilAttachment}});
      },
      web_set_pipeline: id => { this.pipeline = this.pipelines.get(id); this.bindings = []; },
      web_set_buffer: (at, id) => this.bind(at, {kind: 'b', id, resource: {buffer: this.buffers.get(id).gpu}}),
      web_set_data: (at, data, count) => {
        const size = (count * 4 + 15) & ~15, offset = this.uniformSize;
        this.uniformSize += Math.ceil(size / UNIFORM_ALIGNMENT) * UNIFORM_ALIGNMENT;
        if (this.uniformSize > this.uniforms.length) {
          const grown = new Uint8Array(Math.max(this.uniformSize, this.uniforms.length * 2));
          grown.set(this.uniforms);
          this.uniforms = grown;
        }
        this.uniforms.set(new Uint8Array(memory().buffer, data >>> 0, count * 4), offset);
        this.bind(at, {kind: 'u', id: size, offset, size});
      },
      web_set_texture: (at, id) => this.bind(at, {kind: 't', id, resource: this.textures.get(id).view}),
      web_set_sampler: (at, id) => this.bind(at, {kind: 's', id, resource: this.samplers[id]}),
      web_draw: (first, count, instances) => this.commands.push({pipeline: this.pipeline, bindings: this.bindings, first, count, instances}),
      web_end_pass: () => this.commands.push({end: true}),
    };
  }
}

class Sound {
  clips = new Table(); voices = new Map(); lastVoice = 0; volume = 1;

  // A browser starts sound only from inside a key, click or touch event.
  unlock() {
    if (!this.context) {
      const Context = window.AudioContext ?? window.webkitAudioContext;
      if (!Context) return;
      this.context = new Context();
      this.master = this.context.createGain();
      this.master.gain.value = this.volume;
      this.master.connect(this.context.destination);
      for (const voice of this.voices.values()) this.start(voice);
    }
    if (this.context.state !== 'running' && !this.isPaused) this.context.resume().catch(() => {});
  }
  pause(isPaused) {
    this.isPaused = isPaused;
    if (this.context) (isPaused ? this.context.suspend() : this.context.resume()).catch(() => {});
  }
  close() { this.context?.close().catch(() => {}); }

  start(voice) {
    const {context} = this, clip = this.clips.get(voice.clip);
    if (!clip.buffer) {
      clip.buffer = context.createBuffer(1, clip.samples.length, clip.rate);
      clip.buffer.copyToChannel(clip.samples, 0);
    }
    voice.source = new AudioBufferSourceNode(context, {buffer: clip.buffer, loop: voice.loops, playbackRate: voice.rate});
    voice.level = new GainNode(context, {gain: voice.gain});
    let end = voice.source.connect(voice.level);
    if (voice.pan && context.createStereoPanner) end = end.connect(new StereoPannerNode(context, {pan: Math.max(-1, Math.min(1, voice.pan))}));
    end.connect(this.master);
    voice.source.onended = () => this.voices.delete(voice.id);
    voice.source.start();
  }

  imports(memory) {
    return {
      web_create_clip: (data, count, rate) => count ? this.clips.add({samples: new Float32Array(memory().buffer, data >>> 0, count).slice(), rate}) : 0,
      web_play_clip: (clip, gain, pan, rate, loops) => {
        if (!clip || (!this.context && !loops)) return 0;
        const voice = {id: ++this.lastVoice, clip, gain, pan, rate, loops: !!loops};
        this.voices.set(voice.id, voice);
        if (this.context) this.start(voice);
        return voice.id;
      },
      web_set_voice: (id, gain, rate) => {
        const voice = this.voices.get(id);
        if (!voice) return;
        Object.assign(voice, {gain, rate});
        voice.level?.gain.setTargetAtTime(gain, this.context.currentTime, 0.03);
        voice.source?.playbackRate.setTargetAtTime(rate, this.context.currentTime, 0.03);
      },
      web_stop_voice: id => { this.voices.get(id)?.source?.stop(); this.voices.delete(id); },
      web_set_master_volume: gain => {
        this.volume = gain;
        this.master?.gain.setTargetAtTime(gain, this.context.currentTime, 0.02);
      },
    };
  }
}

class Controls {
  events = [];
  touches = new Set();
  pads = new Map();

  constructor(canvas, sound) {
    const stop = this.stop = new AbortController();
    const on = (target, names, listener, options) => { for (const name of names.split(' ')) target.addEventListener(name, listener, {signal: stop.signal, ...options}); };
    const place = event => {
      const area = canvas.getBoundingClientRect();
      return [(event.clientX - area.left) * canvas.width / area.width, (event.clientY - area.top) * canvas.height / area.height];
    };
    on(canvas, 'keydown', event => {
      sound.unlock();
      const code = KEYS[event.code];
      if (code === undefined || event.metaKey || event.ctrlKey || LEFT_TO_THE_BROWSER.test(event.code)) return;
      event.preventDefault();
      if (!event.repeat) this.push(EVENT.keyDown, code);
    });
    on(canvas, 'keyup', event => { if (KEYS[event.code] !== undefined) this.push(EVENT.keyUp, KEYS[event.code]); });
    on(canvas, 'pointerdown', event => {
      canvas.focus({preventScroll: true});
      canvas.setPointerCapture(event.pointerId);
      if (event.pointerType === 'touch') { if (this.touches.size) return; this.touches.add(event.pointerId); }
      this.push(EVENT.down, ...place(event), event.button);
    });
    on(canvas, 'pointermove', event => { if (event.pointerType !== 'touch' || this.touches.has(event.pointerId)) this.push(EVENT.move, ...place(event)); });
    on(canvas, 'pointerup pointercancel', event => {
      sound.unlock();
      if (event.pointerType === 'touch' && !this.touches.delete(event.pointerId)) return;
      this.push(EVENT.up, ...place(event), Math.max(0, event.button));
    });
    on(canvas, 'pointerenter', () => this.push(EVENT.inside, 1));
    on(canvas, 'pointerleave', () => this.push(EVENT.inside, 0));
    on(canvas, 'contextmenu', event => event.preventDefault());
    on(canvas, 'wheel', event => {
      event.preventDefault();
      this.push(EVENT.wheel, event.deltaX, -event.deltaY, event.deltaMode === 0 ? 1 : 0);
    }, {passive: false});
    on(canvas, 'focus', () => this.push(EVENT.focus, 1));
    on(canvas, 'blur', () => this.push(EVENT.focus, 0));
    on(window, 'blur', () => this.push(EVENT.focus, 0));
    on(window, 'focus', () => { if (document.activeElement === canvas || canvas.getRootNode().activeElement === canvas) this.push(EVENT.focus, 1); });
  }

  push(kind, a = 0, b = 0, c = 0) {
    const last = this.events.at(-1);
    if (kind === EVENT.move && last?.[0] === kind) this.events.pop();
    if (this.events.length < EVENT_LIMIT) this.events.push([kind, a, b, c]);
  }

  readGamepads() {
    const pad = navigator.getGamepads?.().find(other => other?.connected && other.mapping === 'standard');
    if (pad?.index !== this.pad) {
      this.push(EVENT.padConnected, pad ? 1 : 0, /054c|dualshock|dualsense|playstation/i.test(pad?.id ?? '') ? 1 : 0);
      this.pad = pad?.index;
      this.pads.clear();
    }
    if (!pad) return;
    const update = (name, kind, index, value) => { if ((this.pads.get(name) ?? 0) !== value) { this.pads.set(name, value); this.push(kind, index, value); } };
    pad.buttons.forEach(({pressed}, i) => { if (i !== 6 && i !== 7) update(`b${i}`, EVENT.padButton, i, pressed ? 1 : 0); });
    pad.axes.slice(0, 4).forEach((value, i) => { const still = Math.abs(value) < 0.12 ? 0 : value; update(`a${i}`, EVENT.padAxis, i, i % 2 ? -still : still); });
    update('a4', EVENT.padAxis, 4, pad.buttons[6]?.value ?? 0);
    update('a5', EVENT.padAxis, 5, pad.buttons[7]?.value ?? 0);
  }

  take() { return this.events.splice(0); }
}

function createSystem({memory, files, name, announce}) {
  const text = (data, size) => utf8.decode(new Uint8Array(memory().buffer, data >>> 0, size));
  const out = (data, bytes, size) => new Uint8Array(memory().buffer, data >>> 0, size).set(bytes.subarray(0, size));
  // Private windows can refuse the storage. The game then runs without saves.
  const saved = key => {
    try {
      const value = localStorage.getItem(`${name}/${key}`);
      return value === null ? null : new TextEncoder().encode(value);
    } catch { return null; }
  };
  return {
    web_write_log: (data, size, isError) => console[isError ? 'error' : 'log'](text(data, size)),
    web_announce: (data, size) => announce(text(data, size)),
    web_random_bits: () => crypto.getRandomValues(new Uint32Array(1))[0],
    web_has_reduced_motion: () => matchMedia('(prefers-reduced-motion: reduce)').matches ? 1 : 0,
    web_has_touch: () => matchMedia('(pointer: coarse)').matches ? 1 : 0,
    web_file_size: (path, size) => files.get(text(path, size))?.length ?? MISSING,
    web_read_file: (path, size, data, count) => out(data, files.get(text(path, size)), count),
    web_saved_size: (key, size) => saved(text(key, size))?.length ?? MISSING,
    web_read_saved: (key, size, data, count) => out(data, saved(text(key, size)), count),
    web_write_saved: (key, size, data, count) => { try { localStorage.setItem(`${name}/${text(key, size)}`, text(data, count)); } catch {} },
  };
}

// The place where Blood stopped, from its last trap.
function describeTrap(exports, error) {
  const at = exports?.__blood_last_trap_ptr?.() >>> 0;
  if (!at || !(error instanceof WebAssembly.RuntimeError)) return error;
  const [kind, expression, name, size] = new Uint32Array(exports.memory.buffer, at, 4);
  if (!kind && !size) return error;
  return Error(`Blood stopped in ${size ? utf8.decode(new Uint8Array(exports.memory.buffer, name, size)) : `function ${name}`}: trap ${kind}, expression ${expression}`);
}

async function openGraphics(canvas, fail) {
  if (!navigator.gpu) throw Error('This game needs WebGPU, and this browser does not have it. Use a current Chrome, Edge, Safari or Firefox.');
  const adapter = await navigator.gpu.requestAdapter({powerPreference: 'high-performance'});
  if (!adapter) throw Error('This game needs WebGPU, and this browser cannot use the graphics card.');
  const device = await adapter.requestDevice();
  device.addEventListener('uncapturederror', ({error}) => fail(Error(error.message)));
  device.lost.then(({reason, message}) => { if (reason !== 'destroyed') fail(Error(`The graphics card was lost. Load the page again. ${message}`)); });
  const context = canvas.getContext('webgpu');
  const format = navigator.gpu.getPreferredCanvasFormat();
  context.configure({device, format, alphaMode: 'opaque'});
  return new Graphics(device, context, format, fail);
}

async function load(url) {
  const answer = await fetch(url);
  if (!answer.ok) throw Error(`${url} did not load: ${answer.status}`);
  return answer;
}

/// Starts the package at `base` in a canvas. The answer has `stop()`. `onError` gets each error, and the game stands still after one.
export async function startGame(canvas, {base = './', announce = () => {}, onError = console.error} = {}) {
  const root = new URL(base, document.baseURI);
  let frame = 0, exports = null, game = 0n, graphics = null, isStopped = false, isVisible = true, eventBuffer = 0;
  const sound = new Sound();
  const stop = () => {
    if (isStopped) return;
    isStopped = true;
    cancelAnimationFrame(frame);
    controls.stop.abort();
    observer.disconnect();
    document.removeEventListener('visibilitychange', update);
    sound.close();
    graphics?.device.destroy();
  };
  const fail = error => {
    if (isStopped) return;
    stop();
    onError(error);
  };
  const controls = new Controls(canvas, sound);
  const observer = new IntersectionObserver(([entry]) => { isVisible = entry.isIntersecting; update(); });
  const tick = now => {
    frame = requestAnimationFrame(tick);
    const ratio = Math.min(devicePixelRatio || 1, MAX_PIXEL_RATIO), limit = graphics.device.limits.maxTextureDimension2D;
    const width = Math.min(limit, Math.max(1, Math.round(canvas.clientWidth * ratio))), height = Math.min(limit, Math.max(1, Math.round(canvas.clientHeight * ratio)));
    if (canvas.width !== width || canvas.height !== height) { canvas.width = width; canvas.height = height; }
    controls.readGamepads();
    const events = controls.take();
    try {
      new Float32Array(exports.memory.buffer, eventBuffer, events.length * 4).set(events.flat());
      graphics.beginFrame();
      exports.draw_frame(game, now, width, height, ratio, eventBuffer, events.length * 4);
      graphics.endFrame();
    } catch (error) { fail(describeTrap(exports, error)); }
  };
  function update() {
    cancelAnimationFrame(frame);
    const runs = exports && !isStopped && isVisible && !document.hidden;
    sound.pause(!runs);
    if (runs) frame = requestAnimationFrame(tick);
  }
  try {
    const manifest = await (await load(new URL('game.json', root))).json();
    const [module, opened, ...loaded] = await Promise.all([
      load(new URL(manifest.program, root)).then(answer => answer.arrayBuffer()).then(bytes => WebAssembly.compile(bytes)),
      openGraphics(canvas, fail),
      ...manifest.files.map(async path => [path, new Uint8Array(await (await load(new URL(path, root))).arrayBuffer())]),
    ]);
    graphics = opened;
    const memory = () => exports.memory;
    const env = {...createSystem({memory, files: new Map(loaded), name: manifest.name, announce}), ...graphics.imports(memory), ...sound.imports(memory)};
    const instance = await WebAssembly.instantiate(module, {env});
    exports = instance.exports;
    exports.__wasm_call_ctors?.();
    eventBuffer = exports.blood_alloc(EVENT_LIMIT * 16, 16) >>> 0;
    if (!eventBuffer) throw Error('There is no memory for the game.');
    if (document.activeElement === canvas || canvas.getRootNode().activeElement === canvas) controls.push(EVENT.focus, 1);
    game = exports.start_game();
    observer.observe(canvas);
    document.addEventListener('visibilitychange', update);
    update();
  } catch (error) { fail(describeTrap(exports, error)); }
  return {stop, canvas};
}

/// `<hemoglobine-game src="snake/">`. With `autofocus` it takes the keys without a click.
class HemoglobineGame extends HTMLElement {
  connectedCallback() {
    const root = this.shadowRoot ?? this.attachShadow({mode: 'open'});
    root.innerHTML = `
      <style>
        :host { display: block; position: relative; aspect-ratio: 16 / 10; background: #090707; color: #ff190e; overflow: hidden }
        canvas { position: absolute; inset: 0; width: 100%; height: 100%; display: block; outline: none; touch-action: none; user-select: none; -webkit-user-select: none; -webkit-touch-callout: none }
        canvas:focus-visible { outline: 1px solid #ff190e66; outline-offset: -1px }
        [role=status] { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%) }
        [role=alert] { position: absolute; inset: 0; display: grid; place-content: center; margin: 0; padding: 2rem; font: 15px/1.5 ui-monospace, monospace; text-align: center; white-space: pre-wrap }
        [role=alert]:empty { display: none }
      </style>
      <canvas tabindex="0" role="application"></canvas><p role="status"></p><p role="alert"></p>`;
    const canvas = root.querySelector('canvas');
    canvas.setAttribute('aria-label', this.getAttribute('label') ?? 'Game');
    if (this.hasAttribute('autofocus')) canvas.focus({preventScroll: true});
    this.game = startGame(canvas, {
      base: this.getAttribute('src') ?? './',
      announce: text => { root.querySelector('[role=status]').textContent = text; },
      onError: error => {
        console.error(error);
        this.error = error;
        root.querySelector('[role=alert]').textContent = error.message;
      },
    });
  }
  disconnectedCallback() { this.game?.then(({stop}) => stop()); }
}
if (!customElements.get('hemoglobine-game')) customElements.define('hemoglobine-game', HemoglobineGame);
