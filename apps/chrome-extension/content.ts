(() => {
  const w = window as any;
  w.jhhy?.disconnect();
  let last = "";
  function read() {
    const type =
      location.hostname === "127.0.0.1"
        ? document.body.dataset.type
        : location.hostname === "web.whatsapp.com"
          ? "whatsapp"
          : location.hostname === "business.facebook.com"
            ? "business"
            : location.pathname.includes("marketplace")
              ? "market"
              : "messenger";
    const selector: string = (
      {
        business: '[role="main"] [role="log"]',
        market: '[role="dialog"] [role="grid"]',
        messenger: '[role="main"] [role="grid"]',
      } as any
    )[type || ""];
    const visible = (e: Element) => {
      let r = e.getBoundingClientRect();
      return (
        r.height > 0 &&
        r.width > 0 &&
        r.top >= 0 &&
        r.bottom <= innerHeight &&
        r.left >= 0 &&
        r.right <= innerWidth &&
        getComputedStyle(e).visibility === "visible"
      );
    };
    if (type === "whatsapp") {
      const root = document.querySelector("#main");
      const name = root
        ?.querySelector("header span[title]")
        ?.getAttribute("title");
      if (!root || !name) return null;
      const rows = Array.from(root.querySelectorAll("[data-id]")).filter(
        visible,
      );
      const messages = [],
        seen = new Set<string>();
      for (const row of rows) {
        const mid = row.getAttribute("data-id") || "",
          block = row.querySelector("[data-pre-plain-text]");
        if (!block) continue;
        const direction = mid.split("_")[0],
          out = direction === "true";
        if (
          !["true", "false"].includes(direction) ||
          row.matches(out ? ".message-in" : ".message-out")
        )
          return null;
        const body = block.querySelector("span.selectable-text,[dir=auto]");
        if (!body || !visible(body)) continue;
        const text = (body as HTMLElement).innerText.trim();
        if (!text || seen.has(mid)) continue;
        seen.add(mid);
        const time =
          block
            .getAttribute("data-pre-plain-text")
            ?.match(/\[([^\]]+)\]/)?.[1] || "";
        messages.push({ mid, text, time, out });
      }
      const peers = new Set(messages.map((m) => m.mid.split("_")[1]));
      if (peers.size !== 1 || Array.from(peers)[0]?.includes("@g.us"))
        return null;
      return { name, url: location.href, messages };
    }
    const roots = Array.from(document.querySelectorAll(selector)).filter(
      visible,
    );
    if (roots.length !== 1) return null;
    let root = roots[0],
      name = root.getAttribute("aria-label");
    if (!name) return null;
    const rows = Array.from(
      root.querySelectorAll("[role=row],[role=listitem]"),
    ).filter(visible);
    const seen = new Set(),
      messages = [];
    for (let row of rows) {
      let label = row.getAttribute("aria-label") || "",
        out = /^(You|你)[:：]/.test(label),
        text = (row as HTMLElement).innerText.trim(),
        time = row.querySelector("time")?.dateTime || "";
      if (
        !text ||
        (!out &&
          !label.startsWith(name + ":") &&
          !label.startsWith(name + "："))
      )
        return null;
      const mid =
        row.getAttribute("data-message-id") ||
        JSON.stringify([text, time, out]);
      if (!seen.has(mid)) {
        messages.push({ mid, text, time, out });
        seen.add(mid);
      }
    }
    return messages.length ? { name, url: location.href, messages } : null;
  }
  function update() {
    const data =
        document.hidden && location.hostname !== "127.0.0.1" ? null : read(),
      v = JSON.stringify(data);
    if (v !== last) {
      last = v;
      chrome.runtime.sendMessage({ type: "snapshot", data }).catch(() => {});
    }
  }
  const obs = new MutationObserver(update);
  w.jhhy = {
    read,
    disconnect() {
      obs.disconnect();
      window.removeEventListener("scroll", update, true);
      document.removeEventListener("visibilitychange", update);
      delete w.jhhy;
    },
  };
  obs.observe(document.body, {
    childList: true,
    subtree: true,
    characterData: true,
    attributes: true,
    attributeFilter: ["aria-label", "role", "title", "data-id"],
  });
  window.addEventListener("scroll", update, true);
  document.addEventListener("visibilitychange", update);
  update();
})();
