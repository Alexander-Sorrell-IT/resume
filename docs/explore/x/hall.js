/* The 3D hall behind every page: reflective grid floor, server racks, gold frames, dust, smoke. */
import * as T from './vendor/three.module.min.js';

const NOISE = `
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*vn(p);p=mat2(1.6,1.2,-1.2,1.6)*p;a*=.5;}return s;}`;

T.ColorManagement.enabled = false; // the shaders below work in plain screen colors

export function createHall(canvas) {
  const r = new T.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' });
  r.outputColorSpace = T.LinearSRGBColorSpace;
  const small = innerWidth < 760;
  let dpr = Math.min(devicePixelRatio || 1, small ? 1.25 : 1.5), smokeOn = true;
  const scene = new T.Scene(), BG = new T.Color('#06070a');
  scene.background = null;
  const cam = new T.PerspectiveCamera(62, 1, 0.1, 140);
  const U = { t: { value: 0 }, gold: { value: new T.Color('#e5a62e') }, cool: { value: new T.Color('#27406b') },
    bg: { value: BG }, torch: { value: new T.Vector2(0, 0) }, vel: { value: 0 } };
  const LEN = 170;

  // smoke, drawn small then stretched
  const smokeRT = new T.WebGLRenderTarget(4, 4, { depthBuffer: false });
  const fsCam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1), quad = new T.PlaneGeometry(2, 2);
  const VS = 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,1.,1.);}';
  const smokeU = { t: U.t, gold: U.gold, cool: U.cool, asp: { value: 1 }, m: { value: new T.Vector2(.5, .5) }, vel: U.vel };
  const smokeScene = new T.Scene();
  smokeScene.add(new T.Mesh(quad, new T.ShaderMaterial({ uniforms: smokeU, vertexShader: VS, depthTest: false, fragmentShader: NOISE + `
    varying vec2 u;uniform float t,asp,vel;uniform vec2 m;uniform vec3 gold,cool;
    void main(){vec2 p=vec2(u.x*asp,u.y)*1.7;vec2 d=(u-m)*vec2(asp,1.);float w=exp(-dot(d,d)*9.);
     p+=vec2(-d.y,d.x)*w*1.3;
     vec2 q=vec2(fbm(p+t*.035),fbm(p+vec2(5.2,1.3)-t*.03));
     vec2 s=vec2(fbm(p+3.4*q+vec2(1.7,9.2)+t*.05),fbm(p+3.4*q+vec2(8.3,2.8)-t*.04));
     float f=fbm(p+3.2*s);
     float ridge=pow(1.-abs(2.*f-1.),5.);
     vec3 c=cool*smoothstep(.35,.8,q.x)*.55+gold*ridge*smoothstep(.42,.72,s.x)*1.0+vec3(1.,.93,.78)*pow(ridge,4.)*smoothstep(.55,.8,s.y)*.45;
     gl_FragColor=vec4(c*(.75+w*.8),1.);}` })));
  const backU = { map: { value: smokeRT.texture }, k: { value: 0 } };
  const back = new T.Mesh(quad, new T.ShaderMaterial({ uniforms: backU, vertexShader: VS, depthTest: false, depthWrite: false,
    fragmentShader: 'varying vec2 u;uniform sampler2D map;uniform float k;void main(){vec3 b=vec3(.022,.026,.036);gl_FragColor=vec4(b+texture2D(map,u).rgb*k,1.);}' }));
  back.frustumCulled = false; back.renderOrder = -10; scene.add(back);

  // floor
  const floor = new T.Mesh(new T.PlaneGeometry(60, LEN + 60), new T.ShaderMaterial({ uniforms: U, transparent: true,
    extensions: { derivatives: true },
    vertexShader: 'varying vec3 w;void main(){vec4 a=modelMatrix*vec4(position,1.);w=a.xyz;gl_Position=projectionMatrix*viewMatrix*a;}',
    fragmentShader: NOISE + `varying vec3 w;uniform float t;uniform vec3 gold,cool;uniform vec2 torch;
    void main(){vec2 g=w.xz/2.4;vec2 e=abs(fract(g-.5)-.5)/fwidth(g);float line=1.-min(min(e.x,e.y),1.);
     float d=distance(cameraPosition,w);float lane=exp(-w.x*w.x*.028);
     float tor=exp(-dot(w.xz-torch,w.xz-torch)*.045);
     float sheen=.55+.45*vn(vec2(w.x*3.,w.z*.35));
     float z=mod(-w.z,16.);float pool=exp(-pow(z-8.,2.)*.05);
     vec3 c=gold*lane*sheen*(.16+.34*pool)+gold*tor*.65+mix(cool,gold,lane)*line*(.12+.5*tor+.18*lane);
     float f=exp(-d*.030);gl_FragColor=vec4(c*f,clamp(f*(.35+lane*.6+tor*.4),0.,.96));}` }));
  floor.rotation.x = -Math.PI / 2; floor.position.set(0, 0, -LEN / 2 + 20); scene.add(floor);

  // racks
  const N = 26, racks = new T.InstancedMesh(new T.BoxGeometry(3.4, 8.5, 4.6), new T.ShaderMaterial({ uniforms: U,
    vertexShader: `varying vec3 w,n;varying vec2 q;varying float id;void main(){vec4 a=instanceMatrix*vec4(position,1.);w=a.xyz;n=normal;q=uv;id=instanceMatrix[3].z+instanceMatrix[3].x*3.;gl_Position=projectionMatrix*modelViewMatrix*a;}`,
    fragmentShader: NOISE + `varying vec3 w,n;varying vec2 q;varying float id;uniform float t;uniform vec3 gold,cool,bg;
    void main(){vec3 c=vec3(.018,.021,.030);
     if(abs(n.y)<.5){vec2 g=q*vec2(14.,42.);vec2 c0=floor(g),f=fract(g);
      float r=h21(c0+id);float on=step(.80,r)*step(.25,fract(r*9.+t*(.15+r*.5)));
      float dotm=smoothstep(.5,.2,abs(f.x-.5))*smoothstep(.42,.18,abs(f.y-.5));
      c+=mix(cool*2.2,gold,step(.93,r))*on*dotm*.95;
      c+=vec3(.03,.035,.05)*smoothstep(.06,.0,abs(fract(q.y*7.)-.5)-.44);
      c+=gold*.22*exp(-w.y*.75);}
     float d=distance(cameraPosition,w);gl_FragColor=vec4(mix(vec3(.022,.026,.036),c,exp(-d*.026)),1.);}` }), N * 2);
  const m4 = new T.Matrix4();
  for (let i = 0; i < N; i++) for (let s = 0; s < 2; s++) racks.setMatrixAt(i * 2 + s, m4.makeTranslation((s ? 1 : -1) * (9.6 + (i % 3) * .35), 4.25, -3 - i * 6.2));
  racks.frustumCulled = false; scene.add(racks);

  // gold frames you travel through
  const gold = new T.MeshBasicMaterial({ color: '#d9992a', fog: true }); scene.fog = new T.FogExp2('#06070a', .024);
  const post = new T.BoxGeometry(.12, 8.6, .12), beam = new T.BoxGeometry(13.6, .08, .08);
  const F = Math.floor(LEN / 16), posts = new T.InstancedMesh(post, gold, F * 2), beams = new T.InstancedMesh(beam, gold, F);
  const glowTex = (() => { const c = document.createElement('canvas'); c.width = 64; c.height = 4; const x = c.getContext('2d'), g = x.createLinearGradient(0, 0, 64, 0);
    g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(.5, 'rgba(255,255,255,.55)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 64, 4); return new T.CanvasTexture(c); })();
  const glows = new T.InstancedMesh(new T.PlaneGeometry(2.6, 8.6), new T.MeshBasicMaterial({ map: glowTex, transparent: true, blending: T.AdditiveBlending, depthWrite: false }), F * 2);
  for (let i = 0; i < F; i++) { const z = -2 - i * 16; beams.setMatrixAt(i, m4.makeTranslation(0, 8.6, z));
    for (let s = 0; s < 2; s++) { const x = s ? 6.8 : -6.8; posts.setMatrixAt(i * 2 + s, m4.makeTranslation(x, 4.3, z)); glows.setMatrixAt(i * 2 + s, m4.makeTranslation(x, 4.3, z + .1)); } }
  [posts, beams, glows].forEach(o => { o.frustumCulled = false; scene.add(o); });

  // dust
  const D = small ? 220 : 520, dp = new Float32Array(D * 3);
  for (let i = 0; i < D; i++) { dp[i * 3] = (Math.random() - .5) * 18; dp[i * 3 + 1] = Math.random() * 8; dp[i * 3 + 2] = 12 - Math.random() * LEN; }
  const dg = new T.BufferGeometry(); dg.setAttribute('position', new T.BufferAttribute(dp, 3));
  const dust = new T.Points(dg, new T.ShaderMaterial({ uniforms: { t: U.t, px: { value: 1 }, gold: U.gold }, transparent: true, depthWrite: false, blending: T.AdditiveBlending,
    vertexShader: 'uniform float t,px;varying float a;void main(){vec3 p=position;p.x+=sin(t*.2+p.z)*.5;p.y+=sin(t*.3+p.x*2.)*.35;vec4 v=modelViewMatrix*vec4(p,1.);a=exp(v.z*.05);gl_PointSize=px*26./-v.z;gl_Position=projectionMatrix*v;}',
    fragmentShader: 'varying float a;uniform vec3 gold;void main(){float d=length(gl_PointCoord-.5);gl_FragColor=vec4(mix(gold,vec3(1.),.45)*smoothstep(.5,.0,d)*a*.75,1.);}' }));
  dust.frustumCulled = false; scene.add(dust);

  // glowing gate at the end of a hallway
  const gate = new T.Group(), gm = new T.MeshBasicMaterial({ fog: false });
  [[.22, 7, -3.4, 3.5], [.22, 7, 3.4, 3.5], [7, .22, 0, 7]].forEach(([w, h, x, y]) => { const m = new T.Mesh(new T.BoxGeometry(w, h, .22), gm); m.position.set(x, y, 0); gate.add(m); });
  const halo = new T.Mesh(new T.PlaneGeometry(16, 14), new T.ShaderMaterial({ uniforms: { gold: U.gold }, transparent: true, depthWrite: false, blending: T.AdditiveBlending,
    vertexShader: 'varying vec2 u;void main(){u=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: 'varying vec2 u;uniform vec3 gold;void main(){vec2 q=abs(u*vec2(8.,7.))-vec2(3.4,3.5);float d=length(max(q,0.))+min(max(q.x,q.y),0.);float e=1.-smoothstep(.7,1.,max(abs(u.x),abs(u.y)));gl_FragColor=vec4(gold*(exp(-abs(d)*1.5)*.85+step(d,0.)*.10)*e,1.);}' }));
  halo.position.set(0, 3.5, -.2); gate.add(halo); gate.scale.setScalar(1.6); scene.add(gate);

  const tint = new T.Color('#e5a62e'), glowMat = glows.material, mouse = { x: 0, y: 0, sx: 0, sy: 0 };
  addEventListener('pointermove', e => { if (e.pointerType === 'touch') return; mouse.x = e.clientX / innerWidth * 2 - 1; mouse.y = e.clientY / innerHeight * 2 - 1; }, { passive: true });
  function size() { const w = innerWidth, h = innerHeight; r.setPixelRatio(dpr); r.setSize(w, h, false); cam.aspect = w / h; cam.fov = w < h ? 70 : 62; cam.updateProjectionMatrix();
    smokeRT.setSize(Math.max(64, Math.round(w / 4)), Math.max(64, Math.round(h / 4))); smokeU.asp.value = w / h; dust.material.uniforms.px.value = dpr; }
  addEventListener('resize', size); size();

  let slow = 16, frames = 0, last = 0, steps = 0;
  return { cam, mouse,
    accent(hex) { tint.set(hex); }, gateAt(z) { gate.position.z = z; },
    /* pose: where the visitor stands; sway: how much the pointer turns the head */
    frame(ms, pose, still) {
      const dt = last ? Math.min(ms - last, 100) : 16; last = ms; U.t.value = still ? 12 : ms / 1000;
      const k = still ? 1 : 1 - Math.pow(.002, dt / 1000);
      U.gold.value.lerp(tint, k * .7); gold.color.copy(U.gold.value); glowMat.color.copy(U.gold.value); gm.color.copy(U.gold.value).lerp(new T.Color('#fff'), .45);
      mouse.sx += ((still ? 0 : mouse.x) - mouse.sx) * k * .6; mouse.sy += ((still ? 0 : mouse.y) - mouse.sy) * k * .6;
      if (!still) for (const a of ['x', 'y']) if (Math.abs(mouse[a] - mouse['s' + a]) < .002) mouse['s' + a] = mouse[a]; // settle fully
      cam.position.set(pose.x + mouse.sx * .5 * pose.sway, pose.y - mouse.sy * .2 * pose.sway, pose.z);
      cam.rotation.set(pose.level ? 0 : -mouse.sy * .035 * pose.sway, -mouse.sx * .07 * pose.sway + (pose.turn || 0), 0);
      cam.updateMatrixWorld(); cam.matrixWorldInverse.copy(cam.matrixWorld).invert();
      U.torch.value.set(pose.x + mouse.sx * 7, pose.z - 8 + mouse.sy * -4); smokeU.m.value.set(mouse.sx * .5 + .5, .5 - mouse.sy * .5);
      backU.k.value = smokeOn ? pose.smoke : 0;
      if (backU.k.value > .01 && (frames % 2 === 0 || still)) { r.setRenderTarget(smokeRT); r.render(smokeScene, fsCam); r.setRenderTarget(null); }
      r.render(scene, cam); frames++;
      // slow device: fewer pixels first, then no smoke
      if (!still && frames > 40) { slow = slow * .95 + dt * .05; if (slow > 23 && frames - steps > 50) { steps = frames; slow = 16; if (dpr > .8) { dpr = Math.max(.75, dpr - .25); size(); } else smokeOn = false; } }
    }, info: () => ({ dpr, smokeOn, avgMs: +slow.toFixed(1) }) };
}
