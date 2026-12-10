// efrikia 테마 동작: 화면 테마 전환, 코드 복사, 이미지 확대, 목차 현재 위치 표시.

// 화면 테마 전환 (초기값은 head.html의 인라인 스크립트가 정한다)
const toggle = document.getElementById("theme-toggle");
if (toggle) {
  toggle.addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("theme", next);
  });
}

// 코드 블록 복사 버튼
document.querySelectorAll(".prose pre").forEach((pre) => {
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "copy-btn";
  btn.textContent = "복사";
  btn.addEventListener("click", async () => {
    const code = pre.querySelector("code") || pre;
    try {
      await navigator.clipboard.writeText(code.innerText);
      btn.textContent = "복사됨";
    } catch {
      btn.textContent = "복사 실패";
    }
    setTimeout(() => (btn.textContent = "복사"), 1500);
  });
  pre.appendChild(btn);
});

// 이미지 확대: 화면에 원본보다 작게 그려진 본문 이미지만 대상으로 한다
function openZoom(img) {
  const overlay = document.createElement("div");
  overlay.className = "zoom-overlay";
  overlay.setAttribute("role", "dialog");
  overlay.setAttribute("aria-label", img.alt || "확대한 이미지");
  const big = document.createElement("img");
  big.src = img.currentSrc || img.src;
  big.alt = img.alt;
  overlay.appendChild(big);
  const close = () => {
    overlay.remove();
    document.removeEventListener("keydown", onKey);
  };
  const onKey = (e) => e.key === "Escape" && close();
  overlay.addEventListener("click", close);
  document.addEventListener("keydown", onKey);
  document.body.appendChild(overlay);
}

function markZoomable(img) {
  if (img.naturalWidth > img.clientWidth + 1) {
    img.classList.add("zoomable");
    img.addEventListener("click", () => openZoom(img));
  }
}

document.querySelectorAll(".prose img").forEach((img) => {
  if (img.complete) markZoomable(img);
  else img.addEventListener("load", () => markZoomable(img), { once: true });
});

// 옆 목차: 지금 읽는 제목을 강조
const tocLinks = document.querySelectorAll(".toc-side a");
if (tocLinks.length && "IntersectionObserver" in window) {
  const byId = new Map();
  tocLinks.forEach((a) => byId.set(decodeURIComponent(a.hash.slice(1)), a));
  const headings = [...byId.keys()].map((id) => document.getElementById(id)).filter(Boolean);
  const visible = new Set();
  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((e) => (e.isIntersecting ? visible.add(e.target) : visible.delete(e.target)));
      const current = headings.find((h) => visible.has(h));
      if (!current) return;
      tocLinks.forEach((a) => a.classList.remove("active"));
      byId.get(current.id)?.classList.add("active");
    },
    { rootMargin: "-80px 0px -65% 0px" }
  );
  headings.forEach((h) => observer.observe(h));
}
