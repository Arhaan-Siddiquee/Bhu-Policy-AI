// Each point starts in a rotating volume. Focus draws it onto a travelling
// strand, with all strands meeting at the same position on the lens.
const vertex = `
  attribute vec4 seed;
  uniform float time;
  uniform float focus;
  uniform float scale;
  uniform mediump float line;
  uniform vec3 pointer;
  varying mediump vec4 ink;
  const float tau = 6.2831853;

  mat2 rotate(float a) {
    return mat2(cos(a), sin(a), -sin(a), cos(a));
  }

  void main() {
    float id = seed.z;
    float phase = tau * id;
    float r = seed.y;
    float t = fract(seed.x + time * (.042 + .095 * seed.w));
    if (line > .5) t = seed.x;
    float x = t * 2. - 1.;
    float radius = sqrt(max(0.,1.-x*x)) * sqrt(r);
    vec3 cloud = vec3(x, radius*cos(phase), radius*sin(phase));
    cloud.xz = rotate(time*.17 + cloud.y*1.65) * cloud.xz;
    cloud.yz = rotate(time*.13 + sin(cloud.x*4.+time*.28)) * cloud.yz;
    float motion = time*.26 + 2.4*t + .62*sin(4.8*t+time*.42);
    float twist = phase + motion + .7*r;
    float width = sin(pow(t,.83)*3.14159) * (1.-t*.72);
    vec3 stream = vec3(mix(-1., .56, t), width * vec2(cos(twist),sin(twist)) * (.14 + 1.04*r));
    stream.yz += width * .135 * vec2(sin(5.*t+time*.47),cos(6.*t+time*.51));
    float pull = smoothstep(.02,.99,focus * 1.07 + t*.28 - .13);
    if (line > .5) pull = 1.;
    else pull *= smoothstep(.0,.33,focus) * (1.-.8*smoothstep(.86,1.,seed.y)*(1.-focus));
    vec3 p = mix(cloud,stream,pull);
    p.yz = rotate(time*.13) * p.yz;
    p.xy *= 1. + p.z*.13;
    vec2 delta = p.xy - pointer.xy;
    float wake = pointer.z * exp(-dot(delta,delta)*9.) * (1.-smoothstep(.74,1.,t));
    p.xy += (delta + vec2(-delta.y,delta.x)*.6) * wake * .87;
    float light = .6 + .4 * sin(6.28318*(t*2. - time*.17 + id*13.));
    float alpha = (.35 + .65*light) * (.74 + .39*p.z);
    vec3 hue = mix(vec3(.06,.86,.78),vec3(.72,1.,.46),seed.x);
    float size = (.65 + pow(seed.w,5.)*3.8) * (1.+.5*p.z);
    if (line > .5) {
      alpha *= focus * (.07 + .34 * pow(light,6.));
    } else {
      alpha *= .65 + seed.w*.88;
      if (seed.w > .98) size *= 1.9;
    }
    alpha *= smoothstep(0.,.18,t) * (1.-smoothstep(.97,1.,t));
    alpha *= 1. - smoothstep(.9,1.,length(p.xy));
    gl_Position = vec4(p.xy * .88,0.,1.);
    gl_PointSize = max(1., size * scale);
    ink = vec4(hue,alpha);
  }
`;

const fragment = `
  precision mediump float;
  uniform mediump float line;
  varying mediump vec4 ink;
  void main() {
    float strength = ink.a;
    if (line < .5) {
      vec2 d = gl_PointCoord - .5;
      float r = dot(d,d);
      strength *= .78*exp(-r*34.) + .24*exp(-r*8.);
    }
    gl_FragColor = vec4(ink.rgb * strength, strength);
  }
`;

function particles() {
  // Reuse the same distribution after a resize or a restored WebGL context.
  let n = 1969;
  const random = () => {
    n = Math.imul(1664525, n) + 1013904223;
    return (n >>> 0) / 4294967296;
  };
  const data = [];
  for (let i = 0; i < 13500; i++) data.push(random(), random(), random(), random());
  const dots = data.length / 4;
  for (let i = 0; i < 110; i++) {
    const radius = random(),
      phase = random(),
      tone = random();
    for (let j = 0; j < 84; j++) {
      data.push(j / 84, radius, phase, tone, (j + 1) / 84, radius, phase, tone);
    }
  }
  return { vertices: new Float32Array(data), dots };
}

