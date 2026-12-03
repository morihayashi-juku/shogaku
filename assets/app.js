/* 小学生 教材棚 — 画面と印刷
   教材の中身は data/*.json に書く（このファイルは画面の仕組みだけ）。
   - data/common.json      … 学年 grades・シリーズ series（年間テーマの予定 plan をふくむ）・プリント一覧のファイル名 libraries
   - data/library-s*.json  … プリントの一覧（学年ごと。tools/yondekeisan/build.py が書く）
   - data/kiroku.json      … 学年ごとの記録（試験運用の負荷など。新しいものを上に）
   PDF の表示・印刷のしくみは数学の教材棚（sugaku）と同じ。 */
"use strict";
pdfjsLib.GlobalWorkerOptions.workerSrc = "lib/pdfjs/pdf.worker.min.js";

const PRINT_DPI = 200;
const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const P = f => "pdf/" + f;
const ICON_PRINT = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 9V3h12v6M6 18H4a1 1 0 0 1-1-1v-6a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v6a1 1 0 0 1-1 1h-2"/><rect x="6" y="14" width="12" height="7"/></svg>';
const ICON_DL = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 3v12m0 0l-4-4m4 4l4-4M4 20h16"/></svg>';
const ICON_EYE = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>';

const SCHOOL = [4, 5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3];          // 学校の1年の順
const thisMonth = () => new Date().getMonth() + 1;

let D = null;                         // {common, items:[…], kiroku}
const ITEMS = new Map();              // file → プリント

const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} },
};

/* ------------------------------------------------------------ データ */
async function loadData() {
  const get = n => fetch(`data/${n}.json`, {cache: "no-cache"}).then(r => {
    if (!r.ok) throw new Error(`data/${n}.json が読めません（${r.status}）`);
    return r.json();
  });
  const common = await get("common");
  const names = common.libraries || [];
  const [libs, kiroku] = await Promise.all([
    Promise.all(names.map(n => get(n).then(l => ({...l, grade: n.replace(/^library-/, "")})))),
    get("kiroku").catch(() => ({})),
  ]);
  const items = libs.flatMap(l => (l.items || []).map(it => ({...it, grade: it.grade || l.grade})));
  D = {common, items, kiroku};
  for (const it of items) ITEMS.set(it.file, it);
  const dates = [...libs.map(l => l.updated), kiroku.updated].filter(Boolean).sort();
  const upd = dates[dates.length - 1];
  $("#updated").textContent = upd ? `最終更新 ${upd.replace(/^(\d+)-0?(\d+)-0?(\d+)$/, "$1年$2月$3日")}` : "";
  // 学年のタブ（プリントがある学年だけ）を「年間テーマ」の前に入れる
  const plan = $('#tabs a[data-tab="plan"]');
  for (const g of shownGrades()) plan.insertAdjacentHTML("beforebegin", `<a href="#${g.id}" data-tab="${g.id}">${esc(g.name)}</a>`);
}
const shownGrades = () => D.common.grades.filter(g => D.items.some(it => it.grade === g.id));
const gradeById = id => D.common.grades.find(g => g.id === id);
const seriesById = id => D.common.series.find(s => s.id === id);
const monthItems = (gid, sid, m) => D.items.filter(it => it.grade === gid && it.series === sid && it.month === m)
  .sort((a, b) => (a.ans ? 1 : 0) - (b.ans ? 1 : 0) || (a.no || 0) - (b.no || 0));
const planOf = (S, gid, m) => ((S.plan || {})[gid] || {})[m] || "";
const mlabel = m => `${m}月`;

