/* Base vehicle 3D viewer.

   Draws window.BASE_MODEL (written by make_base_model.py, real inches) into
   every <div class="basevehicle3d">, or the model named by the div's
   data-model attribute (the receiver layouts in model/receivers/ use this).
   A part may carry its own color, and a layer name: every part in the "pods"
   layer is switched by the Pods checkbox (model/chairs/ uses both). Needs three.min.js loaded first.
   Z is up, X runs front to rear, Y across. Drag to orbit, wheel or pinch to
   zoom, buttons for the four drawing views.
*/
(function () {
  'use strict';
  var COLORS = { frame: 0xb9c6d4, wheel: 0x2b3a4f, axle: 0x8a96a5, keepout: 0xe07a5f,
                   receiver: 0x46566b, arm: 0xc98b2b, pod: 0xeadfc8 };
  var EDGE = 0x1b2a41;

  function decode(b64) {
    var bin = atob(b64), n = bin.length, bytes = new Uint8Array(n);
    for (var i = 0; i < n; i++) bytes[i] = bin.charCodeAt(i);
    return new Float32Array(bytes.buffer);
  }

  function init(host) {
    var model = window[host.getAttribute('data-model') || 'BASE_MODEL'];
    if (!window.THREE || !model) {
      host.innerHTML = '<p class="err3d">The 3D model did not load.</p>';
      return;
    }
    var T = window.THREE;
    var canvas = document.createElement('canvas');
    host.appendChild(canvas);
    var renderer;
    try {
      renderer = new T.WebGLRenderer({ canvas: canvas, antialias: true, alpha: true });
    } catch (e) {
      host.innerHTML = '<p class="err3d">This browser cannot show the 3D model. The drawings below show the same geometry.</p>';
      return;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));

    var scene = new T.Scene();
    scene.add(new T.HemisphereLight(0xffffff, 0x9aa6b4, 0.85));
    var sun = new T.DirectionalLight(0xffffff, 0.55);
    sun.position.set(-60, -120, 160);
    scene.add(sun);

    var L = model.size[0], W = model.size[1], H = model.size[2];
    var target = new T.Vector3(L / 2, 0, H / 2);
    var groups = {}, layers = {};
    model.parts.forEach(function (p) {
      var g = new T.BufferGeometry();
      g.setAttribute('position', new T.BufferAttribute(decode(p.positions), 3));
      g.computeVertexNormals();
      var mesh = new T.Mesh(g, new T.MeshLambertMaterial({
        color: p.color != null ? p.color : (COLORS[p.kind] || COLORS.frame), polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1
      }));
      var edges = new T.LineSegments(new T.EdgesGeometry(g, 30), new T.LineBasicMaterial({ color: EDGE }));
      var grp = new T.Group();
      grp.add(mesh);
      grp.add(edges);
      scene.add(grp);
      groups[p.name] = grp;
      if (p.layer) (layers[p.layer] = layers[p.layer] || []).push(grp);
    });

    // ground: a faint sheet with a one-foot grid
    var grid = new T.GridHelper(240, 20, 0x9db3c9, 0xd5dce4);
    grid.rotation.x = Math.PI / 2;
    grid.position.set(L / 2, 0, 0);
    scene.add(grid);

    var camera = new T.PerspectiveCamera(32, 1.5, 1, 2000);
    camera.up.set(0, 0, 1);
    var VIEWS = {
      iso:   { az: -62, el: 26, dist: 235 },
      top:   { az: -90, el: 89.9, dist: 250 },
      side:  { az: -90, el: 4, dist: 235 },
      front: { az: 180, el: 6, dist: 190 },
      rear:  { az: 0, el: 6, dist: 190 }
    };
    var cam = { az: 0, el: 0, dist: 0 };

    function place() {
      var a = cam.az * Math.PI / 180, e = cam.el * Math.PI / 180;
      camera.position.set(
        target.x + cam.dist * Math.cos(e) * Math.cos(a),
        target.y + cam.dist * Math.cos(e) * Math.sin(a),
        target.z + cam.dist * Math.sin(e));
      camera.lookAt(target);
      renderer.render(scene, camera);
    }
    function setView(name) {
      var v = VIEWS[name];
      cam.az = v.az; cam.el = v.el; cam.dist = v.dist * fit * (model.zoom || 1);
      place();
      host.querySelectorAll('[data-view]').forEach(function (b) {
        b.setAttribute('aria-pressed', b.getAttribute('data-view') === name ? 'true' : 'false');
      });
    }

    var fit = 1;
    function resize() {
      var w = host.clientWidth, h = host.clientHeight;
      if (!w || !h) return;
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      fit = camera.aspect < 1.2 ? 1.2 / camera.aspect : 1;   // back off on narrow screens
      camera.updateProjectionMatrix();
      place();
    }

    // controls
    var bar = document.createElement('div');
    bar.className = 'bar3d';
    [['iso', '3D'], ['top', 'Top'], ['side', 'Left side'], ['front', 'Front'], ['rear', 'Rear']].forEach(function (v) {
      var b = document.createElement('button');
      b.type = 'button';
      b.textContent = v[1];
      b.setAttribute('data-view', v[0]);
      b.addEventListener('click', function () { setView(v[0]); });
      bar.appendChild(b);
    });
    var lab = document.createElement('label');
    var chk = document.createElement('input');
    chk.type = 'checkbox';
    chk.checked = true;
    chk.addEventListener('change', function () {
      ['wheels', 'axles'].forEach(function (n) { if (groups[n]) groups[n].visible = chk.checked; });
      place();
    });
    lab.appendChild(chk);
    lab.appendChild(document.createTextNode(' Wheels'));
    bar.appendChild(lab);
    var podGroups = (layers.pods || []).concat(groups.pods ? [groups.pods] : []);
    if (podGroups.length) {
      var lab2 = document.createElement('label');
      var chk2 = document.createElement('input');
      chk2.type = 'checkbox';
      chk2.checked = true;
      chk2.addEventListener('change', function () { podGroups.forEach(function (g) { g.visible = chk2.checked; }); place(); });
      lab2.appendChild(chk2);
      lab2.appendChild(document.createTextNode(' Pods'));
      bar.appendChild(lab2);
    }
    host.appendChild(bar);
    var hint = document.createElement('p');
    hint.className = 'hint3d';
    hint.textContent = 'Drag to orbit · scroll or pinch to zoom · grid squares are one foot';
    host.appendChild(hint);

    // orbit and zoom
    var pts = {}, pinch = 0;
    function clampDist(d) { return Math.max(60, Math.min(600, d)); }
    canvas.addEventListener('pointerdown', function (e) {
      canvas.setPointerCapture(e.pointerId);
      pts[e.pointerId] = { x: e.clientX, y: e.clientY };
      pinch = 0;
    });
    canvas.addEventListener('pointermove', function (e) {
      var p = pts[e.pointerId];
      if (!p) return;
      var ids = Object.keys(pts);
      if (ids.length === 1) {
        cam.az -= (e.clientX - p.x) * 0.4;
        cam.el = Math.max(-5, Math.min(89.9, cam.el + (e.clientY - p.y) * 0.4));
      }
      p.x = e.clientX; p.y = e.clientY;
      if (ids.length === 2) {
        var a = pts[ids[0]], b = pts[ids[1]], d = Math.hypot(a.x - b.x, a.y - b.y);
        if (pinch) cam.dist = clampDist(cam.dist * pinch / d);
        pinch = d;
      }
      place();
    });
    function up(e) { delete pts[e.pointerId]; pinch = 0; }
    canvas.addEventListener('pointerup', up);
    canvas.addEventListener('pointercancel', up);
    canvas.addEventListener('wheel', function (e) {
      e.preventDefault();
      cam.dist = clampDist(cam.dist * Math.exp(e.deltaY * 0.0012));
      place();
    }, { passive: false });

    window.addEventListener('resize', resize);
    resize();
    setView('iso');
  }

  function start() {
    document.querySelectorAll('.basevehicle3d').forEach(init);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
