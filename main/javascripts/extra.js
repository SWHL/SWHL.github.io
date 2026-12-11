/* ==========================================
   Zensical-Wcowin 自定义脚本
   ========================================== */

function getSharePayload() {
  return {
    title: document.querySelector("h1")?.textContent?.trim() || document.title,
    url: window.location.href.split("#")[0],
  };
}

async function copyShareText(text) {
  if (navigator.clipboard && window.isSecureContext) {
    await navigator.clipboard.writeText(text);
    return;
  }

  const input = document.createElement("textarea");
  input.value = text;
  input.setAttribute("readonly", "");
  input.style.position = "fixed";
  input.style.opacity = "0";
  document.body.appendChild(input);
  input.select();
  document.execCommand("copy");
  input.remove();
}

function showShareToast(message) {
  document.querySelectorAll(".post-share-toast").forEach((toast) => toast.remove());

  const toast = document.createElement("div");
  toast.className = "post-share-toast";
  toast.textContent = message;
  document.body.appendChild(toast);

  requestAnimationFrame(() => {
    toast.classList.add("post-share-toast--visible");
  });

  setTimeout(() => {
    toast.classList.remove("post-share-toast--visible");
    setTimeout(() => toast.remove(), 200);
  }, 3000);
}

const REPO_STARS_CACHE_KEY = "swhl:repo-stars:v1";
const REPO_STARS_TTL = 30 * 60 * 1000;
const repoStarsInflight = new Map();

function readRepoStarsCache() {
  try {
    const raw = localStorage.getItem(REPO_STARS_CACHE_KEY);
    const parsed = raw ? JSON.parse(raw) : {};
    return parsed && typeof parsed === "object" ? parsed : {};
  } catch {
    return {};
  }
}

function writeRepoStarsCache(cache) {
  try {
    localStorage.setItem(REPO_STARS_CACHE_KEY, JSON.stringify(cache));
  } catch {
    // Storage may be disabled; live fetch still works.
  }
}

function formatRepoStars(count) {
  if (count >= 1000) {
    const digits = count >= 10000 ? 0 : 1;
    return `${(count / 1000).toFixed(digits)}k`;
  }
  return String(count);
}

function renderRepoStars(node, repo, label) {
  node.textContent = `★ ${label}`;
  node.title = `${repo} · GitHub Stars: ${label}`;
}

async function fetchRepoStars(repo, cache) {
  const cached = cache[repo];
  if (cached && Date.now() - cached.ts < REPO_STARS_TTL) {
    return cached.label;
  }

  if (repoStarsInflight.has(repo)) {
    return repoStarsInflight.get(repo);
  }

  const task = (async () => {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 8000);
    try {
      // Shields fetches from its own IP, avoiding GitHub API rate limits.
      const badge = await fetch(
        `https://img.shields.io/github/stars/${repo}.json`,
        { signal: controller.signal },
      );
      if (badge.ok) {
        const data = await badge.json();
        if (data.value) {
          cache[repo] = { label: String(data.value), ts: Date.now() };
          writeRepoStarsCache(cache);
          return cache[repo].label;
        }
      }

      const response = await fetch(`https://api.github.com/repos/${repo}`, {
        headers: { Accept: "application/vnd.github+json" },
        signal: controller.signal,
      });
      if (!response.ok) {
        throw new Error(`GitHub API ${response.status}`);
      }
      const data = await response.json();
      if (typeof data.stargazers_count !== "number") {
        throw new Error("Missing stargazers_count");
      }
      cache[repo] = {
        label: formatRepoStars(data.stargazers_count),
        ts: Date.now(),
      };
      writeRepoStarsCache(cache);
      return cache[repo].label;
    } finally {
      clearTimeout(timeout);
      repoStarsInflight.delete(repo);
    }
  })();

  repoStarsInflight.set(repo, task);
  return task;
}

function setupRepoStars() {
  const nodes = document.querySelectorAll("[data-repo-stars]");
  if (!nodes.length) {
    return;
  }

  const cache = readRepoStarsCache();

  nodes.forEach((node) => {
    const repo = node.dataset.repoStars;
    if (!repo) {
      return;
    }
    const cached = cache[repo];
    if (cached && Date.now() - cached.ts < REPO_STARS_TTL) {
      renderRepoStars(node, repo, cached.label);
    } else {
      node.textContent = "★ …";
    }
  });

  Promise.allSettled(
    Array.from(nodes).map(async (node) => {
      const repo = node.dataset.repoStars;
      if (!repo) {
        return;
      }
      try {
        const count = await fetchRepoStars(repo, cache);
        renderRepoStars(node, repo, count);
      } catch {
        if (!cache[repo]) {
          node.textContent = "★ —";
          node.title = "Star 数获取失败";
        }
      }
    }),
  );
}

function setupPostShare() {
  const container = document.querySelector(".post-share");
  if (!container) {
    return;
  }

  const payload = getSharePayload();
  const shareText = `${payload.title}\n${payload.url}`;
  const xLink = container.querySelector("[data-share-x]");

  if (xLink) {
    const params = new URLSearchParams({
      text: payload.title,
      url: payload.url,
    });
    xLink.href = `https://twitter.com/intent/tweet?${params.toString()}`;
  }

  const weiboLink = container.querySelector("[data-share-weibo]");
  if (weiboLink) {
    const params = new URLSearchParams({
      title: payload.title,
      url: payload.url,
    });
    weiboLink.href = `https://service.weibo.com/share/share.php?${params.toString()}`;
  }

  container.querySelectorAll("[data-share-wechat]").forEach((button) => {
    button.addEventListener("click", async () => {
      try {
        await copyShareText(shareText);
        showShareToast("标题和链接已复制，请前往微信或公众号后台粘贴分享。");
      } catch (error) {
        showShareToast("复制失败，请手动复制地址栏链接。");
      }
    });
  });
}

// 即时导航兼容
document$.subscribe(function () {
  setupPostShare();
  setupRepoStars();
});
