export const languages = Object.freeze({en: "English", th: "ไทย", nl: "Nederlands", es: "Español", fr: "Français", de: "Deutsch", da: "Dansk"});
let catalog = {};
let language = "en";
let preference = null;
let pageLanguage = "auto";
let showSelector = false;
const storageKey = "access-pages-language";

export function chooseLanguage(preferred, browserLanguages = []) {
  if (Object.hasOwn(languages, preferred)) return preferred;
  for (const candidate of browserLanguages) {
    const base = String(candidate).toLowerCase().split(/[-_]/)[0];
    if (Object.hasOwn(languages, base)) return base;
  }
  return "en";
}

export function t(key, values = {}) {
  const entries = catalog[language] || {};
  const fallback = catalog.en || {};
  const template = Object.hasOwn(entries, key) ? entries[key] : Object.hasOwn(fallback, key) ? fallback[key] : key;
  return String(template).replace(/\{([a-z_]+)\}/g, (match, name) =>
    Object.hasOwn(values, name) ? String(values[name]) : match);
}

export function guestLanguage() { return language; }

export function translatedPage(page) {
  const copy = page.translations?.[language] || {};
  return {...page, title: copy.title || page.title,
    description: copy.description ?? page.description,
    resources: page.resources.map(resource => ({...resource,
      name: copy.resource_names && Object.hasOwn(copy.resource_names, resource.id)
        ? copy.resource_names[resource.id] || resource.name : resource.name,
    })),
  };
}

function translateStatic() {
  document.documentElement.lang = language;
  document.querySelectorAll("[data-i18n]").forEach(element => {
    element.textContent = t(element.dataset.i18n);
  });
  document.querySelectorAll("[data-i18n-aria]").forEach(element => {
    element.setAttribute("aria-label", t(element.dataset.i18nAria));
  });
}

export function configureGuestLanguage(page) {
  pageLanguage = Object.hasOwn(languages, page.guest_language) ? page.guest_language : "auto";
  showSelector = page.show_language_selector === true;
  const selected = showSelector ? (preference || pageLanguage) : pageLanguage;
  const nextLanguage = chooseLanguage(selected, navigator.languages || [navigator.language]);
  const select = document.getElementById("guest-language");
  if (select.value !== selected) select.value = selected;
  select.closest(".guest-language-label").classList.toggle("hidden", !showSelector);
  if (language !== nextLanguage) {
    language = nextLanguage;
    translateStatic();
  }
}

export async function initializeLanguages(onChange) {
  try {
    const stored = localStorage.getItem(storageKey);
    preference = stored === "auto" || Object.hasOwn(languages, stored) ? stored : null;
  } catch { /* Private browsing can disable storage. */ }
  language = chooseLanguage(preference, navigator.languages || [navigator.language]);
  try {
    const response = await fetch(new URL("./guest-translations.json", import.meta.url), {
      credentials: "same-origin", redirect: "error", signal: AbortSignal.timeout(5000),
    });
    if (response.ok) catalog = await response.json();
  } catch { /* English strings remain available without the catalogue. */ }
  const select = document.getElementById("guest-language");
  select.value = Object.hasOwn(languages, preference) ? preference : "auto";
  select.addEventListener("change", () => {
    if (!showSelector) return;
    preference = select.value;
    try { localStorage.setItem(storageKey, preference); } catch { /* Optional preference only. */ }
    language = chooseLanguage(preference, navigator.languages || [navigator.language]);
    translateStatic();
    onChange();
  });
  translateStatic();
}
