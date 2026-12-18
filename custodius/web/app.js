// The catalog page. It reads window.CUSTODIUS (written by `custodius site` into data.js) and needs no server,
// so it works straight off a disc. Fields of each book row are listed in FIELDS.
(() => {
  "use strict";
  const data = window.CUSTODIUS;
  const FIELDS = ["id", "title", "author", "category", "folders", "format", "size", "disc", "cover", "description", "path"];
  const books = data.books.map((row) => {
    const b = Object.fromEntries(FIELDS.map((f, i) => [f, row[i]]));
    b.trail = [b.category, ...(b.folders ? b.folders.split("/") : [])].filter(Boolean);
    b.haystack = `${b.title} ${b.author} ${b.description} ${b.trail.join(" ")}`.toLowerCase();
    return b;
  });
  const PAGE = 120;
  const $ = (id) => document.getElementById(id);
  const state = { trail: [], query: "", format: "", sort: "title", view: localStorage.getItem("custodius-view") || "grid", shown: PAGE };

  // The folder tree: every folder knows its children and how many books sit at or below it.
  const root = { name: "", children: new Map(), count: 0 };
  for (const b of books) {
    let node = root;
    node.count++;
    for (const part of b.trail) {
      if (!node.children.has(part)) node.children.set(part, { name: part, children: new Map(), count: 0 });
      node = node.children.get(part);
      node.count++;
    }
  }
  const nodeAt = (trail) => trail.reduce((n, p) => (n && n.children.get(p)) || null, root);
  const hashOf = (trail) => "#/" + trail.map(encodeURIComponent).join("/");
  const sorted = (map) => [...map.values()].sort((a, b) => a.name.localeCompare(b.name));
  const el = (tag, props = {}, ...kids) => {
    const n = Object.assign(document.createElement(tag), props);
    for (const k of kids) if (k != null) n.append(k);
    return n;
  };
  const size = (bytes) => bytes >= 1 << 30 ? (bytes / (1 << 30)).toFixed(1) + " GB"
    : bytes >= 1 << 20 ? (bytes / (1 << 20)).toFixed(1) + " MB" : Math.max(1, Math.round(bytes / 1024)) + " KB";
  const here = (b) => data.disc === 0 || b.disc === data.disc;
  const href = (b) => data.base + b.path.split("/").map(encodeURIComponent).join("/");

  $("disc-label").textContent = data.disc
    ? `Disc ${data.disc} of ${data.total} · ${books.length.toLocaleString()} files in the library`
    : `All ${data.total} discs · ${books.length.toLocaleString()} files`;
  for (const f of [...new Set(books.map((b) => b.format))].sort()) $("format").append(el("option", { value: f, textContent: f }));

  function drawTree() {
    const list = (node, trail) => {
      const ul = el("ul");
      for (const child of sorted(node.children)) {
        const t = [...trail, child.name];
        const open = state.trail.slice(0, t.length).join("/") === t.join("/");
        const a = el("a", { href: hashOf(t) }, el("span", { textContent: child.name }), el("span", { className: "n", textContent: child.count }));
        if (open && t.length === state.trail.length && !state.query) a.setAttribute("aria-current", "page");
        const li = el("li", {}, a);
        if (open && child.children.size) li.append(list(child, t));
        ul.append(li);
      }
      return ul;
    };
    $("tree").replaceChildren(list(root, []));
  }

  function drawCrumbs() {
    const items = [el("li", {}, el("a", { href: "#/", textContent: "Library" }))];
    if (!state.query) state.trail.forEach((p, i) => items.push(el("li", {}, el("a", { href: hashOf(state.trail.slice(0, i + 1)), textContent: p }))));
    if (state.query) items.push(el("li", { textContent: `Search: “${state.query}”` }));
    $("crumbs").replaceChildren(...items);
  }

  function matches() {
    const words = state.query.toLowerCase().split(/\s+/).filter(Boolean);
    const inTrail = (b) => state.trail.every((p, i) => b.trail[i] === p);
    let list = books.filter((b) => (words.length ? words.every((w) => b.haystack.includes(w)) : inTrail(b)));
    if (state.format) list = list.filter((b) => b.format === state.format);
    const by = { title: (a, b) => a.title.localeCompare(b.title), author: (a, b) => (a.author || "~").localeCompare(b.author || "~") || a.title.localeCompare(b.title), size: (a, b) => b.size - a.size };
    return list.sort(by[state.sort]);
  }

  function coverOf(b) {
    const box = el("span", { className: "cover" });
    if (b.cover) box.append(el("img", { src: `${data.assets}/covers/${b.id}.jpg`, alt: "", loading: "lazy", decoding: "async", width: 160, height: 240 }));
    else box.textContent = b.format;
    return box;
  }

  function drawBooks() {
    const node = nodeAt(state.trail);
    const folders = !state.query && node ? sorted(node.children) : [];
    $("folders").replaceChildren(...folders.map((f) => el("li", {}, el("a", { href: hashOf([...state.trail, f.name]) },
      el("span", { textContent: f.name }), el("span", { className: "n", textContent: `${f.count} ${f.count === 1 ? "file" : "files"}` })))));
    const list = matches();
    const place = state.trail.length ? state.trail[state.trail.length - 1] : "the library";
    $("count").textContent = `${list.length.toLocaleString()} ${list.length === 1 ? "file" : "files"} ${state.query ? "found" : `in ${place}`}`;
    $("books").className = `books ${state.view}`;
    $("books").replaceChildren(...list.slice(0, state.shown).map((b) => {
      const tags = el("span", { className: "tags" }, el("span", { textContent: `${b.format} · ${size(b.size)}` }));
      if (!here(b)) tags.append(el("span", { className: "badge", textContent: `Disc ${b.disc}` }));
      if (state.query || b.trail.length > state.trail.length) tags.append(el("span", { textContent: b.trail.slice(state.query ? 0 : state.trail.length).join(" › ") }));
      const text = el("span", {}, el("span", { className: "title", textContent: b.title }),
        b.author ? el("span", { className: "by", textContent: b.author }) : null, tags,
        b.description ? el("span", { className: "desc", textContent: b.description }) : null);
      const button = el("button", { type: "button", className: "book" }, coverOf(b), text);
      button.addEventListener("click", () => openDetail(b));
      return el("li", {}, button);
    }));
    $("more").hidden = list.length <= state.shown;
    $("view-grid").setAttribute("aria-pressed", state.view === "grid");
    $("view-list").setAttribute("aria-pressed", state.view === "list");
  }

  function openDetail(b) {
    $("detail-cover").replaceChildren(coverOf(b));
    $("detail-title").textContent = b.title;
    $("detail-author").textContent = b.author || "";
    $("detail-meta").textContent = `${b.format} · ${size(b.size)} · ${here(b) ? (data.disc ? "on this disc" : "on this computer") : `on disc ${b.disc}`}`;
    $("detail-desc").textContent = b.description || "";
    $("detail-path").textContent = b.trail.join(" › ");
    const open = $("detail-open");
    if (here(b)) { open.href = href(b); open.textContent = "Open"; open.removeAttribute("aria-disabled"); }
    else { open.removeAttribute("href"); open.textContent = `Insert disc ${b.disc}`; open.setAttribute("aria-disabled", "true"); }
    $("detail").showModal();
  }

  function route() {
    const raw = location.hash.replace(/^#\/?/, "");
    const trail = raw ? raw.split("/").map(decodeURIComponent) : [];
    state.trail = nodeAt(trail) ? trail : [];
    state.query = "";
    $("q").value = "";
    state.shown = PAGE;
    draw();
  }
  const draw = () => { drawTree(); drawCrumbs(); drawBooks(); };

  let timer;
  $("q").addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(() => { state.query = $("q").value.trim(); state.shown = PAGE; draw(); }, 150); });
  $("search-form").addEventListener("submit", (e) => e.preventDefault());
  $("format").addEventListener("change", (e) => { state.format = e.target.value; state.shown = PAGE; drawBooks(); });
  $("sort").addEventListener("change", (e) => { state.sort = e.target.value; drawBooks(); });
  for (const v of ["grid", "list"]) $(`view-${v}`).addEventListener("click", () => { state.view = v; localStorage.setItem("custodius-view", v); drawBooks(); });
  $("more").addEventListener("click", () => { state.shown += PAGE; drawBooks(); });
  $("detail-close").addEventListener("click", () => $("detail").close());
  $("detail").addEventListener("click", (e) => { if (e.target === $("detail")) $("detail").close(); });
  window.addEventListener("hashchange", route);
  route();
})();
