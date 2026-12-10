// 검색: Hugo가 만든 /index.json을 받아 브라우저에서 찾는다 (외부 서비스·라이브러리 없음).
// 공백으로 나눈 모든 단어가 제목·태그·요약·본문 어딘가에 있으면 결과에 넣고, 제목·태그 일치에 가중치를 준다.

const script = document.currentScript;
const input = document.getElementById("search-q");
const list = document.getElementById("search-results");
const status = document.getElementById("search-status");

let index = null;

function escapeHtml(s) {
  return s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

function highlight(text, terms) {
  let html = escapeHtml(text);
  for (const t of terms) {
    const re = new RegExp(escapeHtml(t).replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gi");
    html = html.replace(re, (m) => `<mark>${m}</mark>`);
  }
  return html;
}

function snippet(item, terms) {
  const body = item.content;
  const lower = body.toLowerCase();
  const at = terms.map((t) => lower.indexOf(t)).filter((i) => i >= 0).sort((a, b) => a - b)[0];
  if (at === undefined || at < 60) return item.summary;
  return "…" + body.slice(at - 40, at + 120) + "…";
}

function search(query) {
  const terms = query.toLowerCase().split(/\s+/).filter(Boolean);
  if (!terms.length) {
    list.innerHTML = "";
    status.textContent = "";
    return;
  }
  const results = [];
  for (const item of index) {
    const title = item.title.toLowerCase();
    const tags = item.tags.join(" ").toLowerCase();
    const text = (item.summary + " " + item.content).toLowerCase();
    let score = 0;
    let all = true;
    for (const t of terms) {
      const s = (title.includes(t) ? 10 : 0) + (tags.includes(t) ? 6 : 0) + (text.includes(t) ? 1 : 0);
      if (!s) {
        all = false;
        break;
      }
      score += s;
    }
    if (all) results.push({ item, score });
  }
  results.sort((a, b) => b.score - a.score);
  status.textContent = `"${query}" 검색 결과 ${results.length}건`;
  list.innerHTML = results
    .map(
      ({ item }) => `<li>
        <a href="${item.url}">${highlight(item.title, terms)}</a>
        <p>${highlight(snippet(item, terms), terms)}</p>
        <div class="meta">${escapeHtml(item.date)}${item.tags.length ? " · " + item.tags.map((t) => "#" + escapeHtml(t)).join(" ") : ""}</div>
      </li>`
    )
    .join("");
}

async function init() {
  status.textContent = "검색 색인을 불러오는 중…";
  try {
    const res = await fetch(script.dataset.index);
    index = await res.json();
  } catch {
    status.textContent = "검색 색인을 불러오지 못했습니다.";
    return;
  }
  status.textContent = "";
  const q = new URLSearchParams(location.search).get("q") || "";
  input.value = q;
  search(q);
  let timer;
  input.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      const url = new URL(location.href);
      input.value ? url.searchParams.set("q", input.value) : url.searchParams.delete("q");
      history.replaceState(null, "", url);
      search(input.value);
    }, 150);
  });
}

init();
