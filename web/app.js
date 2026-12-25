(() => {
  "use strict";

  const data = window.POLAR_KG_DATA;
  if (!data) return;

  const i18n = data.i18n || {};
  const root = document.documentElement;
  const byId = new Map(data.concepts.map(item => [item.id, item]));
  const sourceById = new Map(data.sources.map(item => [item.id, item]));
  const sourceByDoi = new Map(data.sources.map(item => [item.doi.toLowerCase(), item]));
  const sourceScopes = source => source.geographic_scopes || source.poles || [];
  const fullTextLevels = new Set(["full_text_extracts", "publisher_full_text_extracts"]);
  const abstractLevels = new Set(["abstract", "publisher_abstract"]);
  const evidenceTier = source => source.curation?.evidence_tier
    || (fullTextLevels.has(source.curation?.access_level) ? "full_text"
      : abstractLevels.has(source.curation?.access_level) ? "abstract_only" : "limited");
  const isFullText = source => evidenceTier(source) === "full_text";
  const isAbstractOnly = source => evidenceTier(source) === "abstract_only";
  const reviewTiers = ["", "full_text", "abstract_only", "limited"];
  const reviewKinds = ["all", "new", "upgraded"];
  const reviewReleases = new Map((data.review_releases || []).map(release => {
    const all = [...release.new, ...release.upgraded];
    return [release.version, {...release, all, memberships: Object.fromEntries(
      Object.entries({all, new: release.new, upgraded: release.upgraded}).map(([kind, items]) => [kind, new Set(items)])
    )}];
  }));
  const validReviewKind = kind => reviewKinds.includes(kind) ? kind : "all";
  // Editorial entry points, not new scientific records. Titles, years and
  // access levels still come from the canonical profile on every rebuild.
  const plateSources = {
    ice: "src:fl-utqiagvik-bottom-ice-filter-time-series",
    water: "src:fl-mirai-western-arctic-freshwater-microplankton",
    seafloor: "src:fl-jiaolong-f3-vertical-methane-cycling",
  };
  const coverageViews = {
    arctic: {pole: "Arctic", label: "region_arctic"},
    antarctic: {pole: "Antarctic", label: "region_antarctic"},
    scs: {collection: "scs-cold-seeps", label: "region_scs"},
    global: {collection: "global-cold-seeps", label: "region_global"},
  };
  const hasView = (source, view) => (!view.pole || sourceScopes(source).includes(view.pole))
    && (!view.collection || (source.collections || [source.collection]).includes(view.collection));
  const sourceTags = (source, field) => source.collection_tags?.[els.collectionFilter.value]?.[field] || source[field] || [];
  const taxonomyLabel = (group, id) => {
    const entry = (data.taxonomy?.[group] || []).find(item => item.id === id);
    return entry ? (isChinese() ? entry.zh : entry.label) : id;
  };
  // The page carries each discovery index's summary; its records arrive with the index
  // (on demand when published, inline in the offline copy).
  const fieldLibrary = data.field_library || {fields: [], facets: {}};
  let fieldPapers = [];
  const FIELD_LIBRARY_ROW_LIMIT = 80;
  const PAPER_PAGE_SIZE = 48;
  const MAX_COMPARE = 3;
  const comparisonKey = "polar-atlas-comparison";
  const FIELD_TIER_ORDER = ["classic", "recent", "foundation", "baseline"];
  let fieldLibraryLimit = FIELD_LIBRARY_ROW_LIMIT;
  const fieldName = field => isChinese() ? field.zh : field.label;
  const facetName = id => (isChinese() ? fieldLibrary.facets?.[id]?.zh : fieldLibrary.facets?.[id]?.label) || id;
  const claimsBySource = new Map();
  data.claims.forEach(claim => {
    if (!claimsBySource.has(claim.source_id)) claimsBySource.set(claim.source_id, []);
    claimsBySource.get(claim.source_id).push(claim);
  });

  const state = {
    selectedSource: null,
    conceptFocus: null,
    mode: "papers",
    fullText: false,
    evidenceTier: "",
    releaseFilter: null,
    releaseVersion: reviewReleases.keys().next().value,
    releaseKind: "all",
    paperLimit: PAPER_PAGE_SIZE,
    sortChosen: false,
    pinned: [],
    timelineTopic: "view",
    timelineYear: "",
    relatedConcept: "",
    habitat: "ice",
    commandOpen: false,
    commandIndex: 0,
    commandMatches: [],
    returnFocus: null,
  };

  const ids = [
    "fieldPlate", "plateStudyMeta", "plateStudyLink", "seepLibraryPanel",
    "updates", "reviewReleaseSelect", "reviewReleaseCounts", "reviewReleaseMeta", "reviewReleaseList",
    "reviewReleaseStatus", "browseReviewRelease", "exportReviewRelease", "shareReviewRelease",
    "statSources", "statReviewed", "explorerSummary", "discoverySummary", "searchInput", "domainFilter",
    "folioSearch", "folioQuery", "startCurated",
    "startFullText", "startAbstractOnly", "statAbstractOnly", "reviewStamp", "coverageGrid", "fullTextFilter", "evidenceTierFilter", "curatedSort",
    "deskStage", "paperPanel", "graphPanel", "comparePanel", "compareBody", "compareCount", "coveragePanel", "coverageBody", "timelinePanel", "timelineBody", "timelineTopic", "relatedPanel", "relatedBody", "relatedConcept", "exportBibtex", "exportReferences", "copyViewLink", "searchNote",
    "appShell", "resultsPanel", "resultsBlock", "resultsDock", "discovery",
    "poleFilter", "collectionFilter", "compartmentFilter", "topicFilter", "siteFilter", "yearFilter", "evidenceFilter", "resetFilters", "sourceCount", "sourceList",
    "graphSvg", "graphTitle", "graphSubtitle", "graphNote", "graphScrollHint", "overviewButton", "conceptFocus",
    "detailBody", "freshness", "toast", "explorer", "openSiteSearch", "metaDescription", "activeFilterBar",
    "activeFilterChips", "clearAllFilters", "openCommand", "commandScrim", "commandDialog",
    "commandInput", "commandResults", "commandPreview",
    "libraryCollection", "librarySearch", "libraryCompartment", "libraryTopic", "librarySite", "libraryPriority", "libraryReview", "libraryCount", "libraryRows", "libraryWindow", "libraryTitle", "libraryDownload", "libraryReviewExport", "libraryProfiles", "libraryRefs",
    "fieldLibraryPanel", "fieldLibraryField", "fieldLibrarySearch", "fieldLibraryTier", "fieldLibraryFacet", "fieldLibraryStatus", "fieldLibrarySort", "fieldLibraryRows", "fieldLibraryCount", "fieldLibraryWindow", "fieldLibraryAsOf",
    "fieldLibraryMore",
  ];
  const els = Object.fromEntries(ids.map(id => [id, document.getElementById(id)]));
  const graphViewport = els.graphSvg.parentElement;
  const updateGraphHint = () => { els.graphScrollHint.hidden = graphViewport.scrollWidth <= graphViewport.clientWidth + 1; };
  const updateComparisonHint = () => {
    if (els.comparePanel.hidden) return;
    const wrap = els.compareBody.querySelector(".comparison-table-wrap");
    const hint = els.compareBody.querySelector(".compare-hint");
    if (!wrap || !hint) return;
    const overflows = wrap.scrollWidth > wrap.clientWidth + 1;
    hint.hidden = state.pinned.length > 1 && !overflows;
    wrap.tabIndex = overflows ? 0 : -1;
  };
  const themeButtons = [...document.querySelectorAll("[data-theme-choice]")];
  const languageButtons = [...document.querySelectorAll("[data-language-choice]")];
  const modeButtons = [...document.querySelectorAll("[data-desk-mode]")];
  const habitatButtons = [...document.querySelectorAll("[data-habitat-choice]")];
  const indexButtons = [...document.querySelectorAll("[data-index]")];
  const reviewKindButtons = [...document.querySelectorAll("[data-review-kind]")];
  const systemPreference = window.matchMedia("(prefers-color-scheme: dark)");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  let globe;
  const jump = (element, {smooth = true, focus = false} = {}) => {
    if (focus) element.focus({preventScroll: true});
    element.scrollIntoView({block: "start", behavior: smooth && !reducedMotion.matches ? "smooth" : "instant"});
  };

  const escapeHTML = value => String(value ?? "").replace(/[&<>'"]/g, character => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;",
  }[character]));
  const uniq = values => [...new Set(values.filter(Boolean))];
  const isChinese = () => root.dataset.language === "zh-CN";
  const locale = () => isChinese() ? "zh-CN" : "en";
  const number = value => value.toLocaleString(locale());
  const viewDate = day => new Intl.DateTimeFormat(locale(), {dateStyle: "medium", timeZone: "UTC"})
    .format(new Date(day + "T12:00:00Z"));
  const reviewDate = source => source?.curation?.last_verified || "";
  const byReviewDate = (a, b) => reviewDate(b).localeCompare(reviewDate(a)) || b.year - a.year || a.doi.localeCompare(b.doi);
  const recentFullText = data.sources.filter(isFullText).sort(byReviewDate);

  function t(key, values = {}) {
    const language = root.dataset.language || "en";
    let text = i18n.ui?.[language]?.[key] ?? i18n.ui?.en?.[key] ?? key;
    Object.entries(values).forEach(([name, value]) => {
      text = String(text).replaceAll(`{${name}}`, value);
    });
    return text;
  }

  function mappedLabel(group, value) {
    if (isChinese() && group === "poles") {
      const region = data.concepts.find(item => item.type === "Region" && item.label === value);
      if (region) return i18n.concepts?.[region.id]?.label || value;
    }
    if (!isChinese()) {
      if (["evidence", "confidence"].includes(group)) return String(value).replace(/^./, char => char.toUpperCase());
      if (group === "predicates") return String(value).replaceAll("_", " ");
      return value;
    }
    return i18n.labels?.[group]?.[value] || value;
  }

  const translatedSource = source => i18n.sources?.[source.id] || {};
  const translatedClaim = claim => i18n.claims?.[claim.id] || {};
  const sourceTitle = source => isChinese() ? (translatedSource(source).title || source.title) : source.title;
  const labelFor = id => {
    if (sourceById.has(id)) return sourceTitle(sourceById.get(id));
    if (isChinese() && i18n.concepts?.[id]?.label) return i18n.concepts[id].label;
    return byId.get(id)?.label || id;
  };

  function sourceView(source) {
    const translation = translatedSource(source);
    const profile = source.study_profile || {};
    const translatedProfile = translation.study_profile || {};
    if (!isChinese()) {
      return {
        title: source.title,
        studyType: source.study_type,
        profile,
        findings: source.key_findings || [],
        limitations: source.limitations || [],
        citeFor: source.cite_for || [],
        doNotOvercite: source.do_not_overcite || [],
        curationBasis: source.curation?.basis || "",
      };
    }
    return {
      title: translation.title || source.title,
      studyType: translation.study_type || source.study_type,
      profile: {...profile, ...translatedProfile},
      findings: translation.key_findings || source.key_findings || [],
      limitations: translation.limitations || source.limitations || [],
      citeFor: translation.cite_for || source.cite_for || [],
      doNotOvercite: translation.do_not_overcite || source.do_not_overcite || [],
      curationBasis: translation.curation_basis || source.curation?.basis || "",
    };
  }

  function claimView(claim) {
    const translation = translatedClaim(claim);
    if (!isChinese()) return claim;
    return {
      ...claim,
      statement: translation.statement || claim.statement,
      scope: translation.scope || claim.scope,
      evidence_basis: translation.evidence_basis || claim.evidence_basis,
      locator: translation.locator || claim.locator,
      confidence_note: translation.confidence_note || claim.confidence_note,
    };
  }

  function applyStaticTranslations() {
    root.lang = root.dataset.language;
    document.title = t("site_title");
    els.metaDescription?.setAttribute("content", t("meta_description"));
    document.querySelectorAll("[data-i18n]").forEach(element => {
      element.textContent = t(element.dataset.i18n);
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach(element => {
      element.setAttribute("placeholder", t(element.dataset.i18nPlaceholder));
    });
    document.querySelectorAll("[data-i18n-aria]").forEach(element => {
      element.setAttribute("aria-label", t(element.dataset.i18nAria));
    });
    document.querySelectorAll("[data-i18n-title]").forEach(element => {
      element.setAttribute("title", t(element.dataset.i18nTitle));
    });
    if (typeof labelThemeButtons === "function") labelThemeButtons();
    languageButtons.forEach(button => {
      button.setAttribute("aria-pressed", String(button.dataset.languageChoice === root.dataset.language));
      button.setAttribute("aria-label", t(button.dataset.languageChoice === "en" ? "english" : "chinese"));
    });
  }

  // On narrow screens only the active theme button shows, and it steps to the next theme.
  const THEME_ORDER = ["system", "light", "dark"];
  const compactTheme = matchMedia("(max-width: 480px)");
  function labelThemeButtons() {
    themeButtons.forEach(button => {
      const name = t(button.dataset.themeChoice);
      const label = compactTheme.matches ? t("theme_compact", {mode: name}) : name;
      button.setAttribute("aria-label", label);
      button.setAttribute("title", label);
    });
  }

  function applyTheme(mode, {persist = true} = {}) {
    root.dataset.theme = mode;
    root.dataset.scheme = mode === "system" ? (systemPreference.matches ? "dark" : "light") : mode;
    themeButtons.forEach(button => button.setAttribute("aria-pressed", String(button.dataset.themeChoice === mode)));
    labelThemeButtons();
    if (persist) {
      try { localStorage.setItem("polar-atlas-theme", mode); } catch (_) {}
    }
  }

  function setLanguage(language, {persist = true} = {}) {
    if (!["en", "zh-CN"].includes(language)) return;
    els.toast.classList.remove("visible");
    root.dataset.language = language;
    root.lang = language;
    if (persist) {
      try { localStorage.setItem("polar-atlas-language", language); } catch (_) {}
      const url = new URL(location.href);
      if (url.searchParams.has("lang")) {
        url.searchParams.set("lang", language);
        history.replaceState(null, "", url);
      }
    }
    applyStaticTranslations();
    populateControls();
    renderStats();
    renderReviewLog();
    globe?.localize();
    render();
    renderLibrary();
    renderFieldLibrary();
    if (state.commandOpen) renderCommand();
  }

  const allProfileConcepts = source => uniq([
    ...(source.expedition_ids || []),
    ...(source.study_profile.habitats || []),
    ...(source.study_profile.methods || []),
    ...(source.study_profile.focal_taxa || []),
    ...(source.study_profile.focal_processes || []),
    ...(source.study_profile.environmental_drivers || []),
  ]);

  const sourceConcepts = source => uniq([
    ...allProfileConcepts(source),
    ...(claimsBySource.get(source.id) || []).flatMap(claim => [claim.subject, claim.object]).filter(id => !id.startsWith("src:")),
  ]);

  // ---- Search ----------------------------------------------------------------
  // Text is folded (case, accents, dashes, punctuation) so "sea-ice" and "Sea ice"
  // compare equal. Earlier query words must match whole words (or simple plurals);
  // the last word may be a prefix because people are still typing it.
  const CJK = /[぀-ヿ㐀-鿿豈-﫿]/;
  const WORD = "[\\p{L}\\p{N}]";
  const STOP_WORDS = new Set(["a", "an", "and", "as", "at", "by", "for", "from", "in", "into", "is", "of", "on", "or", "the", "to", "with"]);
  const SEARCH_WEIGHTS = [8, 6, 4, 2, 1]; // title, identifiers and authors, concepts, findings, other profile text
  const foldText = value => String(value ?? "").normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu, " ").trim();
  const escapeRegExp = value => value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const sourceIndexById = new Map(data.sources.map((source, index) => [source.id, index]));
  const plainStrings = (value, out = []) => {
    if (typeof value === "string") out.push(value);
    else if (Array.isArray(value)) value.forEach(item => plainStrings(item, out));
    else if (value && typeof value === "object") Object.entries(value).forEach(([key, item]) => { if (!key.startsWith("_")) plainStrings(item, out); });
    return out;
  };
  // Plural and singular forms, so "seeps" finds "seep" and "virus" finds "viruses".
  const wordForms = token => {
    const forms = new Set([token, token + "s", token + "es"]);
    if (token.length >= 5 && token.endsWith("ies")) forms.add(token.slice(0, -3) + "y");
    if (token.length >= 5 && token.endsWith("es")) forms.add(token.slice(0, -2));
    if (token.length >= 4 && token.endsWith("s") && !token.endsWith("ss")) forms.add(token.slice(0, -1));
    return [...forms];
  };

  let searchIndex = null;
  function buildSearchIndex() {
    const vocabulary = new Map(); // word -> number of papers containing it
    const docs = data.sources.map(source => {
      const translation = translatedSource(source);
      const claims = claimsBySource.get(source.id) || [];
      const profile = source.study_profile || {};
      const conceptIds = uniq([...(source.regions || []), ...sourceConcepts(source)]);
      const fields = [
        [source.title, translation.title],
        [source.doi, source.citation_key, source.bibliographic.authors.join(" "), source.bibliographic.journal, String(source.year)],
        [...source.domains.flatMap(domain => [domain, i18n.labels?.domains?.[domain]]),
          ...conceptIds.flatMap(id => [byId.get(id)?.label || id, i18n.concepts?.[id]?.label])],
        [...(source.key_findings || []), ...claims.map(claim => claim.statement), ...plainStrings(translation.key_findings),
          ...claims.flatMap(claim => plainStrings(translatedClaim(claim).statement))],
        [source.study_type, profile.spatial_scope, profile.temporal_scope, profile.sample_design, ...(profile.measured_or_derived || []),
          ...(source.limitations || []), ...(source.cite_for || []), ...(source.do_not_overcite || []), source.curation?.basis,
          ...claims.flatMap(claim => [claim.scope, claim.evidence_basis, claim.locator]),
          ...plainStrings({...translation, title: undefined, key_findings: undefined}),
          ...claims.flatMap(claim => plainStrings({...translatedClaim(claim), statement: undefined}))],
      ].map(parts => foldText(parts.filter(Boolean).join(" ")));
      new Set(fields.join(" ").split(" ")).forEach(word => { if (word) vocabulary.set(word, (vocabulary.get(word) || 0) + 1); });
      return fields.map(text => " " + text + " "); // padded for whole-word checks
    });
    // Each synonym group also accepts its linked concept's English and Chinese labels.
    const groups = (data.search_synonyms || []).map(group => {
      const variants = new Set(group.variants.map(foldText));
      if (group.concept) [byId.get(group.concept)?.label, i18n.concepts?.[group.concept]?.label].forEach(label => label && variants.add(foldText(label)));
      const conceptDocs = new Set();
      if (group.concept) data.sources.forEach((source, index) => { if (sourceConcepts(source).includes(group.concept)) conceptDocs.add(index); });
      return {variants: [...variants].filter(Boolean), shown: group.variants, concept: group.concept, conceptDocs};
    });
    const variantIndex = new Map();
    groups.forEach(group => group.variants.forEach(variant => { if (!variantIndex.has(variant)) variantIndex.set(variant, group); }));
    const longestVariant = Math.max(1, ...[...variantIndex.keys()].map(variant => variant.split(" ").length));
    return {docs, vocabulary: [...vocabulary.keys()].sort(), docFrequency: vocabulary, groups, variantIndex, longestVariant};
  }

  // Bounded Damerau–Levenshtein distance; returns limit + 1 once it is exceeded.
  function editDistance(a, b, limit) {
    if (Math.abs(a.length - b.length) > limit) return limit + 1;
    let previous2 = null, previous = Array.from({length: b.length + 1}, (_, j) => j);
    for (let i = 1; i <= a.length; i++) {
      const current = [i];
      let rowMin = i;
      for (let j = 1; j <= b.length; j++) {
        const cost = a[i - 1] === b[j - 1] ? 0 : 1;
        let value = Math.min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost);
        if (previous2 && i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) value = Math.min(value, previous2[j - 2] + 1);
        current[j] = value;
        rowMin = Math.min(rowMin, value);
      }
      if (rowMin > limit) return limit + 1;
      previous2 = previous;
      previous = current;
    }
    return previous[b.length];
  }

  function vocabularyHas(index, word, prefix) {
    const words = index.vocabulary;
    let low = 0, high = words.length;
    while (low < high) { const mid = (low + high) >> 1; if (words[mid] < word) low = mid + 1; else high = mid; }
    return low < words.length && (prefix ? words[low].startsWith(word) : words[low] === word);
  }

  // Only a word that matches nothing at all is corrected, so real terms that differ
  // by one letter (nitrate and nitrite, sulfate and sulfite) never stand in for each other.
  function correction(index, token) {
    if (token.length < 4 || CJK.test(token) || /\d/.test(token)) return [];
    const limit = token.length >= 8 ? 2 : 1;
    let best = limit + 1, found = [];
    for (const word of index.vocabulary) {
      if (Math.abs(word.length - token.length) > limit || /\d/.test(word)) continue;
      const distance = editDistance(token, word, limit);
      if (distance < best) { best = distance; found = [word]; } else if (distance === best) found.push(word);
    }
    return best > limit ? [] : found.sort((a, b) => index.docFrequency.get(b) - index.docFrequency.get(a)).slice(0, 3);
  }

  // A clause checks one padded field. Returns match quality between 0 and 1.
  function clauseQuality(clause, text) {
    if (clause.kind === "cjk") return text.includes(clause.text) ? 1 : 0;
    if (clause.kind === "phrase") return text.includes(" " + clause.text) ? 1 : 0;
    if (clause.kind === "word") {
      if (text.includes(" " + clause.text + " ")) return 1;
      if (clause.forms.some(form => text.includes(" " + form + " "))) return 0.9;
      if (clause.prefix && text.includes(" " + clause.text)) return 0.8;
      // A corrected last word keeps prefix matching, like the word it replaces.
      if (clause.fuzzy.some(word => text.includes(" " + word + (clause.prefix ? "" : " ")))) return 0.55;
      return 0;
    }
    // Synonym group: the typed variant counts fully, the others slightly less.
    let best = 0;
    for (const variant of clause.group.variants) {
      const quality = CJK.test(variant) ? (text.includes(variant) ? 1 : 0)
        : variant.includes(" ") ? (text.includes(" " + variant) ? 1 : 0)
        : variant.length <= 4 ? (text.includes(" " + variant + " ") ? 1 : 0)
        : (text.includes(" " + variant) ? 1 : 0);
      if (quality) best = Math.max(best, variant === clause.text ? 1 : 0.85);
    }
    return best;
  }

  function highlightPattern(clauses) {
    const parts = [];
    const asPhrase = text => text.split(" ").map(escapeRegExp).join("[^\\p{L}\\p{N}]+");
    for (const clause of clauses) {
      if (clause.kind === "cjk") parts.push(escapeRegExp(clause.text));
      else if (clause.kind === "phrase") parts.push(`(?<!${WORD})${asPhrase(clause.text)}${WORD}*`);
      else if (clause.kind === "word") {
        parts.push(`(?<!${WORD})(?:${[...clause.forms, ...clause.fuzzy].map(escapeRegExp).join("|")})(?!${WORD})`);
        if (clause.prefix) [clause.text, ...clause.fuzzy].forEach(word => parts.push(`(?<!${WORD})${escapeRegExp(word)}${WORD}*`));
      } else {
        for (const variant of clause.group.variants) {
          if (CJK.test(variant)) parts.push(escapeRegExp(variant));
          else if (variant.length <= 4 && !variant.includes(" ")) parts.push(`(?<!${WORD})${escapeRegExp(variant)}(?!${WORD})`);
          else parts.push(`(?<!${WORD})${asPhrase(variant)}${WORD}*`);
        }
      }
    }
    return parts.length ? new RegExp(parts.sort((a, b) => b.length - a.length).join("|"), "giu") : null;
  }

  // Parse a query into clauses. Every clause must match; the score ranks papers.
  function parseSearch(raw) {
    const text = String(raw || "").trim();
    if (!text) return null;
    const index = searchIndex ||= buildSearchIndex();
    const doi = text.replace(/^https?:\/\/(dx\.)?doi\.org\//i, "").replace(/^doi:\s*/i, "").toLowerCase();
    if (/^10\.\d{4,9}\/\S+$/.test(doi)) {
      const scores = new Map();
      data.sources.forEach((source, i) => { if (source.doi.toLowerCase() === doi) scores.set(i, 100); });
      return {scores, pattern: new RegExp(escapeRegExp(doi), "giu"), notes: {synonyms: [], corrections: []}};
    }
    const clauses = [];
    // Quoted text stays a phrase; so do codes with short parts such as ANME-2 or 2.3.4.4b.
    let rest = text.replace(/"([^"]+)"|“([^”]+)”/g, (_, plain, curly) => {
      const phrase = foldText(plain || curly);
      if (phrase) clauses.push(CJK.test(phrase) && !phrase.includes(" ") ? {kind: "cjk", text: phrase} : {kind: "phrase", text: phrase});
      return " ";
    });
    rest = rest.replace(/[\p{L}\p{N}]+(?:[-‐–.][\p{L}\p{N}]+)+/gu, compound => {
      const folded = foldText(compound);
      if (folded.split(" ").some(part => part.length <= 2) && !index.variantIndex.has(folded)) { clauses.push({kind: "phrase", text: folded}); return " "; }
      return compound;
    });
    const tokens = foldText(rest).split(" ").filter(Boolean);
    const notes = {synonyms: [], corrections: []};
    for (let i = 0; i < tokens.length;) {
      let matched = null;
      for (let size = Math.min(index.longestVariant, tokens.length - i); size >= 1 && !matched; size--) {
        const candidate = tokens.slice(i, i + size).join(" ");
        const group = index.variantIndex.get(candidate);
        if (group) { matched = {kind: "synonym", text: candidate, group}; i += size; }
      }
      if (matched) {
        clauses.push(matched);
        notes.synonyms.push({typed: matched.text, group: matched.group});
        continue;
      }
      const token = tokens[i++];
      if (STOP_WORDS.has(token) && tokens.length > 1) continue;
      if (CJK.test(token)) { clauses.push({kind: "cjk", text: token}); continue; }
      const last = i === tokens.length;
      const clause = {kind: "word", text: token, forms: wordForms(token), prefix: last && token.length >= 3, fuzzy: []};
      const known = clause.forms.some(form => vocabularyHas(index, form, false)) || (clause.prefix && vocabularyHas(index, token, true));
      if (!known) {
        clause.fuzzy = correction(index, token);
        if (clause.fuzzy.length) notes.corrections.push({typed: token, used: clause.fuzzy});
      }
      clauses.push(clause);
    }
    if (!clauses.length) return null;
    const phrase = tokens.length > 1 ? tokens.join(" ") : "";
    const scores = new Map();
    index.docs.forEach((fields, docIndex) => {
      let total = 0;
      for (const clause of clauses) {
        let best = 0;
        fields.forEach((field, bit) => {
          const quality = clauseQuality(clause, field);
          if (quality) best = Math.max(best, SEARCH_WEIGHTS[bit] * quality);
        });
        if (!best && clause.kind === "synonym" && clause.group.conceptDocs.has(docIndex)) best = SEARCH_WEIGHTS[2] * 0.9;
        if (!best) return;
        total += best;
      }
      if (phrase) total += fields[0].includes(" " + phrase) ? 6 : fields.some(field => field.includes(" " + phrase)) ? 2 : 0;
      scores.set(docIndex, total);
    });
    return {scores, pattern: highlightPattern(clauses), notes};
  }

  let lastSearch = {raw: null, result: null};
  const currentSearch = () => {
    const raw = els.searchInput.value;
    if (lastSearch.raw !== raw) lastSearch = {raw, result: parseSearch(raw)};
    return lastSearch.result;
  };
  const searchScore = (search, source) => search?.scores.get(sourceIndexById.get(source.id)) || 0;

  function highlightText(text, pattern) {
    const value = String(text ?? "");
    if (!pattern) return escapeHTML(value);
    pattern.lastIndex = 0;
    let out = "", last = 0;
    for (const match of value.matchAll(pattern)) {
      if (!match[0]) continue;
      out += escapeHTML(value.slice(last, match.index)) + "<mark>" + escapeHTML(match[0]) + "</mark>";
      last = match.index + match[0].length;
    }
    return out + escapeHTML(value.slice(last));
  }

  // Where a paper matched, when its title alone does not show it.
  function searchSnippet(source, pattern) {
    if (!pattern) return "";
    const view = sourceView(source);
    const claims = (claimsBySource.get(source.id) || []).map(claimView);
    const texts = [...view.findings, ...claims.map(claim => claim.statement), view.profile.spatial_scope,
      view.profile.sample_design, ...view.limitations, ...view.citeFor].filter(Boolean);
    for (const text of texts) {
      pattern.lastIndex = 0;
      const match = pattern.exec(text);
      if (!match) continue;
      let start = Math.max(0, match.index - 70), end = Math.min(text.length, match.index + match[0].length + 90);
      if (start > 0) start = text.indexOf(" ", start) + 1 || start;
      if (end < text.length) end = text.lastIndexOf(" ", end) > match.index ? text.lastIndexOf(" ", end) : end;
      return (start > 0 ? "…" : "") + highlightText(text.slice(start, end), pattern) + (end < text.length ? "…" : "");
    }
    const concept = sourceConcepts(source).map(labelFor).find(label => { pattern.lastIndex = 0; return pattern.test(label); });
    return concept ? escapeHTML(t("matched_concept")) + " · " + highlightText(concept, pattern) : "";
  }

  // "Best match" follows the query unless the reader picked another order.
  function syncSortToSearch() {
    const query = els.searchInput.value.trim();
    if (!query && els.curatedSort.value === "relevance") els.curatedSort.value = "reviewed";
    else if (query && !state.sortChosen) els.curatedSort.value = "relevance";
    else if (!els.curatedSort.value) els.curatedSort.value = "reviewed";
  }

  // Say when a word was corrected or synonyms widened the search.
  function renderSearchNote() {
    const search = currentSearch();
    const notes = [];
    (search?.notes.corrections || []).forEach(item => notes.push(t("search_corrected", {typed: item.typed, used: item.used.join(" / ")})));
    const widened = uniq((search?.notes.synonyms || []).flatMap(({typed, group}) => [
      ...group.shown.filter(variant => foldText(variant) !== typed),
      ...(group.concept ? [t("search_tagged", {label: labelFor(group.concept)})] : []),
    ]));
    if (widened.length) notes.push(t("search_synonyms", {terms: widened.slice(0, 5).join(" · ")}));
    els.searchNote.textContent = notes.join(" ");
    els.searchNote.hidden = !notes.length;
  }

  // Discovery tables: the same folding, phrases and synonyms, without ranking.
  const libraryText = new Map();
  function libraryMatcher(raw) {
    const search = String(raw || "").trim();
    if (!search) return null;
    const index = searchIndex ||= buildSearchIndex();
    const clauses = [];
    let rest = search.replace(/"([^"]+)"|“([^”]+)”/g, (_, plain, curly) => { const phrase = foldText(plain || curly); if (phrase) clauses.push({kind: "phrase", text: phrase}); return " "; });
    const tokens = foldText(rest).split(" ").filter(Boolean);
    for (let i = 0; i < tokens.length;) {
      let matched = null;
      for (let size = Math.min(index.longestVariant, tokens.length - i); size >= 1 && !matched; size--) {
        const group = index.variantIndex.get(tokens.slice(i, i + size).join(" "));
        if (group) { matched = {kind: "synonym", text: tokens.slice(i, i + size).join(" "), group}; i += size; }
      }
      if (matched) { clauses.push(matched); continue; }
      const token = tokens[i++];
      if (STOP_WORDS.has(token) && tokens.length > 1) continue;
      clauses.push(CJK.test(token) ? {kind: "cjk", text: token}
        : {kind: "word", text: token, forms: wordForms(token), prefix: i === tokens.length && token.length >= 3, fuzzy: []});
    }
    return (key, parts) => {
      if (!libraryText.has(key)) libraryText.set(key, " " + foldText(parts.filter(Boolean).join(" ")) + " ");
      const text = libraryText.get(key);
      return clauses.every(clause => clauseQuality(clause, text) > 0);
    };
  }

  function replaceOptions(select, options) {
    const current = select.value;
    select.replaceChildren(...options.map(([label, value]) => new Option(label, value)));
    if (options.some(([, value]) => String(value) === current)) select.value = current;
  }

  function populateControls() {
    replaceOptions(els.reviewReleaseSelect, [...reviewReleases.values()].map(release => [
      t("updates_meta", {version: release.version, date: viewDate(release.date)}), release.version,
    ]));
    for (const [control, group, allKey] of [
      [els.collectionFilter, "collections", "all_collections"],
      [els.compartmentFilter, "compartments", "all_compartments"],
      [els.topicFilter, "topics", "all_topics"],
      [els.siteFilter, "sites", "all_sites"],
      [els.libraryCompartment, "compartments", "all_compartments"],
      [els.libraryTopic, "topics", "all_topics"],
      [els.librarySite, "sites", "all_sites"],
    ]) {
      replaceOptions(control, [[t(allKey), ""], ...(data.taxonomy?.[group] || []).map(item => [taxonomyLabel(group, item.id), item.id])]);
    }
    replaceOptions(els.libraryPriority, [[t("all_priorities"), ""], [t("microbial_priority"), "microbial"], [t("context_priority"), "context"]]);
    replaceOptions(els.libraryCollection, ["scs-cold-seeps", "global-cold-seeps"].map(id => [taxonomyLabel("collections", id), id]));
    replaceOptions(els.libraryReview, [[t("all_review_statuses"), ""], ...["curated", "awaiting_source_review", "awaiting_source_text", "screened_context", "excluded", "linked_notice", "version_check"].map(status => [t("review_" + status), status])]);
    replaceOptions(els.fieldLibraryField, fieldLibrary.fields.map(field => [`${fieldName(field)} (${FIELD_TIER_ORDER.reduce((sum, tier) => sum + (field.counts[tier] || 0), 0)})`, field.id]));
    replaceOptions(els.fieldLibraryTier, [[t("all_tiers"), ""], ...["classic", "foundation", "recent", "baseline"].map(tier => [t("tier_" + tier), tier])]);
    replaceOptions(els.fieldLibraryStatus, [[t("all_review_statuses"), ""], ...["curated", "screened", "awaiting_screening"].map(status => [t("field_status_" + status), status])]);
    replaceOptions(els.fieldLibrarySort, [[t("sort_tier"), "tier"], [t("sort_citations"), "citations"], [t("sort_local"), "local"], [t("sort_newest"), "newest"], [t("sort_oldest"), "oldest"]]);
    replaceOptions(els.curatedSort, [[t("sort_relevance"), "relevance"], [t("sort_reviewed"), "reviewed"], [t("sort_recent_papers"), "year"], [t("sort_title_az"), "title"]]);
    syncSortToSearch();
    replaceOptions(els.domainFilter, [
      [t("all_areas"), ""],
      ...data.domains.map(domain => [mappedLabel("domains", domain), domain]),
    ]);
    replaceOptions(els.poleFilter, [
      [t("all_poles"), ""],
      ...uniq(data.sources.flatMap(sourceScopes)).map(pole => [mappedLabel("poles", pole), pole]),
    ]);
    replaceOptions(els.yearFilter, [
      [t("all_years"), ""],
      ...uniq(data.sources.map(source => source.year)).sort((a, b) => b - a).map(year => [year, year]),
    ]);
    replaceOptions(els.evidenceFilter, [
      [t("all_evidence"), ""],
      ...["reported", "inferred", "modeled", "synthesized"].map(value => [mappedLabel("evidence", value), value]),
    ]);
    replaceOptions(els.evidenceTierFilter, [
      [t("all_tiers"), ""],
      [t("tier_full_text"), "full_text"],
      [t("tier_abstract_only"), "abstract_only"],
      [t("tier_limited"), "limited"],
    ]);
    els.evidenceTierFilter.value = state.evidenceTier;
  }

  function filteredSources() {
    const search = currentSearch();
    const domain = els.domainFilter.value;
    const pole = els.poleFilter.value;
    const year = els.yearFilter.value;
    const evidence = els.evidenceFilter.value;
    return data.sources.filter(source => {
      if (state.releaseFilter && !reviewReleases.get(state.releaseFilter.version)
        .memberships[state.releaseFilter.kind].has(source.id)) return false;
      if (state.fullText && !isFullText(source)) return false;
      if (state.evidenceTier && evidenceTier(source) !== state.evidenceTier) return false;
      if (search && !search.scores.has(sourceIndexById.get(source.id))) return false;
      if (domain && !source.domains.includes(domain)) return false;
      if (pole && !sourceScopes(source).includes(pole)) return false;
      if (els.collectionFilter.value && !(source.collections || [source.collection]).includes(els.collectionFilter.value)) return false;
      if (els.compartmentFilter.value && !sourceTags(source, "compartments").includes(els.compartmentFilter.value)) return false;
      if (els.topicFilter.value && !sourceTags(source, "topics").includes(els.topicFilter.value)) return false;
      if (els.siteFilter.value && !sourceTags(source, "sites").includes(els.siteFilter.value)) return false;
      if (year && String(source.year) !== year) return false;
      if (evidence && !(claimsBySource.get(source.id) || []).some(claim => claim.evidence_type === evidence)) return false;
      if (state.conceptFocus && !sourceConcepts(source).includes(state.conceptFocus)) return false;
      return true;
    }).sort((a, b) => {
      if (els.curatedSort.value === "relevance") return searchScore(search, b) - searchScore(search, a) || byReviewDate(a, b);
      if (els.curatedSort.value === "reviewed") return byReviewDate(a, b);
      const title = sourceTitle(a).localeCompare(sourceTitle(b), locale());
      return els.curatedSort.value === "title" ? title : b.year - a.year || title;
    });
  }

  function renderStats() {
    els.statSources.textContent = number(data.sources.length);
    els.statReviewed.textContent = number(recentFullText.length);
    els.statAbstractOnly.textContent = number(data.sources.filter(isAbstractOnly).length);
    els.explorerSummary.textContent = t("explorer_totals", {count: number(data.claims.length)});
    els.discoverySummary.textContent = t("discovery_totals", {count: number(fieldLibrary.paper_count ?? fieldPapers.length)});
    document.querySelectorAll("[data-region-link], [data-timeline-link]").forEach(link => {
      const url = new URL(link.href);
      url.searchParams.set("lang", root.lang);
      link.href = url.href;
    });
    const latest = reviewDate(recentFullText[0]);
    els.reviewStamp.textContent = latest ? t("review_stamp", {date: viewDate(latest)}) : "";
    els.coverageGrid.innerHTML = Object.entries(coverageViews).map(([key, view]) => {
      const total = data.sources.filter(source => hasView(source, view)).length;
      const reviewed = recentFullText.filter(source => hasView(source, view)).length;
      const ratio = total ? reviewed / total : 0;
      const label = t("register_open", {region: t(view.label), total: number(total), reviewed: number(reviewed)});
      return `<button type="button" class="register-row" data-coverage="${key}" aria-label="${escapeHTML(label)}">
        <span class="register-region"><span>${escapeHTML(t(view.label))}</span>
        <span class="register-bar" aria-hidden="true"><i style="--share:${ratio}"></i></span></span>
        <span class="register-value">${number(total)}</span><span class="register-value checked">${number(reviewed)}</span>
      </button>`;
    }).join("");
    renderPlate();
  }

  const editionSources = (release, kind) => (release?.[kind] || []).map(id => sourceById.get(id));

  function renderReviewLog() {
    const release = reviewReleases.get(state.releaseVersion);
    els.updates.hidden = !release;
    document.querySelector('.site-nav a[href="#updates"]').hidden = !release;
    if (!release) {
      els.reviewStamp.removeAttribute("href");
      return;
    }
    els.reviewReleaseSelect.value = release.version;
    const kind = state.releaseKind;
    const items = editionSources(release, kind).sort((a, b) => b.year - a.year || a.doi.localeCompare(b.doi));
    els.reviewReleaseMeta.textContent = t("updates_meta", {version: release.version, date: viewDate(release.date)});
    els.reviewReleaseCounts.innerHTML = ["new", "upgraded"].map(key =>
      `<div><dt>${escapeHTML(t("updates_" + key))}</dt><dd>${number(release[key].length)}</dd></div>`).join("");
    reviewKindButtons.forEach(button => button.setAttribute("aria-pressed", String(button.dataset.reviewKind === kind)));
    const status = t("updates_status", {version: release.version, count: number(items.length), kind: t("updates_" + kind)});
    if (els.reviewReleaseStatus.textContent !== status) els.reviewReleaseStatus.textContent = status;
    // The preview stays compact; all papers remain available in the workbench.
    const used = new Set();
    const balanced = kind === "all" ? [
      ...items.filter(source => release.memberships.new.has(source.id)).slice(0, 2),
      ...items.filter(source => release.memberships.upgraded.has(source.id)).slice(0, 1),
      ...items,
    ].filter(source => { if (used.has(source.id)) return false; used.add(source.id); return true; }) : items;
    els.reviewReleaseList.innerHTML = balanced.length ? balanced.slice(0, 3).map(source => {
      const change = release.memberships.new.has(source.id) ? "new" : "upgraded";
      const href = "?" + new URLSearchParams({source: source.id, lang: root.lang}) + "#paperPanel";
      return `<li><a href="${escapeHTML(href)}" class="release-paper">
        <div class="release-paper-meta"><span>${escapeHTML(source.bibliographic.journal || source.bibliographic.author_short)} · ${source.year}</span>${change === "upgraded" ? `<span class="release-badge" data-change="upgraded">${escapeHTML(t("updates_upgraded_tag"))}</span>` : ""}</div>
        <strong>${escapeHTML(sourceTitle(source))}</strong></a></li>`;
    }).join("") : `<li class="release-empty">${escapeHTML(t("updates_empty"))}</li>`;
    els.browseReviewRelease.textContent = t("updates_browse", {count: number(items.length)});
    els.browseReviewRelease.disabled = !items.length;
    els.shareReviewRelease.disabled = !items.length;
    els.exportReviewRelease.disabled = !items.length || items.some(source => !source.bibliographic.apa);
  }

  function renderPlate() {
    const available = Object.keys(plateSources).filter(h => {
      const s = sourceById.get(plateSources[h]);
      return s && isFullText(s);
    });
    if (!available.includes(state.habitat)) state.habitat = available[0] || "";
    const habitat = state.habitat;
    els.fieldPlate.dataset.habitat = habitat;
    habitatButtons.forEach(b => {
      b.disabled = !available.includes(b.dataset.habitatChoice);
      b.setAttribute("aria-pressed", String(b.dataset.habitatChoice === habitat));
    });
    els.fieldPlate.querySelectorAll("[data-habitat-hotspot]").forEach(mark => {
      mark.style.display = available.includes(mark.dataset.habitatHotspot) ? "" : "none";
    });
    const paper = sourceById.get(plateSources[habitat]);
    const link = els.plateStudyLink;
    link.hidden = !paper;
    if (!paper) { els.plateStudyMeta.textContent = t("plate_unavailable"); return; }
    els.plateStudyMeta.textContent = sourceView(paper).findings[0] || "";
    link.textContent = t("plate_study_" + habitat);
    const citation = document.createElement("span");
    citation.textContent = paper.bibliographic.author_short + " (" + paper.year + ")";
    link.append(citation);
    link.title = sourceTitle(paper);
    link.setAttribute("aria-label", t("plate_read", {sample: link.textContent, title: sourceTitle(paper)}));
    // A real relative link works offline, with modifier keys and browser Back.
    const params = new URLSearchParams({source: paper.id, lang: root.lang});
    link.href = "?" + params + "#paperPanel";
  }

  function showIndex(id) {
    if (id !== "seepLibraryPanel" && id !== "fieldLibraryPanel") return false;
    if (!fieldLibrary.fields.length) id = "seepLibraryPanel";
    indexButtons.forEach(b => {
      b.hidden = b.dataset.index === "fieldLibraryPanel" && !fieldLibrary.fields.length;
      b.setAttribute("aria-pressed", String(b.dataset.index === id));
      els[b.dataset.index].hidden = b.dataset.index !== id;
    });
    return true;
  }

  const claimsFor = source => claimsBySource.get(source.id) || [];
  const abstractLocatedOnly = source => {
    const claims = claimsFor(source);
    return claims.length > 0 && claims.every(claim => abstractOnlyLocator(claim.locator));
  };

  function reviewLabel(source) {
    const tier = evidenceTier(source);
    if (tier === "full_text" && abstractLocatedOnly(source)) return t("tier_full_text_abstract_locators");
    if (tier === "full_text") return t("tier_full_text");
    if (tier === "abstract_only") return t("tier_abstract_only");
    return t("tier_limited");
  }

  function openAccessLabel(source) {
    const status = source.open_access?.status || "unknown";
    return t("oa_" + (["gold", "hybrid", "green", "diamond", "bronze", "closed", "unknown"].includes(status) ? status : "unknown"));
  }

  function reviewBadge(source) {
    const tier = evidenceTier(source);
    return `<span class="review-note review-note-${tier}">${escapeHTML(reviewLabel(source))}</span>`;
  }

  function tierNotice(source) {
    const tier = evidenceTier(source);
    if (tier === "abstract_only") return t("abstract_only_notice");
    if (tier === "limited") return t("limited_notice");
    if (abstractLocatedOnly(source)) return t("full_text_abstract_locator_notice");
    return t("full_text_notice");
  }

  function domainClass(domain) {
    if (domain.includes("virus")) return "virus";
    if (domain.includes("prokaryote")) return "prok";
    if (domain.includes("eukaryote")) return "euk";
    return "earth";
  }

  function renderSourceList(sources) {
    els.sourceCount.textContent = t("matching_papers", {count: sources.length.toLocaleString(locale())});
    if (!sources.length) {
      els.sourceList.innerHTML = `<div class="empty">${escapeHTML(t("no_sources"))}</div>`;
      return;
    }
    const visible = sources.slice(0, state.paperLimit);
    const remaining = Math.min(PAPER_PAGE_SIZE, sources.length - visible.length);
    const pattern = currentSearch()?.pattern || null;
    // Cards are links, so a modified click opens the profile in a new tab. The docked
    // list hides the journal, finding and check date to stay compact.
    els.sourceList.innerHTML = visible.map(source => {
      const view = sourceView(source);
      const claim = (claimsBySource.get(source.id) || [])[0];
      const title = highlightText(view.title, pattern);
      const originalTitle = isChinese() && view.title !== source.title ? highlightText(source.title, pattern) : "";
      const original = originalTitle ? `<span class="source-original-title" lang="en">${originalTitle}</span>` : "";
      const snippet = pattern && !(title + originalTitle).includes("<mark>") ? searchSnippet(source, pattern) : "";
      const finding = snippet ? "" : highlightText(claim ? claimView(claim).statement : view.citeFor[0] || view.studyType, pattern);
      const journal = source.bibliographic.journal;
      const note = reviewBadge(source);
      const href = "?" + new URLSearchParams({source: source.id, lang: root.lang}) + "#paperPanel";
      return `<a class="source-card" href="${escapeHTML(href)}" data-source-id="${escapeHTML(source.id)}" aria-current="${state.selectedSource === source.id}">
        <span class="source-body"><span class="source-title">${title}</span>${original}
        <span class="source-meta">${escapeHTML(source.bibliographic.author_short || source.citation_key)} · ${source.year}${journal ? `<span class="source-journal"> · ${escapeHTML(journal)}</span>` : ""}${note ? ` · ${note}` : ""}</span>
        ${snippet ? `<span class="source-snippet">${snippet}</span>` : finding ? `<span class="source-finding">${finding}</span>` : ""}</span>
      </a>`;
    }).join("") + (remaining ? `<button class="button paper-more" type="button" data-more-papers>${escapeHTML(t("paper_more", {count: number(remaining)}))}</button>` : "");
  }

  // Results read in the main column. Once a paper opens, or another view takes the
  // desk, they dock in the rail beside it.
  function placeResults(docked) {
    const home = docked ? els.resultsDock : els.resultsPanel;
    if (els.resultsBlock.parentElement !== home) home.prepend(els.resultsBlock);
    els.appShell.dataset.results = docked ? "docked" : "main";
  }

  // Keep the open paper's card in view inside the docked list.
  function revealCurrentCard() {
    const card = els.sourceList.querySelector('[aria-current="true"]');
    if (!card || els.appShell.dataset.results !== "docked") return;
    const list = els.sourceList.getBoundingClientRect(), box = card.getBoundingClientRect();
    if (box.top < list.top || box.bottom > list.bottom) els.sourceList.scrollTop += box.top - list.top - 8;
  }

  function renderActiveFilters() {
    const filters = [];
    if (els.searchInput.value.trim()) filters.push({kind: "search", label: `“${els.searchInput.value.trim()}”`});
    if (els.domainFilter.value) filters.push({kind: "domain", label: mappedLabel("domains", els.domainFilter.value)});
    if (els.poleFilter.value) filters.push({kind: "pole", label: mappedLabel("poles", els.poleFilter.value)});
    for (const [kind, control, group] of [["collection", els.collectionFilter, "collections"], ["compartment", els.compartmentFilter, "compartments"], ["topic", els.topicFilter, "topics"], ["site", els.siteFilter, "sites"]]) {
      if (control.value) filters.push({kind, label: taxonomyLabel(group, control.value)});
    }
    if (els.yearFilter.value) filters.push({kind: "year", label: els.yearFilter.value});
    if (els.evidenceFilter.value) filters.push({kind: "evidence", label: mappedLabel("evidence", els.evidenceFilter.value)});
    if (state.fullText) filters.push({kind: "full-text", label: t("full_text_only")});
    if (state.evidenceTier) filters.push({kind: "evidence-tier", label: t("tier_" + state.evidenceTier)});
    if (state.releaseFilter) filters.push({kind: "release", label: t("updates_corpus", {
      version: state.releaseFilter.version, kind: t("updates_" + state.releaseFilter.kind),
    })});
    if (state.conceptFocus) filters.push({kind: "concept", label: labelFor(state.conceptFocus)});
    els.activeFilterBar.hidden = filters.length === 0;
    els.activeFilterChips.innerHTML = filters.map(filter => `<button class="filter-chip" type="button" data-filter-kind="${filter.kind}" aria-label="${escapeHTML(t("remove_filter", {label: filter.label}))}">${escapeHTML(filter.label)}</button>`).join("");
    els.activeFilterChips.querySelectorAll("[data-filter-kind]").forEach(button => button.addEventListener("click", () => {
      const kind = button.dataset.filterKind;
      if (kind === "search") { els.searchInput.value = ""; syncSortToSearch(); }
      if (kind === "domain") els.domainFilter.value = "";
      if (kind === "pole") els.poleFilter.value = "";
      if (kind === "collection") els.collectionFilter.value = "";
      if (kind === "compartment") els.compartmentFilter.value = "";
      if (kind === "topic") els.topicFilter.value = "";
      if (kind === "site") els.siteFilter.value = "";
      if (kind === "year") els.yearFilter.value = "";
      if (kind === "evidence") els.evidenceFilter.value = "";
      if (kind === "full-text") { state.fullText = false; if (state.evidenceTier === "full_text") state.evidenceTier = ""; }
      if (kind === "evidence-tier") { state.evidenceTier = ""; state.fullText = false; }
      if (kind === "release") { state.releaseFilter = null; clearReleaseURL(); }
      if (kind === "concept") state.conceptFocus = null;
      state.selectedSource = null;
      state.paperLimit = PAPER_PAGE_SIZE;
      render();
    }));
  }

  const SVG_NS = "http://www.w3.org/2000/svg";
  const svgEl = name => document.createElementNS(SVG_NS, name);
  function addSvg(parent, name, attrs = {}) {
    const element = svgEl(name);
    Object.entries(attrs).forEach(([key, value]) => element.setAttribute(key, value));
    parent.appendChild(element);
    return element;
  }

  const labelMeasure = document.createElement("canvas").getContext("2d");
  if (labelMeasure) labelMeasure.font = `590 14px ${getComputedStyle(root).getPropertyValue("--sans")}`;
  const labelWidth = value => labelMeasure?.measureText(value).width ?? [...value].reduce((sum, char) => sum + (/\p{Script=Han}/u.test(char) ? 14 : 7), 0);
  const chineseWords = typeof Intl.Segmenter === "function" ? new Intl.Segmenter("zh-CN", {granularity: "word"}) : null;
  function wrapLabel(value, width, maxLines = 2) {
    const text = String(value).trim();
    const cjk = /\p{Script=Han}/u.test(text);
    const units = cjk && chineseWords ? [...chineseWords.segment(text)].map(item => item.segment)
      : cjk ? [...text] : text.match(/\S+\s*/g) || [text];
    const lines = [];
    let current = "";
    for (const unit of units) {
      const candidate = current + unit;
      if (labelWidth(candidate.trimEnd()) <= width) {
        current = candidate;
        continue;
      }
      if (current && lines.length < maxLines - 1 && labelWidth(unit.trim()) <= width) {
        lines.push(current.trimEnd());
        current = unit.trimStart();
        continue;
      }
      const chars = [...candidate.trimEnd()];
      while (chars.length && labelWidth(chars.join("") + "…") > width) chars.pop();
      return [...lines, chars.join("").trimEnd() + "…"];
    }
    return [...lines, current.trimEnd()];
  }

  function nodeWidth(label, min = 126, max = 220) {
    return Math.max(min, Math.min(max, labelWidth(String(label)) + 28));
  }

  function drawNode(svg, node, x, y, options = {}) {
    const label = options.label || labelFor(node.id) || node.label;
    const width = options.width || nodeWidth(label, options.minWidth || 126, options.maxWidth || 220);
    const lines = wrapLabel(label, width - 21, options.maxLines || 2);
    const height = options.height || Math.max(44, 16 + lines.length * 16 + (options.count ? 15 : 0));
    const group = addSvg(svg, "g", {
      class: `graph-node ${options.kind || "facet"}`,
      transform: `translate(${x - width / 2} ${y - height / 2})`,
      "aria-label": options.count ? `${label}, ${t("source_count", {count: options.count})}` : label,
    });
    if (options.onSelect) {
      group.setAttribute("role", "button");
      group.setAttribute("tabindex", "0");
    }
    addSvg(group, "rect", {width, height, rx: 2});
    const labelY = (height - (options.count ? 14 : 0) - (lines.length - 1) * 16) / 2 + 4;
    const text = addSvg(group, "text", {x: width / 2, y: labelY, "text-anchor": "middle"});
    lines.forEach((line, index) => {
      const span = addSvg(text, "tspan", {x: width / 2, dy: index === 0 ? 0 : 16});
      span.textContent = line;
    });
    if (options.count) {
      const count = addSvg(group, "text", {class: "node-count", x: width / 2, y: height - 9, "text-anchor": "middle"});
      count.textContent = t("source_count", {count: options.count});
    }
    if (options.onSelect) {
      group.addEventListener("click", () => options.onSelect(node));
      group.addEventListener("keydown", event => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          options.onSelect(node);
        }
      });
    }
    const title = addSvg(group, "title");
    title.textContent = options.title || label;
    return {group, width, height, x, y};
  }

  function curve(svg, start, end, className, weight = 1, titleText = "") {
    const path = addSvg(svg, "path", {
      class: `graph-edge ${className}`,
      d: `M ${start.x} ${start.y} C ${(start.x + end.x) / 2} ${start.y}, ${(start.x + end.x) / 2} ${end.y}, ${end.x} ${end.y}`,
      "stroke-width": Math.min(6.5, 1.05 + Math.sqrt(weight) * .32),
    });
    if (titleText) {
      const title = addSvg(path, "title");
      title.textContent = titleText;
    }
    return path;
  }

  function renderOverview(sources) {
    const svg = els.graphSvg;
    svg.replaceChildren();
    svg.dataset.mode = "overview";
    svg.classList.remove("has-focus");
    els.overviewButton.hidden = true;
    els.graphTitle.textContent = t("graph_structure");
    els.graphSubtitle.textContent = t("graph_structure_subtitle");
    els.graphNote.textContent = t("graph_note_overview");
    const poleCounts = new Map();
    const domainCounts = new Map();
    const facetCounts = new Map();
    const poleDomain = new Map();
    const domainFacet = new Map();
    sources.forEach(source => {
      sourceScopes(source).forEach(pole => poleCounts.set(pole, (poleCounts.get(pole) || 0) + 1));
      source.domains.forEach(domain => domainCounts.set(domain, (domainCounts.get(domain) || 0) + 1));
      const facets = sourceConcepts(source).filter(id => !id.startsWith("pole:"));
      facets.forEach(id => facetCounts.set(id, (facetCounts.get(id) || 0) + 1));
      sourceScopes(source).forEach(pole => source.domains.forEach(domain => {
        const key = `${pole}\u0000${domain}`;
        poleDomain.set(key, (poleDomain.get(key) || 0) + 1);
      }));
      source.domains.forEach(domain => facets.forEach(id => {
        const key = `${domain}\u0000${id}`;
        domainFacet.set(key, (domainFacet.get(key) || 0) + 1);
      }));
    });
    const sorted = counts => [...counts].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], "en"));
    const domains = sorted(domainCounts).slice(0, 6);
    const poles = sorted(poleCounts).filter(([pole]) => domains.some(([domain]) => poleDomain.has(`${pole}\u0000${domain}`))).slice(0, 5);
    const rankedFacets = sorted(facetCounts);
    const primaryFacet = ([domain]) => rankedFacets.filter(([id]) => domainFacet.has(`${domain}\u0000${id}`))
      .sort(([a], [b]) => domainFacet.get(`${domain}\u0000${b}`) - domainFacet.get(`${domain}\u0000${a}`))[0]?.[0];
    const visibleFacets = new Set(uniq([...domains.map(primaryFacet), ...rankedFacets.filter(([id]) => domains.some(([domain]) => domainFacet.has(`${domain}\u0000${id}`))).map(([id]) => id)]).slice(0, 7));
    const facets = rankedFacets.filter(([id]) => visibleFacets.has(id));
    const height = Math.max(324, 83 + Math.max(poles.length, domains.length, facets.length) * 65);
    svg.setAttribute("viewBox", `0 0 820 ${height}`);
    if (!sources.length) {
      const text = addSvg(svg, "text", {x: 410, y: 165, "text-anchor": "middle", fill: "currentColor"});
      text.textContent = t("graph_no_matches");
      return;
    }
    const columns = [
      {kind: "pole", title: "layer_pole", rows: poles, x: 115, w: 184, label: id => mappedLabel("poles", id), filter: id => { els.poleFilter.value = id; }},
      {kind: "domain", title: "layer_area", rows: domains, x: 405, w: 220, label: id => mappedLabel("domains", id), filter: id => { els.domainFilter.value = id; }},
      {kind: "facet", title: "layer_facet", rows: facets, x: 699, w: 210, label: labelFor, filter: id => { state.conceptFocus = id; }},
    ];
    columns.forEach(column => {
      const label = addSvg(svg, "text", {class: "layer-label", x: column.x, y: 32, "text-anchor": "middle"});
      label.textContent = t(column.title);
      const gap = column.rows.length > 1 ? Math.min(92, (height - 125) / (column.rows.length - 1)) : 0;
      column.nodes = column.rows.map(([id, count], index) => ({id, count, key: `${column.kind}:${id}`, x: column.x, w: column.w,
        y: (height + 28 - gap * (column.rows.length - 1)) / 2 + gap * index}));
    });
    const links = [];
    function leading(left, right, counts, type) {
      const pairs = left.flatMap(a => right.map(b => ({a, b, count: counts.get(`${a.id}\u0000${b.id}`) || 0})))
        .filter(pair => pair.count).sort((a, b) => b.count - a.count);
      const shown = new Set();
      // At least one link per endpoint, then the two leading outgoing paths.
      right.forEach(node => pairs.filter(pair => pair.b === node).slice(0, 1).forEach(pair => shown.add(pair)));
      left.forEach(node => pairs.filter(pair => pair.a === node).slice(0, 2).forEach(pair => shown.add(pair)));
      shown.forEach(({a, b, count}) => {
        const path = curve(svg, {x: a.x + a.w / 2, y: a.y}, {x: b.x - b.w / 2, y: b.y}, type, count, t("matching_sources", {count}));
        links.push({a: a.key, b: b.key, path});
      });
    }
    leading(columns[0].nodes, columns[1].nodes, poleDomain, "pole-domain");
    leading(columns[1].nodes, columns[2].nodes, domainFacet, "domain-facet");
    const renderedNodes = new Map();
    const highlight = key => {
      svg.classList.toggle("has-focus", Boolean(key));
      const related = new Set([key]);
      links.forEach(link => {
        const active = link.a === key || link.b === key;
        link.path.classList.toggle("is-related", active);
        if (active) { related.add(link.a); related.add(link.b); }
      });
      renderedNodes.forEach((group, id) => group.classList.toggle("is-related", related.has(id)));
    };
    columns.forEach(column => column.nodes.forEach(node => {
      const {group} = drawNode(svg, node, node.x, node.y, {
        width: node.w, kind: column.kind, count: node.count, label: column.label(node.id),
        onSelect: () => {
          const restoreFocus = document.activeElement?.matches("#graphSvg :focus-visible");
          column.filter(node.id);
          state.selectedSource = null;
          render();
          syncFieldLibrary();
          if (restoreFocus) graphViewport.focus({preventScroll: true});
        },
      });
      renderedNodes.set(node.key, group);
      group.addEventListener("pointerenter", () => highlight(node.key));
      group.addEventListener("pointerleave", () => highlight(group.matches(":focus-visible") ? node.key : null));
      group.addEventListener("focus", () => highlight(node.key));
      group.addEventListener("blur", () => highlight(null));
    }));
  }

  function sourceFacetGroups(source) {
    return [
      ["pole", sourceScopes(source).map(value => ({id: ({Arctic: "pole:arctic", Antarctic: "pole:antarctic", Bipolar: "pole:bipolar"}[value] || value), value, label: mappedLabel("poles", value), kind: "pole"}))],
      ["area", source.domains.map(value => ({id: `domain:${value.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "")}`, value, label: mappedLabel("domains", value), kind: "domain"}))],
      ["expedition", (source.expedition_ids || []).map(id => ({...(byId.get(id) || {id}), label: labelFor(id), kind: "concept"}))],
      ["habitat", (source.study_profile.habitats || []).map(id => ({...(byId.get(id) || {id}), label: labelFor(id), kind: "concept"}))],
      ["method", (source.study_profile.methods || []).map(id => ({...(byId.get(id) || {id}), label: labelFor(id), kind: "concept"}))],
      ["taxon", (source.study_profile.focal_taxa || []).map(id => ({...(byId.get(id) || {id}), label: labelFor(id), kind: "concept"}))],
      ["process", (source.study_profile.focal_processes || []).map(id => ({...(byId.get(id) || {id}), label: labelFor(id), kind: "concept"}))],
      ["driver", (source.study_profile.environmental_drivers || []).map(id => ({...(byId.get(id) || {id}), label: labelFor(id), kind: "concept"}))],
    ].map(([name, items]) => [name, items.filter(Boolean)]).filter(([, items]) => items.length);
  }

  function renderSourceGraph(source) {
    const svg = els.graphSvg;
    svg.replaceChildren();
    svg.dataset.mode = "source";
    svg.classList.remove("has-focus");
    els.overviewButton.hidden = false;
    const groups = sourceFacetGroups(source);
    const leftGroups = groups.filter(([name]) => ["pole", "area", "habitat", "method"].includes(name));
    const rightGroups = groups.filter(([name]) => !["pole", "area", "habitat", "method"].includes(name));
    const leftItems = leftGroups.flatMap(([group, items]) => items.map(item => ({...item, group})));
    const rightItems = rightGroups.flatMap(([group, items]) => items.map(item => ({...item, group})));
    const claims = claimsBySource.get(source.id) || [];
    const profileHeight = Math.max(280, 32 + Math.max(leftItems.length, rightItems.length) * 62);
    const height = profileHeight + (claims.length ? 38 + claims.length * 92 : 12);
    svg.setAttribute("viewBox", `0 0 1000 ${height}`);
    const sourcePosition = {x: 500, y: profileHeight / 2};
    const positions = (items, x) => items.map((item, i) => ({x, w: nodeWidth(item.label, 145, 210), y: items.length === 1 ? profileHeight / 2 : 45 + i * (profileHeight - 90) / (items.length - 1)}));
    const leftPositions = positions(leftItems, 165);
    const rightPositions = positions(rightItems, 835);
    leftPositions.forEach(position => curve(svg, {x: position.x + position.w / 2, y: position.y}, {x: sourcePosition.x - 140, y: sourcePosition.y}, "profile", 1));
    rightPositions.forEach(position => curve(svg, {x: sourcePosition.x + 140, y: sourcePosition.y}, {x: position.x - position.w / 2, y: position.y}, "profile", 1));
    drawNode(svg, {id: source.id}, sourcePosition.x, sourcePosition.y, {
      kind: "source", width: 280, height: 88, maxLines: 3, label: sourceTitle(source), title: `${source.title} (${source.year})`,
    });
    const facetSelect = item => {
      if (item.kind === "domain") {
        els.domainFilter.value = item.value;
        state.selectedSource = null;
      } else if (item.kind === "pole") {
        els.poleFilter.value = item.value;
        state.selectedSource = null;
      } else {
        state.conceptFocus = item.id;
        state.selectedSource = null;
      }
      render();
    };
    const drawFacets = (items, coords) => items.forEach((item, i) => drawNode(svg, item, coords[i].x, coords[i].y, {label: item.label, width: coords[i].w, kind: item.kind, onSelect: facetSelect, title: item.label}));
    drawFacets(leftItems, leftPositions);
    drawFacets(rightItems, rightPositions);
    let y = profileHeight + 53;
    claims.forEach((claim, index) => {
      const view = claimView(claim);
      if (index) addSvg(svg, "line", {x1: 120, x2: 880, y1: y - 30, y2: y - 30, stroke: "var(--border)"});
      const start = {x: 245, y};
      const end = {x: 755, y};
      const line = addSvg(svg, "line", {class: "graph-edge claim", x1: start.x + 110, y1: y, x2: end.x - 110, y2: y});
      const title = addSvg(line, "title");
      title.textContent = view.statement;
      addSvg(svg, "path", {d: `M ${end.x - 118} ${y - 5} L ${end.x - 108} ${y} L ${end.x - 118} ${y + 5}`, fill: "none", stroke: "var(--virus)", "stroke-width": 2});
      drawNode(svg, byId.get(claim.subject) || sourceById.get(claim.subject) || {id: claim.subject}, start.x, y, {
        kind: "claim-node", width: 220, maxLines: 2, label: labelFor(claim.subject),
        onSelect: item => { if (!item.id.startsWith("src:")) { state.conceptFocus = item.id; state.selectedSource = null; render(); } },
      });
      drawNode(svg, byId.get(claim.object) || {id: claim.object}, end.x, y, {
        kind: "claim-node", width: 220, maxLines: 2, label: labelFor(claim.object),
        onSelect: item => { state.conceptFocus = item.id; state.selectedSource = null; render(); },
      });
      const predicate = addSvg(svg, "text", {class: "edge-label", x: 500, y: y - 9, "text-anchor": "middle"});
      predicate.textContent = mappedLabel("predicates", claim.predicate);
      const evidence = addSvg(svg, "text", {class: "node-count", x: 500, y: y + 17, "text-anchor": "middle"});
      evidence.textContent = isChinese()
        ? `${mappedLabel("evidence", claim.evidence_type)} · ${t("confidence")}：${mappedLabel("confidence", claim.confidence)}`
        : `${mappedLabel("evidence", claim.evidence_type)} · ${mappedLabel("confidence", claim.confidence)} ${t("confidence")}`;
      y += 92;
    });
    els.graphTitle.textContent = t("source_graph");
    els.graphSubtitle.textContent = `${source.bibliographic.author_short || source.citation_key}, ${source.year}`;
    els.graphNote.textContent = t("source_graph_note");
  }

  const apaPlain = source => (source.bibliographic.apa || "").replaceAll("*", "");
  function citationText(source) {
    const bibliography = source.bibliographic;
    const authors = bibliography.authors.length ? bibliography.authors.join(", ") : source.citation_key;
    return `${authors} (${source.year}). ${source.title}. ${bibliography.journal}${bibliography.volume ? ` ${bibliography.volume}` : ""}${bibliography.pages ? `, ${bibliography.pages}` : ""}. https://doi.org/${source.doi}`;
  }

  const list = items => `<ul>${(items || []).map(item => `<li>${escapeHTML(item)}</li>`).join("")}</ul>`;
  const action = (id, key, className = "button") =>
    `<button class="${className}" type="button" data-desk-action="${id}">${escapeHTML(t(key))}</button>`;

  function renderDetail(source) {
    const view = sourceView(source);
    const discussion = source.comparison ? (isChinese() ? source.comparison.reason_zh : source.comparison.reason) || "" : "";
    const profile = view.profile;
    const claims = claimsBySource.get(source.id) || [];
    const originalTitle = isChinese() && view.title !== source.title
      ? `<p class="published-title" lang="en"><strong>${escapeHTML(t("published_title"))}:</strong> ${escapeHTML(source.title)}</p>` : "";
    const translationNote = isChinese() ? `<p class="translation-note">${escapeHTML(t("translation_note"))}</p>` : "";
    const pinned = state.pinned.includes(source.id);
    const citation = escapeHTML(source.bibliographic.apa || citationText(source)).replace(/\*([^*]+)\*/g, "<em>$1</em>");
    const primary = /^https:\/\//.test(source.curation?.evidence_url || "") ? source.curation.evidence_url : null;
    els.detailBody.innerHTML = `<header class="paper-heading">
      <div class="paper-nav">${action("overview", "back_to_papers", "text-button")}<span class="paper-access">${escapeHTML(reviewLabel(source))} · ${escapeHTML(openAccessLabel(source))}${reviewDate(source) ? " · " + escapeHTML(viewDate(reviewDate(source))) : ""}</span></div>
      <h2 class="detail-title">${escapeHTML(view.title)}</h2>${originalTitle}
      <p class="citation" lang="en">${citation}</p>${translationNote}
      <p class="tier-banner tier-banner-${evidenceTier(source)}">${escapeHTML(tierNotice(source))}</p>
      <div class="tags">${source.domains.map(domain => `<span class="tag ${domainClass(domain)}">${escapeHTML(mappedLabel("domains", domain))}</span>`).join("")}${source.poles.map(pole => `<span class="tag">${escapeHTML(mappedLabel("poles", pole))}</span>`).join("")}</div>
      <div class="detail-actions">
        <button class="button pin-button" type="button" data-desk-action="pin" data-paper="${escapeHTML(source.id)}" aria-pressed="${pinned}"><span aria-hidden="true">${pinned ? "✓" : "+"}</span> ${escapeHTML(t(pinned ? "unpin_paper" : "pin_paper"))}</button>
        ${source.bibliographic.apa ? action("apa", "copy_apa") : ""}
        ${action("share", "share_paper")}${action("print", "print_profile")}
        ${primary ? `<a class="link-button" href="${escapeHTML(primary)}" target="_blank" rel="noopener">${escapeHTML(t("inspected_source"))}</a>` : ""}
        <a class="link-button" href="${escapeHTML(source.bibliographic.url)}" target="_blank" rel="noopener">${escapeHTML(t("open_doi"))}</a>
      </div></header>
      <div class="paper-sections"><div class="paper-main">
      <h3>${escapeHTML(t("study_design"))}</h3><dl class="definition-list">
        <dt>${escapeHTML(t("type"))}</dt><dd>${escapeHTML(view.studyType)}</dd>
        <dt>${escapeHTML(t("space"))}</dt><dd>${escapeHTML(profile.spatial_scope)}</dd>
        <dt>${escapeHTML(t("time"))}</dt><dd>${escapeHTML(profile.temporal_scope)}</dd>
        <dt>${escapeHTML(t("sampling"))}</dt><dd>${escapeHTML(profile.sample_design)}</dd>
        <dt>${escapeHTML(t("methods"))}</dt><dd>${escapeHTML((source.study_profile.methods || []).map(labelFor).join(isChinese() ? "；" : "; "))}</dd>
        <dt>${escapeHTML(t("variables"))}</dt><dd>${escapeHTML((profile.measured_or_derived || []).join(isChinese() ? "；" : "; "))}</dd>
      </dl>
      <h3>${escapeHTML(t((isAbstractOnly(source) || abstractLocatedOnly(source)) ? (claims.length === 1 ? "abstract_finding" : "abstract_findings") : claims.length === 1 ? "atomic_claim" : "atomic_claims"))}</h3>${claims.map(claim => {
        const claimText = claimView(claim);
        const confidenceText = isChinese()
          ? `${t("confidence")}：${mappedLabel("confidence", claim.confidence)}`
          : `${mappedLabel("confidence", claim.confidence)} ${t("confidence")}`;
        return `<div class="claim-box"><div class="claim-label"><span class="tag evidence">${escapeHTML(mappedLabel("evidence", claim.evidence_type))}</span><span>${escapeHTML(confidenceText)}</span></div><p>${escapeHTML(claimText.statement)}</p><div class="claim-locator">${escapeHTML(claimText.locator)}</div>
          ${claimJumpHTML(source, claim)}
          ${relatedClaimsHTML(claim)}
          <details class="claim-meta"><summary>${escapeHTML(t("basis"))}</summary>
          <p>${escapeHTML(claimText.evidence_basis)}</p><p>${escapeHTML(t("scope"))}: ${escapeHTML(claimText.scope)}</p><p>${escapeHTML(t("confidence_reason"))}: ${escapeHTML(claimText.confidence_note)}</p></details></div>`;
      }).join("") || list(view.findings)}
      </div><aside class="paper-context" aria-label="${escapeHTML(t("paper_summary"))}">
      <h3>${escapeHTML(t("cite_for"))}</h3>${list(view.citeFor)}
      <h3>${escapeHTML(t("do_not_overcite"))}</h3><div class="warning-box">${list(view.doNotOvercite)}</div>
      ${view.limitations.some(item => !view.doNotOvercite.includes(item)) ? `<h3>${escapeHTML(t("limitations"))}</h3>${list(view.limitations.filter(item => !view.doNotOvercite.includes(item)))}` : ""}
      ${source.collection?.includes("cold-seeps") ? `<dl class="definition-list context-classification"><dt>${escapeHTML(t("compartment"))}</dt><dd>${sourceTags(source, "compartments").map(id => escapeHTML(taxonomyLabel("compartments", id))).join(" · ")}</dd><dt>${escapeHTML(t("topic"))}</dt><dd>${sourceTags(source, "topics").map(id => escapeHTML(taxonomyLabel("topics", id))).join(" · ")}</dd><dt>${escapeHTML(t("site"))}</dt><dd>${sourceTags(source, "sites").map(id => escapeHTML(taxonomyLabel("sites", id))).join(" · ")}</dd></dl>` : ""}
      ${discussion && !view.citeFor.some(item => item.trim() === discussion.trim()) ? `<h3>${escapeHTML(t("discussion_use"))}</h3><p>${escapeHTML(discussion)}</p>` : ""}
      <h3>${escapeHTML(t("data_curation"))}</h3><dl class="definition-list">
        <dt>${escapeHTML(t("accessions"))}</dt><dd>${escapeHTML(source.data_accessions.length ? source.data_accessions.join("; ") : t("none_recorded"))}</dd>
        <dt>${escapeHTML(t("checked"))}</dt><dd>${escapeHTML(source.curation.last_verified)}</dd>
        <dt>${escapeHTML(t("evidence_tier_filter"))}</dt><dd>${escapeHTML(reviewLabel(source))}</dd>
        ${evidenceTier(source) === "limited" ? `<dt>${escapeHTML(t("recorded_review_scope"))}</dt><dd>${escapeHTML(t(source.curation?.access_level === "bibliographic_record" ? "bibliographic_label" : "limited_label"))}</dd>` : ""}
        <dt>${escapeHTML(t("open_access_status"))}</dt><dd>${escapeHTML(openAccessLabel(source))}</dd>
        <dt>${escapeHTML(t("basis"))}</dt><dd>${escapeHTML(view.curationBasis)}</dd>
        <dt>${escapeHTML(t("key"))}</dt><dd><code>${escapeHTML(source.citation_key)}</code></dd>
      </dl>
      <div class="detail-actions">${action("bib", "copy_bibtex")}${action("key", "copy_key")}${source.curation?.correction?.doi ? `<a class="link-button" href="https://doi.org/${escapeHTML(source.curation.correction.doi)}" target="_blank" rel="noopener">${escapeHTML(t("review_linked_notice"))}</a>` : ""}</div>
      </aside></div>`;
  }

  function copyText(value, message) {
    const fallback = () => {
      const area = document.createElement("textarea");
      area.value = value;
      area.className = "sr-only";
      document.body.appendChild(area);
      const previous = document.activeElement;
      area.select();
      let copied = false;
      try { copied = document.execCommand("copy"); } catch (_) {}
      area.remove();
      previous?.focus?.();
      showToast(copied ? message : t("copy_failed"));
    };
    if (navigator.clipboard?.writeText) navigator.clipboard.writeText(value).then(() => showToast(message)).catch(fallback);
    else fallback();
  }

  let toastTimer;
  function showToast(message) {
    clearTimeout(toastTimer);
    els.toast.textContent = message;
    els.toast.classList.add("visible");
    toastTimer = setTimeout(() => els.toast.classList.remove("visible"), 1700);
  }

  function renderConceptFocus() {
    if (state.conceptFocus) {
      els.conceptFocus.classList.add("visible");
      els.conceptFocus.querySelector("span").textContent = t("concept_filter", {label: labelFor(state.conceptFocus)});
    } else {
      els.conceptFocus.classList.remove("visible");
    }
  }

  function renderFreshness() {
    const latestVerified = data.sources.map(source => source.curation.last_verified).sort().at(-1);
    const built = new Intl.DateTimeFormat(locale(), {dateStyle: "medium", timeStyle: "short"}).format(new Date(data.generated_at));
    els.freshness.textContent = t("built_status", {built, verified: latestVerified});
  }

  function openPaper(id, clear = false) {
    if (!sourceById.has(id)) return;
    if (clear) clearFilters();
    state.mode = "papers";
    state.selectedSource = id;
    const url = new URL(location.href);
    url.searchParams.set("source", id);
    url.searchParams.set("lang", root.lang);
    url.hash = "paperPanel";
    history.replaceState(null, "", url);
    render();
    jump(els.paperPanel, {focus: true});
    revealCurrentCard();
  }

  function sharedLink(key, value) {
    const url = location.protocol === "file:" ? new URL("https://skate-debug.github.io/polar-evidence-atlas/") : new URL(location.href);
    url.search = "";
    url.searchParams.set(key, value);
    url.searchParams.set("lang", root.dataset.language || "en");
    url.hash = key === "compare" ? "comparePanel" : key === "batch" ? "explorer" : "paperPanel";
    return url.href;
  }

  // Filters that a shared view link carries, as URL key to control.
  const VIEW_PARAMS = {q: "searchInput", domain: "domainFilter", pole: "poleFilter", collection: "collectionFilter",
    compartment: "compartmentFilter", topic: "topicFilter", site: "siteFilter", year: "yearFilter",
    evidence: "evidenceFilter", sort: "curatedSort"};

  function viewLink() {
    const url = new URL(location.protocol === "file:" ? "https://skate-debug.github.io/polar-evidence-atlas/" : location.href);
    url.search = "";
    Object.entries(VIEW_PARAMS).forEach(([key, id]) => { if (els[id].value) url.searchParams.set(key, els[id].value); });
    if (state.evidenceTier) url.searchParams.set("review", state.evidenceTier === "full_text" ? "full-text" : state.evidenceTier === "abstract_only" ? "abstract-only" : "limited");
    else if (state.fullText) url.searchParams.set("review", "full-text");
    if (state.conceptFocus) url.searchParams.set("concept", state.conceptFocus);
    if (state.mode !== "papers") url.searchParams.set("view", state.mode);
    if (state.mode === "timeline" && state.timelineYear) url.searchParams.set("year", state.timelineYear);
    if (state.releaseFilter) {
      url.searchParams.set("batch", state.releaseFilter.version);
      if (state.releaseFilter.kind !== "all") url.searchParams.set("change", state.releaseFilter.kind);
    }
    url.searchParams.set("lang", root.dataset.language || "en");
    url.hash = state.mode === "compare" ? "comparePanel" : state.mode === "coverage" ? "coveragePanel" : state.mode === "timeline" ? "timelinePanel" : state.mode === "related" ? "relatedPanel" : "explorer";
    return url.href;
  }

  function applyViewParameters(params) {
    let applied = false;
    Object.entries(VIEW_PARAMS).forEach(([key, id]) => {
      const value = params.get(key);
      if (value === null) return;
      // Only accept values the control actually offers, so a stale link cannot
      // leave a filter set to something the corpus no longer has.
      const control = els[id];
      if (control.tagName === "INPUT" || [...control.options].some(option => option.value === value)) {
        control.value = value;
        applied = applied || Boolean(value);
      }
    });
    const concept = params.get("concept");
    if (concept && data.concepts.some(item => item.id === concept)) { state.conceptFocus = concept; applied = true; }
    const view = params.get("view");
    if (["graph", "compare", "coverage", "timeline", "related"].includes(view)) { state.mode = view; applied = true; }
    const timelineYear = params.get("year");
    if (view === "timeline" && /^\d{4}$/.test(timelineYear || "")) { state.timelineYear = timelineYear; applied = true; }
    const sort = params.get("sort");
    if (sort && els.curatedSort.value === sort) state.sortChosen = sort !== "relevance";
    syncSortToSearch();
    return applied;
  }

  function releaseLink(version, kind) {
    const url = new URL(sharedLink("batch", version));
    if (kind !== "all") url.searchParams.set("change", kind);
    return url;
  }

  function clearReleaseURL() {
    const url = new URL(location.href);
    if (!url.searchParams.has("batch") && !url.searchParams.has("change")) return;
    url.searchParams.delete("batch");
    url.searchParams.delete("change");
    history.replaceState(null, "", url);
  }

  function exportRelease() {
    const release = reviewReleases.get(state.releaseVersion);
    const papers = editionSources(release, state.releaseKind);
    if (!papers.length || papers.some(source => !source.bibliographic.apa)) return;
    const citations = papers.map(source => source.bibliographic.apa).sort((a, b) => a.localeCompare(b, "en"));
    const header = t("updates_export_title", {version: release.version});
    const scope = t("updates_status", {version: release.version, count: number(papers.length), kind: t("updates_" + state.releaseKind)});
    const file = new Blob([`# ${header}\n\n${scope}\n\n${citations.join("\n\n")}\n`], {type: "text/markdown;charset=utf-8"});
    const link = document.createElement("a");
    link.href = URL.createObjectURL(file);
    link.download = `atlas-${release.version}-${state.releaseKind}-apa7.md`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 2000);
  }

  const plainAPA = s => s.bibliographic.apa.replace(/\*([^*]+)\*/g, "$1");
  function renderCompare() {
    const papers = state.pinned.map(id => sourceById.get(id));
    if (!papers.length) {
      els.compareBody.innerHTML = '<div class="comparison-empty"><h3>' + escapeHTML(t("comparison_empty")) + '</h3><p>' + escapeHTML(t("comparison_guide")) + '</p>' + action("overview", "back_to_papers") + '</div>';
      return;
    }
    const rows = [
      ["compare_evidence", s => reviewBadge(s) + "<p>" + escapeHTML(sourceView(s).curationBasis) + "</p>"],
      ["compare_source_scope", s => list([sourceView(s).profile.spatial_scope, sourceView(s).profile.temporal_scope].filter(Boolean))],
      ["study_design", s => list([sourceView(s).studyType, sourceView(s).profile.sample_design].filter(Boolean))],
      ["compare_finding", s => (claimsBySource.get(s.id) || []).map(claimView).map(c => "<p>" + escapeHTML(c.statement) + '<small class="claim-locator">' + escapeHTML(isAbstractOnly(s) ? t("abstract_locator_prefix") + " " : "") + escapeHTML(c.locator) + "</small></p>").join("") || escapeHTML(t("compare_unavailable"))],
      ["cite_for", s => list(sourceView(s).citeFor)],
      ["do_not_overcite", s => list(uniq([...sourceView(s).doNotOvercite, ...sourceView(s).limitations]))],
    ];
    const paperButton = (s, op, key) => '<button type="button" class="text-button" data-desk-action="' + op + '" data-paper="' + escapeHTML(s.id) + '">' + escapeHTML(t(key)) + '</button>';
    els.compareBody.innerHTML = '<div class="compare-tools">' + action("print", "print_comparison") + action("compare-link", "compare_share") + (papers.every(s => s.bibliographic.apa) ? action("compare-apa", "compare_citations") : "") + '</div><p class="compare-hint">' + escapeHTML(t(papers.length === 1 ? "comparison_add_more" : "compare_scroll")) + '</p><div class="comparison-table-wrap" tabindex="0" role="region" aria-labelledby="compareTitle"><table class="comparison-table"><thead><tr><th scope="col">' + escapeHTML(t("compare_study")) + "</th>" + papers.map(s => '<th scope="col">' + escapeHTML(sourceTitle(s)) + '<small class="compare-doi" lang="en">' + escapeHTML(s.doi) + '</small><div class="compare-actions">' + paperButton(s,"open","compare_open") + paperButton(s,"remove","unpin_paper") + "</div></th>").join("") + "</tr></thead><tbody>" + rows.map(([key, cell]) => '<tr><th scope="row">' + escapeHTML(t(key)) + '</th>' + papers.map(s => "<td>" + cell(s) + "</td>").join("") + "</tr>").join("") + "</tbody></table></div>";
  }

  const httpsURL = value => /^https:\/\//.test(value || "") ? value : "";
  const abstractOnlyLocator = locator => {
    const text = String(locator || "").toLowerCase();
    return /\babstract\b/.test(text) && !passageLocator(locator);
  };
  const passageLocator = locator => /\b(results?|methods?|fig(?:ure)?s?|tables?|discussion|conclusions?|sections?|pages?|sampling|samples?|data records?|technical validation|introduction|main text|summary|announcement|study (?:area|site|sites|objects)|supplement|opening|materials|experiments?|analysis|collection|measurements?)\b|\b\d+(?:\.\d+)+\b/i.test(String(locator || ""));

  function claimJump(source, claim) {
    const locator = claimView(claim).locator || claim.locator || "";
    const url = httpsURL(source.curation?.evidence_url);
    if (isAbstractOnly(source)) return {ok: false, message: t("jump_unavailable_abstract")};
    if (evidenceTier(source) !== "full_text") return {ok: false, message: t("jump_unavailable_limited")};
    if (!String(claim.locator || "").trim()) return {ok: false, message: t("jump_unavailable_locator")};
    if (abstractOnlyLocator(claim.locator)) return {ok: false, message: t("jump_unavailable_abstract_locator")};
    if (!passageLocator(claim.locator)) return {ok: false, message: t("jump_unavailable_passage")};
    if (!url) return {ok: false, message: t("jump_unavailable_url")};
    return {ok: true, url, locator, message: t("jump_passage_note")};
  }

  function claimJumpHTML(source, claim) {
    const jump = claimJump(source, claim);
    if (!jump.ok) return `<p class="claim-jump claim-jump-unavailable">${escapeHTML(jump.message)}</p>`;
    return `<p class="claim-jump"><a class="link-button" href="${escapeHTML(jump.url)}" target="_blank" rel="noopener">${escapeHTML(t("jump_to_passage"))}</a> <span>${escapeHTML(jump.message)}</span></p>`;
  }

  function relatedClaimsFor(claim) {
    const keys = [claim.object, claim.subject].filter(id => id && !String(id).startsWith("src:"));
    if (!keys.length) return [];
    return data.claims.filter(other => other.id !== claim.id && other.source_id !== claim.source_id
      && keys.some(id => other.object === id || other.subject === id));
  }

  function relatedClaimsHTML(claim) {
    const related = relatedClaimsFor(claim);
    if (!related.length) return `<p class="related-empty">${escapeHTML(t("related_none_for_claim"))}</p>`;
    const shown = related.slice(0, 6);
    return `<div class="related-claims"><p>${escapeHTML(t("related_for_claim", {count: related.length}))}</p><ul>${shown.map(other => {
      const paper = sourceById.get(other.source_id);
      const shared = [claim.object, claim.subject].find(id => id && !String(id).startsWith("src:") && (other.object === id || other.subject === id));
      return `<li><a href="?${escapeHTML(new URLSearchParams({source: other.source_id, lang: root.lang}))}#paperPanel">${escapeHTML(sourceTitle(paper))}</a> · ${escapeHTML(labelFor(shared))} · ${escapeHTML(claimView(other).statement)}</li>`;
    }).join("")}</ul>${related.length > shown.length ? `<p>${escapeHTML(t("related_more", {count: related.length - shown.length}))}</p>` : ""}</div>`;
  }

  function downloadText(filename, text, type) {
    const file = new Blob([text], {type});
    const link = document.createElement("a");
    link.href = URL.createObjectURL(file);
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 2000);
  }

  function exportCurrentBibtex() {
    const papers = filteredSources().filter(source => source.bibtex);
    if (!papers.length) { showToast(t("export_empty")); return; }
    downloadText("atlas-references.bib", papers.map(source => source.bibtex).join("\n\n") + "\n", "application/x-bibtex;charset=utf-8");
    showToast(t("export_bibtex_done", {count: papers.length}));
  }

  function exportCurrentReferences() {
    const papers = filteredSources().filter(source => source.bibliographic?.apa);
    if (!papers.length) { showToast(t("export_empty")); return; }
    const citations = papers.map(source => plainAPA(source)).sort((a, b) => a.localeCompare(b, "en"));
    downloadText("atlas-references-apa7.md", `# ${t("export_references_title")}\n\n${citations.join("\n\n")}\n`, "text/markdown;charset=utf-8");
    showToast(t("export_references_done", {count: papers.length}));
  }

  function timelineTopics() {
    const domains = uniq(data.sources.flatMap(source => source.domains)).sort((a, b) => a.localeCompare(b, "en"));
    const conceptCounts = new Map();
    data.claims.forEach(claim => {
      [claim.subject, claim.object].forEach(id => {
        if (id && !id.startsWith("src:")) conceptCounts.set(id, (conceptCounts.get(id) || 0) + 1);
      });
    });
    const concepts = [...conceptCounts.entries()].filter(([, count]) => count > 1).map(([id]) => id)
      .sort((a, b) => labelFor(a).localeCompare(labelFor(b), locale()));
    return [
      [t("timeline_current_view"), "view"],
      ...domains.map(domain => [mappedLabel("domains", domain), "domain:" + domain]),
      ...concepts.map(id => [labelFor(id), "concept:" + id]),
    ];
  }

  function timelineSources(sources) {
    const topic = state.timelineTopic || "view";
    if (topic === "view") return sources;
    if (topic.startsWith("domain:")) return sources.filter(source => source.domains.includes(topic.slice(7)));
    if (topic.startsWith("concept:")) {
      const id = topic.slice(8);
      return sources.filter(source => sourceConcepts(source).includes(id)
        || (claimsBySource.get(source.id) || []).some(claim => claim.subject === id || claim.object === id));
    }
    return sources;
  }

  function renderTimeline(sources) {
    const options = timelineTopics();
    if (!options.some(([, value]) => value === state.timelineTopic)) state.timelineTopic = "view";
    replaceOptions(els.timelineTopic, options);
    els.timelineTopic.value = state.timelineTopic;
    const papers = timelineSources(sources);
    if (!papers.length) {
      els.timelineBody.innerHTML = `<p class="coverage-empty">${escapeHTML(t("timeline_empty"))}</p>`;
      return;
    }
    const years = uniq(papers.map(source => source.year)).sort((a, b) => a - b);
    const rows = years.map(year => {
      const yearPapers = papers.filter(source => source.year === year);
      const claims = yearPapers.flatMap(source => claimsBySource.get(source.id) || []);
      return {
        year,
        papers: yearPapers.length,
        claims: claims.length,
        full: yearPapers.filter(isFullText).length,
        abstract: yearPapers.filter(isAbstractOnly).length,
      };
    });
    const peak = Math.max(1, ...rows.map(row => row.claims || row.papers));
    const yearSet = new Set(rows.map(row => String(row.year)));
    if (!yearSet.has(String(state.timelineYear))) state.timelineYear = String(rows.at(-1).year);
    const selected = rows.find(row => String(row.year) === String(state.timelineYear));
    const axisStart = rows[0].year;
    const axisEnd = rows.at(-1).year;
    const byYear = new Map(rows.map(row => [row.year, row]));
    const marks = [];
    for (let year = axisStart; year <= axisEnd; year += 1) marks.push(byYear.get(year) || {year, papers: 0, claims: 0, full: 0, abstract: 0});
    const yearPapers = papers.filter(source => String(source.year) === String(state.timelineYear))
      .sort((a, b) => sourceTitle(a).localeCompare(sourceTitle(b), locale()));
    els.timelineBody.innerHTML = `<p class="timeline-summary">${escapeHTML(t("timeline_summary", {papers: papers.length, claims: papers.reduce((sum, source) => sum + (claimsBySource.get(source.id) || []).length, 0)}))}</p>
      <div class="horizon" role="group" aria-label="${escapeHTML(t("timeline_axis"))}">
        <div class="horizon-stage">
          <div class="horizon-track">${marks.map(row => {
            const height = row.claims || row.papers ? Math.round(18 + 86 * ((row.claims || row.papers) / peak)) : 4;
            const active = String(row.year) === String(state.timelineYear);
            if (!row.papers) return `<span class="horizon-gap" aria-hidden="true"><span class="horizon-stem" style="height:${height}px"></span><span class="horizon-year">${row.year}</span></span>`;
            return `<button type="button" class="horizon-year-button" data-desk-action="timeline-year" data-year="${row.year}" aria-pressed="${active}" aria-label="${escapeHTML(t("timeline_year_label", row))}">
              <span class="horizon-count">${row.claims}</span>
              <span class="horizon-stem" style="height:${height}px"><span style="height:${Math.round(100 * row.full / row.papers)}%"></span></span>
              <span class="horizon-year">${row.year}</span>
            </button>`;
          }).join("")}</div>
          <div class="horizon-axis" aria-hidden="true"><span>${axisStart}</span><span>${escapeHTML(t("timeline_axis"))}</span><span>${axisEnd}</span></div>
        </div>
      </div>
      <section class="timeline-year-panel" aria-labelledby="timelineYearTitle">
        <header>
          <h3 id="timelineYearTitle">${escapeHTML(t("timeline_year_heading", {year: selected.year}))}</h3>
          <p>${escapeHTML(t("timeline_year_counts", selected))}</p>
        </header>
        <ol class="timeline-evidence">${yearPapers.map(source => {
          const claims = claimsBySource.get(source.id) || [];
          const href = "?" + new URLSearchParams({source: source.id, lang: root.lang}) + "#paperPanel";
          return `<li>
            <a class="timeline-paper" href="${escapeHTML(href)}">${escapeHTML(sourceTitle(source))}</a>
            <p class="timeline-paper-meta">${escapeHTML(source.bibliographic.author_short || source.citation_key)} · ${source.year} · ${escapeHTML(reviewLabel(source))}</p>
            ${claims.map(claim => `<div class="timeline-claim"><p>${escapeHTML(claimView(claim).statement)}</p><p class="claim-locator">${escapeHTML(claimView(claim).locator)}</p></div>`).join("")}
          </li>`;
        }).join("")}</ol>
      </section>`;
    const active = els.timelineBody.querySelector('.horizon-year-button[aria-pressed="true"]');
    if (active && state.timelineYear) active.scrollIntoView({inline: "nearest", block: "nearest", behavior: "instant"});
  }

  function relatedConceptOptions(sources) {
    const ids = new Set();
    sources.forEach(source => (claimsBySource.get(source.id) || []).forEach(claim => {
      [claim.subject, claim.object].forEach(id => { if (id && !id.startsWith("src:")) ids.add(id); });
    }));
    return [...ids].sort((a, b) => labelFor(a).localeCompare(labelFor(b), locale()));
  }

  function renderRelated(sources) {
    const concepts = relatedConceptOptions(sources);
    if (!concepts.length) {
      els.relatedBody.innerHTML = `<p class="coverage-empty">${escapeHTML(t("related_empty"))}</p>`;
      return;
    }
    const relatedSourceIds = new Set(sources.map(source => source.id));
    const papersByConcept = new Map();
    data.claims.forEach(claim => {
      if (!relatedSourceIds.has(claim.source_id)) return;
      [claim.subject, claim.object].forEach(id => {
        if (!id || id.startsWith("src:")) return;
        if (!papersByConcept.has(id)) papersByConcept.set(id, new Set());
        papersByConcept.get(id).add(claim.source_id);
      });
    });
    const overlapping = concepts.find(id => (papersByConcept.get(id) || new Set()).size > 1);
    if (!concepts.includes(state.relatedConcept)) state.relatedConcept = overlapping || concepts[0];
    replaceOptions(els.relatedConcept, concepts.map(id => [labelFor(id), id]));
    els.relatedConcept.value = state.relatedConcept;
    const sourceIds = new Set(sources.map(source => source.id));
    const claims = data.claims.filter(claim => sourceIds.has(claim.source_id)
      && (claim.subject === state.relatedConcept || claim.object === state.relatedConcept));
    const papers = uniq(claims.map(claim => claim.source_id));
    if (papers.length < 2) {
      els.relatedBody.innerHTML = `<p>${escapeHTML(t("related_single", {concept: labelFor(state.relatedConcept), papers: papers.length, claims: claims.length}))}</p>`;
      return;
    }
    els.relatedBody.innerHTML = `<p>${escapeHTML(t("related_summary", {concept: labelFor(state.relatedConcept), papers: papers.length, claims: claims.length}))}</p>
      <ul class="related-claim-list">${claims.map(claim => {
        const paper = sourceById.get(claim.source_id);
        return `<li><a href="?${escapeHTML(new URLSearchParams({source: paper.id, lang: root.lang}))}#paperPanel">${escapeHTML(sourceTitle(paper))}</a>
          <span class="claim-locator">${escapeHTML(claimView(claim).locator)}</span>
          <p>${escapeHTML(claimView(claim).statement)}</p>
          <p class="library-meta">${escapeHTML(reviewLabel(paper))} · ${escapeHTML(paper.year)} · ${escapeHTML(mappedLabel("evidence", claim.evidence_type))}</p></li>`;
      }).join("")}</ul>`;
  }

  const EVIDENCE_KINDS = ["reported", "inferred", "modeled", "synthesized"];

  function evidenceKinds(source) {
    return new Set((claimsBySource.get(source.id) || []).map(claim => claim.evidence_type));
  }

  // Papers by research domain and kind of evidence, counted over the current filters.
  function renderCoverage(sources) {
    if (!sources.length) {
      els.coverageBody.innerHTML = '<div class="coverage-empty"><p>' + escapeHTML(t("coverage_empty")) + "</p>" + action("overview", "clear_all") + "</div>";
      return;
    }
    const domains = uniq(sources.flatMap(source => source.domains)).sort((a, b) => a.localeCompare(b, "en"));
    const rows = domains.map(domain => {
      const papers = sources.filter(source => source.domains.includes(domain));
      const kinds = papers.map(evidenceKinds);
      return {domain, total: papers.length, cells: EVIDENCE_KINDS.map(kind => kinds.filter(set => set.has(kind)).length)};
    });
    const peak = Math.max(1, ...rows.flatMap(row => row.cells));
    const peakTotal = Math.max(1, ...rows.map(row => row.total));
    const cell = (value, share, domain, kind) => {
      const pressed = kind ? els.domainFilter.value === domain && els.evidenceFilter.value === kind : els.domainFilter.value === domain && !els.evidenceFilter.value;
      const label = kind ? t("coverage_cell_label", {count: value, domain: mappedLabel("domains", domain), evidence: mappedLabel("evidence", kind)})
        : t("coverage_row_label", {count: value, domain: mappedLabel("domains", domain)});
      return `<td${kind ? "" : ' class="matrix-total"'} style="--fill:${value ? Math.round(18 + 62 * share) : 0}">`
        + `<button type="button" data-desk-action="coverage-cell" data-domain="${escapeHTML(domain)}" data-evidence="${escapeHTML(kind || "")}"`
        + ` aria-pressed="${pressed}" aria-label="${escapeHTML(label)}"${value ? "" : " disabled"}>${number(value)}</button></td>`;
    };
    const matrix = '<div class="coverage-matrix-wrap"><table class="evidence-matrix"><thead><tr>'
      + `<th scope="col">${escapeHTML(t("coverage_domain"))}</th><th scope="col">${escapeHTML(t("coverage_papers"))}</th>`
      + EVIDENCE_KINDS.map(kind => `<th scope="col">${escapeHTML(mappedLabel("evidence", kind))}</th>`).join("")
      + "</tr></thead><tbody>"
      + rows.map(row => `<tr><th scope="row">${escapeHTML(mappedLabel("domains", row.domain))}</th>`
        + cell(row.total, row.total / peakTotal, row.domain, "")
        + row.cells.map((value, index) => cell(value, value / peak, row.domain, EVIDENCE_KINDS[index])).join("") + "</tr>").join("")
      + "</tbody></table></div>"
      + `<p class="coverage-legend"><span>${escapeHTML(t("coverage_legend"))}</span></p>`;

    const years = uniq(sources.map(source => source.year)).sort((a, b) => a - b);
    const byYear = years.map(year => {
      const papers = sources.filter(source => source.year === year);
      return {year, total: papers.length, reviewed: papers.filter(isFullText).length};
    });
    const tallest = Math.max(1, ...byYear.map(item => item.total));
    const strip = '<section class="coverage-section"><h3>' + escapeHTML(t("coverage_years_title")) + "</h3><p>" + escapeHTML(t("coverage_years_intro")) + '</p><div class="year-strip" role="group" aria-label="' + escapeHTML(t("coverage_years_title")) + '">'
      + byYear.map(item => {
        const height = Math.round(12 + 96 * (item.total / tallest));
        const share = Math.round(100 * item.reviewed / item.total);
        return `<button type="button" data-desk-action="coverage-year" data-year="${item.year}" aria-pressed="${String(els.yearFilter.value) === String(item.year)}"`
          + ` aria-label="${escapeHTML(t("coverage_year_label", {year: item.year, count: item.total, reviewed: item.reviewed}))}">`
          + `<span class="year-bar" style="height:${height}px"><span style="height:${share}%"></span></span>${item.year}</button>`;
      }).join("") + "</div></section>";
    els.coverageBody.innerHTML = matrix + strip;
  }

  function render() {
    const sources = filteredSources();
    if (state.selectedSource && !sources.some(source => source.id === state.selectedSource)) state.selectedSource = null;
    const selected = state.selectedSource ? sourceById.get(state.selectedSource) : null;
    const docked = state.mode !== "papers" || Boolean(selected);
    placeResults(docked);
    renderSourceList(sources);
    renderSearchNote();
    renderActiveFilters();
    renderConceptFocus();
    renderFreshness();
    els.resultsPanel.hidden = docked;
    els.paperPanel.hidden = state.mode !== "papers" || !selected;
    els.graphPanel.hidden = state.mode !== "graph";
    els.comparePanel.hidden = state.mode !== "compare";
    els.coveragePanel.hidden = state.mode !== "coverage";
    els.timelinePanel.hidden = state.mode !== "timeline";
    els.relatedPanel.hidden = state.mode !== "related";
    els.fullTextFilter.setAttribute("aria-pressed", String(state.fullText || Boolean(state.releaseFilter)));
    els.fullTextFilter.disabled = Boolean(state.releaseFilter);
    els.evidenceTierFilter.value = state.evidenceTier;
    els.evidenceTierFilter.disabled = Boolean(state.releaseFilter);
    els.compareCount.hidden = !state.pinned.length;
    els.compareCount.textContent = number(state.pinned.length);
    modeButtons.forEach(b => b.setAttribute("aria-pressed", String(b.dataset.deskMode === state.mode)));
    if (state.mode === "papers" && selected) renderDetail(selected);
    if (state.mode === "compare") { renderCompare(); updateComparisonHint(); }
    if (state.mode === "coverage") renderCoverage(sources);
    if (state.mode === "timeline") renderTimeline(sources);
    if (state.mode === "related") renderRelated(sources);
    if (state.mode === "graph") {
      if (selected) renderSourceGraph(selected); else renderOverview(sources);
      updateGraphHint();
    }
  }

  function clearFilters() {
    [els.searchInput, els.domainFilter, els.poleFilter, els.collectionFilter, els.compartmentFilter, els.topicFilter, els.siteFilter, els.yearFilter, els.evidenceFilter].forEach(control => { control.value = ""; });
    state.selectedSource = null;
    state.conceptFocus = null;
    state.fullText = false;
    state.evidenceTier = "";
    state.releaseFilter = null;
    clearReleaseURL();
    state.paperLimit = PAPER_PAGE_SIZE;
    syncSortToSearch();
  }

  function reset() {
    clearFilters();
    render();
  }

  // ---- Discovery index ---------------------------------------------------------
  // The field library and the cold-seep inventories are about half of the atlas's
  // download. The published page fetches each when its panel is about to be read;
  // the offline copy carries both inline. A script tag, unlike fetch, also works when
  // the page is opened from disk.
  const discovery = {fields: {status: "idle"}, seeps: {status: "idle"}};
  const indexDataset = id => id === "seepLibraryPanel" ? "seeps" : "fields";
  const renderDataset = key => key === "fields" ? renderFieldLibrary() : renderLibrary();

  function applyDataset(key, value) {
    if (key === "fields") {
      Object.assign(fieldLibrary, value);
      fieldPapers = (fieldLibrary.papers || []).map(row => Object.fromEntries(fieldLibrary.paper_columns.map((column, index) => [column, row[index]])));
    } else {
      Object.entries(value).forEach(([collection, library]) => Object.assign(data.cold_seep_libraries[collection] ||= {}, library));
    }
    discovery[key].status = "ready";
  }

  function loadDataset(key) {
    const entry = discovery[key];
    const src = data.discovery?.[key];
    if (!src || !["idle", "failed"].includes(entry.status)) return;
    entry.status = "loading";
    const script = document.createElement("script");
    const settle = () => {
      script.remove();
      const value = window.ATLAS_DISCOVERY?.[key];
      if (value) applyDataset(key, value); else entry.status = "failed";
      renderDataset(key);
    };
    script.src = src;
    script.addEventListener("load", settle);
    script.addEventListener("error", settle);
    document.head.append(script);
    renderDataset(key);
  }

  // Until its index is ready, a table shows that it is loading, or why it is empty.
  function datasetPending(key, rows, count, more) {
    const status = discovery[key].status;
    if (status === "ready") return false;
    const failed = status === "failed";
    const message = t(failed ? "discovery_failed" : "discovery_loading");
    if (count.textContent !== message) count.textContent = message;
    if (more) more.hidden = true;
    rows.innerHTML = `<tr><td colspan="5" class="discovery-state">${escapeHTML(message)}${failed
      ? ` <button class="button" type="button" data-discovery-retry="${key}">${escapeHTML(t("discovery_retry"))}</button>` : ""}</td></tr>`;
    return true;
  }

  // The offline copy defines both indexes before this script runs.
  Object.keys(discovery).forEach(key => {
    if (window.ATLAS_DISCOVERY?.[key]) applyDataset(key, window.ATLAS_DISCOVERY[key]);
    else if (!data.discovery?.[key]) discovery[key].status = "ready";
  });

  function renderLibrary() {
    const collection = els.libraryCollection.value || "scs-cold-seeps";
    const library = data.cold_seep_libraries?.[collection] || {papers: []};
    const prefix = collection === "global-cold-seeps" ? "global-cold-seep" : "cold-seep";
    els.libraryTitle.textContent = taxonomyLabel("collections", collection);
    els.libraryDownload.href = `${prefix}-literature.csv`;
    els.libraryReviewExport.href = `${prefix}-review-summary.md`;
    els.libraryProfiles.href = `${prefix}-evidence-profiles.md`;
    els.libraryRefs.href = `../references/${prefix}-curated-apa7.md`;
    els.libraryWindow.textContent = `${library.since} → ${library.until}`;
    if (datasetPending("seeps", els.libraryRows, els.libraryCount)) return;
    const matcher = libraryMatcher(els.librarySearch.value);
    const papers = (library.papers || []).filter(paper => {
      if (els.libraryCompartment.value && !paper.compartments.includes(els.libraryCompartment.value)) return false;
      if (els.libraryTopic.value && !paper.topics.includes(els.libraryTopic.value)) return false;
      if (els.librarySite.value && !paper.sites.includes(els.librarySite.value)) return false;
      if (els.libraryPriority.value && paper.priority !== els.libraryPriority.value) return false;
      if (els.libraryReview.value && (paper.review?.status || "awaiting_source_review") !== els.libraryReview.value) return false;
      const translatedTags = ["compartments", "topics", "sites"].flatMap(group => (paper[group] || []).map(id => taxonomyLabel(group, id)));
      return !matcher || matcher(`${collection}:${paper.doi}:${root.dataset.language}`, [paper.title, paper.doi, paper.journal, ...paper.authors, ...translatedTags]);
    });
    els.libraryCount.textContent = t("library_count", {count: papers.length, total: (library.papers || []).length});
    els.libraryRows.innerHTML = papers.length ? papers.map(paper => {
      const review = paper.review || {status: "awaiting_source_review"};
      const curated = review.status === "curated" ? sourceByDoi.get(paper.doi.toLowerCase()) : null;
      const reason = isChinese() ? review.reason_zh || "" : review.reason || "";
      const access = curated ? `<div class="library-meta">${escapeHTML(reviewLabel(curated))} · ${escapeHTML(openAccessLabel(curated))}</div>` : "";
      const reviewContent = curated ? `<button class="button" data-library-source="${escapeHTML(curated.id)}">${escapeHTML(t("view_evidence"))}</button>${access}` : `<span class="library-pending">${escapeHTML(t("review_" + review.status))}</span>${reason ? `<div class="library-meta">${escapeHTML(reason)}</div>` : ""}`;
      return `<tr><td>${paper.publication_date || paper.year}${paper.publication_stage === "preprint" ? `<br><span class="tag">${escapeHTML(t("preprint"))}</span>` : ""}</td><td><a href="${escapeHTML(paper.url)}" target="_blank" rel="noopener" lang="en">${escapeHTML(paper.title)}</a><div class="library-meta" lang="en">${escapeHTML(paper.authors[0] || "")} ${paper.authors.length > 1 ? "et al." : ""} · ${escapeHTML(paper.journal)}<br>${escapeHTML(paper.doi)}</div></td><td>${paper.compartments.map(id => escapeHTML(taxonomyLabel("compartments", id))).join("<br>") || "—"}</td><td>${paper.topics.map(id => `<span class="tag">${escapeHTML(taxonomyLabel("topics", id))}</span>`).join(" ")}</td><td>${reviewContent}</td></tr>`;
    }).join("") : `<tr><td colspan="5">${escapeHTML(t("library_empty"))}</td></tr>`;
    els.libraryRows.querySelectorAll("[data-library-source]").forEach(button => button.addEventListener("click", () => {
      openPaper(button.dataset.librarySource, true);
    }));
  }

  function renderFieldLibrary() {
    if (!fieldLibrary.fields.length) {
      els.fieldLibraryPanel.hidden = true;
      return;
    }
    const field = fieldLibrary.fields.find(item => item.id === els.fieldLibraryField.value) || fieldLibrary.fields[0];
    els.fieldLibraryField.value = field.id;
    replaceOptions(els.fieldLibraryFacet, [[t("all_facets"), ""], ...field.facets.map(id => [facetName(id), id])]);
    els.fieldLibraryWindow.textContent = `${field.since} → ${field.until}`;
    const retrieved = fieldLibrary.retrieved;
    els.fieldLibraryAsOf.textContent = !retrieved ? fieldLibrary.as_of : retrieved.from === retrieved.to ? retrieved.from : `${retrieved.from} – ${retrieved.to}`;
    if (datasetPending("fields", els.fieldLibraryRows, els.fieldLibraryCount, els.fieldLibraryMore)) return;
    const matcher = libraryMatcher(els.fieldLibrarySearch.value);
    const tier = els.fieldLibraryTier.value;
    const facet = els.fieldLibraryFacet.value;
    const status = els.fieldLibraryStatus.value;
    const members = fieldLibrary.members?.[field.id] || [];
    const rows = members.map(([paper, tierValue, rank, facets, local]) => ({...fieldPapers[paper], tier: tierValue, rank, facets, local: local || 0}))
      .filter(row => (!tier || row.tier === tier) && (!facet || row.facets.includes(facet)) && (!status || row.status === status)
        && (!matcher || matcher("field:" + row.doi, [row.title, row.doi, row.author, row.journal, String(row.year)])));
    const byCitations = (a, b) => (b.citations ?? -1) - (a.citations ?? -1) || String(b.published).localeCompare(String(a.published));
    const newest = (a, b) => String(b.published).localeCompare(String(a.published)) || byCitations(a, b);
    const sorters = {
      // Classics and foundations by their field rank, recent works and baselines newest first.
      tier: (a, b) => FIELD_TIER_ORDER.indexOf(a.tier) - FIELD_TIER_ORDER.indexOf(b.tier)
        || (a.rank || Infinity) - (b.rank || Infinity) || newest(a, b),
      citations: byCitations,
      local: (a, b) => b.local - a.local || byCitations(a, b),
      newest,
      oldest: (a, b) => String(a.published).localeCompare(String(b.published)) || byCitations(a, b),
    };
    rows.sort(sorters[els.fieldLibrarySort.value] || sorters.tier);
    const shown = rows.slice(0, fieldLibraryLimit);
    els.fieldLibraryCount.textContent = t("field_library_count", {count: rows.length, total: members.length})
      + (rows.length > shown.length ? " " + t("field_library_truncated", {shown: shown.length}) : "");
    els.fieldLibraryMore.hidden = rows.length <= shown.length;
    els.fieldLibraryMore.textContent = t("field_library_more", {count: Math.min(rows.length - shown.length, FIELD_LIBRARY_ROW_LIMIT)});
    els.fieldLibraryRows.innerHTML = shown.length ? shown.map(row => {
      const curated = row.status === "curated" && row.source_id && sourceById.has(row.source_id);
      const statusContent = curated
        ? `<button class="button" data-field-source="${escapeHTML(row.source_id)}">${escapeHTML(t("view_evidence"))}</button>`
        : `<span class="library-pending">${escapeHTML(t("field_status_" + row.status))}</span>`;
      const author = row.author ? escapeHTML(row.author) + " · " : "";
      return `<tr><td>${escapeHTML(row.published || row.year)}${row.stage === "preprint" ? `<br><span class="tag">${escapeHTML(t("preprint"))}</span>` : ""}</td>`
        + `<td><a href="https://doi.org/${escapeHTML(row.doi)}" target="_blank" rel="noopener" lang="en">${escapeHTML(row.title)}</a><div class="library-meta" lang="en">${author}${escapeHTML(row.journal)}<br>${escapeHTML(row.doi)}</div></td>`
        + `<td><span class="tag tier-${escapeHTML(row.tier)}">${escapeHTML(t("tier_" + row.tier))}</span>${row.rank ? `<div class="library-meta">#${row.rank}</div>` : ""}</td>`
        + `<td class="numeric">${row.citations ?? "—"}${row.local ? `<div class="library-meta">${escapeHTML(t("field_library_local", {count: row.local}))}</div>` : ""}</td><td>${statusContent}</td></tr>`;
    }).join("") : `<tr><td colspan="5">${escapeHTML(t("library_empty"))}</td></tr>`;
    els.fieldLibraryRows.querySelectorAll("[data-field-source]").forEach(button => button.addEventListener("click", () => {
      openPaper(button.dataset.fieldSource, true);
    }));
  }

  function syncFieldLibrary() {
    // Follow the main collection and literature-area filters when they name a field.
    const domainField = fieldLibrary.fields.find(field => (field.label === els.domainFilter.value) || (els.domainFilter.value && field.id === els.domainFilter.value.toLowerCase().replaceAll(" ", "-")));
    const collection = els.collectionFilter.value;
    const current = fieldLibrary.fields.find(field => field.id === els.fieldLibraryField.value);
    const target = domainField
      || (collection && current?.collection !== collection ? fieldLibrary.fields.find(field => field.collection === collection) : null);
    if (target && target.id !== els.fieldLibraryField.value) {
      els.fieldLibraryField.value = target.id;
      els.fieldLibraryFacet.value = "";
      fieldLibraryLimit = FIELD_LIBRARY_ROW_LIMIT;
      renderFieldLibrary();
    }
  }

  function commandPreview(source) {
    if (!source) {
      els.commandPreview.innerHTML = `<div class="command-section-label">${escapeHTML(t("command_preview"))}</div><p>${escapeHTML(t("command_initial"))}</p>`;
      return;
    }
    const view = sourceView(source);
    const original = isChinese() && view.title !== source.title ? `<p lang="en">${escapeHTML(source.title)}</p>` : "";
    els.commandPreview.innerHTML = `<div class="command-section-label">${escapeHTML(t("command_preview"))}</div><h2>${escapeHTML(view.title)}</h2>${original}
      <p>${escapeHTML(source.bibliographic.author_short || source.citation_key)} · ${source.year} · DOI ${escapeHTML(source.doi)}</p>
      <div class="tags">${source.domains.map(domain => `<span class="tag ${domainClass(domain)}">${escapeHTML(mappedLabel("domains", domain))}</span>`).join("")}</div>
      ${view.findings[0] ? `<p><strong>${escapeHTML(t("key_findings"))}</strong><br>${escapeHTML(view.findings[0])}</p>` : ""}
      ${view.citeFor[0] ? `<p><strong>${escapeHTML(t("cite_for"))}</strong><br>${escapeHTML(view.citeFor[0])}</p>` : ""}`;
  }

  function setCommandIndex(index) {
    if (!state.commandMatches.length) {
      state.commandIndex = 0;
      commandPreview(null);
      return;
    }
    state.commandIndex = Math.max(0, Math.min(index, state.commandMatches.length - 1));
    els.commandResults.querySelectorAll(".command-result").forEach((button, buttonIndex) => {
      button.classList.toggle("active", buttonIndex === state.commandIndex);
      button.setAttribute("aria-selected", String(buttonIndex === state.commandIndex));
      if (buttonIndex === state.commandIndex) button.scrollIntoView({block: "nearest"});
    });
    commandPreview(state.commandMatches[state.commandIndex]);
  }

  function renderCommand() {
    const search = parseSearch(els.commandInput.value);
    const candidates = search ? data.sources.filter(source => search.scores.has(sourceIndexById.get(source.id))) : filteredSources();
    state.commandMatches = candidates
      .sort((a, b) => search ? searchScore(search, b) - searchScore(search, a) || byReviewDate(a, b)
        : b.year - a.year || sourceTitle(a).localeCompare(sourceTitle(b), locale()))
      .slice(0, 24);
    state.commandIndex = Math.min(state.commandIndex, Math.max(0, state.commandMatches.length - 1));
    if (!state.commandMatches.length) {
      els.commandResults.innerHTML = `<div class="command-empty">${escapeHTML(t("command_empty"))}</div>`;
      commandPreview(null);
      return;
    }
    els.commandResults.innerHTML = state.commandMatches.map((source, index) => `<button class="command-result${index === state.commandIndex ? " active" : ""}" type="button" data-command-index="${index}" aria-selected="${index === state.commandIndex}">
      <span class="command-result-title">${highlightText(sourceTitle(source), search?.pattern)}</span>
      <span class="command-result-meta">${escapeHTML(source.bibliographic.author_short || source.citation_key)} · ${source.year} · ${escapeHTML(source.doi)}</span>
    </button>`).join("");
    els.commandResults.querySelectorAll("[data-command-index]").forEach(button => {
      button.addEventListener("mouseenter", () => setCommandIndex(Number(button.dataset.commandIndex)));
      button.addEventListener("focus", () => setCommandIndex(Number(button.dataset.commandIndex)));
      button.addEventListener("click", () => selectCommandSource(Number(button.dataset.commandIndex)));
    });
    commandPreview(state.commandMatches[state.commandIndex]);
  }

  function openCommand() {
    state.commandOpen = true;
    state.returnFocus = document.activeElement;
    state.commandIndex = 0;
    els.commandInput.value = els.searchInput.value;
    els.commandScrim.hidden = false;
    els.commandDialog.hidden = false;
    document.body.classList.add("dialog-open");
    renderCommand();
    requestAnimationFrame(() => {
      els.commandInput.focus();
      els.commandInput.select();
    });
  }

  function closeCommand() {
    if (!state.commandOpen) return;
    state.commandOpen = false;
    els.commandScrim.hidden = true;
    els.commandDialog.hidden = true;
    document.body.classList.remove("dialog-open");
    state.returnFocus?.focus?.();
  }

  function selectCommandSource(index) {
    const source = state.commandMatches[index];
    if (!source) return;
    closeCommand();
    openPaper(source.id, true);
  }

  applyTheme(root.dataset.theme || "system", {persist: false});
  applyStaticTranslations();
  populateControls();
  renderStats();
  renderReviewLog();
  globe = window.mountAtlasGlobe({
    mask: data.land_mask, translate: t,
    countFor: view => data.sources.filter(source => (!view.pole || sourceScopes(source).includes(view.pole))
      && (!view.collection || (source.collections || [source.collection]).includes(view.collection))).length.toLocaleString(locale()),
    openView: view => openRegion(view),
    viewChanged: key => {
      els.coverageGrid.querySelectorAll("[data-coverage]").forEach(b => {
        b.classList.toggle("in-map", b.dataset.coverage === key);
      });
    },
  });

  function openRegion(view, full = false) {
      clearFilters();
      state.fullText = full;
      state.evidenceTier = full ? "full_text" : "";
      state.mode = "papers";
      els.collectionFilter.value = view.collection || "";
      els.poleFilter.value = view.pole || "";
      if (view.collection) els.libraryCollection.value = view.collection;
      const url = new URL(location.href);
      url.search = "";
      url.searchParams.set("lang", root.lang);
      if (view.q) {
        els.searchInput.value = view.q;
        syncSortToSearch();
        url.searchParams.set("q", view.q);
      }
      if (full) url.searchParams.set("review", "full-text");
      if (view.collection) url.searchParams.set("collection", view.collection);
      if (view.pole) url.searchParams.set("pole", view.pole);
      url.hash = "#explorer";
      history.replaceState(null, "", url);
      render();
      renderLibrary();
      syncFieldLibrary();
      jump(els.explorer, {focus: true});
  }

  modeButtons.forEach(b => b.addEventListener("click", () => { state.mode = b.dataset.deskMode; render(); }));
  document.querySelectorAll("[data-timeline-link]").forEach(link => link.addEventListener("click", event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button) return;
    event.preventDefault();
    state.mode = "timeline";
    state.selectedSource = null;
    const url = new URL(location.href);
    url.searchParams.set("view", "timeline");
    url.searchParams.set("lang", root.lang);
    if (state.timelineYear) url.searchParams.set("year", state.timelineYear);
    url.hash = "timelinePanel";
    history.replaceState(null, "", url);
    render();
    jump(els.timelinePanel, {focus: true});
  }));
  habitatButtons.forEach(b => b.addEventListener("click", () => { state.habitat = b.dataset.habitatChoice; renderPlate(); }));
  // The drawing is a pointer shortcut to the same accessible keyboard controls.
  els.fieldPlate.addEventListener("click", e => {
    const mark = e.target.closest("[data-habitat-hotspot]");
    if (mark) habitatButtons.find(b => b.dataset.habitatChoice === mark.dataset.habitatHotspot)?.click();
  });
  // Show a discovery index and start loading its records if they are not here yet.
  function openIndex(id) {
    if (!showIndex(id)) return false;
    loadDataset(indexDataset(id));
    return true;
  }
  indexButtons.forEach(b => b.addEventListener("click", () => {
    openIndex(b.dataset.index);
    // Keep a direct link to the visible inventory, without jumping past its switch.
    if (location.hash !== "#" + b.dataset.index) history.replaceState(null, "", "#" + b.dataset.index);
  }));
  // Reveal a hidden target before the browser follows an existing in-page link.
  document.querySelectorAll('a[href="#seepLibraryPanel"], a[href="#fieldLibraryPanel"]').forEach(a => {
    a.addEventListener("click", e => {
      if (e.button === 0 && !e.metaKey && !e.ctrlKey && !e.shiftKey && !e.altKey) openIndex(a.hash.slice(1));
    });
  });
  addEventListener("hashchange", () => {
    const id = location.hash.slice(1);
    if (openIndex(id)) jump(els[id], {smooth: false});
  });
  els.discovery.addEventListener("click", event => {
    const key = event.target.closest("[data-discovery-retry]")?.dataset.discoveryRetry;
    if (key) loadDataset(key);
  });
  // Scrolling the discovery section into view loads the index it shows.
  const loadVisibleIndex = () => loadDataset(els.seepLibraryPanel.hidden ? "fields" : "seeps");
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(entries => { if (entries.some(entry => entry.isIntersecting)) loadVisibleIndex(); },
      {rootMargin: "200px 0px"}).observe(els.discovery);
  } else addEventListener("load", loadVisibleIndex, {once: true});
  // Include evidence basis, scope and confidence in print without changing the reader's saved view.
  let printDisclosures = [];
  addEventListener("beforeprint", () => {
    if (printDisclosures.length || els.paperPanel.hidden) return;
    printDisclosures = [...els.paperPanel.querySelectorAll("details.claim-meta:not([open])")];
    printDisclosures.forEach(node => { node.open = true; });
  });
  addEventListener("afterprint", () => {
    printDisclosures.forEach(node => { node.open = false; });
    printDisclosures = [];
  });
  els.fullTextFilter.addEventListener("click", () => {
    state.fullText = !state.fullText;
    state.evidenceTier = state.fullText ? "full_text" : "";
    state.paperLimit = PAPER_PAGE_SIZE;
    render();
  });
  els.evidenceTierFilter.addEventListener("change", () => {
    state.evidenceTier = reviewTiers.includes(els.evidenceTierFilter.value) ? els.evidenceTierFilter.value : "";
    state.fullText = state.evidenceTier === "full_text";
    state.paperLimit = PAPER_PAGE_SIZE;
    render();
  });
  els.curatedSort.addEventListener("change", () => {
    state.sortChosen = els.curatedSort.value !== "relevance";
    state.paperLimit = PAPER_PAGE_SIZE;
    render();
  });
  els.exportBibtex.addEventListener("click", exportCurrentBibtex);
  els.exportReferences.addEventListener("click", exportCurrentReferences);
  els.timelineTopic.addEventListener("change", () => { state.timelineTopic = els.timelineTopic.value; render(); });
  els.relatedConcept.addEventListener("change", () => { state.relatedConcept = els.relatedConcept.value; render(); });
  els.folioSearch.addEventListener("submit", event => {
    event.preventDefault();
    openRegion({q: els.folioQuery.value.trim()});
  });
  els.startCurated.addEventListener("click", () => openRegion({}));
  els.startFullText.addEventListener("click", () => openRegion({}, true));
  els.startAbstractOnly.addEventListener("click", () => {
    openRegion({});
    state.evidenceTier = "abstract_only";
    state.fullText = false;
    const url = new URL(location.href);
    url.searchParams.set("review", "abstract-only");
    url.hash = "#explorer";
    history.replaceState(null, "", url);
    render();
  });
  document.querySelectorAll("[data-region-link]").forEach(link => link.addEventListener("click", event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button) return;
    event.preventDefault();
    const key = link.dataset.regionLink;
    globe.setView(key);
    openRegion(coverageViews[key]);
  }));
  els.reviewReleaseSelect.addEventListener("change", () => {
    state.releaseVersion = els.reviewReleaseSelect.value;
    state.releaseKind = "all";
    renderReviewLog();
  });
  reviewKindButtons.forEach(button => button.addEventListener("click", () => {
    state.releaseKind = button.dataset.reviewKind;
    renderReviewLog();
  }));
  els.browseReviewRelease.addEventListener("click", () => {
    if (!reviewReleases.has(state.releaseVersion)) return;
    clearFilters();
    state.releaseFilter = {version: state.releaseVersion, kind: state.releaseKind};
    state.mode = "papers";
    const url = releaseLink(state.releaseVersion, state.releaseKind);
    history.replaceState(null, "", url.search + url.hash);
    render();
    jump(els.explorer, {focus: true});
  });
  els.shareReviewRelease.addEventListener("click", () => copyText(releaseLink(state.releaseVersion, state.releaseKind).href, t("link_copied")));
  els.exportReviewRelease.addEventListener("click", exportRelease);
  els.copyViewLink.addEventListener("click", () => copyText(viewLink(), t("view_link_copied")));
  els.coverageGrid.addEventListener("click", e => {
    const key = e.target.closest("[data-coverage]")?.dataset.coverage;
    if (coverageViews[key]) { globe.setView(key); openRegion(coverageViews[key]); }
  });
  els.sourceList.addEventListener("click", event => {
    const card = event.target.closest("[data-source-id]");
    if (card) {
      // A modified click keeps the link's own behavior: a new tab or window.
      if (event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      openPaper(card.dataset.sourceId);
    } else if (event.target.closest("[data-more-papers]")) {
      const firstNew = state.paperLimit;
      state.paperLimit += PAPER_PAGE_SIZE;
      renderSourceList(filteredSources());
      els.sourceList.querySelectorAll("[data-source-id]")[firstNew]?.focus();
    }
  });
  els.deskStage.addEventListener("click", e => {
    const button = e.target.closest("[data-desk-action]");
    if (!button) return;
    const op = button.dataset.deskAction;
    if (op === "print") { window.print(); return; }
    const id = button.dataset.paper || state.selectedSource;
    const s = sourceById.get(id);
    if (op === "open") { openPaper(id, !filteredSources().some(p => p.id === id)); return; }
    if (op === "overview") {
      const previous = state.selectedSource;
      state.mode = "papers";
      state.selectedSource = null;
      render();
      // Return to the card of the paper just read, or to the top of the results.
      const card = previous && els.sourceList.querySelector(`[data-source-id="${CSS.escape(previous)}"]`);
      if (card) {
        card.focus({preventScroll: true});
        card.scrollIntoView({block: "center", behavior: "instant"});
      } else jump(els.resultsPanel, {smooth: false, focus: true});
      return;
    }
    if (op === "coverage-cell") {
      // A pressed cell is the active filter, so selecting it again clears that filter.
      const {domain, evidence} = button.dataset;
      const pressed = button.getAttribute("aria-pressed") === "true";
      els.domainFilter.value = pressed ? "" : domain;
      els.evidenceFilter.value = pressed ? "" : evidence;
      state.selectedSource = null;
      state.paperLimit = PAPER_PAGE_SIZE;
      render();
      return;
    }
    if (op === "coverage-year") {
      const pressed = button.getAttribute("aria-pressed") === "true";
      els.yearFilter.value = pressed ? "" : button.dataset.year;
      state.selectedSource = null;
      state.paperLimit = PAPER_PAGE_SIZE;
      render();
      return;
    }
    if (op === "timeline-year") {
      state.timelineYear = button.dataset.year;
      state.mode = "timeline";
      state.selectedSource = null;
      const url = new URL(location.href);
      url.searchParams.set("view", "timeline");
      url.searchParams.set("year", state.timelineYear);
      url.searchParams.set("lang", root.lang);
      url.hash = "timelinePanel";
      history.replaceState(null, "", url);
      render();
      return;
    }
    if ((op === "pin" || op === "remove") && s) {
      if (state.pinned.includes(id)) state.pinned = state.pinned.filter(p => p !== id);
      else if (state.pinned.length < MAX_COMPARE) state.pinned.push(id);
      else { showToast(t("compare_limit")); return; }
      try { localStorage.setItem(comparisonKey, JSON.stringify(state.pinned)); } catch (_) {}
      render();
      (els.deskStage.querySelector('[data-desk-action="' + op + '"]') || modeButtons.find(b => b.dataset.deskMode === state.mode))?.focus({preventScroll:true});
    }
    if (op === "compare-link") copyText(sharedLink("compare", state.pinned.join(",")), t("link_copied"));
    if (op === "compare-apa") copyText(state.pinned.map(id => plainAPA(sourceById.get(id))).sort((a,b) => a.localeCompare(b,"en")).join("\n\n"), t("apa_copied"));
    if (!s) return;
    if (op === "apa") copyText(plainAPA(s), t("apa_copied"));
    if (op === "key") copyText(s.citation_key, t("citation_key_copied"));
    if (op === "bib") copyText(s.bibtex, t("bibtex_copied"));
    if (op === "share") copyText(sharedLink("source", id), t("link_copied"));
  });

  themeButtons.forEach(button => button.addEventListener("click", () => {
    const mode = button.dataset.themeChoice;
    const next = THEME_ORDER[(THEME_ORDER.indexOf(mode) + 1) % THEME_ORDER.length];
    applyTheme(compactTheme.matches && root.dataset.theme === mode ? next : mode);
    if (compactTheme.matches) themeButtons.find(item => item.getAttribute("aria-pressed") === "true")?.focus();
  }));
  compactTheme.addEventListener("change", labelThemeButtons);
  languageButtons.forEach(button => button.addEventListener("click", () => setLanguage(button.dataset.languageChoice)));
  systemPreference.addEventListener?.("change", () => {
    if (root.dataset.theme === "system") applyTheme("system", {persist: false});
  });
  [els.searchInput, els.domainFilter, els.poleFilter, els.collectionFilter, els.compartmentFilter, els.topicFilter, els.siteFilter, els.yearFilter, els.evidenceFilter].forEach(control => {
    control.addEventListener(control === els.searchInput ? "input" : "change", () => {
      state.selectedSource = null;
      state.paperLimit = PAPER_PAGE_SIZE;
      if (control === els.searchInput) syncSortToSearch();
      if (control === els.collectionFilter && ["scs-cold-seeps", "global-cold-seeps"].includes(control.value)) { els.libraryCollection.value = control.value; renderLibrary(); }
      render();
      if (control === els.collectionFilter || control === els.domainFilter) syncFieldLibrary();
    });
  });
  [els.libraryCollection, els.librarySearch, els.libraryCompartment, els.libraryTopic, els.librarySite, els.libraryPriority, els.libraryReview].forEach(control => {
    control.addEventListener(control === els.librarySearch ? "input" : "change", renderLibrary);
  });
  const refreshFieldLibrary = () => { fieldLibraryLimit = FIELD_LIBRARY_ROW_LIMIT; renderFieldLibrary(); };
  els.fieldLibraryField.addEventListener("change", () => { els.fieldLibraryFacet.value = ""; refreshFieldLibrary(); });
  [els.fieldLibrarySearch, els.fieldLibraryTier, els.fieldLibraryFacet, els.fieldLibraryStatus, els.fieldLibrarySort].forEach(control => {
    control.addEventListener(control === els.fieldLibrarySearch ? "input" : "change", refreshFieldLibrary);
  });
  els.fieldLibraryMore.addEventListener("click", () => { fieldLibraryLimit += FIELD_LIBRARY_ROW_LIMIT; renderFieldLibrary(); });
  els.resetFilters.addEventListener("click", reset);
  els.clearAllFilters.addEventListener("click", reset);
  els.overviewButton.addEventListener("click", () => { state.selectedSource = null; render(); });
  els.conceptFocus.querySelector("button").addEventListener("click", () => { state.conceptFocus = null; state.selectedSource = null; render(); });
  els.openCommand.addEventListener("click", openCommand);
  els.openSiteSearch.addEventListener("click", openCommand);
  els.commandScrim.addEventListener("click", closeCommand);
  els.commandInput.addEventListener("input", () => { state.commandIndex = 0; renderCommand(); });
  els.commandInput.addEventListener("keydown", event => {
    if (event.key === "ArrowDown") { event.preventDefault(); setCommandIndex(state.commandIndex + 1); }
    if (event.key === "ArrowUp") { event.preventDefault(); setCommandIndex(state.commandIndex - 1); }
    if (event.key === "Enter") { event.preventDefault(); selectCommandSource(state.commandIndex); }
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Tab" && state.commandOpen) {
      const controls = [...els.commandDialog.querySelectorAll("input, button:not([disabled])")];
      const first = controls[0], last = controls.at(-1);
      const wrap = event.shiftKey ? document.activeElement === first : document.activeElement === last;
      if (wrap) {
        event.preventDefault();
        (event.shiftKey ? last : first).focus();
      }
    }
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      if (!state.commandOpen) openCommand();
    }
    if (event.key === "Escape" && state.commandOpen) {
      event.preventDefault();
      closeCommand();
    } else if (event.key === "Escape" && document.activeElement === els.searchInput && els.searchInput.value) {
      els.searchInput.value = "";
      state.selectedSource = null;
      render();
    }
  });

  const startupParameters = new URLSearchParams(location.search);
  const startupSource = startupParameters.get("source");
  const startupBatch = startupParameters.get("batch");
  if (!startupSource && reviewReleases.has(startupBatch)) {
    state.releaseVersion = startupBatch;
    state.releaseKind = validReviewKind(startupParameters.get("change"));
    state.releaseFilter = {version: startupBatch, kind: state.releaseKind};
    renderReviewLog();
  }
  const startupReview = startupSource ? "" : startupParameters.get("review");
  state.fullText = startupReview === "full-text";
  state.evidenceTier = startupReview === "full-text" ? "full_text"
    : startupReview === "abstract-only" ? "abstract_only"
    : startupReview === "limited" ? "limited" : "";
  let pins = [];
  try { pins = JSON.parse(localStorage.getItem(comparisonKey) || "[]"); } catch (_) {}
  if (startupParameters.has("compare") && !startupSource) { pins = startupParameters.get("compare").split(","); state.mode = "compare"; }
  state.pinned = Array.isArray(pins) ? uniq(pins.filter(id => sourceById.has(id))).slice(0, MAX_COMPARE) : [];
  const startupCollection = startupParameters.get("collection");
  if ((data.taxonomy?.collections || []).some(item => item.id === startupCollection)) els.collectionFilter.value = startupCollection;
  const startupPole = startupParameters.get("pole");
  if ([...els.poleFilter.options].some(option => option.value === startupPole)) els.poleFilter.value = startupPole;
  if (["scs-cold-seeps", "global-cold-seeps"].includes(startupCollection)) els.libraryCollection.value = startupCollection;
  const startupGlobe = {"scs-cold-seeps": "scs", "global-cold-seeps": "global"}[startupCollection] || {Arctic: "arctic", Antarctic: "antarctic"}[startupPole];
  if (startupGlobe) globe.setView(startupGlobe, {animate: false});
  if (startupSource && sourceById.has(startupSource)) state.selectedSource = startupSource;
  const startupView = applyViewParameters(startupParameters);
  const startupField = startupParameters.get("field");
  const startupFieldEntry = fieldLibrary.fields.find(field => field.id === startupField) || fieldLibrary.fields.find(field => field.collection === startupCollection);
  if (startupFieldEntry) els.fieldLibraryField.value = startupFieldEntry.id;
  render();
  renderLibrary();
  renderFieldLibrary();
  // Shared links still reach their workbench or library directly, bypassing the intro.
  showIndex(location.hash === "#seepLibraryPanel" ? "seepLibraryPanel" : "fieldLibraryPanel");
  const anchor = document.getElementById(location.hash.slice(1));
  const sharedPanel = state.selectedSource ? els.paperPanel
    : state.mode === "compare" ? els.comparePanel : state.mode === "coverage" ? els.coveragePanel : state.mode === "timeline" ? els.timelinePanel : state.mode === "related" ? els.relatedPanel : null;
  const destination = sharedPanel && (!anchor || anchor === els.explorer) ? sharedPanel
    : anchor || (fieldLibrary.fields.some(field => field.id === startupField) ? els.fieldLibraryPanel
      : (startupView || els.collectionFilter.value || els.poleFilter.value || state.fullText || state.evidenceTier || state.releaseFilter) ? els.explorer : null);
  // A link into the discovery section starts its index loading with the page.
  if ([els.discovery, els.fieldLibraryPanel, els.seepLibraryPanel].includes(destination)) loadVisibleIndex();
  if (destination) {
    // Older share links end in #explorer. Let the native fragment and the final
    // scroll agree so a late fragment jump cannot leave a phone at the filter rail.
    if (sharedPanel && anchor === els.explorer) history.replaceState(history.state, "", "#" + sharedPanel.id);
    const arrive = () => requestAnimationFrame(() => {
      jump(destination, {smooth: false, focus: destination === sharedPanel});
      revealCurrentCard();
    });
    if (document.readyState === "complete") arrive();
    else addEventListener("pageshow", arrive, {once: true});
  }
  const nav = [...document.querySelectorAll(".site-nav a")].map(link => [link, document.getElementById(link.hash.slice(1))]);
  let navFrame = 0;
  const markChapter = () => {
    navFrame = 0;
    if (matchMedia("print").matches) return;
    const limit = document.querySelector(".site-header").clientHeight + 82;
    const active = nav.filter(([, section]) => section.getClientRects().length && section.getBoundingClientRect().top <= limit).at(-1) || nav[0];
    nav.forEach(([link]) => { if (link === active[0]) link.setAttribute("aria-current", "location"); else link.removeAttribute("aria-current"); });
  };
  const scheduleChapter = () => { if (!navFrame) navFrame = requestAnimationFrame(markChapter); };
  addEventListener("scroll", scheduleChapter, {passive: true});
  addEventListener("resize", scheduleChapter, {passive: true});
  addEventListener("afterprint", scheduleChapter);
  matchMedia("print").addEventListener("change", scheduleChapter);
  if (typeof ResizeObserver === "function") {
    new ResizeObserver(updateGraphHint).observe(graphViewport);
    new ResizeObserver(updateComparisonHint).observe(els.comparePanel);
  } else {
    addEventListener("resize", updateGraphHint);
    addEventListener("resize", updateComparisonHint);
  }
  scheduleChapter();
  if (startupParameters.get("command") === "1") {
    openCommand();
    const startupQuery = startupParameters.get("q");
    if (startupQuery) {
      els.commandInput.value = startupQuery;
      renderCommand();
    }
  }
})();
