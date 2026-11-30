function init() {
  $ui.register((ctx) => {
    const requests = new Map();
    const inserted = new Map();
    function clean(x) { return typeof x === "string" ? x.trim() : ""; }
    function names(values) {
      return [...new Set(values.map(clean).filter(Boolean))];
    }
    async function get(id) {
      if (!requests.has(id)) {
        if (requests.size >= 30) requests.clear();
        requests.set(id, (async () => {
          const res = await ctx.fetch("https://shikimori.io/api/animes/" + id, {
            headers: {"User-Agent":"Marmellad-Anime/0.4 (personal metadata lookup)", "Accept":"application/json"}
          });
          const d = res.json();
          if (Number(d.myanimelist_id || d.id) !== id) throw new Error("MAL ID mismatch");
          return d;
        })());
      }
      try { return await requests.get(id); }
      catch (e) { requests.delete(id); throw e; }
    }
    ctx.dom.observe("[data-anime-entry-page]", async (els) => {
      const page = els[0];
      if (!page) return;
      let media;
      try { media = JSON.parse((await page.getDataAttribute("media")) || "{}"); }
      catch (_) { return; }
      const mal = Number(media.idMal);
      if (!Number.isSafeInteger(mal) || mal <= 0) return;
      const key = String(media.id || mal);
      const current = inserted.get(key);
      const html = page.innerHTML || "";
      if (current && (current === "pending" || html.includes('id="' + current + '"'))) return;
      inserted.set(key, "pending");
      try {
        const d = await get(mal);
        const t = media.title || {};
        const titles = names([d.russian,t.native,t.english,t.romaji]);
        const studios = names(Array.isArray(d.fandubbers) ? d.fandubbers : []);
        const $ = LoadDoc(html);
        const anchor = $("[data-media-page-header-entry-details-title-container] p").attr("id") ||
          $("[data-media-page-header-entry-details-title-container] div").attr("id");
        if (!anchor) { inserted.delete(key); return; }
        const el = await ctx.dom.createElement("p");
        el.setProperty("className",["text-sm","text-[--muted]"]);
        el.setText(titles.join(" · ") + (studios.length ? " | Известные озвучки: " + studios.join(", ") : "") + " | Шикимори: каталог, не проверка наличия дорожек");
        const elId = await el.getAttribute("id");
        if (!elId) { inserted.delete(key); return; }
        ctx.dom.asElement(anchor).after(el);
        inserted.set(key,elId);
      } catch (e) { inserted.delete(key); console.log("Marmellad metadata:",String(e)); }
    }, {withInnerHTML:true,identifyChildren:true});
  });
}
