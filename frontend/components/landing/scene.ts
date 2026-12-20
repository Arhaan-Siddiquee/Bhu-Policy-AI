// Three independently lit, rounded document meshes. A shared buffer and local
// text textures keep the public page independent of the dashboard and API.
const vertex = `
  attribute vec3 position;
  attribute vec3 normal;
  uniform vec4 pose;
  varying vec2 uv;
  varying vec3 surface;
  varying vec3 point;
  void main() {
    float a = pose.x, b = pose.y;
    mat3 yaw = mat3(cos(a),0.,sin(a), 0.,1.,0., -sin(a),0.,cos(a));
    mat3 pitch = mat3(1.,0.,0., 0.,cos(b),sin(b), 0.,-sin(b),cos(b));
    point = pitch * (yaw * position + vec3(0.,pose.z,0.));
    surface = pitch * yaw * normal;
    uv = position.xz / vec2(2.4,1.8) + .5;
    gl_Position = vec4(point.x / 1.94, (point.y + pose.w) / 1.64, -point.z * .2, 1. - point.z / 8.);
  }
`;

const fragment = `
  precision mediump float;
  varying vec2 uv;
  varying vec3 point;
  varying vec3 surface;
  uniform sampler2D page;
  uniform float layer;
  uniform float sweep;
  void main() {
    vec3 n = normalize(surface);
    vec3 eye = normalize(vec3(0.,0.,8.) - point);
    float rim = pow(max(0., 1. - abs(dot(eye,n))), 3.);
    float gloss = pow(max(dot(reflect(-eye,n), normalize(vec3(-.5,.85,-.2))),0.), 12.);
    float glint = max(0., 1. - abs(point.x + .44 * point.y - sweep * 3. + 1.5));
    vec3 color = texture2D(page,uv).rgb;
    if (layer < 1.5) {
      color += vec3(.18,.4,.21) * glint * glint;
      color += vec3(.17,.38,.12) * smoothstep(.68,1.,uv.y);
    } else {
      float d = abs(uv.y - sweep);
      color += vec3(.19,.47,.14) * (.28 * exp(-d*17.) + exp(-d*320.));
    }
    if (n.z < .26 || abs(n.x) > .01) {
      float stripe = .5 + .5 * sin(point.x*6. + point.z*3.);
      color = mix(vec3(.018,.11,.082), vec3(.54,.94,.61), stripe*.65 + .24*n.y);
      color += vec3(.6,1.,.59) * (rim + gloss + pow(glint,5.));
    }
    gl_FragColor = vec4(color + .08*gloss + .045*rim, 1.);
  }
`;

function pageMesh() {
  const vertices: number[] = [];
  const corners: number[][] = [];
  for (let side = 0; side < 4; side++) {
    for (let step = 0; step <= 8; step++) {
      const angle = ((side + step / 8) * Math.PI) / 2;
      const nx = Math.cos(angle),
        nz = Math.sin(angle);
      corners.push([side === 0 || side === 3 ? 1.1 : -1.1, side < 2 ? 0.8 : -0.8, nx, nz]);
    }
  }
  const edge = ([x, z, nx, nz]: number[], y: number, radius: number, ny: number) => [
    x + nx * radius,
    y,
    z + nz * radius,
    nx,
    ny,
    nz,
  ];
  for (let i = 0; i < corners.length; i++) {
    const a = corners[i],
      b = corners[(i + 1) % corners.length];
    const face = ([x, z, nx, nz]: number[]) => [x + nx * 0.09, 0.032, z + nz * 0.09, 0, 1, 0];
    vertices.push(0, 0.032, 0, 0, 1, 0, ...face(a), ...face(b));
    const ring = (corner: number[]) => [
      edge(corner, 0.032, 0.09, 1),
      edge(corner, 0.021, 0.1, 0),
      edge(corner, -0.021, 0.1, 0),
      edge(corner, -0.032, 0.09, -1),
    ];
    const left = ring(a),
      right = ring(b);
    for (let j = 0; j < 3; j++) {
      vertices.push(
        ...left[j],
        ...right[j],
        ...left[j + 1],
        ...left[j + 1],
        ...right[j],
        ...right[j + 1],
      );
    }
  }
  return new Float32Array(vertices);
}