/* ------------------------------------------------------------ 部品 */
function tile(it) {
  return `<div class="tile${it.ans ? " ans" : ""}">
    <button type="button" class="open" data-act="view" data-file="${esc(it.file)}" aria-label="${esc(it.title)}を見る">
      <span class="thumb${it.pages > 1 ? " stack" : ""}" data-thumb="${esc(it.file)}"><span class="pg">${it.pages}p</span></span>
      <span class="t">${esc(it.title)}</span>${it.note ? `<span class="n">${esc(it.note)}</span>` : ""}
    </button>
    <div class="tact">
      <button type="button" class="btn pr" data-act="print" data-file="${esc(it.file)}">${ICON_PRINT}印刷</button>
      <a class="btn pr" href="${P(it.file)}" download="${esc(it.file)}" data-dl="${esc(it.file)}" aria-label="${esc(it.title)}をPDFでダウンロード">${ICON_DL}PDF</a>
    </div>
  </div>`;
}
const logList = (list, g) => list && list.length
  ? `<ul class="log">${list.map(l => `<li><time>${esc(String(l.date).replace(/^\d+-0?(\d+)-0?(\d+)$/, "$1/$2"))}</time><span>${esc(l.text)}</span></li>`).join("")}</ul>`
  : `<p class="muted">まだ記録はありません。チャットで「${esc(g.name)}の③、8分・ちょうどいい」のように伝えると、ここに書きこみます（名前は書かずに番号で）。</p>`;

/* ------------------------------------------------------------ 画面：学年 */
function renderGrade(gid, sub) {
  const g = gradeById(gid);
  const now = thisMonth();
  const series = D.common.series.filter(S => D.items.some(it => it.grade === gid && it.series === S.id));
  const secs = series.map(S => {
    const months = SCHOOL.map(m => ({m, its: monthItems(gid, S.id, m)}));
    const nav = `<nav class="unav" aria-label="月">${months.map(({m, its}) => {
      const n = its.filter(x => !x.ans).length;
      return `<a href="#${gid}/${S.id}-${m}" class="${n ? "" : "off"}${m === now ? " cur" : ""}">${mlabel(m)}${n ? `<small>${n}</small>` : ""}</a>`;
    }).join("")}</nav>`;
    const body = months.map(({m, its}) => {
      const theme = planOf(S, gid, m);
      const sheets = its.filter(x => !x.ans), ans = its.filter(x => x.ans);
      const tag = m === now ? '<span class="here">今月</span>' : "";
      if (!its.length) return `<section class="stepsec none" id="${gid}-${S.id}-${m}"><h3><span class="mn">${mlabel(m)}</span>${esc(theme)}${tag}<span class="muted">まだ作っていません</span></h3></section>`;
      return `<section class="stepsec month" id="${gid}-${S.id}-${m}">
        <h3><span class="mn">${mlabel(m)}</span>${esc(theme)}${tag}<span class="muted">${sheets.length}枚</span></h3>
        <div class="macts">
          <button type="button" class="btn key" data-act="printmonth" data-grade="${gid}" data-series="${S.id}" data-month="${m}">${ICON_PRINT}${mlabel(m)}の分をまとめて印刷</button>
          ${ans.length ? `<button type="button" class="btn" data-act="maru" data-grade="${gid}" data-series="${S.id}" data-month="${m}">${ICON_EYE}こたえを画面で見る</button>` : ""}
        </div>
        <div class="tiles">${its.map(tile).join("")}</div>
      </section>`;
    }).join("");
    return `<section class="unit" id="${gid}-${S.id}">
      <div class="libbar">${series.length > 1 ? `<h2>${esc(S.name)}</h2>` : ""}${nav}</div>
      ${S.lead ? `<p class="lead">${esc(S.lead)}</p>` : ""}
      <div class="steps">${body}</div>
    </section>`;
  }).join("");
  return `
  <section class="prep-head"><h1>${esc(g.name)}　${esc(series.map(S => S.name).join("・"))}</h1></section>
  <div class="layout">
    <div>${secs}</div>
    <aside class="side">
      <div class="panel"><h2>記録</h2>${logList((D.kiroku || {})[gid], g)}</div>
      ${D.common.howto ? `<div class="panel"><h2>使い方</h2>${D.common.howto.map(p => `<p>${esc(p)}</p>`).join("")}</div>` : ""}
    </aside>
  </div>`;
}

