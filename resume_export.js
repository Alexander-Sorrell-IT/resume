/* Zero-dependency dynamic DOCX & vector PDF exporter for Alexander Sorrell's resume site.
 * Ensures any combination of Lens (Engineer / Creative / Engineer + Creative),
 * Engineer sub-tab (All Public / Alexander-Sorrell-IT / matrixbuilderops), and
 * selected Role(s) (1 role with lens/tab override, or 2+ combined roles) downloads
 * an exact matching Menlo-template .docx and crisp selectable-text vector .pdf.
 */
(function (global) {
  'use strict';

  var W_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main';
  var XML_NS = 'http://www.w3.org/XML/1998/namespace';
  var STARRECKON_CARD_URL = 'https://alexander-sorrell-it.github.io/starreckon/#s=30.1&g=MASTERWORK&a=The_Systems_Architect&v=7.0%2C6.6%2C6.1%2C5.1%2C5.3&ss=14264&h=1290&d=75&k=49&tok=109.4B&n=Alexander+Sorrell&gh=Alexander-Sorrell-IT&li=alexander-sorrell-it&em=alexander.sorrell.it%40gmail.com&web=github.com%2FAlexander-Sorrell-IT';

  // ---- CRC-32 & UTF-8 helpers ----
  var CRC_TABLE = (function () {
    var t = new Uint32Array(256);
    for (var n = 0; n < 256; n++) {
      var c = n;
      for (var k = 0; k < 8; k++) c = (c & 1) ? (0xedb88320 ^ (c >>> 1)) : (c >>> 1);
      t[n] = c >>> 0;
    }
    return t;
  })();

  function crc32(u8) {
    var c = 0xffffffff;
    for (var i = 0; i < u8.length; i++) c = CRC_TABLE[(c ^ u8[i]) & 0xff] ^ (c >>> 8);
    return (c ^ 0xffffffff) >>> 0;
  }

  var _enc = new TextEncoder();
  var _dec = new TextDecoder('utf-8');
  function utf8Encode(s) { return _enc.encode(s); }
  function utf8Decode(u8) { return _dec.decode(u8); }

  function concatU8(parts) {
    var total = 0;
    for (var i = 0; i < parts.length; i++) total += parts[i].length;
    var out = new Uint8Array(total);
    var off = 0;
    for (var j = 0; j < parts.length; j++) {
      out.set(parts[j], off);
      off += parts[j].length;
    }
    return out;
  }

  async function streamTransform(u8, StreamCtor, format) {
    var cs = new StreamCtor(format);
    var writer = cs.writable.getWriter();
    var writePromise = writer.write(u8).then(function () { return writer.close(); });
    var reader = cs.readable.getReader();
    var chunks = [];
    while (true) {
      var res = await reader.read();
      if (res.done) break;
      chunks.push(res.value);
    }
    await writePromise;
    return concatU8(chunks);
  }

  async function inflateRaw(u8) {
    if (typeof DecompressionStream !== 'function') {
      throw new Error('This browser does not support DecompressionStream required for dynamic DOCX assembly.');
    }
    return streamTransform(u8, DecompressionStream, 'deflate-raw');
  }

  async function deflateRaw(u8) {
    if (typeof CompressionStream !== 'function') return null;
    try { return await streamTransform(u8, CompressionStream, 'deflate-raw'); }
    catch (e) { return null; }
  }

  async function deflateZlib(u8) {
    if (typeof CompressionStream !== 'function') return null;
    try { return await streamTransform(u8, CompressionStream, 'deflate'); }
    catch (e) { return null; }
  }

  // ---- Minimal ZIP reader/writer (preserves untouched entries raw) ----
  function readU16(u8, o) { return u8[o] | (u8[o + 1] << 8); }
  function readU32(u8, o) { return (u8[o] | (u8[o + 1] << 8) | (u8[o + 2] << 16) | (u8[o + 3] << 24)) >>> 0; }
  function writeU16(dv, o, v) { dv.setUint16(o, v & 0xffff, true); }
  function writeU32(dv, o, v) { dv.setUint32(o, v >>> 0, true); }

  function readZip(u8) {
    var eocd = -1;
    var minOff = Math.max(0, u8.length - 65558);
    for (var i = u8.length - 22; i >= minOff; i--) {
      if (readU32(u8, i) === 0x06054b50) { eocd = i; break; }
    }
    if (eocd < 0) throw new Error('Invalid DOCX archive (missing ZIP EOCD)');
    var cdCount = readU16(u8, eocd + 10);
    var cdOff = readU32(u8, eocd + 16);
    var entries = [];
    var pos = cdOff;
    for (var idx = 0; idx < cdCount; idx++) {
      if (readU32(u8, pos) !== 0x02014b50) throw new Error('Invalid ZIP central directory entry');
      var versionMade = readU16(u8, pos + 4);
      var versionNeed = readU16(u8, pos + 6);
      var flags = readU16(u8, pos + 8);
      var method = readU16(u8, pos + 10);
      var modTime = readU16(u8, pos + 12);
      var modDate = readU16(u8, pos + 14);
      var crc = readU32(u8, pos + 16);
      var compSize = readU32(u8, pos + 20);
      var uncompSize = readU32(u8, pos + 24);
      var nameLen = readU16(u8, pos + 28);
      var extraLen = readU16(u8, pos + 30);
      var commentLen = readU16(u8, pos + 32);
      var intAttr = readU16(u8, pos + 36);
      var extAttr = readU32(u8, pos + 38);
      var localOff = readU32(u8, pos + 42);
      var nameBytes = u8.subarray(pos + 46, pos + 46 + nameLen);
      var name = utf8Decode(nameBytes);
      pos += 46 + nameLen + extraLen + commentLen;

      if (readU32(u8, localOff) !== 0x04034b50) throw new Error('Invalid ZIP local header for ' + name);
      var lNameLen = readU16(u8, localOff + 26);
      var lExtraLen = readU16(u8, localOff + 28);
      var dataStart = localOff + 30 + lNameLen + lExtraLen;
      var compData = u8.subarray(dataStart, dataStart + compSize);

      entries.push({
        name: name,
        nameBytes: nameBytes,
        versionMade: versionMade,
        versionNeed: versionNeed,
        flags: flags & ~0x0008, // clear data-descriptor bit since we write exact sizes in local header
        method: method,
        modTime: modTime,
        modDate: modDate,
        crc: crc,
        compSize: compSize,
        uncompSize: uncompSize,
        intAttr: intAttr,
        extAttr: extAttr,
        compData: compData
      });
    }
    return entries;
  }

  function writeZip(entries) {
    var localParts = [];
    var cdParts = [];
    var offset = 0;

    for (var i = 0; i < entries.length; i++) {
      var e = entries[i];
      var nameBytes = e.nameBytes || utf8Encode(e.name);
      var lh = new Uint8Array(30 + nameBytes.length);
      var ldv = new DataView(lh.buffer);
      writeU32(ldv, 0, 0x04034b50);
      writeU16(ldv, 4, e.versionNeed || 20);
      writeU16(ldv, 6, e.flags || 0);
      writeU16(ldv, 8, e.method);
      writeU16(ldv, 10, e.modTime || 0);
      writeU16(ldv, 12, e.modDate || 0);
      writeU32(ldv, 14, e.crc);
      writeU32(ldv, 18, e.compSize);
      writeU32(ldv, 22, e.uncompSize);
      writeU16(ldv, 26, nameBytes.length);
      writeU16(ldv, 28, 0);
      lh.set(nameBytes, 30);

      localParts.push(lh, e.compData);

      var cd = new Uint8Array(46 + nameBytes.length);
      var cdv = new DataView(cd.buffer);
      writeU32(cdv, 0, 0x02014b50);
      writeU16(cdv, 4, e.versionMade || 20);
      writeU16(cdv, 6, e.versionNeed || 20);
      writeU16(cdv, 8, e.flags || 0);
      writeU16(cdv, 10, e.method);
      writeU16(cdv, 12, e.modTime || 0);
      writeU16(cdv, 14, e.modDate || 0);
      writeU32(cdv, 16, e.crc);
      writeU32(cdv, 20, e.compSize);
      writeU32(cdv, 24, e.uncompSize);
      writeU16(cdv, 28, nameBytes.length);
      writeU16(cdv, 30, 0);
      writeU16(cdv, 32, 0);
      writeU16(cdv, 34, 0);
      writeU16(cdv, 36, e.intAttr || 0);
      writeU32(cdv, 38, e.extAttr || 0);
      writeU32(cdv, 42, offset);
      cd.set(nameBytes, 46);
      cdParts.push(cd);

      offset += lh.length + e.compData.length;
    }

    var cdBytes = concatU8(cdParts);
    var eocd = new Uint8Array(22);
    var edv = new DataView(eocd.buffer);
    writeU32(edv, 0, 0x06054b50);
    writeU16(edv, 4, 0);
    writeU16(edv, 6, 0);
    writeU16(edv, 8, entries.length);
    writeU16(edv, 10, entries.length);
    writeU32(edv, 12, cdBytes.length);
    writeU32(edv, 16, offset);
    writeU16(edv, 20, 0);

    return concatU8(localParts.concat([cdBytes, eocd]));
  }

  // ---- OOXML word/document.xml patcher (matches generate_lens_resumes.py 1:1) ----
  function directChildren(el, localName) {
    var out = [];
    for (var n = el.firstChild; n; n = n.nextSibling) {
      if (n.nodeType === 1 && n.localName === localName && n.namespaceURI === W_NS) out.push(n);
    }
    return out;
  }

  function findFirstChild(el, localName) {
    for (var n = el.firstChild; n; n = n.nextSibling) {
      if (n.nodeType === 1 && n.localName === localName && n.namespaceURI === W_NS) return n;
    }
    return null;
  }

  function cloneParaWithRuns(xmlDoc, templateP, runsSpec) {
    var newEl = templateP.cloneNode(true);
    var templateRPr = null;
    var toRemove = [];
    for (var n = newEl.firstChild; n; n = n.nextSibling) {
      if (n.nodeType === 1 && n.localName === 'r' && n.namespaceURI === W_NS) {
        if (!templateRPr) {
          var rp = findFirstChild(n, 'rPr');
          if (rp) templateRPr = rp.cloneNode(true);
        }
        toRemove.push(n);
      }
    }
    for (var i = 0; i < toRemove.length; i++) newEl.removeChild(toRemove[i]);

    for (var s = 0; s < runsSpec.length; s++) {
      var text = runsSpec[s][0];
      var bold = runsSpec[s][1];
      var sizePt = runsSpec[s].length > 2 ? runsSpec[s][2] : null;
      var r = xmlDoc.createElementNS(W_NS, 'w:r');
      var rPr = templateRPr ? templateRPr.cloneNode(true) : xmlDoc.createElementNS(W_NS, 'w:rPr');
      ['b', 'bCs'].forEach(function (tag) {
        var ex = findFirstChild(rPr, tag);
        if (ex) rPr.removeChild(ex);
      });
      if (bold) rPr.appendChild(xmlDoc.createElementNS(W_NS, 'w:b'));
      if (sizePt !== null && sizePt !== undefined) {
        ['sz', 'szCs'].forEach(function (tag) {
          var ex = findFirstChild(rPr, tag);
          if (ex) rPr.removeChild(ex);
          var szEl = xmlDoc.createElementNS(W_NS, 'w:' + tag);
          szEl.setAttributeNS(W_NS, 'w:val', String(Math.round(sizePt * 2)));
          rPr.appendChild(szEl);
        });
      }
      r.appendChild(rPr);

      var parts = String(text).split('\n');
      for (var pi = 0; pi < parts.length; pi++) {
        if (pi > 0) r.appendChild(xmlDoc.createElementNS(W_NS, 'w:br'));
        if (parts[pi]) {
          var t = xmlDoc.createElementNS(W_NS, 'w:t');
          t.setAttributeNS(XML_NS, 'xml:space', 'preserve');
          t.textContent = parts[pi];
          r.appendChild(t);
        }
      }
      newEl.appendChild(r);
    }
    return newEl;
  }

  function setTcTextAndStyle(xmlDoc, tcEl, newText, bold, shadeFill, bottomBorder) {
    var tcPr = findFirstChild(tcEl, 'tcPr');
    if (tcPr) {
      if (shadeFill) {
        var oldShd = findFirstChild(tcPr, 'shd');
        if (oldShd) tcPr.removeChild(oldShd);
        var shd = xmlDoc.createElementNS(W_NS, 'w:shd');
        shd.setAttributeNS(W_NS, 'w:val', 'clear');
        shd.setAttributeNS(W_NS, 'w:color', 'auto');
        shd.setAttributeNS(W_NS, 'w:fill', shadeFill);
        tcPr.appendChild(shd);
      }
      if (bottomBorder) {
        var tcBorders = findFirstChild(tcPr, 'tcBorders');
        if (!tcBorders) {
          tcBorders = xmlDoc.createElementNS(W_NS, 'w:tcBorders');
          tcPr.appendChild(tcBorders);
        }
        var oldB = findFirstChild(tcBorders, 'bottom');
        if (oldB) tcBorders.removeChild(oldB);
        var b = xmlDoc.createElementNS(W_NS, 'w:bottom');
        b.setAttributeNS(W_NS, 'w:val', 'single');
        b.setAttributeNS(W_NS, 'w:sz', bottomBorder[0]);
        b.setAttributeNS(W_NS, 'w:color', bottomBorder[1]);
        tcBorders.appendChild(b);
      }
    }
    var ps = directChildren(tcEl, 'p');
    if (!ps.length) return;
    var p0 = ps[0];
    for (var i = 1; i < ps.length; i++) tcEl.removeChild(ps[i]);
    var replaced = cloneParaWithRuns(xmlDoc, p0, [[newText, bold]]);
    tcEl.replaceChild(replaced, p0);
  }

  function buildAlignmentTableXml(xmlDoc, skillsTbl, rows) {
    var tbl = skillsTbl.cloneNode(true);
    var trs = directChildren(tbl, 'tr');
    var rowTpl = trs[0].cloneNode(true);
    for (var i = 0; i < trs.length; i++) tbl.removeChild(trs[i]);

    var hdrTr = rowTpl.cloneNode(true);
    var hdrTcs = directChildren(hdrTr, 'tc');
    setTcTextAndStyle(xmlDoc, hdrTcs[0], 'What the role asks for', true, 'F2F4F7', ['6', '999999']);
    setTcTextAndStyle(xmlDoc, hdrTcs[1], 'Proof', true, 'F2F4F7', ['6', '999999']);
    tbl.appendChild(hdrTr);

    for (var r = 0; r < rows.length; r++) {
      var tr = rowTpl.cloneNode(true);
      var tcs = directChildren(tr, 'tc');
      var req = rows[r][0];
      var proof = rows[r][1];
      var href = rows[r][2] || '';
      var linkTxt = (href && href.indexOf('http') === 0) ? (' (' + href.replace(/^https?:\/\//, '') + ')') : '';
      setTcTextAndStyle(xmlDoc, tcs[0], req, true, null, null);
      setTcTextAndStyle(xmlDoc, tcs[1], proof + linkTxt, false, null, null);
      tbl.appendChild(tr);
    }
    return tbl;
  }

  function patchDocumentXml(xmlText, spec, live) {
    var parser = new DOMParser();
    var xmlDoc = parser.parseFromString(xmlText, 'application/xml');
    var parseErr = xmlDoc.getElementsByTagName('parsererror');
    if (parseErr && parseErr.length) throw new Error('Failed to parse DOCX word/document.xml');

    var body = xmlDoc.getElementsByTagNameNS(W_NS, 'body')[0];
    var bodyTables = directChildren(body, 'tbl');
    var bodyParas = directChildren(body, 'p');

    // 1. Update header role line in Table 0, Row 0, Cell 0
    if (spec.headerRole && bodyTables.length > 0) {
      var tr0 = directChildren(bodyTables[0], 'tr')[0];
      var tc0 = tr0 && directChildren(tr0, 'tc')[0];
      if (tc0) {
        var hdrParas = directChildren(tc0, 'p');
        var ROLE_KEYS = ['AI Principal', 'Creative Technologist', 'Verification'];
        for (var hp = 0; hp < hdrParas.length; hp++) {
          var pText = hdrParas[hp].textContent || '';
          var matched = ROLE_KEYS.some(function (k) { return pText.indexOf(k) !== -1; });
          if (matched) {
            var runs = directChildren(hdrParas[hp], 'r');
            var replacedRun = false;
            for (var ri = 0; ri < runs.length; ri++) {
              var rt = runs[ri].textContent || '';
              if (ROLE_KEYS.some(function (k) { return rt.indexOf(k) !== -1; })) {
                var ts = directChildren(runs[ri], 't');
                if (ts.length) {
                  ts[0].textContent = spec.headerRole;
                  for (var ti = 1; ti < ts.length; ti++) runs[ri].removeChild(ts[ti]);
                  replacedRun = true;
                  break;
                }
              }
            }
            if (!replacedRun) {
              var newP = cloneParaWithRuns(xmlDoc, hdrParas[hp], [[spec.headerRole, true]]);
              tc0.replaceChild(newP, hdrParas[hp]);
            }
            break;
          }
        }
      }
    }

    // 2. Match generate_lens_resumes.py 1:1:
    //    (a) append role summary lead line to PROFESSIONAL SUMMARY
    //    (b) reorder PROOF OF WORK / SELECTED WORLDS bullets so featured items lead #1-#3 (no duplicates)
    //    (c) insert ROLE ALIGNMENT & FEATURED PROOF + 2-column table right before PROOF OF WORK
    if (spec.hasRoles && bodyParas.length >= 4 && bodyTables.length >= 2) {
      var pHeading = bodyParas[0];
      var pSummary = bodyParas[1];
      var pPowHeading = bodyParas[2];
      var pBullet = bodyParas[3];
      var skillsTbl = bodyTables[1];

      // (a) Append role/combo lead line to PROFESSIONAL SUMMARY
      if (spec.summaryAppend) {
        var curSum = (pSummary.textContent || '').trim();
        if (curSum.indexOf(spec.summaryAppend) === -1) {
          var newSum = cloneParaWithRuns(xmlDoc, pSummary, [[curSum + ' ' + spec.summaryAppend, false]]);
          body.replaceChild(newSum, pSummary);
        }
      }

      // (b) Collect contiguous "•" bullets after pPowHeading and reorder featured first
      var bullets = [];
      for (var bi = 3; bi < bodyParas.length; bi++) {
        var bt = (bodyParas[bi].textContent || '').trim();
        if (bt.indexOf('•') === 0) bullets.push(bodyParas[bi]);
        else break;
      }
      if (bullets.length && spec.featured && spec.featured.length) {
        var powHeads = spec.powHeads || {};
        var lead = [];
        var usedIdx = {};
        var bulletTpl = pBullet.cloneNode(true);
        for (var fi = 0; fi < spec.featured.length; fi++) {
          var fc = spec.featured[fi];
          var headPrefix = powHeads[fc.id];
          var foundIdx = -1;
          if (headPrefix) {
            for (var k = 0; k < bullets.length; k++) {
              if (usedIdx[k]) continue;
              var stripped = (bullets[k].textContent || '').trim().replace(/^•\s*/, '');
              if (stripped.indexOf(headPrefix) === 0) { foundIdx = k; break; }
            }
          }
          if (foundIdx !== -1) {
            usedIdx[foundIdx] = true;
            lead.push(bullets[foundIdx]);
          } else {
            var ltxt = fc.cleanHref ? (' (' + fc.cleanHref + ')') : '';
            lead.push(cloneParaWithRuns(xmlDoc, bulletTpl, [
              ['• ', false],
              [fc.title + '.', true],
              [' ' + fc.desc + ltxt, false]
            ]));
          }
        }
        var rest = [];
        for (var r2 = 0; r2 < bullets.length; r2++) {
          if (!usedIdx[r2]) rest.push(bullets[r2]);
        }
        var afterAnchor = bullets[bullets.length - 1].nextSibling;
        for (var rm = 0; rm < bullets.length; rm++) body.removeChild(bullets[rm]);
        var ordered = lead.concat(rest);
        for (var oi = 0; oi < ordered.length; oi++) body.insertBefore(ordered[oi], afterAnchor);
      }

      // (c) Insert ROLE ALIGNMENT & FEATURED PROOF + 2-column table right before pPowHeading
      var elems = [cloneParaWithRuns(xmlDoc, pHeading, [['ROLE ALIGNMENT & FEATURED PROOF', true]])];
      if (spec.rows && spec.rows.length) {
        elems.push(buildAlignmentTableXml(xmlDoc, skillsTbl, spec.rows));
      }
      for (var ei = 0; ei < elems.length; ei++) {
        body.insertBefore(elems[ei], pPowHeading);
      }

      // (d) Replace SELECTED PROJECTS block with curated role/combo groups (matches generate_lens_resumes.py 1:1)
      if (spec.projectSpec && spec.projectsCatalog) {
        var curParas = directChildren(body, 'p');
        var pStart = -1, pEnd = -1;
        for (var pi = 0; pi < curParas.length; pi++) {
          var pt = (curParas[pi].textContent || '').trim();
          if (pStart === -1 && (pt.indexOf('SELECTED PROJECTS') === 0 || pt.indexOf('PROJECTS —') === 0) && pt === pt.toUpperCase()) {
            pStart = pi;
          } else if (pStart !== -1 && (pt.indexOf('SHIPPED TOOLING') === 0 || pt.indexOf('EDUCATION & CERTIFICATIONS') === 0) && pt === pt.toUpperCase()) {
            pEnd = pi;
            break;
          }
        }
        if (pStart !== -1 && pEnd > pStart) {
          var sec = curParas.slice(pStart, pEnd);
          var mainHdrTpl = sec[0].cloneNode(true);
          var introTpl = (sec[1] || sec[0]).cloneNode(true);
          var subHdrTpl = mainHdrTpl;
          var projTpl = introTpl;
          for (var si = 2; si < sec.length; si++) {
            var stxt = (sec[si].textContent || '').trim();
            if (subHdrTpl === mainHdrTpl && stxt === stxt.toUpperCase() && stxt.length < 80) subHdrTpl = sec[si].cloneNode(true);
            else if (projTpl === introTpl && stxt.indexOf(' — ') !== -1) projTpl = sec[si].cloneNode(true);
          }
          var pAnchor = curParas[pEnd];
          for (var ri2 = 0; ri2 < sec.length; ri2++) body.removeChild(sec[ri2]);

          var pNew = [
            cloneParaWithRuns(xmlDoc, mainHdrTpl, [[spec.projectSpec.heading, true, 8.0]]),
            cloneParaWithRuns(xmlDoc, introTpl, [[spec.projectSpec.intro, false, 7.0]])
          ];
          (spec.projectSpec.groups || []).forEach(function (g) {
            pNew.push(cloneParaWithRuns(xmlDoc, subHdrTpl, [[g[0], true, 7.5]]));
            (g[1] || []).forEach(function (pid) {
              var pr = spec.projectsCatalog[pid];
              if (!pr) return;
              pNew.push(cloneParaWithRuns(xmlDoc, projTpl, [
                [pr.title, true, 7.5],
                [' — ' + pr.desc + '\n', false, 7.5],
                [pr.meta, false, 6.5]
              ]));
            });
          });
          if (spec.projectSpec.footer) {
            pNew.push(cloneParaWithRuns(xmlDoc, introTpl, [[spec.projectSpec.footer, false, 7.0]]));
          }
          for (var ni = 0; ni < pNew.length; ni++) body.insertBefore(pNew[ni], pAnchor);
        }
      }
    }

    if (live) patchTelemetry(xmlDoc, live);

    var outXml = new XMLSerializer().serializeToString(xmlDoc);
    if (outXml.indexOf('<?xml') !== 0) {
      outXml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' + outXml;
    }
    return outXml;
  }

  // Write live download numbers into the telemetry lines of a resume .docx. Lines keep the
  // column widths generate_lens_resumes.py gave them.
  // Closing section line -> [label, rest] with today's day count and, for the public side, the live repo count.
  function liveRepoLine(line) {
    var rules = global.RESUME_REPO_RULES, isAll = line.indexOf('Public + private') === 0;
    var set = isAll ? rules.all_scopes : rules.scopes;
    var scope = Object.keys(set).find(function (k) { return line.indexOf(' ' + set[k].lines.toLocaleString('en-US') + ' lines of code') !== -1; });
    if (!scope) throw new Error('Closing section does not match the saved repo totals: ' + line);
    if (!isAll && global.ResumeRepos) line = line.replace(/^(Public: )\d+/, '$1' + global.ResumeRepos[scope]);
    line = line.replace(/\d+ days \(counted/, global.resumeRepoDays(set[scope].since) + ' days (lines counted');
    var cut = line.indexOf(': ') + 2;
    return [line.slice(0, cut), line.slice(cut)];
  }

  function patchTelemetry(xmlDoc, live) {
    var int = function (n) { return Math.round(n).toLocaleString('en-US'); };
    var dec = function (n) { return n.toLocaleString('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 }); };
    var sum = function (list, key) { return list.reduce(function (t, p) { return t + p[key]; }, 0); };
    var byName = {};
    live.pypi.concat(live.npm).forEach(function (p) { byName[p.package] = p; });
    var paras = Array.prototype.slice.call(xmlDoc.getElementsByTagNameNS(W_NS, 'p'));
    var lines = paras.map(function (p) { return p.textContent; });

    // The document's own metrics table says which packages are in scope
    var isMetric = function (cells) { return cells.length === 11 && byName[cells[1].trim()]; };
    var scope = lines.map(function (t) { return t.split('│'); }).filter(isMetric).map(function (c) { return byName[c[1].trim()]; });
    if (!scope.length) throw new Error('DOCX has no package metrics table');
    var pypi = scope.filter(function (p) { return live.pypi.indexOf(p) !== -1; });
    var npm = scope.filter(function (p) { return live.npm.indexOf(p) !== -1; });
    var L = 'downloads_lifetime';
    var pTot = sum(pypi, L), pDirect = sum(pypi, 'downloads_direct'), nTot = sum(npm, L);

    function setCells(p, cells, values) { // values: {column index: text}
      var out = cells.map(function (c, i) {
        if (values[i] === undefined) return c;
        var right = i > 5 || cells.length === 8; // number columns are right-aligned
        var pad = i === cells.length - 1 ? 0 : 1;
        var w = c.length - 1 - pad;
        return ' ' + (right ? values[i].padStart(w) : values[i].padEnd(w)) + (pad ? ' ' : '');
      });
      setRuns(p, [out.join('│')]);
    }
    function setRuns(p, texts) {
      var ts = p.getElementsByTagNameNS(W_NS, 't');
      if (ts.length !== texts.length) throw new Error('Unexpected runs in telemetry line: ' + p.textContent.slice(0, 60));
      for (var i = 0; i < texts.length; i++) {
        ts[i].textContent = texts[i];
        ts[i].setAttributeNS('http://www.w3.org/XML/1998/namespace', 'xml:space', 'preserve');
      }
    }
    var categories = {
      'PyPI (with mirrors)': [pypi, pTot, true], 'PyPI (direct, no mirr)': [pypi, pDirect, false],
      'NPM (npx)': [npm, nTot, true], 'ALL (with mirrors)': [scope, pTot + nTot, true],
      'ALL (direct, no mirr)': [scope, pDirect + nTot, false], 'ALL ECOSYSTEM': [scope, nTot, true]
    };

    paras.forEach(function (p, i) {
      var t = lines[i], cells = t.split('│');
      if (isMetric(cells)) {
        var m = byName[cells[1].trim()];
        setCells(p, cells, {
          2: m.first_version, 3: m.first_date, 4: m.current_version, 5: m.current_date, 6: m.days_live + 'd',
          7: int(m.downloads_last_day), 8: int(m.downloads_current_day), 9: int(m.downloads_per_month), 10: int(m[L])
        });
      } else if (cells.length === 8 && categories[cells[0].trim()]) {
        var c = categories[cells[0].trim()], list = c[0], n = list.length;
        var values = { 1: n + ' pkgs', 2: dec(sum(list, 'days_live') / n) + 'd', 6: dec(c[1] / n) + ' / pkg', 7: int(c[1]) };
        if (c[2]) {
          values[3] = dec(sum(list, 'downloads_last_day') / n) + ' / day';
          values[4] = dec(sum(list, 'downloads_current_day') / n) + ' / day';
          values[5] = dec(sum(list, 'downloads_per_month') / n) + ' / mo';
        }
        setCells(p, cells, values);
      } else if (/^• [\d,]+ lifetime downloads/.test(t)) {
        var across = ' across ' + (/ across (the \S+ account's )?/.exec(t)[1] || '') + scope.length + ' published packages and ' + sum(scope, 'total_releases') + ' releases on ';
        setRuns(p, pypi.length ? [
          '• ', int(pTot + nTot) + ' lifetime downloads with mirrors (' + int(pDirect + nTot) + ' direct excluding PyPI mirrors)',
          across + 'PyPI and npm (live registry pull, ' + live.pulled + ') — PyPI: ' + int(pTot) + ' with mirrors / ' + int(pDirect) + ' direct · npm: ' + int(nTot) + '.'
        ] : ['• ', int(nTot) + ' lifetime downloads', across + 'npm (live registry pull, ' + live.pulled + ').']);
      } else if (/^Public( \+ private)?: \d+ repositories/.test(t)) {
        setRuns(p, liveRepoLine(t));
      } else if (t.indexOf('lifetime PyPI with mirrors (') !== -1) {
        setRuns(p, [t.replace(/mirrors \([\d,]+ across/, 'mirrors (' + int(pTot) + ' across')]);
      } else if (t.indexOf('the PyPI packages total ') !== -1) {
        setRuns(p, [t.replace(/total [\d,]+:/, 'total ' + int(pDirect) + ':')]);
      }
    });
  }

  async function buildDocxBytes(baseDocxU8, spec, live) {
    var entries = readZip(baseDocxU8);
    var docEntry = null;
    for (var i = 0; i < entries.length; i++) {
      if (entries[i].name === 'word/document.xml') { docEntry = entries[i]; break; }
    }
    if (!docEntry) throw new Error('Base DOCX missing word/document.xml');

    var xmlU8 = docEntry.method === 0 ? docEntry.compData : await inflateRaw(docEntry.compData);
    var patchedXml = patchDocumentXml(utf8Decode(xmlU8), spec, live);
    var newRaw = utf8Encode(patchedXml);
    var deflated = await deflateRaw(newRaw);

    docEntry.crc = crc32(newRaw);
    docEntry.uncompSize = newRaw.length;
    if (deflated) {
      docEntry.method = 8;
      docEntry.compData = deflated;
      docEntry.compSize = deflated.length;
    } else {
      docEntry.method = 0;
      docEntry.compData = newRaw;
      docEntry.compSize = newRaw.length;
    }
    return writeZip(entries);
  }

  // ---- Zero-dependency Vector PDF 1.4 Generator ----
  var WINANSI_MAP = {
    0x2013: 0x96, // –
    0x2014: 0x97, // —
    0x2018: 0x91, // ‘
    0x2019: 0x92, // ’
    0x201c: 0x93, // “
    0x201d: 0x94, // ”
    0x2022: 0x95, // •
    0x2026: 0x85, // …
    0x2122: 0x99  // ™
  };

  function normalizeTextForPdf(s) {
    return String(s || '')
      .replace(/\u00a0/g, ' ')
      .replace(/\u2192/g, '->')
      .replace(/\u2190/g, '<-')
      .replace(/\s+/g, ' ');
  }

  function pdfStr(s) {
    var txt = normalizeTextForPdf(s);
    var out = '(';
    for (var i = 0; i < txt.length; i++) {
      var cp = txt.charCodeAt(i);
      var b;
      if (cp < 128) b = cp;
      else if (cp <= 255) b = cp;
      else if (WINANSI_MAP[cp]) b = WINANSI_MAP[cp];
      else b = 0x3f; // '?'
      if (b === 0x28 || b === 0x29 || b === 0x5c) {
        out += '\\' + String.fromCharCode(b);
      } else if (b < 32 || b >= 127) {
        var oct = b.toString(8);
        while (oct.length < 3) oct = '0' + oct;
        out += '\\' + oct;
      } else {
        out += String.fromCharCode(b);
      }
    }
    return out + ')';
  }

  function charWidth(size) { return size * 0.6; }

  // Wrap rich runs: [{ text, font }] into lines of [{ text, font }] fitting maxWidth
  function wrapRuns(runs, size, maxWidth) {
    var cw = charWidth(size);
    var maxChars = Math.max(8, Math.floor(maxWidth / cw));
    var tokens = [];
    for (var r = 0; r < runs.length; r++) {
      var font = runs[r].font || 'F1';
      var norm = normalizeTextForPdf(runs[r].text);
      // Split preserving spaces as separate attachable tokens
      var parts = norm.match(/\S+|\s+/g) || [];
      for (var pi = 0; pi < parts.length; pi++) {
        var tok = parts[pi];
        if (tok.length > maxChars && !/^\s+$/.test(tok)) {
          // Break very long URLs/identifiers cleanly across lines
          for (var cut = 0; cut < tok.length; cut += maxChars) {
            tokens.push({ text: tok.slice(cut, cut + maxChars), font: font, space: false });
          }
        } else {
          tokens.push({ text: tok, font: font, space: /^\s+$/.test(tok) });
        }
      }
    }
    var lines = [];
    var cur = [];
    var curLen = 0;

    function pushCur() {
      // Trim trailing whitespace run
      while (cur.length && /^\s+$/.test(cur[cur.length - 1].text)) cur.pop();
      if (cur.length) lines.push(cur);
      cur = [];
      curLen = 0;
    }

    for (var ti = 0; ti < tokens.length; ti++) {
      var t = tokens[ti];
      if (t.space && curLen === 0) continue; // skip leading space on wrapped line
      if (curLen + t.text.length > maxChars && curLen > 0) {
        pushCur();
        if (t.space) continue;
      }
      if (cur.length && cur[cur.length - 1].font === t.font) {
        cur[cur.length - 1].text += t.text;
      } else {
        cur.push({ text: t.text, font: t.font });
      }
      curLen += t.text.length;
    }
    pushCur();
    return lines.length ? lines : [[{ text: '', font: 'F1' }]];
  }

  function wrapPlain(text, size, maxWidth, font) {
    return wrapRuns([{ text: text, font: font || 'F1' }], size, maxWidth);
  }

  function cleanCloneText(el) {
    var clone = el.cloneNode(true);
    clone.querySelectorAll('.role-lead-badge, .role-match-badge').forEach(function (b) {
      if (b.parentNode) b.parentNode.removeChild(b);
    });
    return (clone.textContent || '').trim();
  }

  function extractSheetData(sheetEl) {
    var blocks = [];
    var content = sheetEl.querySelector('.resume-sheet-content');
    if (!content) return blocks;

    function visitChildren(container) {
      for (var child = container.firstElementChild; child; child = child.nextElementSibling) {
        var cls = child.className || '';
        if (cls.indexOf('projects-section-block') !== -1 || cls.indexOf('telemetry-section-block') !== -1) {
          visitChildren(child);
          continue;
        }
        if (cls.indexOf('telemetry-live-status') !== -1) {
          continue;
        }
        if (cls.indexOf('closing-grid') !== -1) {
          child.querySelectorAll('[data-repo-line]').forEach(function (el) {
            blocks.push({ type: 'para', text: liveRepoLine(el.getAttribute('data-repo-line')).join('') });
          });
          blocks.push({ type: 'para', text: 'Your ideas, built at the speed of thought. Speed you can audit. · alexander.sorrell.it@gmail.com' });
          continue;
        }
        if (child.tagName === 'DETAILS' && cls.indexOf('resume-section') !== -1) {
          visitChildren(child); // collapsible section, open or closed
          continue;
        }
        if (child.tagName === 'SUMMARY' && cls.indexOf('resume-summary') !== -1) {
          blocks.push({ type: 'heading', text: cleanCloneText(child) });
          continue;
        }
        if (cls.indexOf('role-align-inline') !== -1) {
          blocks.push({ type: 'heading', text: 'ROLE ALIGNMENT & FEATURED PROOF' });
          var aRows = [];
          child.querySelectorAll('tbody tr').forEach(function (tr) {
            var tds = tr.querySelectorAll('td');
            if (tds.length >= 2) aRows.push([cleanCloneText(tds[0]), cleanCloneText(tds[1])]);
          });
          if (aRows.length) blocks.push({ type: 'align_table', rows: aRows });
          continue;
        }
        if (child.tagName === 'H3' && cls.indexOf('resume-heading') !== -1) {
          blocks.push({ type: 'heading', text: cleanCloneText(child) });
        } else if (child.tagName === 'P' && cls.indexOf('resume-p') !== -1) {
          blocks.push({ type: 'para', text: cleanCloneText(child) });
        } else if (cls.indexOf('resume-bullet') !== -1) {
          var bc = child.querySelector('.bullet-content');
          if (bc) {
            var st = bc.querySelector('strong');
            var full = cleanCloneText(bc);
            if (st) {
              var head = cleanCloneText(st);
              var tail = full.indexOf(head) === 0 ? full.slice(head.length).trim() : full;
              blocks.push({ type: 'bullet', head: head, tail: tail });
            } else {
              blocks.push({ type: 'bullet', head: '', tail: full });
            }
          }
        } else if (cls.indexOf('skills-table-wrap') !== -1) {
          var sRows = [];
          child.querySelectorAll('tr').forEach(function (tr) {
            var tds = tr.querySelectorAll('td');
            if (tds.length >= 2) sRows.push([cleanCloneText(tds[0]), cleanCloneText(tds[1])]);
          });
          if (sRows.length) blocks.push({ type: 'skills', rows: sRows });
        } else if (child.tagName === 'H4' && cls.indexOf('exp-role-title') !== -1) {
          var et = cleanCloneText(child);
          var sep = et.indexOf(' — ');
          if (sep !== -1) blocks.push({ type: 'exp', head: et.slice(0, sep), rest: et.slice(sep) });
          else blocks.push({ type: 'exp', head: et, rest: '' });
        } else if (cls.indexOf('project-entry') !== -1) {
          var pn = child.querySelector('.proj-name');
          var ps = child.querySelector('.proj-summary');
          var sub = [];
          child.querySelectorAll('.proj-metrics-line, .proj-code-line, .proj-run-line').forEach(function (el) {
            sub.push(cleanCloneText(el));
          });
          blocks.push({
            type: 'project',
            name: pn ? cleanCloneText(pn) : '',
            summary: ps ? cleanCloneText(ps) : '',
            details: sub
          });
        } else if (cls.indexOf('resume-table-wrapper') !== -1) {
          var headers = [];
          child.querySelectorAll('thead th').forEach(function (th) { headers.push(cleanCloneText(th)); });
          var tRows = [];
          child.querySelectorAll('tbody tr').forEach(function (tr) {
            var cells = [];
            tr.querySelectorAll('td').forEach(function (td) { cells.push(cleanCloneText(td)); });
            tRows.push({ cells: cells, highlight: tr.className.indexOf('highlight-row') !== -1 });
          });
          if (headers.length || tRows.length) blocks.push({ type: 'table', headers: headers, rows: tRows });
        } else if (child.tagName === 'PRE' && cls.indexOf('code-block') !== -1) {
          blocks.push({ type: 'code', text: cleanCloneText(child) });
        }
      }
    }
    visitChildren(content);
    return blocks;
  }

  async function extractQrGrayscale(sheetEl) {
    try {
      var img = (sheetEl && sheetEl.querySelector('.resume-qr-img')) || document.querySelector('.resume-qr-img');
      if (!img || !img.complete || !img.naturalWidth) return null;
      var size = 140;
      var canvas = document.createElement('canvas');
      canvas.width = size;
      canvas.height = size;
      var ctx = canvas.getContext('2d');
      ctx.fillStyle = '#ffffff';
      ctx.fillRect(0, 0, size, size);
      ctx.imageSmoothingEnabled = false;
      ctx.drawImage(img, 0, 0, size, size);
      var rgba = ctx.getImageData(0, 0, size, size).data;
      var gray = new Uint8Array(size * size);
      for (var i = 0, j = 0; i < rgba.length; i += 4, j++) {
        gray[j] = Math.round(0.299 * rgba[i] + 0.587 * rgba[i + 1] + 0.114 * rgba[i + 2]);
      }
      var compressed = await deflateZlib(gray);
      return { width: size, height: size, data: compressed || gray, flate: !!compressed };
    } catch (e) {
      return null;
    }
  }

  async function buildPdfBytes(blocks, spec, qrImage) {
    var zoom = spec.zoom || 1, W = 612 * zoom, H = 792 * zoom; // a bigger sheet, scaled back down, holds more
    var ML = 36, MR = 36, MT = 34, MB = 34;
    var CW = W - ML - MR; // 540 pt

    var pages = [];
    var ops = [];
    var annots = [];
    var y = H - MT;

    function newPage() {
      if (ops.length) pages.push({ ops: ops.join('\n'), annots: annots });
      ops = [];
      annots = [];
      y = H - MT;
    }

    function ensure(pts) {
      if (y - pts < MB + 12) newPage();
    }

    function fmt(n) { return (Math.round(n * 100) / 100).toString(); }

    function setRgbFill(r, g, b) { ops.push(fmt(r) + ' ' + fmt(g) + ' ' + fmt(b) + ' rg'); }
    function setRgbStroke(r, g, b) { ops.push(fmt(r) + ' ' + fmt(g) + ' ' + fmt(b) + ' RG'); }

    function drawRect(x, bottomY, w, h, fillRgb, strokeRgb, lineW) {
      ops.push('q');
      if (fillRgb) setRgbFill(fillRgb[0], fillRgb[1], fillRgb[2]);
      if (strokeRgb) {
        setRgbStroke(strokeRgb[0], strokeRgb[1], strokeRgb[2]);
        ops.push(fmt(lineW || 0.5) + ' w');
      }
      ops.push(fmt(x) + ' ' + fmt(bottomY) + ' ' + fmt(w) + ' ' + fmt(h) + ' re ' + (fillRgb && strokeRgb ? 'B' : (fillRgb ? 'f' : 'S')));
      ops.push('Q');
    }

    function drawLine(x1, y1, x2, y2, rgb, lw) {
      ops.push('q');
      setRgbStroke(rgb[0], rgb[1], rgb[2]);
      ops.push(fmt(lw || 0.5) + ' w');
      ops.push(fmt(x1) + ' ' + fmt(y1) + ' m ' + fmt(x2) + ' ' + fmt(y2) + ' l S');
      ops.push('Q');
    }

    function addUriAnnot(x1, y1, x2, y2, url) {
      if (!url) return;
      annots.push({ rect: [fmt(x1), fmt(y1), fmt(x2), fmt(y2)], uri: url });
    }

    function drawLineRuns(x, baselineY, runs, size, rgb) {
      var curX = x;
      var cw = charWidth(size);
      ops.push('q');
      if (rgb) setRgbFill(rgb[0], rgb[1], rgb[2]);
      else setRgbFill(0.08, 0.08, 0.08);
      for (var i = 0; i < runs.length; i++) {
        var r = runs[i];
        if (!r.text) continue;
        ops.push('BT /' + r.font + ' ' + fmt(size) + ' Tf ' + fmt(curX) + ' ' + fmt(baselineY) + ' Td ' + pdfStr(r.text) + ' Tj ET');
        // Detect URLs inside run for clickable annotations
        var norm = normalizeTextForPdf(r.text);
        var urlRx = /(https?:\/\/[^\s),;]+|github\.com\/[A-Za-z0-9_.\-\/]+|linkedin\.com\/in\/[A-Za-z0-9_\-]+|[A-Za-z0-9_.+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9-.]+)/g;
        var m;
        while ((m = urlRx.exec(norm)) !== null) {
          var raw = m[0];
          var href = raw.indexOf('@') !== -1 && raw.indexOf('http') !== 0 ? ('mailto:' + raw)
            : (raw.indexOf('http') === 0 ? raw : ('https://' + raw));
          var lx1 = curX + m.index * cw;
          var lx2 = lx1 + raw.length * cw;
          addUriAnnot(lx1, baselineY - 2, lx2, baselineY + size, href);
        }
        curX += norm.length * cw;
      }
      ops.push('Q');
    }

    function drawCentered(cx, baselineY, text, size, font, rgb) {
      var norm = normalizeTextForPdf(text);
      var tw = norm.length * charWidth(size);
      drawLineRuns(cx - tw / 2, baselineY, [{ text: norm, font: font || 'F1' }], size, rgb);
    }

    function drawHeading(text) {
      ensure(42);
      y -= 8;
      var size = 8.4;
      drawLineRuns(ML, y - size, [{ text: text, font: 'F2' }], size, [0.05, 0.05, 0.05]);
      y -= (size + 3);
      drawLine(ML, y, ML + CW, y, [0.15, 0.15, 0.15], 0.75);
      y -= 6;
    }

    function drawParagraph(text, size, lead, rgb) {
      size = size || 7.4;
      lead = lead || 10.2;
      var lines = wrapPlain(text, size, CW, 'F1');
      for (var i = 0; i < lines.length; i++) {
        ensure(lead + 2);
        drawLineRuns(ML, y - size, lines[i], size, rgb);
        y -= lead;
      }
      y -= 3;
    }

    function drawBullet(head, tail) {
      var size = 7.3;
      var lead = 10.0;
      var indent = 10;
      var runs = [];
      if (head) runs.push({ text: head + (tail ? ' ' : ''), font: 'F2' });
      if (tail) runs.push({ text: tail, font: 'F1' });
      var lines = wrapRuns(runs, size, CW - indent);
      ensure(Math.min(lines.length, 2) * lead + 3);
      for (var i = 0; i < lines.length; i++) {
        ensure(lead + 2);
        if (i === 0) drawLineRuns(ML + 2, y - size, [{ text: '•', font: 'F2' }], size, [0.08, 0.08, 0.08]);
        drawLineRuns(ML + indent, y - size, lines[i], size);
        y -= lead;
      }
      y -= 2.5;
    }

    function drawTwoColTable(headers, rows, col1Ratio) {
      var w1 = Math.round(CW * (col1Ratio || 0.27));
      var w2 = CW - w1;
      var padX = 5, padY = 4;
      var size = 7.0, lead = 9.4;

      function renderHeader() {
        if (!headers) return;
        var h1 = wrapPlain(headers[0], size, w1 - padX * 2, 'F2');
        var h2 = wrapPlain(headers[1], size, w2 - padX * 2, 'F2');
        var nLines = Math.max(h1.length, h2.length);
        var rowH = nLines * lead + padY * 2;
        ensure(rowH + 18);
        drawRect(ML, y - rowH, CW, rowH, [0.95, 0.96, 0.97], null, 0);
        for (var i = 0; i < h1.length; i++) drawLineRuns(ML + padX, y - padY - size - i * lead, h1[i], size, [0.06, 0.06, 0.06]);
        for (var j = 0; j < h2.length; j++) drawLineRuns(ML + w1 + padX, y - padY - size - j * lead, h2[j], size, [0.06, 0.06, 0.06]);
        drawLine(ML, y - rowH, ML + CW, y - rowH, [0.55, 0.55, 0.55], 0.7);
        y -= rowH;
      }

      renderHeader();
      for (var ri = 0; ri < rows.length; ri++) {
        var c1Lines = wrapPlain(rows[ri][0], size, w1 - padX * 2, 'F2');
        var c2Lines = wrapPlain(rows[ri][1], size, w2 - padX * 2, 'F1');
        var nLines = Math.max(c1Lines.length, c2Lines.length);
        var rowH = nLines * lead + padY * 2;
        if (y - rowH < MB + 12) {
          newPage();
          renderHeader();
        }
        for (var a = 0; a < c1Lines.length; a++) drawLineRuns(ML + padX, y - padY - size - a * lead, c1Lines[a], size, [0.06, 0.06, 0.06]);
        for (var b = 0; b < c2Lines.length; b++) drawLineRuns(ML + w1 + padX, y - padY - size - b * lead, c2Lines[b], size, [0.12, 0.12, 0.12]);
        drawLine(ML, y - rowH, ML + CW, y - rowH, [0.85, 0.85, 0.85], 0.45);
        y -= rowH;
      }
      y -= 5;
    }

    function drawDataTable(headers, rows) {
      var nCols = headers.length || (rows[0] ? rows[0].cells.length : 0);
      if (!nCols) return;
      var size = nCols >= 8 ? 5.6 : (nCols >= 6 ? 6.1 : 6.6);
      var lead = size + 2.4;
      var padX = 3, padY = spec.sectionOnly ? 1.4 : 3;

      // Measure natural char width per column
      var maxLens = [];
      for (var c = 0; c < nCols; c++) maxLens[c] = Math.max(4, (headers[c] || '').length);
      for (var r = 0; r < rows.length; r++) {
        for (var c2 = 0; c2 < nCols; c2++) {
          var v = (rows[r].cells[c2] || '').length;
          if (v > maxLens[c2]) maxLens[c2] = Math.min(v, 48);
        }
      }
      var sumLen = 0;
      for (var c3 = 0; c3 < nCols; c3++) sumLen += maxLens[c3];
      var colW = [];
      var used = 0;
      for (var c4 = 0; c4 < nCols; c4++) {
        var w = c4 === nCols - 1 ? (CW - used) : Math.max(28, Math.floor((maxLens[c4] / sumLen) * CW));
        colW.push(w);
        used += w;
      }

      function renderRow(cells, isHeader, isHighlight) {
        var wrapped = [];
        var maxL = 1;
        for (var ci = 0; ci < nCols; ci++) {
          var fnt = (isHeader || isHighlight || ci === 0) ? 'F2' : 'F1';
          var wl = wrapPlain(cells[ci] || '', size, Math.max(16, colW[ci] - padX * 2), fnt);
          wrapped.push(wl);
          if (wl.length > maxL) maxL = wl.length;
        }
        var rowH = maxL * lead + padY * 2;
        if (!isHeader && y - rowH < MB + 12) {
          newPage();
          if (headers.length) renderRow(headers, true, false);
        }
        if (isHeader) drawRect(ML, y - rowH, CW, rowH, [0.94, 0.95, 0.97], null, 0);
        else if (isHighlight) drawRect(ML, y - rowH, CW, rowH, [0.96, 0.96, 0.94], null, 0);

        var cx = ML;
        for (var ci2 = 0; ci2 < nCols; ci2++) {
          var lines = wrapped[ci2];
          for (var li = 0; li < lines.length; li++) {
            drawLineRuns(cx + padX, y - padY - size - li * lead, lines[li], size, isHeader ? [0.05, 0.05, 0.05] : [0.1, 0.1, 0.1]);
          }
          cx += colW[ci2];
        }
        drawLine(ML, y - rowH, ML + CW, y - rowH, isHeader ? [0.55, 0.55, 0.55] : [0.86, 0.86, 0.86], isHeader ? 0.7 : 0.4);
        y -= rowH;
      }

      ensure(36);
      if (headers.length) renderRow(headers, true, false);
      for (var ri = 0; ri < rows.length; ri++) renderRow(rows[ri].cells, false, rows[ri].highlight);
      y -= 5;
    }

    // ---- Page 1 Header (matches Menlo Word/LibreOffice Header Table) ----
    if (!spec.sectionOnly) {
    var topY = y;
    var leftW = 412;
    var rightX = ML + 422;
    var rightW = CW - 422; // 118 pt
    var rightCx = rightX + rightW / 2;

    // Left column: Name, dynamic role headline, contact lines
    var ly = topY;
    drawLineRuns(ML, ly - 17, [{ text: 'Alexander Sorrell', font: 'F2' }], 17.5, [0.04, 0.04, 0.04]);
    ly -= 24;

    var roleLineText = (spec.headerRole || 'AI Principal / Builder / Breaker — Verification & Evaluation') + ' · (817) 996-6123 · alexander.sorrell.it@gmail.com';
    var roleLines = wrapRuns([
      { text: spec.headerRole || 'AI Principal / Builder / Breaker — Verification & Evaluation', font: 'F2' },
      { text: ' · (817) 996-6123 · alexander.sorrell.it@gmail.com', font: 'F1' }
    ], 7.6, leftW);
    for (var rl = 0; rl < roleLines.length; rl++) {
      drawLineRuns(ML, ly - 7.6, roleLines[rl], 7.6, [0.06, 0.06, 0.06]);
      ly -= 10.6;
    }
    ly -= 1;
    drawLineRuns(ML, ly - 7.5, [{ text: 'linkedin.com/in/alexander-sorrell-it · github.com/Alexander-Sorrell-IT', font: 'F1' }], 7.5, [0.1, 0.1, 0.1]);
    ly -= 11;
    drawLineRuns(ML, ly - 7.2, [{ text: 'Colleyville, TX (Dallas–Fort Worth) — open to remote, onsite, or relocation', font: 'F3' }], 7.2, [0.22, 0.22, 0.22]);
    ly -= 12;

    // Right column: Starreckon QR code & verified audit caption
    var ry = topY;
    drawCentered(rightCx, ry - 5.2, 'github.com/Alexander-Sorrell-IT/', 5.1, 'F1', [0.22, 0.22, 0.22]);
    ry -= 6.8;
    drawCentered(rightCx, ry - 5.2, 'starreckon', 5.1, 'F1', [0.22, 0.22, 0.22]);
    ry -= 6.8;
    drawCentered(rightCx, ry - 5.2, 'npx starreckon', 5.1, 'F1', [0.22, 0.22, 0.22]);
    ry -= 8.5;

    var qrSize = 72;
    var qrX = rightCx - qrSize / 2;
    var qrBottom = ry - qrSize;
    if (qrImage) {
      ops.push('q ' + fmt(qrSize) + ' 0 0 ' + fmt(qrSize) + ' ' + fmt(qrX) + ' ' + fmt(qrBottom) + ' cm /Im1 Do Q');
    } else {
      drawRect(qrX, qrBottom, qrSize, qrSize, [0.97, 0.97, 0.97], [0.7, 0.7, 0.7], 0.6);
      drawCentered(rightCx, qrBottom + qrSize / 2, 'STARRECKON QR', 5.5, 'F2', [0.2, 0.2, 0.2]);
    }
    addUriAnnot(qrX, qrBottom, qrX + qrSize, qrBottom + qrSize, STARRECKON_CARD_URL);
    ry = qrBottom - 3;

    drawCentered(rightCx, ry - 5.2, 'VERIFIED AUDIT · 30.1', 5.1, 'F2', [0.12, 0.12, 0.12]);
    ry -= 6.6;
    drawCentered(rightCx, ry - 5.2, 'MASTERWORK', 5.1, 'F2', [0.12, 0.12, 0.12]);
    ry -= 6.8;
    drawCentered(rightCx, ry - 4.7, 'QR Code: Verified AI-Coding Audit Card', 4.5, 'F1', [0.22, 0.22, 0.22]);
    ry -= 5.9;
    drawCentered(rightCx, ry - 4.9, '109.4 billion tokens', 4.8, 'F2', [0.12, 0.12, 0.12]);
    ry -= 6.0;
    drawCentered(rightCx, ry - 4.7, '14,264 sessions · 1,290 hrs', 4.5, 'F1', [0.22, 0.22, 0.22]);
    ry -= 5.5;

    y = Math.min(ly, ry) - 4;
    }

    // ---- Use already-tailored live blocks if .role-align-inline is present; else splice cleanly ----
    var alreadyAligned = blocks.some(function (b) { return b.type === 'align_table'; });
    var finalBlocks = [];
    var injected = false;
    var headingCount = 0;
    for (var bi = 0; bi < blocks.length; bi++) {
      var blk = blocks[bi];
      if (blk.type === 'heading') {
        headingCount++;
        if (headingCount === 2 && spec.hasRoles && !injected && !alreadyAligned) {
          injected = true;
          finalBlocks.push({ type: 'heading', text: 'ROLE ALIGNMENT & FEATURED PROOF' });
          if (spec.rows && spec.rows.length) {
            finalBlocks.push({
              type: 'align_table',
              rows: spec.rows.map(function (r) {
                var lt = (r[2] && r[2].indexOf('http') === 0) ? (' (' + r[2].replace(/^https?:\/\//, '') + ')') : '';
                return [r[0], r[1] + lt];
              })
            });
          }
        }
      }
      finalBlocks.push(blk);
    }

    // ---- Render all blocks ----
    for (var k = 0; k < finalBlocks.length; k++) {
      var b = finalBlocks[k];
      if (b.type === 'heading') {
        drawHeading(b.text);
      } else if (b.type === 'para') {
        drawParagraph(b.text);
      } else if (b.type === 'bullet') {
        drawBullet(b.head, b.tail);
      } else if (b.type === 'align_table') {
        drawTwoColTable(['What the role asks for', 'Proof'], b.rows, 0.30);
      } else if (b.type === 'skills') {
        drawTwoColTable(null, b.rows, 0.27);
      } else if (b.type === 'exp') {
        ensure(32);
        y -= 3;
        var expLines = wrapRuns([
          { text: b.head, font: 'F2' },
          { text: b.rest || '', font: 'F1' }
        ], 7.5, CW);
        for (var ei = 0; ei < expLines.length; ei++) {
          ensure(11);
          drawLineRuns(ML, y - 7.5, expLines[ei], 7.5, [0.05, 0.05, 0.05]);
          y -= 10.2;
        }
        y -= 1.5;
      } else if (b.type === 'project') {
        ensure(26);
        var pRuns = [{ text: b.name, font: 'F2' }];
        if (b.summary) pRuns.push({ text: ' — ' + b.summary, font: 'F1' });
        var pLines = wrapRuns(pRuns, 7.2, CW);
        for (var pl = 0; pl < pLines.length; pl++) {
          ensure(10);
          drawLineRuns(ML, y - 7.2, pLines[pl], 7.2, [0.08, 0.08, 0.08]);
          y -= 9.6;
        }
        for (var di = 0; di < (b.details || []).length; di++) {
          var dLines = wrapPlain(b.details[di], 6.4, CW - 4, 'F1');
          for (var dl = 0; dl < dLines.length; dl++) {
            ensure(9);
            drawLineRuns(ML + 4, y - 6.4, dLines[dl], 6.4, [0.28, 0.28, 0.28]);
            y -= 8.6;
          }
        }
        y -= 4;
      } else if (b.type === 'table') {
        drawDataTable(b.headers, b.rows);
      } else if (b.type === 'code') {
        var cLines = [].concat.apply([], b.text.split('\n').map(function (line) { return wrapPlain(line, 6.8, CW - 12, 'F1'); }));
        var boxH = cLines.length * 9.2 + 8;
        ensure(boxH + 4);
        drawRect(ML, y - boxH, CW, boxH, [0.96, 0.97, 0.98], [0.82, 0.84, 0.86], 0.5);
        for (var ci = 0; ci < cLines.length; ci++) {
          drawLineRuns(ML + 6, y - 4 - 6.8 - ci * 9.2, cLines[ci], 6.8, [0.1, 0.1, 0.1]);
        }
        y -= (boxH + 4);
      }
    }

    if (ops.length) pages.push({ ops: ops.join('\n'), annots: annots });

    // Add crisp subtle page numbers on multi-page PDFs
    if (pages.length > 1 && !spec.sectionOnly) {
      for (var pi = 0; pi < pages.length; pi++) {
        var foot = 'Alexander Sorrell · Page ' + (pi + 1) + ' of ' + pages.length;
        var fw = foot.length * charWidth(6.2);
        pages[pi].ops += '\nq 0.42 0.42 0.42 rg BT /F1 6.2 Tf ' + fmt(W - MR - fw) + ' 18 Td ' + pdfStr(foot) + ' Tj ET Q\n';
      }
    }

    // ---- Assemble valid PDF 1.4 binary with exact byte offsets ----
    var objects = []; // 1-indexed via objects[id - 1]
    function addObj(parts) {
      objects.push(parts);
      return objects.length;
    }

    var catalogId = addObj([]); // 1
    var pagesId = addObj([]);   // 2
    var f1Id = addObj([utf8Encode('<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>')]);
    var f2Id = addObj([utf8Encode('<< /Type /Font /Subtype /Type1 /BaseFont /Courier-Bold /Encoding /WinAnsiEncoding >>')]);
    var f3Id = addObj([utf8Encode('<< /Type /Font /Subtype /Type1 /BaseFont /Courier-Oblique /Encoding /WinAnsiEncoding >>')]);

    var qrObjId = null;
    if (qrImage) {
      var imgDict = '<< /Type /XObject /Subtype /Image /Width ' + qrImage.width +
        ' /Height ' + qrImage.height +
        ' /ColorSpace /DeviceGray /BitsPerComponent 8' +
        (qrImage.flate ? ' /Filter /FlateDecode' : '') +
        ' /Length ' + qrImage.data.length + ' >>\nstream\n';
      qrObjId = addObj([utf8Encode(imgDict), qrImage.data, utf8Encode('\nendstream')]);
    }

    var xobjEntry = qrObjId ? (' /XObject << /Im1 ' + qrObjId + ' 0 R >>') : '';
    var resDict = '<< /Font << /F1 ' + f1Id + ' 0 R /F2 ' + f2Id + ' 0 R /F3 ' + f3Id + ' 0 R >>' + xobjEntry + ' >>';

    var pageIds = [];
    for (var p = 0; p < pages.length; p++) {
      var rawStream = utf8Encode(pages[p].ops);
      var compStream = await deflateZlib(rawStream);
      var sBytes = compStream || rawStream;
      var sHdr = '<< ' + (compStream ? '/Filter /FlateDecode ' : '') + '/Length ' + sBytes.length + ' >>\nstream\n';
      var contentId = addObj([utf8Encode(sHdr), sBytes, utf8Encode('\nendstream')]);

      var annotIds = [];
      for (var ai = 0; ai < pages[p].annots.length; ai++) {
        var an = pages[p].annots[ai];
        var aStr = '<< /Type /Annot /Subtype /Link /Rect [' + an.rect.join(' ') + '] /Border [0 0 0] /A << /S /URI /URI ' + pdfStr(an.uri) + ' >> >>';
        annotIds.push(addObj([utf8Encode(aStr)]) + ' 0 R');
      }
      var annotsStr = annotIds.length ? (' /Annots [' + annotIds.join(' ') + ']') : '';
      var pageStr = '<< /Type /Page /Parent ' + pagesId + ' 0 R /MediaBox [0 0 ' + W + ' ' + H + '] /Resources ' + resDict + ' /Contents ' + contentId + ' 0 R' + annotsStr + ' >>';
      pageIds.push(addObj([utf8Encode(pageStr)]));
    }

    objects[catalogId - 1] = [utf8Encode('<< /Type /Catalog /Pages ' + pagesId + ' 0 R >>')];
    objects[pagesId - 1] = [utf8Encode('<< /Type /Pages /Kids [' + pageIds.map(function (id) { return id + ' 0 R'; }).join(' ') + '] /Count ' + pageIds.length + ' >>')];

    var pdfHeader = new Uint8Array([0x25, 0x50, 0x44, 0x46, 0x2d, 0x31, 0x2e, 0x34, 0x0a, 0x25, 0xe2, 0xe3, 0xcf, 0xd3, 0x0a]);
    var chunks = [pdfHeader];
    var byteLen = pdfHeader.length;
    var offsets = [0]; // object 0

    for (var oi = 0; oi < objects.length; oi++) {
      offsets.push(byteLen);
      var hdr = utf8Encode((oi + 1) + ' 0 obj\n');
      var ftr = utf8Encode('\nendobj\n');
      chunks.push(hdr);
      byteLen += hdr.length;
      for (var partIdx = 0; partIdx < objects[oi].length; partIdx++) {
        chunks.push(objects[oi][partIdx]);
        byteLen += objects[oi][partIdx].length;
      }
      chunks.push(ftr);
      byteLen += ftr.length;
    }

    var xrefOff = byteLen;
    var xref = 'xref\n0 ' + (objects.length + 1) + '\n0000000000 65535 f \n';
    for (var xi = 1; xi < offsets.length; xi++) {
      var sOff = String(offsets[xi]);
      while (sOff.length < 10) sOff = '0' + sOff;
      xref += sOff + ' 00000 n \n';
    }
    xref += 'trailer\n<< /Size ' + (objects.length + 1) + ' /Root ' + catalogId + ' 0 R >>\nstartxref\n' + xrefOff + '\n%%EOF\n';
    chunks.push(utf8Encode(xref));

    return concatU8(chunks);
  }

  function triggerDownload(bytes, mime, filename) {
    var blob = new Blob([bytes], { type: mime });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    setTimeout(function () {
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    }, 60000);
  }

  var _docxCache = {};
  async function downloadDynamicDocx(baseDocxUrl, spec, filename, live) {
    var baseU8 = _docxCache[baseDocxUrl];
    if (!baseU8) {
      var resp = await fetch(baseDocxUrl, { cache: 'no-cache' });
      if (!resp.ok) throw new Error('Failed to fetch base DOCX (' + resp.status + '): ' + baseDocxUrl);
      baseU8 = new Uint8Array(await resp.arrayBuffer());
      _docxCache[baseDocxUrl] = baseU8;
    }
    var outBytes = await buildDocxBytes(baseU8, spec, live);
    triggerDownload(outBytes, 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', filename);
  }

  async function downloadDynamicPdf(sheetEl, spec, filename) {
    var blocks = extractSheetData(sheetEl);
    var qrImg = await extractQrGrayscale(sheetEl);
    var outBytes = await buildPdfBytes(blocks, spec, qrImg);
    triggerDownload(outBytes, 'application/pdf', filename);
  }

  function loadScript(url) {
    return new Promise(function (resolve, reject) {
      var s = document.createElement('script');
      s.src = url;
      s.onload = resolve;
      s.onerror = function () { reject(new Error('Failed to load ' + url)); };
      document.head.appendChild(s);
    });
  }

  // Pre-built PDF with live download numbers: its typeset pages are kept as they are. Only the
  // last page, which holds the whole downloads section, is redrawn from the live page.
  async function downloadLivePdf(pdfUrl, sheetEl, pdfLibUrl, filename) {
    var blocks = extractSheetData(sheetEl);
    var start = blocks.findIndex(function (b) { return b.type === 'heading' && b.text.indexOf('SHIPPED TOOLING') === 0; });
    if (start === -1) throw new Error('No downloads section on the page');
    await replaceLastPage(pdfUrl, blocks.slice(start), pdfLibUrl, filename);
  }

  async function replaceLastPage(pdfUrl, blocks, pdfLibUrl, filename) {
    if (!global.PDFLib) await loadScript(pdfLibUrl);
    var resp = await fetch(pdfUrl, { cache: 'no-cache' });
    if (!resp.ok) throw new Error('Failed to fetch PDF (' + resp.status + '): ' + pdfUrl);
    var pdf = await global.PDFLib.PDFDocument.load(await resp.arrayBuffer());
    var joined = blocks.reduce(function (out, b) { // consecutive commands share one box
      var last = out[out.length - 1];
      if (b.type === 'code' && last && last.type === 'code') last.text += '\n' + b.text;
      else out.push(Object.assign({}, b));
      return out;
    }, []);
    // The section must stay on the one page it replaces, so it is drawn as large as fits.
    var tail = null;
    for (var zoom = 1; zoom <= 1.4 && (!tail || tail.getPageCount() > 1); zoom += 0.02) {
      tail = await global.PDFLib.PDFDocument.load(await buildPdfBytes(joined, { sectionOnly: true, zoom: zoom }, null));
      tail.getPages().forEach(function (page) { page.scale(1 / zoom, 1 / zoom); });
    }
    if (tail.getPageCount() > 1) throw new Error('Downloads section does not fit on one page');
    pdf.removePage(pdf.getPageCount() - 1);
    (await pdf.copyPages(tail, tail.getPageIndices())).forEach(function (page) { pdf.addPage(page); });
    triggerDownload(await pdf.save(), 'application/pdf', filename);
  }

  // The live numbers a download should carry, or null if the registries do not answer in time.
  // GitHub's repository count is waited for separately, so it cannot hold the download counts back.
  function liveNumbers() {
    var within = function (promise, ms) { return Promise.race([promise, new Promise(function (done) { setTimeout(done, ms, null); })]); };
    return Promise.all([within(global.ResumeLive, 12000), within(global.ResumeReposReady, 3000)])
      .then(function (got) { return got[0] || null; });
  }

  // The downloads section of a resume .docx, as blocks the PDF builder draws.
  function docxTail(xmlDoc) {
    var paras = Array.prototype.slice.call(xmlDoc.getElementsByTagNameNS(W_NS, 'p'));
    var start = paras.findIndex(function (p) { return p.textContent.indexOf('SHIPPED TOOLING') === 0; });
    if (start === -1) return null;
    var blocks = [], table = null;
    paras.slice(start).forEach(function (p) {
      var t = p.textContent.trim(), runs = p.getElementsByTagNameNS(W_NS, 't');
      if (!t || /^[=─]+$/.test(t)) return;
      if (t.indexOf('│') !== -1) {
        var cells = t.split('│').map(function (c) { return c.trim(); });
        if (table) table.rows.push({ cells: cells, highlight: cells[0].indexOf('ALL') === 0 });
        else blocks.push(table = { type: 'table', headers: cells, rows: [] });
        return;
      }
      table = null;
      if (t.indexOf('• ') === 0) {
        if (runs.length !== 3) throw new Error('Unexpected runs in bullet: ' + t.slice(0, 60));
        blocks.push({ type: 'bullet', head: runs[1].textContent.trim(), tail: runs[2].textContent.trim() });
      } else if (/^(# |#  |curl )/.test(t)) blocks.push({ type: 'code', text: t });
      else if (t === t.toUpperCase()) blocks.push({ type: 'heading', text: t });
      else blocks.push({ type: 'para', text: t });
    });
    return blocks;
  }

  // Any saved resume, rebuilt here with the numbers this visitor's browser just pulled.
  // The Word file is rewritten in place; the PDF keeps its pages and gets a new last page.
  // Returns false when the file carries no download numbers, so the saved one is already right.
  async function downloadLiveFile(stemUrl, kind, live, pdfLibUrl, filename) {
    var resp = await fetch(stemUrl + '.docx', { cache: 'no-cache' });
    if (!resp.ok) throw new Error('Failed to fetch DOCX (' + resp.status + '): ' + stemUrl);
    var base = new Uint8Array(await resp.arrayBuffer());
    var entry = readZip(base).filter(function (e) { return e.name === 'word/document.xml'; })[0];
    var xml = utf8Decode(entry.method === 0 ? entry.compData : await inflateRaw(entry.compData));
    if (xml.indexOf('SHIPPED TOOLING') === -1) return false;
    if (kind === 'docx') {
      triggerDownload(await buildDocxBytes(base, {}, live), 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', filename);
      return true;
    }
    var blocks = docxTail(new DOMParser().parseFromString(patchDocumentXml(xml, {}, live), 'application/xml'));
    await replaceLastPage(stemUrl + '.pdf', blocks, pdfLibUrl, filename);
    return true;
  }

  global.ResumeExport = {
    liveNumbers: liveNumbers,
    downloadLiveFile: downloadLiveFile,
    downloadLivePdf: downloadLivePdf,
    buildDocxBytes: buildDocxBytes,
    buildPdfBytes: buildPdfBytes,
    extractSheetData: extractSheetData,
    downloadDynamicDocx: downloadDynamicDocx,
    downloadDynamicPdf: downloadDynamicPdf
  };
})(typeof window !== 'undefined' ? window : globalThis);