// Typeset once, then reuse across animation frames.
function drawPage(layer: number, excerpt: string, index: number) {
  const sheet = document.createElement('canvas');
  sheet.width = 1024;
  sheet.height = 1024;
  const ctx = sheet.getContext('2d')!;
  ctx.scale(1, 1024 / 768);
  const top = layer === 2;
  const tint = ctx.createLinearGradient(100, 0, 860, 768);
  tint.addColorStop(0, top ? '#fbfff4' : '#438764');
  tint.addColorStop(0.45, top ? '#deefdf' : '#0a3b32');
  tint.addColorStop(1, top ? '#aecbb5' : '#071e1c');
  ctx.fillStyle = tint;
  ctx.fillRect(0, 0, 1024, 768);
  ctx.strokeStyle = top ? '#ffffff' : '#beffab';
  ctx.lineWidth = 5;
  ctx.beginPath();
  ctx.roundRect(7, 7, 1010, 754, 39);
  ctx.stroke();
  if (!top) {
    ctx.fillStyle = '#c1ffa137';
    for (let x = 35; x < 1024; x += 44) ctx.fillRect(x, 25, 2, 718);
    for (let y = 35; y < 768; y += 44) ctx.fillRect(25, y, 974, 2);
    if (layer === 1) {
      ctx.fillStyle = '#a2eeb5';
      for (let x = 0; x < 32; x++) {
        const h = 30 + 160 * Math.abs(Math.sin(x * 0.34) * Math.cos(x * 0.29));
        ctx.fillRect(65 + x * 28, 690 - h, 16, h);
      }
    } else {
      ctx.strokeStyle = '#c7ffdf';
      ctx.lineWidth = 3;
      for (let i = 0; i < 11; i++) {
        ctx.beginPath();
        ctx.moveTo(40, 520 + i * 19);
        ctx.bezierCurveTo(450, 800 - i * 29, 525, 355 + i * 31, 985, 480 + i * 22);
        ctx.stroke();
      }
    }
    return sheet;
  }
  ctx.fillStyle = '#174734';
  ctx.font = 'bold 26px Arial';
  ctx.fillText('RESEARCH BRIEF', 75, 92);
  ctx.fillText('0' + (index + 1) + ' / 03', 819, 92);
  ctx.fillRect(75, 122, 874, 3);
  ctx.font = '82px Georgia, serif';
  ctx.fillText('SVAMITVA', 70, 227);
  ctx.fillStyle = '#80a494';
  [840, 770, 530].forEach((width, i) => ctx.fillRect(75, 267 + i * 32, width, 12));
  ctx.font = 'bold 36px Arial';
  const lines = [''];
  for (const word of excerpt.split(' ')) {
    const line = lines.length - 1;
    const next = (lines[line] + ' ' + word).trim();
    if (ctx.measureText(next).width > 835) lines.push(word);
    else lines[line] = next;
  }
  lines.forEach((text, i) => {
    const y = 423 + 61 * i;
    ctx.fillStyle = '#adfc77';
    ctx.fillRect(68, y - 41, ctx.measureText(text).width + 24, 54);
    ctx.fillStyle = '#163e27';
    ctx.fillText(text, 80, y);
  });
  ctx.fillStyle = '#759786';
  [762, 856, 649].forEach((width, i) => ctx.fillRect(75, 568 + i * 32, width, 12));
  ctx.fillStyle = '#315f48';
  ctx.font = 'bold 23px Arial';
  ctx.fillText('BHUPOLICY AI     /     PASSAGE 0' + (index + 1), 75, 709);
  return sheet;
}