/* ------------------------------------------------------------ 画面：年間テーマ（全学年の予定と、できた月） */
function renderPlan() {
  const now = thisMonth();
  return D.common.series.map(S => `
  <section class="prep-head"><h1>年間テーマ　${esc(S.name)}</h1></section>
  <p class="lead">学校の理科・社会（小1・小2は生活科）の単元に合わせた、1か月1テーマの予定です。色がついている月はプリントができています（数は枚数）。単元の順番は学校の年間指導計画に合わせて入れかえてください。</p>
  <div class="plan-wrap"><table class="plan">
    <thead><tr><th></th>${D.common.grades.map(g => `<th>${esc(g.name)}</th>`).join("")}</tr></thead>
    <tbody>${SCHOOL.map(m => `<tr class="${m === now ? "cur" : ""}"><th>${mlabel(m)}</th>${D.common.grades.map(g => {
      const n = monthItems(g.id, S.id, m).filter(x => !x.ans).length;
      const t = esc(planOf(S, g.id, m));
      return n ? `<td class="done"><a href="#${g.id}/${S.id}-${m}">${t}</a><small>${n}枚</small></td>` : `<td>${t}</td>`;
    }).join("")}</tr>`).join("")}</tbody>
  </table></div>`).join("");
}

/* ------------------------------------------------------------ 画面の切りかえ */
function route() {
  const [tab, sub] = (location.hash.replace(/^#/, "") || "").split("/");
  const grades = shownGrades().map(g => g.id);
  const t = tab === "plan" || grades.includes(tab) ? tab : (grades.includes(store.get("shogaku-grade")) ? store.get("shogaku-grade") : grades[0] || "plan");
  document.querySelectorAll(".tabs a").forEach(a => {
    if (a.dataset.tab === t) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  });
  if (t !== "plan") store.set("shogaku-grade", t);
  $("#app").innerHTML = t === "plan" ? renderPlan() : renderGrade(t, sub);
  document.title = (t === "plan" ? "年間テーマ" : gradeById(t).name) + " | 小学生 教材棚";
  // 月を指定されたらそこへ。なければ今月（プリントがあれば）へ
  const nowTag = t !== "plan" ? $(".stepsec.month h3 .here") : null;
  const el = sub ? $(`#${t}-${CSS.escape(sub)}`) : nowTag ? nowTag.closest(".stepsec") : null;
  if (el) {
    el.scrollIntoView({block: "start"}); window.scrollBy(0, -(70 + ($(".libbar") ? $(".libbar").offsetHeight : 0)));
    if (sub) { el.classList.add("flash"); setTimeout(() => el.classList.remove("flash"), 1600); }
  } else window.scrollTo(0, 0);
  observeThumbs();
  setTopH();
}
function setTopH() { document.documentElement.style.setProperty("--toph", $(".top").offsetHeight + "px"); }
window.addEventListener("resize", () => { if (D) setTopH(); });

/* ------------------------------------------------------------ ここから下は数学の教材棚（sugaku）と同じ：PDF の表示・ビューア・まとめて印刷・印刷・保存 */
/* ------------------------------------------------------------ PDF を読む・描く */
const docs = new Map();
function getDoc(file) {
  if (!docs.has(file)) {
    const p = pdfjsLib.getDocument({url: P(file)}).promise;
    p.catch(() => docs.delete(file));
    docs.set(file, p);
  }
  return docs.get(file);
}
async function drawPage(file, n, cssWidth, ratio) {
  const doc = await getDoc(file);
  const page = await doc.getPage(n);
  const base = page.getViewport({scale: 1});
  const vp = page.getViewport({scale: (cssWidth * ratio) / base.width});
  const c = document.createElement("canvas");
  c.width = Math.ceil(vp.width); c.height = Math.ceil(vp.height);
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, c.width, c.height);
  await page.render({canvasContext: ctx, viewport: vp}).promise;
  return c;
}

const thumbQueue = []; let thumbBusy = 0;
const thumbIO = "IntersectionObserver" in window ? new IntersectionObserver(es => {
  for (const e of es) if (e.isIntersecting) { thumbIO.unobserve(e.target); thumbQueue.push(e.target); }
  pumpThumbs();
}, {rootMargin: "200px"}) : null;
function observeThumbs() {
  document.querySelectorAll(".thumb[data-thumb]:not([data-done])").forEach(el => thumbIO ? thumbIO.observe(el) : thumbQueue.push(el));
  if (!thumbIO) pumpThumbs();
}
function pumpThumbs() {
  while (thumbBusy < 2 && thumbQueue.length) {
    const el = thumbQueue.shift();
    if (el.dataset.done) continue;
    el.dataset.done = "1"; thumbBusy++;
    drawPage(el.dataset.thumb, 1, el.clientWidth || 118, Math.min(window.devicePixelRatio || 1, 2))
      .then(c => { el.style.aspectRatio = c.width + " / " + c.height; el.prepend(c); }).catch(() => { el.insertAdjacentHTML("afterbegin", '<span class="muted" style="padding:6px;display:block">読めません</span>'); })
      .finally(() => { thumbBusy--; pumpThumbs(); });
  }
}
document.addEventListener("toggle", e => { if (e.target.matches && e.target.matches("details[open]")) observeThumbs(); }, true);

/* ------------------------------------------------------------ ビューア（1つ／いくつかのPDFを続けて見る）
   iPad で丸つけするときに使う。＋−で拡大、上のボタンでPDFを切りかえ。
   メモリを使いすぎないように、画面から遠いページの絵は消して、近づいたら描きなおす。 */
const viewer = $("#viewer");
const ZOOMS = [0.6, 0.8, 1, 1.25, 1.5, 1.75, 2];
let zoom = store.get("shogaku-zoom", 1);
if (!ZOOMS.includes(zoom)) zoom = 1;
let viewing = null, viewIO = null;
const vBody = $("#v-body");
const pageW = () => Math.floor(Math.min(820, Math.max(240, vBody.clientWidth - 32)) * zoom);
function drawInto(el) {
  if (el.dataset.done) return;
  el.dataset.done = "1";
  const w = el.clientWidth, me = viewing;
  const ratio = Math.min(Math.min(window.devicePixelRatio || 1, 2) * 1.25, 2400 / w);
  drawPage(el.dataset.file, +el.dataset.n, w, ratio).then(c => {
    if (viewing !== me || !el.dataset.done) { c.width = c.height = 0; return; }
    el.querySelectorAll("canvas").forEach(x => { x.width = x.height = 0; x.remove(); });
    el.prepend(c);
  }).catch(() => {});
}
function dropFrom(el) {
  delete el.dataset.done;
  el.querySelectorAll("canvas").forEach(x => { x.width = x.height = 0; x.remove(); });
}
function setZoom(z) {
  const ratio = vBody.scrollHeight ? vBody.scrollTop / vBody.scrollHeight : 0;
  zoom = z; store.set("shogaku-zoom", z);
  $("#v-zl").textContent = Math.round(z * 100) + "%";
  $("#v-zout").disabled = z === ZOOMS[0]; $("#v-zin").disabled = z === ZOOMS[ZOOMS.length - 1];
  const w = pageW();
  vBody.classList.toggle("wide", w > vBody.clientWidth - 32);
  vBody.querySelectorAll(".v-page").forEach(p => { p.style.width = w + "px"; dropFrom(p); });
  vBody.scrollTop = ratio * vBody.scrollHeight;
  if (viewIO) { viewIO.disconnect(); vBody.querySelectorAll(".v-page").forEach(p => viewIO.observe(p)); }
}
async function openViewer(files, title) {
  if (typeof files === "string") files = [files];
  const list = files.map(f => ITEMS.get(f) || {file: f, title: f, pages: "?"});
  const me = viewing = {title: title || list[0].title, files: list, cur: 0};
  $("#v-title").textContent = me.title;
  $("#v-pages").textContent = "";
  $("#v-print").hidden = list.every(it => it.ans);          // こたえだけを見るときは、印刷ボタンは出さない
  const jump = $("#v-jump");
  jump.hidden = list.length < 2;
  jump.innerHTML = list.length < 2 ? "" : list.map((it, i) => `<button type="button" data-jump="${i}">${esc(it.title.replace(/\s*(の)?こたえ$/, ""))}</button>`).join("");
  if (!viewer.open) viewer.showModal();
  if (viewIO) viewIO.disconnect();
  viewIO = new IntersectionObserver(es => {
    for (const e of es) { if (e.isIntersecting) drawInto(e.target); else dropFrom(e.target); }
  }, {root: vBody, rootMargin: "900px 0px"});
  setZoom(zoom);
  showDoc(me, 0);
}
// 複数のPDFは、タブで1つずつ切りかえて見る
async function showDoc(me, i) {
  if (viewing !== me) return;
  me.cur = i;
  const it = me.files[i];
  vBody.innerHTML = ""; vBody.scrollTop = vBody.scrollLeft = 0;
  $("#v-open").href = P(it.file);
  $("#v-dl").href = P(it.file); $("#v-dl").setAttribute("download", it.file); $("#v-dl").dataset.dl = it.file;
  $("#v-jump").querySelectorAll("button").forEach((b, n) => b.setAttribute("aria-current", n === i ? "true" : "false"));
  try {
    const doc = await getDoc(it.file);
    if (viewing !== me || me.cur !== i) return;
    for (let n = 1; n <= doc.numPages; n++) {
      const pg = await doc.getPage(n), vp0 = pg.getViewport({scale: 1});
      if (viewing !== me || me.cur !== i) return;
      const d = document.createElement("div");
      d.style.aspectRatio = vp0.width + " / " + vp0.height;
      d.className = "v-page"; d.dataset.file = it.file; d.dataset.n = n; d.style.width = pageW() + "px";
      d.setAttribute("aria-label", `${it.title} ${n}ページ目`);
      vBody.append(d); viewIO.observe(d);
    }
    $("#v-pages").textContent = `${doc.numPages}ページ`;
  } catch (e) {
    if (viewing === me && me.cur === i) vBody.innerHTML = `<p class="v-err">${esc(it.title)} を開けませんでした（pdf/${esc(it.file)}）。</p>`;
  }
}
$("#v-close").addEventListener("click", () => viewer.close());
$("#v-zin").addEventListener("click", () => { const i = ZOOMS.indexOf(zoom); if (i < ZOOMS.length - 1) setZoom(ZOOMS[i + 1]); });
$("#v-zout").addEventListener("click", () => { const i = ZOOMS.indexOf(zoom); if (i > 0) setZoom(ZOOMS[i - 1]); });
$("#v-jump").addEventListener("click", e => {
  const b = e.target.closest("[data-jump]"); if (b && viewing) showDoc(viewing, +b.dataset.jump);
});
let rsz = null;
window.addEventListener("resize", () => { if (!viewer.open) return; clearTimeout(rsz); rsz = setTimeout(() => setZoom(zoom), 250); });
$("#v-print").addEventListener("click", () => viewing && printJob(viewing.title, viewing.files.map(it => ({file: it.file, copies: 1}))));
viewer.addEventListener("close", () => { if (viewIO) viewIO.disconnect(); vBody.innerHTML = ""; viewing = null; });

/* ------------------------------------------------------------ まとめて印刷（1つの回／その曜日の全員分） */
const sp = $("#setprint");
let spRows = [];
function openPrintList(title, sections) {
  // sections: [{label, kind, items:[item]}]
  $("#sp-title").textContent = title;
  spRows = [];
  let html = "";
  for (const sec of sections) {
    html += `<li class="g ${esc(sec.kind || "")}">${esc(sec.label)}</li>`;
    for (const it of sec.items) {
      const on = (it.copies ?? 1) > 0 && !(it.ans && sec.kind !== "hw");   // こたえは画面で見られるので最初はチェックなし（宿題のこたえは家で使うのでチェック）
      const i = spRows.push({it, on, copies: Math.max(it.copies ?? 1, 1)}) - 1;
      html += `<li><input type="checkbox" id="sp${i}" data-i="${i}"${spRows[i].on ? " checked" : ""}>
        <label class="nm" for="sp${i}">${esc(it.title)}<small>${it.pages}ページ${it.note ? "　" + esc(it.note) : ""}</small></label>
        <span class="step"><button type="button" data-i="${i}" data-d="-1" aria-label="${esc(it.title)}の部数をへらす">−</button><span id="spc${i}">${spRows[i].copies}部</span><button type="button" data-i="${i}" data-d="1" aria-label="${esc(it.title)}の部数をふやす">＋</button></span></li>`;
    }
  }
  $("#sp-list").innerHTML = html;
  $("#sp-sub").textContent = sections.some(x => x.items.some(it => it.ans && x.kind !== "hw"))
    ? "印刷するものと部数をえらんでください。こたえは「丸つけ」で画面に出せるので、最初はチェックを外しています。"
    : "印刷するものと部数をえらんでください。";
  spTotal();
  sp.dataset.title = title.replace(/をまとめて印刷$|を全員まとめて印刷$/, "");
  sp.showModal();
}
function spTotal() {
  const n = spRows.reduce((a, r) => a + (r.on ? r.it.pages * r.copies : 0), 0);
  $("#sp-total").textContent = `合計 ${n}ページ`;
  $("#sp-go").disabled = n === 0;
  $("#sp-go").textContent = n ? `${n}ページを印刷する` : "印刷する";
}
$("#sp-list").addEventListener("change", e => { const i = e.target.dataset.i; if (i != null) { spRows[i].on = e.target.checked; spTotal(); } });
$("#sp-list").addEventListener("click", e => {
  const b = e.target.closest("button[data-d]"); if (!b) return;
  const r = spRows[b.dataset.i];
  r.copies = Math.min(30, Math.max(1, r.copies + +b.dataset.d)); r.on = true;
  $("#spc" + b.dataset.i).textContent = r.copies + "部"; $("#sp" + b.dataset.i).checked = true; spTotal();
});
$("#sp-cancel").addEventListener("click", () => sp.close());
$("#sp-go").addEventListener("click", () => {
  const jobs = spRows.filter(r => r.on).map(r => ({file: r.it.file, copies: r.copies}));
  sp.close();
  printJob(sp.dataset.title, jobs);
});

/* ------------------------------------------------------------ 印刷のしくみ
   PDF をページごとに画像にして #print-root にならべ、ブラウザの印刷を呼ぶ。 */
const pageImg = new Map();
const progress = $("#progress");
let printing = false;
let lastJobs = [];
const TOUCH = navigator.maxTouchPoints > 1;
async function renderForPrint(file, n) {
  const k = file + "#" + n;
  if (pageImg.has(k)) return pageImg.get(k);
  const doc = await getDoc(file);
  const page = await doc.getPage(n);
  const base = page.getViewport({scale: 1});
  const c = await drawPage(file, n, base.width, PRINT_DPI / 72);
  const url = await new Promise(res => c.toBlob(b => res(URL.createObjectURL(b)), "image/png"));
  c.width = c.height = 0;
  pageImg.set(k, url);
  return url;
}
async function printJob(title, jobs) {
  if (printing || !jobs.length) return;
  printing = true; lastJobs = jobs;
  if (viewer.open) viewer.close();
  $("#pg-title").textContent = "印刷の準備をしています";
  $("#pg-btns").hidden = true; $("#pg-again").hidden = false; $("#pg-bar").style.width = "0"; $("#pg-text").textContent = "";
  progress.showModal();
  const root = $("#print-root");
  root.innerHTML = "";
  try {
    const docsN = await Promise.all(jobs.map(j => getDoc(j.file).then(d => d.numPages)));
    const total = docsN.reduce((a, n) => a + n, 0);
    const sheets = docsN.reduce((a, n, i) => a + n * jobs[i].copies, 0);
    let done = 0;
    const urls = [];
    for (let j = 0; j < jobs.length; j++) {
      const list = [];
      for (let n = 1; n <= docsN[j]; n++) {
        list.push(await renderForPrint(jobs[j].file, n));
        done++;
        $("#pg-bar").style.width = (100 * done / total) + "%";
        $("#pg-text").textContent = `${done} / ${total} ページ（印刷するのは全部で ${sheets} ページ）`;
      }
      for (let c = 0; c < jobs[j].copies; c++) urls.push(...list);
    }
    const frag = document.createDocumentFragment();
    const imgs = urls.map(u => { const d = document.createElement("div"); d.className = "sheet"; const im = new Image(); im.src = u; im.alt = ""; d.append(im); frag.append(d); return im; });
    root.append(frag);
    await Promise.all(imgs.map(im => im.decode ? im.decode().catch(() => {}) : null));
    progress.close();
    doPrint(title);
    $("#pg-title").textContent = "印刷の用意ができました";
    $("#pg-text").textContent = `全部で ${sheets} ページ。印刷画面が出ないとき（iPad など）は、下の「PDFで印刷」を押して、出てきた画面の「プリント」を選んでください。部数は印刷画面ではなく、ここでえらんだ部数になっています。`;
    $("#pg-btns").hidden = false; $("#pg-share").hidden = !TOUCH;
    progress.showModal();
  } catch (e) {
    $("#pg-title").textContent = "印刷の準備ができませんでした";
    $("#pg-text").textContent = "PDF が読めませんでした。ページを読みこみなおして、もう一度ためしてください。";
    $("#pg-btns").hidden = false; $("#pg-again").hidden = true;
  } finally { printing = false; }
}
function doPrint(title) {
  const old = document.title;
  document.title = title || old;
  try { window.print(); } finally { setTimeout(() => { document.title = old; }, 500); }
}
$("#pg-again").addEventListener("click", () => { progress.close(); doPrint(); setTimeout(() => { if (!progress.open) progress.showModal(); }, 1500); });
/* iPad で window.print() が効かないとき：PDF そのものを共有画面に出し、そこから「プリント」を選ぶ */
$("#pg-share").addEventListener("click", async () => {
  const btn = $("#pg-share"), old = btn.textContent; btn.disabled = true; btn.textContent = "PDFを用意しています…";
  try {
    const files = [];
    for (const j of lastJobs) {
      const blob = await (await fetch(P(j.file))).blob();
      for (let c = 0; c < j.copies; c++) files.push(new File([blob], (c ? c + "_" : "") + j.file, {type: "application/pdf"}));
    }
    if (navigator.canShare && navigator.canShare({files})) await navigator.share({files});
    else if (lastJobs[0]) window.open(P(lastJobs[0].file), "_blank");
  } catch (e) { /* キャンセル */ }
  btn.disabled = false; btn.textContent = old;
});
$("#pg-close").addEventListener("click", () => { progress.close(); $("#pg-again").hidden = false; });
window.__shogakuPrintJob = printJob;          // 動作確認用

/* ------------------------------------------------------------ PDF の保存
   iPad・iPhone は、ふつうのダウンロードだと PDF を開くだけで保存されない。
   タッチ端末では「共有」の画面（ファイルに保存・AirDrop など）を出して、そこから保存できるようにする。 */
async function savePdf(file) {
  try {
    if (navigator.maxTouchPoints > 1 && navigator.canShare && navigator.share) {
      const blob = await (await fetch(P(file))).blob();
      const f = new File([blob], file, {type: "application/pdf"});
      if (navigator.canShare({files: [f]})) { await navigator.share({files: [f]}); return true; }
    }
  } catch (e) { if (e && e.name === "AbortError") return true; }   // 共有をやめたときは何もしない
  return false;                                                      // 使えなければふつうのダウンロード
}
document.addEventListener("click", async e => {
  const a = e.target.closest("a[data-dl]");
  if (!a) return;
  e.preventDefault();
  if (!(await savePdf(a.dataset.dl))) { const t = document.createElement("a"); t.href = a.href; t.download = a.dataset.dl; document.body.append(t); t.click(); t.remove(); }
});

/* ------------------------------------------------------------ 月の分をまとめて印刷・こたえを見る */
function openMonthPrint(gid, sid, m) {
  const its = monthItems(gid, sid, m), S = seriesById(sid), g = gradeById(gid);
  const theme = planOf(S, gid, m);
  openPrintList(`${g.name} ${mlabel(m)}「${theme}」をまとめて印刷`, [
    {label: `${S.name}（1日1枚）`, kind: "thu", items: its.filter(x => !x.ans)},
    {label: "こたえ（先生用）", kind: "teacher", items: its.filter(x => x.ans)},
  ].filter(s => s.items.length));
}

/* ------------------------------------------------------------ 操作 */
document.addEventListener("click", e => {
  const b = e.target.closest("[data-act]");
  if (!b || b.tagName === "INPUT") return;
  const act = b.dataset.act;
  if (act === "view") openViewer(b.dataset.file);
  else if (act === "print") { const it = ITEMS.get(b.dataset.file); printJob(it ? it.title : b.dataset.file, [{file: b.dataset.file, copies: 1}]); }
  else if (act === "printmonth") openMonthPrint(b.dataset.grade, b.dataset.series, +b.dataset.month);
  else if (act === "maru") {
    const its = monthItems(b.dataset.grade, b.dataset.series, +b.dataset.month).filter(x => x.ans);
    if (its.length) openViewer(its.map(x => x.file), `${gradeById(b.dataset.grade).name} ${mlabel(+b.dataset.month)}のこたえ（丸つけ用）`);
  }
});
window.addEventListener("hashchange", route);

loadData().then(route).catch(err => {
  $("#app").innerHTML = `<p class="v-err">教材の一覧を読みこめませんでした：${esc(err.message)}</p>`;
});