function webglField(canvas: HTMLCanvasElement) {
  const gl = canvas.getContext('webgl', {
    alpha: true,
    antialias: false,
    depth: false,
    powerPreference: 'low-power',
  });
  if (!gl) return null;
  const program = gl.createProgram();
  if (!program) return null;
  for (const [type, code] of [
    [gl.VERTEX_SHADER, vertex],
    [gl.FRAGMENT_SHADER, fragment],
  ] as const) {
    const shader = gl.createShader(type);
    if (!shader) return null;
    gl.shaderSource(shader, code);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
    gl.deleteShader(shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    gl.deleteProgram(program);
    return null;
  }
  gl.useProgram(program);
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE, gl.ONE);
  const { vertices, dots } = particles();
  const buffer = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
  gl.bufferData(gl.ARRAY_BUFFER, vertices, gl.STATIC_DRAW);
  const seed = gl.getAttribLocation(program, 'seed');
  gl.enableVertexAttribArray(seed);
  gl.vertexAttribPointer(seed, 4, gl.FLOAT, false, 0, 0);
  const time = gl.getUniformLocation(program, 'time');
  const focus = gl.getUniformLocation(program, 'focus');
  const scale = gl.getUniformLocation(program, 'scale');
  const line = gl.getUniformLocation(program, 'line');
  const pointer = gl.getUniformLocation(program, 'pointer');

  return {
    resize(width: number) {
      gl.viewport(0, 0, width, width);
      gl.uniform1f(scale, Math.max(0.75, width / 640));
    },
    draw(seconds: number, amount: number, x: number, y: number, intensity: number) {
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.uniform1f(time, seconds);
      gl.uniform1f(focus, amount);
      gl.uniform3f(pointer, x, y, intensity);
      if (amount > 0.01) {
        gl.uniform1f(line, 1);
        gl.drawArrays(gl.LINES, dots, vertices.length / 4 - dots);
      }
      gl.uniform1f(line, 0);
      gl.drawArrays(gl.POINTS, 0, dots);
    },
    dispose() {
      gl.deleteBuffer(buffer);
      gl.deleteProgram(program);
    },
  };
}

// A smaller particle field for browsers with hardware acceleration disabled.
function canvasField(canvas: HTMLCanvasElement) {
  const ctx = canvas.getContext('2d');
  if (!ctx) return null;
  const seeds = Float32Array.from({ length: 1800 * 3 }, () => Math.random());
  return {
    resize(width: number) {
      ctx.setTransform(width * 0.44, 0, 0, width * 0.44, width * 0.5, width * 0.5);
      ctx.globalCompositeOperation = 'lighter';
    },
    draw(seconds: number, amount: number) {
      ctx.clearRect(-2, -2, 4, 4);
      for (let i = 0; i < seeds.length; i += 3) {
        const t = (seeds[i] + seconds * 0.08) % 1;
        const radius = Math.sqrt(seeds[i + 1]);
        const phase = seeds[i + 2] * Math.PI * 2 + seconds * 0.42;
        const x = (2 - 0.44 * amount) * t - 1;
        const spread =
          (1 - amount) * Math.sqrt(4 * t * (1 - t)) +
          amount * Math.sin(t * Math.PI) * (1 - 0.72 * t);
        const y = radius * spread * Math.sin(phase + 4 * t);
        const size = 0.003 + 0.008 * seeds[i + 2];
        ctx.fillStyle = i % 2 ? '#b7ff9ca6' : '#63ffdd91';
        ctx.fillRect(x, y, size, size);
      }
    },
    dispose() {
      ctx.clearRect(-2, -2, 4, 4);
    },
  };
}

export function createScene(canvas: HTMLCanvasElement) {
  const field = webglField(canvas) ?? canvasField(canvas);
  if (!field) return null;
  const lens = canvas.parentElement!;
  let elapsed = 0,
    last = 0,
    frame = 0;
  let target = 0,
    amount = 0,
    opening = true;
  let paused = true,
    visible = false;
  let mouseX = 0,
    mouseY = 0,
    hover = 0,
    intensity = 0;
  const schedule = () => {
    if (!frame && visible && !document.hidden) frame = requestAnimationFrame(draw);
  };
  const draw = (now: number) => {
    frame = 0;
    if (!visible || document.hidden) return;
    if (!paused) {
      const dt = Math.min(0.08, (now - last) / 1000);
      elapsed += dt;
      intensity += (hover - intensity) * (1 - Math.exp(-dt * 9));
      if (opening) {
        const t = Math.min(elapsed / 2.4, 1);
        amount = target * t * t * (3 - 2 * t);
        opening = t < 1;
      } else {
        amount += (target - amount) * (1 - Math.exp(-dt * 6));
        if (Math.abs(target - amount) < 0.001) amount = target;
      }
    }
    last = now;
    lens.style.setProperty('--focus', amount.toFixed(3));
    field.draw(elapsed, amount, mouseX, mouseY, intensity);
    if (!paused) schedule();
  };

  const resize = new ResizeObserver(() => {
    const width = Math.min(1152, Math.round(canvas.clientWidth * Math.min(1.6, devicePixelRatio)));
    canvas.width = canvas.height = width;
    field.resize(width);
    schedule();
  });
  const observer = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    schedule();
  });
  const move = (event: PointerEvent) => {
    if (paused) return;
    const rect = canvas.getBoundingClientRect();
    mouseX = ((event.clientX - rect.left) / rect.width - 0.5) / 0.44;
    mouseY = (0.5 - (event.clientY - rect.top) / rect.height) / 0.44;
    hover = 1;
  };
  const leave = () => {
    hover = 0;
  };
  canvas.addEventListener('pointermove', move);
  canvas.addEventListener('pointerleave', leave);
  document.addEventListener('visibilitychange', schedule);
  resize.observe(canvas);
  observer.observe(canvas);
  return {
    update(value: number, stop: boolean) {
      if (stop || (last && target !== value)) opening = false;
      target = value;
      paused = stop;
      if (paused) intensity = hover = 0;
      if (paused) amount = target;
      schedule();
    },
    dispose() {
      cancelAnimationFrame(frame);
      observer.disconnect();
      resize.disconnect();
      canvas.removeEventListener('pointermove', move);
      canvas.removeEventListener('pointerleave', leave);
      document.removeEventListener('visibilitychange', schedule);
      field.dispose();
    },
  };
}
