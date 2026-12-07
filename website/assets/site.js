"use strict";

const get = (id) => document.getElementById(id);

function selectText(target) {
  if (target instanceof HTMLTextAreaElement) {
    target.focus();
    target.select();
    return;
  }
  const selection = window.getSelection();
  if (!selection) return;
  const range = document.createRange();
  range.selectNodeContents(target);
  selection.removeAllRanges();
  selection.addRange(range);
}

async function copyToClipboard(target) {
  const content = target instanceof HTMLTextAreaElement ? target.value : target.textContent;
  if (navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(content);
      return true;
    } catch {
      // Continue with copy support for older browsers and restricted clipboard contexts.
    }
  }
  const previousFocus = document.activeElement;
  const clipboardField = document.createElement("textarea");
  clipboardField.value = content;
  clipboardField.setAttribute("readonly", "");
  clipboardField.className = "sr-only";
  document.body.append(clipboardField);
  clipboardField.select();
  let copied = false;
  try {
    copied = document.execCommand("copy");
  } finally {
    clipboardField.remove();
    previousFocus?.focus({ preventScroll: true });
  }
  if (!copied) selectText(target);
  return copied;
}

function downloadText(content, filename) {
  const url = URL.createObjectURL(new Blob([content], { type: "text/plain;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.append(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 2000);
}

for (const link of document.querySelectorAll("[data-download-text]")) {
  const content = get(link.dataset.downloadText);
  if (!content) continue;
  link.addEventListener("click", (event) => {
    event.preventDefault();
    downloadText(content.textContent + "\n", link.download);
  });
}

const feedback = get("copy-feedback");
for (const button of document.querySelectorAll("[data-copy]")) {
  const target = get(button.dataset.copy);
  if (!target) continue;
  button.hidden = false;
  const label = button.textContent;
  let reset;
  button.addEventListener("click", async () => {
    let copied = false;
    try {
      copied = await copyToClipboard(target);
    } catch {
      selectText(target);
    }
    button.textContent = copied ? "已复制" : "请手动复制";
    feedback.textContent = button.textContent;
    window.clearTimeout(reset);
    reset = window.setTimeout(() => {
      button.textContent = label;
      feedback.textContent = "";
    }, 2400);
  });
}

function openLinkedPrompt() {
  const prompt = get(window.location.hash.slice(1));
  const details = prompt?.matches(".prompt-card") ? prompt.querySelector("details") : null;
  if (details) details.open = true;
}
window.addEventListener("hashchange", openLinkedPrompt);
openLinkedPrompt();

function setupFilters(filters) {
  const search = get("tool-search");
  const category = get("tool-category");
  const count = get("tool-count");
  const cards = Array.from(document.querySelectorAll(".tool-card"));
  const normalize = (value) => value.normalize("NFKC").toLocaleLowerCase("zh-CN").trim();
  function update() {
    const terms = normalize(search.value).split(/\s+/u).filter(Boolean);
    let matches = 0;
    for (const card of cards) {
      const sameCategory = !category.value || card.dataset.category === category.value;
      const haystack = normalize(card.textContent);
      const visible = sameCategory && terms.every((term) => haystack.includes(term));
      card.hidden = !visible;
      if (visible) matches += 1;
    }
    count.textContent = matches ? "显示 " + matches + " / " + cards.length + " 个 Skill" : "没有匹配的 Skill。试试缩短关键词或重置筛选。";
  }
  search.addEventListener("input", update);
  category.addEventListener("change", update);
  get("tool-reset").addEventListener("click", () => {
    search.value = "";
    category.value = "";
    update();
    search.focus();
  });
  filters.hidden = false;
  update();
}

const filters = get("tool-filters");
if (filters) setupFilters(filters);

const briefWorkflows = {
  product: "列出真实界面、可见操作、和结果证据。先完成分镜并审核素材，再安排渲染。",
  manim: "把概念拆成三个连续的画面，固定颜色语义。输出单场低清预览和文字检查项。",
  screencast: "用时间码标出真实操作与结果，写出粗剪顺序和字幕。核对竖屏安全区。",
  react: "列出知识卡、时长和动画状态。先做静态画面，再用可重放的时间轴录制。",
  cinematic: "为每个镜头写清视觉锚点、素材与许可、起止帧和验收。先审阅低成本预览。",
};

function setupBrief(form) {
  const kind = get("brief-kind");
  const audience = get("brief-audience");
  const goal = get("brief-goal");
  const output = get("brief-output");
  const status = get("brief-status");
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const empty = [audience, goal].find((field) => !field.value.trim());
    if (empty) {
      status.textContent = "请输入观众和你希望观众看懂的结果。";
      empty.focus();
      return;
    }
    output.value = [
      "视频制作简报｜" + kind.selectedOptions[0].textContent,
      "",
      "观众：" + audience.value.trim(),
      "看完要懂什么：" + goal.value.trim(),
      "目标画幅：" + get("brief-format").value,
      "目标时长：" + get("brief-duration").value + " 秒",
      "可公开素材：" + (get("brief-assets").value.trim() || "待补充素材文件、出处和许可"),
      "",
      "建议先做：" + briefWorkflows[kind.value],
      "交付：镜头及证据表、低清预览、最终文件、导出验收记录。",
      "待确认：尚缺的素材、可公开权限、所需运行环境与成本。",
    ].join("\n");
    get("brief-result").hidden = false;
    status.textContent = "简报已生成，可以编辑、复制或下载。";
    output.focus();
  });
  get("brief-download").addEventListener("click", () => {
    downloadText(output.value + "\n", "andy-video-brief.txt");
  });
  form.hidden = false;
}

const brief = get("brief-form");
if (brief) setupBrief(brief);
