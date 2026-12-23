/* ===== AIRROB drawing: calc numbers -> company DXF. Runs the drawing maker (Python) in a background worker, so the page stays usable. ===== */
var DRAW_ENGINE = 'https://cdn.jsdelivr.net/pyodide/v0.28.0/full/', _dw = null, _dwReady = null;
function drawWorkerSrc() {
  return 'var py=null,eng=' + JSON.stringify(DRAW_ENGINE) + ';' +
    'function say(t){postMessage({step:t})}' +
    'async function start(f){say("Loading the drawing engine (first time only)");importScripts(eng+"pyodide.js");py=await loadPyodide({indexURL:eng});' +
    'await py.loadPackage(["numpy","fonttools","pyparsing","typing-extensions"],{messageCallback:function(){}});' +
    'py.FS.mkdirTree("/draw");py.unpackArchive(f["ezdxf.whl"],"zip",{extractDir:"/draw"});Object.keys(f).forEach(function(k){if(k!=="ezdxf.whl")py.FS.writeFile("/draw/"+k,new Uint8Array(f[k]))});' +
    'await py.runPythonAsync("import sys,os,json,gzip\\nsys.path.insert(0,\'/draw\')\\nos.chdir(\'/draw\')\\nimport maker\\n_c={}\\ndef _r(n):\\n    if n not in _c:_c[n]=gzip.open(\'/draw/\'+n+\'.gz\',\'rt\',encoding=\'utf8\').read()\\n    return _c[n]\\ndef run(j,v,say):\\n    try:\\n        x,s=maker.make(json.loads(j),json.loads(v),_r,say)\\n        open(\'/draw/out.dxf\',\'w\',encoding=\'utf8\').write(x)\\n        return json.dumps({\'ok\':1,\'sum\':s})\\n    except maker.Problem as e:return json.dumps({\'ok\':0,\'msg\':str(e)})\\n")}' +
    'onmessage=async function(e){try{if(e.data.files){await start(e.data.files);postMessage({ready:1});return}' +
    'var r=JSON.parse(py.globals.get("run")(e.data.job,e.data.v,say));if(!r.ok){postMessage({problem:r.msg});return}' +
    'var b=py.FS.readFile("/draw/out.dxf");postMessage({dxf:b.buffer,sum:r.sum},[b.buffer])}catch(x){postMessage({error:String(x&&x.message||x)})}}';
}
var _drawFiles = null;
function drawGetFiles() { if (!_drawFiles) { _drawFiles = drawFiles(); _drawFiles.catch(function () { _drawFiles = null; }); } return _drawFiles; }      // loaded once, used by the layout screen and the drawing engine
function drawStart(onStep) {
  if (_dwReady) { _dw.step = onStep; return _dwReady; }
  _dwReady = drawGetFiles().then(function (files) {
    return new Promise(function (res, rej) {
      _dw = new Worker(URL.createObjectURL(new Blob([drawWorkerSrc()], { type: 'text/javascript' }))); _dw.step = onStep;
      _dw.onmessage = function (e) { var d = e.data; if (d.step) _dw.step(d.step); else if (d.ready) res(); else { console.error(d.error); rej(new Error('The drawing engine could not start. Check your internet connection and try again.')); }; };
      _dw.onerror = function () { rej(new Error('The drawing engine could not be loaded. Check your internet connection.')); };
      _dw.postMessage({ files: files });
    });
  });
  _dwReady.catch(function () { if (_dw) _dw.terminate(); _dw = null; _dwReady = null; });
  return _dwReady;
}
function drawRun(job, v, onStep) {
  return drawStart(onStep).then(function () {
    return new Promise(function (res, rej) {
      _dw.onmessage = function (e) {
        var d = e.data; if (d.step) { _dw.step(d.step); return; }
        if (d.dxf) res(d); else rej(new Error(d.problem || ('The drawing could not be made: ' + (d.error || '').split('\n').filter(Boolean).pop())));
      };
      _dw.postMessage({ job: JSON.stringify(job), v: JSON.stringify(v) });
    });
  });
}
function safeName(s) { return String(s || '').toUpperCase().replace(/[^A-Z0-9._-]+/g, '_').replace(/^_+|_+$/g, ''); }
function openDrawing(lay, warnings) {                 // lay = result of the layout screen (layout.js)
  var v = S.v, last = {}; try { last = JSON.parse(ls(K + 'draw') || '{}') || {}; } catch (e) { }
  var d = new Date(), p2 = function (x) { return String(x).padStart(2, '0'); }, pr = S.project;
  var num = function (id, label, val, min) { return '<div><label for="' + id + '">' + label + '</label><input id="' + id + '" inputmode="numeric" data-min="' + min + '" data-label="' + label + '" value="' + val + '"></div>'; };
  var txt = function (id, label, val, ph) { return '<div><label for="' + id + '">' + label + '</label><input id="' + id + '" maxlength="60" value="' + esc(val || '') + '" placeholder="' + esc(ph || '') + '"></div>'; };
  var many = function (n, a) { return n + ' ' + a + (n === 1 ? '' : 's'); };
  var o = openSheet('<h3>Create drawing</h3><div class="sub"><b>' + esc(S.inputs.robotType) + '</b> · ' + fmtNum(v.levels) + ' levels · ' + fmtNum(v.racksPerRow) + ' bays · rack height ' + fmtNum(v.rackHeight) + ' mm</div>' +
    '<div class="row">' + txt('dw_id', 'Drawing ID *', '', 'P260001-A-V1') + txt('dw_date', 'Date', p2(d.getDate()) + '-' + p2(d.getMonth() + 1) + '-' + d.getFullYear()) + '</div>' +
    txt('dw_pj', 'Project text *', pr ? 'AIRROB_' + String(pr.client || pr.name).toUpperCase() + (pr.site ? '_' + String(pr.site).toUpperCase() : '') : '', 'AIRROB_CLIENT_POSTCODE') +
    '<div class="row">' + num('dw_top', 'Top track level', v.levels, 2) + num('dw_fb', 'Floorbots', last.fb || 1, 0) + '</div>' +
    '<div class="row">' + txt('dw_ds', 'Designed by', last.ds) + txt('dw_ck', 'Checked by', last.ck) + '</div>' + txt('dw_ct', 'Contact person', last.ct, 'NAME +60 12-345 6789') +
    '<div class="hint">From the layout: ' + many(lay.workstations, 'workstation') + ', ' + many(lay.chargers, 'charging station') + (warnings ? '. ' + many(warnings, 'warning') + ' in the layout.' : '.') + '</div>' +
    '<label style="display:flex;gap:9px;align-items:center;font-size:13.5px;color:var(--ink);cursor:pointer"><input type="checkbox" id="dw_wd" style="width:20px;height:20px;flex:none"> Also show the workstation distances on the drawing</label>' +
    '<p class="muted" id="dw_st" role="status" style="min-height:20px;margin:12px 0 0;font-weight:600"></p>' +
    '<div class="btns"><button class="btn sec" id="cx" type="button">Close</button><button class="btn" id="go" type="button">Create DXF</button></div>');
  $('#cx', o).onclick = o.close;
  $('#go', o).onclick = function () {
    var g = function (id) { return $('#' + id, o).value.trim(); }, bad = null;
    if (!g('dw_id')) { $('#dw_id', o).focus(); toast('Fill in the drawing ID', true); return; }
    if (!g('dw_pj')) { $('#dw_pj', o).focus(); toast('Fill in the project text', true); return; }
    $$('input[data-min]', o).forEach(function (i) { var n = Number(i.value.replace(/,/g, '')); if (!bad && !(i.value.trim() !== '' && Number.isInteger(n) && n >= Number(i.dataset.min))) bad = i; });
    if (bad) { bad.focus(); toast(bad.dataset.label + ': enter a whole number, ' + bad.dataset.min + ' or more', true); return; }
    var n = function (id) { return Number(g(id).replace(/,/g, '')); };
    if (n('dw_top') > v.levels) { $('#dw_top', o).focus(); toast('Top track level can be at most ' + v.levels, true); return; }
    ls(K + 'draw', JSON.stringify({ fb: n('dw_fb'), ds: g('dw_ds'), ck: g('dw_ck'), ct: g('dw_ct') }));
    var job = { calc: S.inputs, pro: S.inputs.robotType === 'AIRROB PRO', topTrackLevel: n('dw_top'), rackToWall: lay.rackToWall, rackX: lay.rackX, items: lay.items, wsDims: $('#dw_wd', o).checked, carpets: lay.carpets, floorbots: n('dw_fb'), chargers: lay.chargers, workstations: lay.workstations, id: g('dw_id'), project: g('dw_pj'), date: g('dw_date'), designer: g('dw_ds'), checker: g('dw_ck'), contact: g('dw_ct') };
    var b = this, st = $('#dw_st', o), t0 = Date.now(), msg = 'Starting', tick = setInterval(show, 500);
    function show() { st.textContent = msg + '… ' + Math.round((Date.now() - t0) / 1000) + ' s'; }
    b.disabled = true; b.textContent = 'Working…'; show();
    drawRun(job, v, function (s) { msg = s; show(); }).then(function (r) {
      if (r.sum.levels !== v.levels || r.sum.height !== v.rackHeight || r.sum.cells !== v.maxTotes) throw new Error('The drawing and the calculation do not agree, so no file was made. Please tell the portal admin.');
      var name = 'FORWARDLOG_' + safeName(job.project) + '_' + safeName(job.id) + '.dxf', a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([r.dxf], { type: 'application/dxf' })); a.download = name; document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(a.href); }, 60000);
      st.innerHTML = 'Done in ' + Math.round((Date.now() - t0) / 1000) + ' s: ' + esc(name) + '. Open it in AutoCAD and use Save As DWG.';
    }).catch(function (e) { st.textContent = e.message; }).then(function () { clearInterval(tick); b.disabled = false; b.textContent = 'Create DXF'; });
  };
}

/* Program files come from this site; the company frame and the AIRROB shapes come from Drive, after sign-in. */
var DRAW_V = '2', DRAW_CODE = ['maker.py', 'library.py', 'dynblock.py', 'assoc.py', 'rules.py', 'flcad.py', 'ezdxf.whl'];
function drawFiles() {
  var o = {};
  return Promise.all(DRAW_CODE.map(function (n) {
    return fetch('drawing/' + n + '?v=' + DRAW_V).then(function (r) { if (!r.ok) throw new Error('Could not load the drawing program (' + n + ')'); return r.arrayBuffer(); }).then(function (b) { o[n] = b; });
  }).concat(api('getDrawingFiles', []).then(function (f) {
    Object.keys(f).forEach(function (k) { var b = atob(f[k]), u = new Uint8Array(b.length); for (var i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); o[k] = u.buffer; });
  }))).then(function () { return o; });
}