export function createScene(canvas: HTMLCanvasElement, excerpts: string[], reduced: boolean) {
  const gl = canvas.getContext('webgl', {
    alpha: true,
    antialias: true,
    powerPreference: 'low-power',
  });
  if (!gl) return null;
  const program = gl.createProgram();
  if (!program) return null;
  for (const [kind, code] of [
    [gl.VERTEX_SHADER, vertex],
    [gl.FRAGMENT_SHADER, fragment],
  ] as const) {
    const shader = gl.createShader(kind);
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
  gl.enable(gl.DEPTH_TEST);
  const mesh = pageMesh();
  const buffer = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
  gl.bufferData(gl.ARRAY_BUFFER, mesh, gl.STATIC_DRAW);
  for (const [name, offset] of [
    ['position', 0],
    ['normal', 12],
  ] as const) {
    const location = gl.getAttribLocation(program, name);
    gl.enableVertexAttribArray(location);
    gl.vertexAttribPointer(location, 3, gl.FLOAT, false, 24, offset);
  }
  const pose = gl.getUniformLocation(program, 'pose');
  const layer = gl.getUniformLocation(program, 'layer');
  const sweep = gl.getUniformLocation(program, 'sweep');
  const paint = (layer: number, index: number) => {
    const page = drawPage(layer, excerpts[index], index);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, page);
    gl.generateMipmap(gl.TEXTURE_2D);
  };
  const textures = [0, 1, 2].map((i) => {
    const texture = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    paint(i, 0);
    return texture;
  });

  let index = 0,
    paused = reduced,
    visible = false,
    frame = 0;
  let angle = 0,
    start: number | null = null,
    elapsed = 0,
    last = 0,
    turn = 0;
  function schedule() {
    if (visible && !frame && !document.hidden) frame = requestAnimationFrame(render);
  }
  const render = (now: number) => {
    frame = 0;
    const dt = Math.min((now - last) / 1000, 0.05);
    last = now;
    if (!paused && start === null) {
      elapsed += dt;
      turn *= Math.exp(-5 * dt);
    }
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.uniform1f(sweep, ((elapsed * 0.32) % 1.5) - 0.25);
    for (let i = 0; i < 3; i++) {
      const yaw = 0.49 + angle + 0.23 * Math.sin(elapsed * 0.87) + turn * (1 + i * 0.13);
      const pitch = 0.67 + 0.075 * Math.sin(elapsed * 1.2);
      const height = (i - 1) * (0.51 + 0.105 * Math.sin(elapsed * 1.65));
      gl.uniform4f(pose, yaw, pitch, height, 0.05 + 0.045 * Math.sin(elapsed + i));
      gl.uniform1f(layer, i);
      gl.bindTexture(gl.TEXTURE_2D, textures[i]);
      gl.drawArrays(gl.TRIANGLES, 0, mesh.length / 6);
    }
    if (!paused && start === null) schedule();
  };
  const resize = new ResizeObserver(() => {
    const scale = Math.min(window.devicePixelRatio, 1.6, 1152 / canvas.clientWidth);
    canvas.width = Math.round(canvas.clientWidth * scale);
    canvas.height = Math.round(canvas.clientHeight * scale);
    gl.viewport(0, 0, canvas.width, canvas.height);
    schedule();
  });
  const observer = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    schedule();
  });
  const down = (event: PointerEvent) => {
    if (!event.isPrimary || event.button !== 0) return;
    canvas.setPointerCapture(event.pointerId);
    start = event.clientX;
  };
  const move = (event: PointerEvent) => {
    if (start === null || !event.isPrimary) return;
    angle += ((event.clientX - start) / canvas.clientWidth) * Math.PI * 2;
    start = event.clientX;
    schedule();
  };
  const end = () => {
    start = null;
    schedule();
  };
  canvas.addEventListener('pointerdown', down);
  canvas.addEventListener('pointermove', move);
  canvas.addEventListener('lostpointercapture', end);
  document.addEventListener('visibilitychange', schedule);
  resize.observe(canvas);
  observer.observe(canvas);
  return {
    rotate(delta: number) {
      angle += delta;
      schedule();
    },
    update(next: number, stop: boolean) {
      if (next !== index) {
        gl.bindTexture(gl.TEXTURE_2D, textures[2]);
        paint(2, next);
        angle = 0;
        turn = stop ? 0 : 1.85;
      }
      index = next;
      paused = stop;
      schedule();
    },
    dispose() {
      cancelAnimationFrame(frame);
      observer.disconnect();
      resize.disconnect();
      canvas.removeEventListener('pointerdown', down);
      canvas.removeEventListener('pointermove', move);
      canvas.removeEventListener('lostpointercapture', end);
      document.removeEventListener('visibilitychange', schedule);
      textures.forEach((texture) => gl.deleteTexture(texture));
      gl.deleteBuffer(buffer);
      gl.deleteProgram(program);
    },
  };
}
