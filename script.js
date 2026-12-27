"use strict";
/* SpiceAI frontend SPA. Talks to the Flask backend (/api/*) when available;
   on GitHub Pages it falls back to SPICES_FALLBACK (generated from
   spice_data.py by tools/build_fallback.py) for Explore/Compare/Assistant. */

/* SPICES_FALLBACK_START */
const SPICES_FALLBACK = [{"id": "turmeric", "label": "turmeric", "name": "Turmeric", "scientific_name": "Curcuma longa", "common_names": {"english": ["Turmeric"], "hindi": "Haldi", "telugu": "Pasupu"}, "category": "both", "origin": "South Asia (India)", "description": "Bright golden-yellow rhizome of the ginger family, the base colour of most Indian curries. Its active compound is curcumin, studied for antioxidant and anti-inflammatory properties.", "culinary_uses": "Curries, dal, rice, haldi doodh (turmeric milk), pickles; a small amount colours and flavours a whole dish.", "storage": "Airtight container away from light and moisture; powder keeps about a year, whole dried fingers longer.", "varieties": "Lakadong (high curcumin), Salem, Alleppey finger turmeric.", "appearance": "Whole: hard orange-brown finger-like rhizomes. Powder: vivid yellow-orange, earthy smell.", "nutrition": "Contains curcumin; traditionally used in Ayurveda. Precise nutrient values: Not available in curated database", "emoji": "🟡", "color": "#e8a812", "image_url": null}, {"id": "red_chilli", "label": "red_chilli", "name": "Red Chilli", "scientific_name": "Capsicum annuum / Capsicum frutescens", "common_names": {"english": ["Red Chilli"], "hindi": "Lal Mirch", "telugu": "Endu Mirapakaya"}, "category": "both", "origin": "Central & South America; now grown widely in India", "description": "Dried ripe chillies that give heat through capsaicin. India is one of the world's largest producers and consumers.", "culinary_uses": "Tempering, curries, chutneys, pickles, spice blends; whole for tadka, powder for heat and colour.", "storage": "Airtight, cool and dry; powder loses pungency and colour with light and air.", "varieties": "Byadgi (colour, mild), Guntur (hot), Kashmiri (deep red, mild), Teja.", "appearance": "Whole: wrinkled deep-red pods with seeds inside. Powder: red to brick-red.", "nutrition": "Source of capsaicin and vitamin C in fresh form. Precise nutrient values: Not available in curated database", "emoji": "🌶️", "color": "#c62828", "image_url": null}, {"id": "black_pepper", "label": "black_pepper", "name": "Black Pepper", "scientific_name": "Piper nigrum", "common_names": {"english": ["Black Pepper"], "hindi": "Kali Mirch", "telugu": "Miriyalu"}, "category": "whole", "origin": "Malabar Coast, Kerala, India", "description": "Dried unripe berries of a climbing vine, once called 'black gold'. Piperine gives its sharp bite.", "culinary_uses": "Almost every savoury dish, rasam, soups, marinades; best freshly ground.", "storage": "Whole peppercorns in airtight jar; grind just before use for full aroma.", "varieties": "Tellicherry, Malabar, Lampong; white/green pepper are other preparations of the same berry.", "appearance": "Small round wrinkled black-brown berries, about 5 mm.", "nutrition": "Contains piperine. Precise nutrient values: Not available in curated database", "emoji": "⚫", "color": "#37474f", "image_url": null}, {"id": "cardamom", "label": "cardamom", "name": "Cardamom (Green)", "scientific_name": "Elettaria cardamomum", "common_names": {"english": ["Cardamom (Green)"], "hindi": "Elaichi", "telugu": "Yalakulu"}, "category": "whole", "origin": "Western Ghats, India", "description": "Aromatic green pods with tiny black seeds, called the 'queen of spices'. One of the most expensive spices by weight.", "culinary_uses": "Chai, biryani, sweets, garam masala; crush pods lightly before adding.", "storage": "Airtight jar; whole pods keep aroma far longer than ground seeds.", "varieties": "Green cardamom (this), black cardamom (Amomum, smoky), Alleppey Green Extra Bold.", "appearance": "Pale-green ribbed oval pods, 1–2 cm, with dark seeds inside.", "nutrition": "Not available in curated database", "emoji": "🟢", "color": "#43a047", "image_url": null}, {"id": "cloves", "label": "cloves", "name": "Cloves", "scientific_name": "Syzygium aromaticum", "common_names": {"english": ["Cloves"], "hindi": "Laung", "telugu": "Lavangalu"}, "category": "whole", "origin": "Maluku Islands, Indonesia", "description": "Dried unopened flower buds, intensely aromatic due to eugenol. A little goes a very long way.", "culinary_uses": "Biryani, garam masala, chai, mulled drinks; 2–4 cloves flavour a dish.", "storage": "Airtight, away from light; whole cloves keep well for a year or more.", "varieties": "Penang, Zanzibar and Madagascar types.", "appearance": "Dark-brown nail-shaped buds with a round head and stem.", "nutrition": "Rich in eugenol. Precise nutrient values: Not available in curated database", "emoji": "🟤", "color": "#6d4c41", "image_url": null}, {"id": "cinnamon", "label": "cinnamon", "name": "Cinnamon", "scientific_name": "Cinnamomum verum (true) / Cinnamomum cassia", "common_names": {"english": ["Cinnamon"], "hindi": "Dalchini", "telugu": "Dalchina Chekka"}, "category": "both", "origin": "Sri Lanka (true cinnamon); cassia from China/Indonesia", "description": "Inner bark of cinnamon trees, rolled into quills. True cinnamon is sweeter and more delicate than cassia.", "culinary_uses": "Biryani, curries, chai, desserts, baking; whole sticks in tempering, powder in blends.", "storage": "Airtight container; sticks keep aroma longer than powder.", "varieties": "Ceylon/true cinnamon (thin, layered quills), cassia (thick, hard bark), Saigon cinnamon.", "appearance": "Brown rolled bark sticks; powder is warm reddish-brown.", "nutrition": "Not available in curated database", "emoji": "🟫", "color": "#8d6e63", "image_url": null}, {"id": "cumin", "label": "cumin", "name": "Cumin", "scientific_name": "Cuminum cyminum", "common_names": {"english": ["Cumin"], "hindi": "Jeera", "telugu": "Jeelakarra"}, "category": "both", "origin": "Eastern Mediterranean / Middle East; major producer India", "description": "Small ridged seeds with a warm, earthy aroma, essential in Indian tempering. Roasting deepens the flavour.", "culinary_uses": "Tadka for dal and vegetables, jeera rice, raita, chaat masala, curries.", "storage": "Airtight jar away from heat; roasted ground cumin loses aroma quickly.", "varieties": "Indian cumin is the common type; black cumin (shahi jeera, Bunium persicum) is a different, finer seed.", "appearance": "Slender, ridged, yellowish-brown seeds about 5 mm long.", "nutrition": "Traditionally used as a digestive aid. Precise nutrient values: Not available in curated database", "emoji": "🟠", "color": "#a1887f", "image_url": null}, {"id": "coriander", "label": "coriander", "name": "Coriander", "scientific_name": "Coriandrum sativum", "common_names": {"english": ["Coriander"], "hindi": "Dhaniya", "telugu": "Dhaniyalu"}, "category": "both", "origin": "Mediterranean; widely grown in India", "description": "Round seeds of the coriander (cilantro) plant with a citrusy, warm flavour; the bulk ingredient of many curry powders.", "culinary_uses": "Curry powders, sambar, rasam, chutneys; lightly roast and grind for best flavour.", "storage": "Airtight container; whole seeds keep about a year.", "varieties": "Eagle and Scooter types in Indian trade; split dal-type coriander for mukhwas.", "appearance": "Pale tan, round, ribbed seeds 3–5 mm; powder is light brown.", "nutrition": "Not available in curated database", "emoji": "🟡", "color": "#c0a062", "image_url": null}, {"id": "mustard_seeds", "label": "mustard_seeds", "name": "Mustard Seeds", "scientific_name": "Brassica juncea (brown) / Brassica nigra (black)", "common_names": {"english": ["Mustard Seeds"], "hindi": "Rai / Sarson", "telugu": "Aavalu"}, "category": "whole", "origin": "Mediterranean / Asia", "description": "Tiny round seeds that pop and turn nutty in hot oil — the signature start of South Indian tempering.", "culinary_uses": "Tadka for dal, sambar, vegetables, pickles; ground mustard in Bengali fish curries.", "storage": "Airtight jar, cool and dry; seeds keep well for a year.", "varieties": "Black, brown and yellow/white mustard; rai is the smaller, more pungent type.", "appearance": "Very small (1–2 mm) round dark-brown to black balls.", "nutrition": "Contains glucosinolates that give mustard its pungency. Precise nutrient values: Not available in curated database", "emoji": "🟤", "color": "#795548", "image_url": null}, {"id": "fenugreek", "label": "fenugreek", "name": "Fenugreek", "scientific_name": "Trigonella foenum-graecum", "common_names": {"english": ["Fenugreek"], "hindi": "Methi", "telugu": "Menthulu"}, "category": "both", "origin": "Mediterranean / Western Asia; major producer India", "description": "Hard yellow-brown seeds with a bitter, maple-like aroma; leaves (methi) are eaten as a vegetable.", "culinary_uses": "Pickles, sambar powder, tempering (small amounts), sprouted seeds, methi paratha (leaves).", "storage": "Airtight container; seeds are hard and keep long.", "varieties": "Common methi; kasuri methi is the dried leaf, not the seed.", "appearance": "Small, angular, yellowish-brown hard seeds with a groove.", "nutrition": "Seeds are a source of soluble fibre. Precise nutrient values: Not available in curated database", "emoji": "🟧", "color": "#d4a017", "image_url": null}, {"id": "bay_leaf", "label": "bay_leaf", "name": "Bay Leaf", "scientific_name": "Cinnamomum tamala (Indian) / Laurus nobilis (Mediterranean)", "common_names": {"english": ["Bay Leaf"], "hindi": "Tej Patta", "telugu": "Biryani Aaku"}, "category": "whole", "origin": "Himalayan region (Indian bay leaf)", "description": "Aromatic leaves that flavour slow-cooked dishes; Indian tej patta tastes of cinnamon and clove, unlike Mediterranean bay.", "culinary_uses": "Biryani, pulao, curries, soups; add whole and remove before serving.", "storage": "Airtight bag/box; dried leaves keep aroma for about a year.", "varieties": "Indian bay leaf (tej patta, three-veined) and Mediterranean bay (single vein).", "appearance": "Long olive-green dried leaves, Indian type with three lengthwise veins.", "nutrition": "Not available in curated database", "emoji": "🍃", "color": "#558b2f", "image_url": null}, {"id": "star_anise", "label": "star_anise", "name": "Star Anise", "scientific_name": "Illicium verum", "common_names": {"english": ["Star Anise"], "hindi": "Chakra Phool", "telugu": "Anasapoovu"}, "category": "whole", "origin": "Vietnam and south-west China", "description": "Star-shaped fruit with a strong liquorice flavour from anethole, a key spice in garam masala and biryani.", "culinary_uses": "Biryani, garam masala, Chinese five-spice, chai, slow braises; one star flavours a pot.", "storage": "Airtight jar; whole stars keep well, ground loses aroma fast.", "varieties": "Chinese star anise is standard; Japanese shikimi is toxic and not for food.", "appearance": "Eight-pointed brown star, each point holding a shiny seed.", "nutrition": "Not available in curated database", "emoji": "⭐", "color": "#8e5b3f", "image_url": null}, {"id": "nutmeg", "label": "nutmeg", "name": "Nutmeg", "scientific_name": "Myristica fragrans", "common_names": {"english": ["Nutmeg"], "hindi": "Jaiphal", "telugu": "Jajikaya"}, "category": "both", "origin": "Banda Islands, Indonesia", "description": "The hard seed inside the nutmeg fruit (mace is its lacy outer covering). Warm, sweet and potent — grate fresh.", "culinary_uses": "Garam masala, sweets, béchamel, eggnog, biryani; a pinch is enough.", "storage": "Whole nuts in airtight jar keep for years; pre-ground fades quickly.", "varieties": "East Indian and West Indian nutmeg.", "appearance": "Oval, hard, brown, wrinkled nut about 2–3 cm; powder is tan.", "nutrition": "Use in culinary amounts only; large doses are harmful. Precise nutrient values: Not available in curated database", "emoji": "🟠", "color": "#a67c52", "image_url": null}, {"id": "fennel", "label": "fennel", "name": "Fennel Seeds", "scientific_name": "Foeniculum vulgare", "common_names": {"english": ["Fennel Seeds"], "hindi": "Saunf", "telugu": "Sopu / Sompu"}, "category": "whole", "origin": "Mediterranean", "description": "Sweet, liquorice-flavoured seeds eaten after meals in India as a mouth freshener and digestive.", "culinary_uses": "Mukhwas, pickles, panch phoron, curries, teas; sugar-coated saunf after meals.", "storage": "Airtight jar; keeps aroma about a year.", "varieties": "Lucknowi (small, sweet) and regular fennel; Florence fennel is the bulb vegetable.", "appearance": "Slender, ridged, greenish-tan seeds about 5–8 mm.", "nutrition": "Traditionally used after meals for digestion. Precise nutrient values: Not available in curated database", "emoji": "🟢", "color": "#7cb342", "image_url": null}, {"id": "garlic", "label": "garlic", "name": "Garlic", "scientific_name": "Allium sativum", "common_names": {"english": ["Garlic"], "hindi": "Lahsun", "telugu": "Vellulli"}, "category": "both", "origin": "Central Asia; now grown widely in India", "description": "Pungent bulb made of individual cloves, a foundation flavour in Indian cooking. Crushing or chopping releases allicin, which gives raw garlic its sharp bite; cooking mellows it to sweet and savoury.", "culinary_uses": "Ginger-garlic paste, curries, dal tempering, chutneys, pickles, marinades and garlic bread; fried garlic flakes garnish many dishes.", "storage": "Whole bulbs in a dry, ventilated place away from direct light; peeled cloves refrigerate for a short time, garlic powder in an airtight jar.", "varieties": "Hardneck and softneck types; Indian garlic is typically smaller-cloved and more pungent, and single-clove (solo) garlic is also sold.", "appearance": "Whole: papery white to purplish bulb enclosing several cloves. Peeled cloves are smooth, cream-coloured and teardrop-shaped; powder is pale beige.", "nutrition": "Contains allicin and related sulphur compounds. Precise nutrient values: Not available in curated database", "emoji": "🧄", "color": "#e8e0d0", "image_url": null}, {"id": "sesame_seeds", "label": "sesame_seeds", "name": "Sesame Seeds", "scientific_name": "Sesamum indicum", "common_names": {"english": ["Sesame Seeds"], "hindi": "Til", "telugu": "Nuvvulu"}, "category": "whole", "origin": "Africa; cultivated in India since ancient times", "description": "Tiny oil-rich seeds with a nutty flavour that deepens on toasting. One of the oldest oilseed crops, sesame is also pressed for til (gingelly) oil.", "culinary_uses": "Til ladoo and chikki, chutneys, podi, tempering, tahini, breads and garnishes; ground seeds thicken gravies in some regional dishes.", "storage": "Airtight container in a cool, dry place; high oil content means seeds can turn rancid, so use within months or refrigerate.", "varieties": "White, black and brown sesame; hulled white seeds are milder, unhulled and black seeds taste stronger.", "appearance": "Very small, flat, oval seeds, white to cream (or black/brown in those varieties), about 2–3 mm long.", "nutrition": "Source of fats, protein and minerals in general terms. Precise nutrient values: Not available in curated database", "emoji": "⚪", "color": "#d9c7a7", "image_url": null}, {"id": "ginger", "label": "ginger", "name": "Ginger", "scientific_name": "Zingiber officinale", "common_names": {"english": ["Ginger"], "hindi": "Adrak (fresh) / Sonth (dry)", "telugu": "Allam (fresh) / Sonti (dry)"}, "category": "both", "origin": "South-East Asia / India", "description": "Knobbly rhizome with pungent heat from gingerol; fresh and dried ginger taste noticeably different.", "culinary_uses": "Chai, curries, marinades, ginger-garlic paste; dry ginger (sonth) in spice blends and sweets.", "storage": "Fresh: refrigerate, use within weeks. Dry powder: airtight jar.", "varieties": "Fresh, dried (sonth), pickled and crystallised forms.", "appearance": "Fresh: tan skin, pale-yellow fibrous flesh. Powder: pale beige.", "nutrition": "Gingerol is its main active compound. Precise nutrient values: Not available in curated database", "emoji": "🫚", "color": "#d7b98a", "image_url": null}, {"id": "saffron", "label": "saffron", "name": "Saffron", "scientific_name": "Crocus sativus", "common_names": {"english": ["Saffron"], "hindi": "Kesar", "telugu": "Kunkumapuvvu"}, "category": "whole", "origin": "Iran; in India, Kashmir (Pampore)", "description": "Hand-picked stigmas of the saffron crocus — the world's most expensive spice by weight. A few strands colour and perfume a dish.", "culinary_uses": "Biryani, kesar milk, sweets, paella; soak strands in warm milk/water before adding.", "storage": "Airtight, dark, cool; a small vial lasts long. Beware dyed imitations.", "varieties": "Kashmiri (mongra), Iranian sargol, Spanish coupe grades.", "appearance": "Thin deep-red threads with slightly wider trumpet tips.", "nutrition": "Contains crocin (colour) and safranal (aroma). Precise nutrient values: Not available in curated database", "emoji": "🟠", "color": "#e65100", "image_url": null}, {"id": "poppy_seeds", "label": "poppy_seeds", "name": "Poppy Seeds", "scientific_name": "Papaver somniferum", "common_names": {"english": ["Poppy Seeds"], "hindi": "Khus Khus", "telugu": "Gasagasalu"}, "category": "whole", "origin": "Mediterranean / Central Asia; grown in India under licence", "description": "Tiny kidney-shaped seeds used to thicken and enrich gravies; white poppy seeds are common in Indian cooking.", "culinary_uses": "Korma gravies, sweets, breads; soak and grind to a paste for curries.", "storage": "Airtight jar; high oil content means they can go rancid — use within months.", "varieties": "White (Indian) and blue/grey (European baking) types.", "appearance": "Minute (about 1 mm) off-white to grey kidney-shaped seeds.", "nutrition": "Source of healthy fats in small amounts. Precise nutrient values: Not available in curated database", "emoji": "⚪", "color": "#bcaaa4", "image_url": null}, {"id": "dry_ginger", "label": "dry_ginger", "name": "Dry Ginger", "scientific_name": "Zingiber officinale (dried rhizome)", "common_names": {"english": ["Dry Ginger"], "hindi": "Sonth / Sukhi Adrak", "telugu": "Sonti"}, "category": "both", "origin": "South-East Asia / India", "description": "Ginger rhizome dried until hard, then used whole or ground. Drying concentrates the heat and changes the flavour from fresh ginger's bright bite to a warmer, more pungent spice.", "culinary_uses": "Chai and masala blends, garam masala, sweets such as sonth ladoo, curries and traditional digestive preparations; usually added as powder.", "storage": "Whole dried pieces or powder in an airtight container away from moisture and light; powder loses aroma faster than whole pieces.", "varieties": "Whole dried ginger (sonth ganth), ground dry ginger powder, and bleached or unbleached dried forms.", "appearance": "Whole: hard, wrinkled, tan to light-brown rhizome pieces. Powder: fine, pale beige to light brown with a warm, pungent smell.", "nutrition": "Contains gingerols and shogaols formed during drying. Precise nutrient values: Not available in curated database", "emoji": "🫚", "color": "#b08968", "image_url": null}];
/* SPICES_FALLBACK_END */

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g,
  (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const pct = (v) => (v == null ? "—" : Math.round(v * 1000) / 10 + "%");
const pretty = (label) => String(label || "").replace(/_/g, " ")
  .replace(/\b\w/g, (c) => c.toUpperCase());

let apiBase = (localStorage.getItem("spiceai_api_base") || "").replace(/\/$/, "");
let threshold = Number(localStorage.getItem("spiceai_threshold") || 50);
let backendOk = false;
let spices = SPICES_FALLBACK.slice();
let currentFile = null;
let lastDetectionId = null;

async function api(path, options) {
  const res = await fetch(apiBase + path, options);
  let data = null;
  try { data = await res.json(); } catch (e) { /* non-JSON */ }
  if (!res.ok) throw new Error((data && data.error) || ("HTTP " + res.status));
  return data;
}
function setBackend(ok) {
  backendOk = ok;
  $("backendBanner").hidden = ok;
}

/* ------------------------------------------------------------- navigation */
function show(view) {
  document.querySelectorAll(".view").forEach((v) => { v.hidden = v.id !== "view-" + view; });
  document.querySelectorAll("#mainNav button").forEach((b) =>
    b.classList.toggle("active", b.dataset.nav === view));
  if (view === "home") loadDashboard();
  if (view === "history") loadHistory();
  if (view === "performance") loadPerformance();
  window.scrollTo({ top: 0, behavior: "smooth" });
}
document.querySelectorAll("[data-nav]").forEach((b) =>
  b.addEventListener("click", () => show(b.dataset.nav)));

/* ------------------------------------------------------------------- TTS */
function speak(spice, lang) {
  if (!("speechSynthesis" in window)) { alert("Text-to-speech is not supported in this browser."); return; }
  speechSynthesis.cancel();
  const names = spice.common_names || {};
  let text;
  if (lang === "hi-IN") text = (names.hindi || spice.name) + ". " + spice.name + ". " + (spice.description || "");
  else if (lang === "te-IN") text = (names.telugu || spice.name) + ". " + spice.name + ". " + (spice.description || "");
  else text = spice.name + ". " + (spice.description || "") + " Uses: " + (spice.culinary_uses || "");
  const u = new SpeechSynthesisUtterance(text);
  u.lang = lang;
  const voice = speechSynthesis.getVoices().find((v) => v.lang && v.lang.startsWith(lang.slice(0, 2)));
  if (voice) u.voice = voice;
  speechSynthesis.speak(u);
}
function ttsButtons(spice) {
  return `<span class="tts">
    <button class="btn ghost small" data-tts="en-IN">🔊 English</button>
    <button class="btn ghost small" data-tts="hi-IN">🔊 Hindi</button>
    <button class="btn ghost small" data-tts="te-IN">🔊 Telugu</button></span>`;
}
function wireTts(container, spice) {
  container.querySelectorAll("[data-tts]").forEach((b) =>
    b.addEventListener("click", () => speak(spice, b.dataset.tts)));
}

/* -------------------------------------------------------------- dashboard */
async function loadDashboard() {
  let d = null;
  try { d = await api("/api/dashboard"); setBackend(true); }
  catch (e) { setBackend(false); }
  const stats = [
    ["🌿", d ? d.total_spices : spices.length, "Supported spices"],
    ["🔍", d ? d.total_predictions : "—", "Total predictions"],
    ["🎯", d && d.accuracy != null ? pct(d.accuracy) : "Not trained yet", "Model accuracy"],
    ["🧠", d ? d.training_status : "Backend offline", "Training status"],
  ];
  $("dashStats").innerHTML = stats.map(([icon, num, lbl]) =>
    `<div class="stat glass"><div class="num">${icon} ${esc(num)}</div><div class="lbl">${lbl}</div></div>`).join("");
  if (!d) {
    $("recentList").innerHTML = `<p class="muted">Connect the backend (<code>python app.py</code>) to see detections.</p>`;
    $("modelInfo").innerHTML = `<p class="muted">Backend not connected. Explore, Compare and the Assistant work offline with built-in data for ${spices.length} spices.</p>`;
    return;
  }
  $("recentList").innerHTML = d.recent.length ? d.recent.map((r) =>
    `<div class="recent-item"><span>${esc(r.spice_name || pretty(r.predicted))}</span>
     <span class="muted">${pct(r.confidence)} · ${esc((r.created_at || "").slice(0, 10))}</span></div>`).join("")
    : `<p class="muted">No detections yet. <a href="#" id="goDetect">Detect your first spice →</a></p>`;
  const go = $("goDetect");
  if (go) go.addEventListener("click", (e) => { e.preventDefault(); show("detect"); });
  const ds = d.dataset;
  $("modelInfo").innerHTML = `
    <p class="kv"><b>Status:</b> ${esc(d.training_status)}</p>
    <p class="kv"><b>Model type:</b> ${esc(d.model_type || "—")}</p>
    <p class="kv"><b>Accuracy:</b> ${d.accuracy != null ? pct(d.accuracy) : "Model not trained yet"}</p>
    <p class="kv"><b>Dataset:</b> ${ds ? `${ds.total ?? "—"} images (train ${ds.train ?? "—"}, val ${ds.val ?? "—"}, test ${ds.test ?? "—"})` : "—"}</p>`;
}

/* ----------------------------------------------------------------- detect */
const drop = $("drop"), fileInput = $("fileInput");
drop.addEventListener("click", () => fileInput.click());
drop.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") fileInput.click(); });
["dragover", "dragenter"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("over"); }));
["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("over"); }));
drop.addEventListener("drop", (e) => { const f = e.dataTransfer.files[0]; if (f) setFile(f); });
fileInput.addEventListener("change", () => { if (fileInput.files[0]) setFile(fileInput.files[0]); });
$("replaceBtn").addEventListener("click", () => fileInput.click());
$("removeBtn").addEventListener("click", () => {
  currentFile = null; fileInput.value = "";
  $("previewBox").hidden = true; $("resultPanel").hidden = true;
  $("detectBtn").disabled = true;
});

function setFile(file) {
  const err = $("detectError");
  if (!/\.(jpe?g|png)$/i.test(file.name)) {
    err.textContent = "Please choose a JPG or PNG image."; err.hidden = false; return;
  }
  if (file.size > 8 * 1024 * 1024) {
    err.textContent = "Image is larger than 8 MB."; err.hidden = false; return;
  }
  err.hidden = true;
  currentFile = file;
  $("previewImg").src = URL.createObjectURL(file);
  $("previewBox").hidden = false;
  $("detectBtn").disabled = false;
}

$("detectBtn").addEventListener("click", async () => {
  if (!currentFile) return;
  const btn = $("detectBtn"), err = $("detectError");
  btn.disabled = true; btn.textContent = "⏳ Detecting…"; err.hidden = true;
  const form = new FormData();
  form.append("image", currentFile);
  try {
    const r = await api("/api/predict", { method: "POST", body: form });
    setBackend(true);
    renderResult(r);
  } catch (e) {
    err.textContent = e.message.includes("Failed to fetch") || e.message.includes("NetworkError")
      ? "Backend not connected — run python app.py locally for AI detection."
      : e.message;
    err.hidden = false;
    if (err.textContent.startsWith("Backend")) setBackend(false);
  } finally {
    btn.disabled = false; btn.textContent = "🔍 Detect spice";
  }
});

function renderResult(r) {
  lastDetectionId = r.detection_id;
  const spice = r.spice || {};
  const uncertain = r.uncertain || (r.confidence * 100 < threshold);
  const panel = $("resultPanel");
  panel.innerHTML = `<div class="result glass">
    ${uncertain ? `<div class="uncertain">⚠️ Unable to identify this spice confidently. Please upload a clearer image.</div>` : ""}
    <div class="result-grid">
      <img class="main" src="${esc(apiBase + (r.image_url || ""))}" alt="Detected spice"
           onerror="this.src='${esc($("previewImg").src)}'">
      <div>
        <p class="muted small">Prediction</p>
        <h2 style="font-size:1.8rem">${esc(spice.emoji || "🌿")} ${esc(spice.name || pretty(r.predicted))}</h2>
        <p class="sci">${esc(spice.scientific_name || "")}</p>
        <p class="conf">${pct(r.confidence)} confidence</p>
        <p class="muted small">Processing time: ${esc(r.processing_ms)} ms${r.model_version ? " · model " + esc(r.model_version) : ""}</p>
        <h3 style="margin-top:14px;color:var(--gold2)">Top 3 matches</h3>
        ${(r.top3 || []).map((t) => `<div class="bar-row"><span>${esc(pretty(t.label))}</span>
          <span class="bar"><i style="width:${Math.round(t.confidence * 100)}%"></i></span>
          <span>${pct(t.confidence)}</span></div>`).join("")}
        <p style="margin-top:12px">${esc(spice.description || "")}</p>
        <div class="row wrap-row">${ttsButtons(spice)}
          <a class="btn gold small" href="${esc(apiBase)}/api/report/${r.detection_id}" download>⬇ PDF report</a>
          <button class="btn ghost small" id="viewSpiceBtn">Full spice details</button>
        </div>
        <div class="row wrap-row" id="feedbackRow">
          <span class="muted">Was this correct?</span>
          <button class="btn ghost small" id="fbYes">👍 Yes</button>
          <button class="btn ghost small" id="fbNo">👎 No</button>
          <span id="fbMsg" class="muted small"></span>
        </div>
        <div class="row" id="fbSuggest" hidden>
          <select id="fbSelect">${spices.map((s) =>
            `<option value="${esc(s.label)}">${esc(s.name)}</option>`).join("")}</select>
          <button class="btn gold small" id="fbSend">Send correction</button>
        </div>
      </div>
    </div></div>`;
  panel.hidden = false;
  wireTts(panel, spice);
  $("viewSpiceBtn").addEventListener("click", () => openSpice(spice.label || r.predicted));
  const sendFeedback = async (correct, suggested) => {
    try {
      await api("/api/feedback", { method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ detection_id: r.detection_id, correct, suggested }) });
      $("fbMsg").textContent = "Thanks! Feedback saved for review.";
      $("fbSuggest").hidden = true;
    } catch (e) { $("fbMsg").textContent = e.message; }
  };
  $("fbYes").addEventListener("click", () => sendFeedback(true, null));
  $("fbNo").addEventListener("click", () => { $("fbSuggest").hidden = false; });
  $("fbSend").addEventListener("click", () => sendFeedback(false, $("fbSelect").value));
  panel.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

/* webcam */
let camStream = null;
$("webcamBtn").addEventListener("click", async () => {
  try {
    camStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
    $("webcamVideo").srcObject = camStream;
    $("webcamBox").hidden = false;
  } catch (e) {
    const err = $("detectError");
    err.textContent = "Camera not available: " + e.message; err.hidden = false;
  }
});
function stopCam() {
  if (camStream) camStream.getTracks().forEach((t) => t.stop());
  camStream = null; $("webcamBox").hidden = true;
}
$("webcamStopBtn").addEventListener("click", stopCam);
$("captureBtn").addEventListener("click", () => {
  const v = $("webcamVideo"), c = document.createElement("canvas");
  c.width = v.videoWidth || 640; c.height = v.videoHeight || 480;
  c.getContext("2d").drawImage(v, 0, 0);
  c.toBlob((blob) => {
    if (blob) setFile(new File([blob], "webcam.jpg", { type: "image/jpeg" }));
    stopCam();
  }, "image/jpeg", 0.92);
});

/* batch */
$("batchBtn").addEventListener("click", () => $("batchInput").click());
$("batchInput").addEventListener("change", async () => {
  const files = [...$("batchInput").files];
  if (!files.length) return;
  const panel = $("batchPanel");
  panel.innerHTML = `<p class="muted">⏳ Detecting ${files.length} image(s)…</p>`;
  panel.hidden = false;
  const form = new FormData();
  files.forEach((f) => form.append("images", f));
  try {
    const data = await api("/api/predict/batch", { method: "POST", body: form });
    setBackend(true);
    const rows = data.results.map((r) => r.error
      ? `<tr><td>${esc(r.filename || "")}</td><td colspan="3" class="error">${esc(r.error)}</td></tr>`
      : `<tr><td>${esc(r.filename || "")}</td><td>${esc((r.spice || {}).name || pretty(r.predicted))}</td>
         <td>${pct(r.confidence)}</td><td>${r.uncertain ? "⚠️ uncertain" : "✓"}</td></tr>`).join("");
    panel.innerHTML = `<h2 style="margin-top:20px">Batch results (${data.count})</h2>
      <div class="table-scroll"><table><tr><th>File</th><th>Prediction</th><th>Confidence</th><th>Status</th></tr>${rows}</table></div>
      <div class="row"><button class="btn gold small" id="batchCsv">⬇ Download CSV</button></div>`;
    $("batchCsv").addEventListener("click", () => {
      const csv = "filename,predicted,confidence,uncertain\n" + data.results.map((r) =>
        [r.filename || "", r.predicted || "", r.confidence ?? "", r.uncertain ?? ""]
          .map((x) => `"${String(x).replace(/"/g, '""')}"`).join(",")).join("\n");
      const a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
      a.download = "spiceai_batch.csv"; a.click();
    });
  } catch (e) {
    panel.innerHTML = `<p class="error">${esc(e.message)}</p>`;
  }
});

/* ---------------------------------------------------------------- explore */
async function loadSpices() {
  try {
    const data = await api("/api/spices?sort=name");
    spices = data.spices; setBackend(true);
  } catch (e) { spices = SPICES_FALLBACK.slice(); setBackend(false); }
  renderSpices(); fillCompare(); fillChatChips();
}
function filteredSpices() {
  const q = $("spiceSearch").value.trim().toLowerCase();
  const cat = $("spiceCategory").value, sort = $("spiceSort").value;
  let rows = spices.filter((s) =>
    (cat === "all" || s.category === cat || s.category === "both") &&
    (!q || [s.name, s.label, s.scientific_name, s.common_names?.hindi,
            s.common_names?.telugu, s.description].join(" ").toLowerCase().includes(q)));
  rows.sort((a, b) => sort === "name_desc" ? b.name.localeCompare(a.name)
    : sort === "category" ? (a.category + a.name).localeCompare(b.category + b.name)
    : a.name.localeCompare(b.name));
  return rows;
}
function spiceVisual(s, cls) {
  const img = backendOk
    ? `<img src="${esc(apiBase)}/api/spices/${esc(s.label)}/image" alt="${esc(s.name)}"
         onerror="this.remove()">` : "";
  return `<div class="${cls}" style="--c:${esc(s.color || "#2e7d32")}">${img}<span>${esc(s.emoji || "🌿")}</span></div>`;
}
function renderSpices() {
  const rows = filteredSpices();
  $("spiceGrid").innerHTML = rows.length ? rows.map((s) => `
    <article class="spice-card glass" data-spice="${esc(s.label)}" tabindex="0">
      ${spiceVisual(s, "spice-visual")}
      <div class="spice-body">
        <h3>${esc(s.name)}</h3>
        <p class="sci">${esc(s.scientific_name || "")}</p>
        <p class="muted small">${esc(s.common_names?.hindi || "")} · ${esc(s.common_names?.telugu || "")}</p>
        <span class="tag">${esc(s.category)}</span><span class="tag">${esc(s.origin || "")}</span>
      </div>
    </article>`).join("")
    : `<p class="muted">No spices match your search.</p>`;
  document.querySelectorAll("[data-spice]").forEach((card) => {
    card.addEventListener("click", () => openSpice(card.dataset.spice));
    card.addEventListener("keydown", (e) => { if (e.key === "Enter") openSpice(card.dataset.spice); });
  });
}
["spiceSearch", "spiceCategory", "spiceSort"].forEach((id) =>
  $(id).addEventListener("input", renderSpices));

function spiceDetailHtml(s) {
  const kv = (k, v) => v ? `<p class="kv"><b>${k}:</b> ${esc(v)}</p>` : "";
  return `${spiceVisual(s, "detail-visual")}
    <h2 style="font-size:1.7rem">${esc(s.emoji || "")} ${esc(s.name)}</h2>
    <p class="sci">${esc(s.scientific_name || "")}</p>
    <div class="row wrap-row">${ttsButtons(s)}</div>
    ${kv("Hindi name", s.common_names?.hindi)}
    ${kv("Telugu name", s.common_names?.telugu)}
    ${kv("Category", s.category)}
    ${kv("Origin", s.origin)}
    ${kv("Description", s.description)}
    ${kv("Culinary uses", s.culinary_uses)}
    ${kv("Storage", s.storage)}
    ${kv("Varieties", s.varieties)}
    ${kv("Appearance / identification", s.appearance)}
    ${kv("Nutrition notes", s.nutrition)}`;
}
async function openSpice(label) {
  let s = spices.find((x) => x.label === label);
  if (backendOk) {
    try { s = (await api("/api/spices/" + encodeURIComponent(label))).spice; } catch (e) { /* keep local */ }
  }
  if (!s) return;
  $("modalContent").innerHTML = spiceDetailHtml(s);
  wireTts($("modalContent"), s);
  $("spiceModal").hidden = false;
}
$("modalClose").addEventListener("click", () => { $("spiceModal").hidden = true; speechSynthesis?.cancel(); });
$("spiceModal").addEventListener("click", (e) => { if (e.target === $("spiceModal")) $("spiceModal").hidden = true; });

/* ---------------------------------------------------------------- history */
async function loadHistory() {
  $("historyCsv").href = apiBase + "/api/history/export.csv";
  const q = $("historySearch").value.trim(), date = $("historyDate").value;
  const params = new URLSearchParams();
  if (q) params.set("q", q);
  if (date) params.set("date", date);
  try {
    const data = await api("/api/history?" + params);
    setBackend(true);
    $("historyList").innerHTML = data.history.length ? data.history.map((h) => `
      <div class="hist-item glass">
        <img src="${esc(apiBase + (h.image_url || ""))}" alt="" onerror="this.style.visibility='hidden'">
        <div class="grow"><b>${esc(h.spice_name || pretty(h.predicted))}</b>
          <span class="muted">· ${pct(h.confidence)} · ${esc(h.processing_ms)} ms</span>
          <div class="muted small">${esc((h.created_at || "").replace("T", " ").slice(0, 19))} UTC</div></div>
        <button class="btn ghost small" data-view="${esc(h.predicted)}">View spice</button>
        <a class="btn ghost small" href="${esc(apiBase)}/api/report/${h.id}" download>PDF</a>
        <button class="btn ghost small" data-del="${h.id}">🗑 Delete</button>
      </div>`).join("")
      : `<p class="muted">No detections found.</p>`;
    document.querySelectorAll("[data-del]").forEach((b) => b.addEventListener("click", async () => {
      if (!confirm("Delete this detection?")) return;
      await api("/api/history/" + b.dataset.del, { method: "DELETE" });
      loadHistory();
    }));
    document.querySelectorAll("[data-view]").forEach((b) =>
      b.addEventListener("click", () => openSpice(b.dataset.view)));
  } catch (e) {
    setBackend(false);
    $("historyList").innerHTML = `<p class="muted">Backend not connected — history needs <code>python app.py</code> running.</p>`;
  }
}
["historySearch", "historyDate"].forEach((id) => $(id).addEventListener("input", loadHistory));
$("historyClear").addEventListener("click", () => {
  $("historySearch").value = ""; $("historyDate").value = ""; loadHistory();
});

/* ------------------------------------------------------------ performance */
async function loadPerformance() {
  const box = $("perfContent");
  let data;
  try { data = await api("/api/model-performance"); setBackend(true); }
  catch (e) {
    setBackend(false);
    box.innerHTML = `<div class="card glass"><p>Backend not connected — run <code>python app.py</code> to see model performance.</p></div>`;
    return;
  }
  if (!data.trained) {
    box.innerHTML = `<div class="card glass"><h2>Model not trained yet</h2>
      <p class="muted">Train the model (train.py / evaluate.py) to generate <code>reports/metrics.json</code>, then refresh this page. No accuracy is claimed until then.</p></div>`;
    return;
  }
  const m = data.metrics, g = data.graphs || {};
  const cards = [["Accuracy", m.accuracy], ["Precision (macro)", m.precision_macro],
                 ["Recall (macro)", m.recall_macro], ["F1 (macro)", m.f1_macro]];
  let html = `<div class="stats">${cards.map(([lbl, v]) =>
    `<div class="stat glass"><div class="num">${pct(v)}</div><div class="lbl">${lbl}</div></div>`).join("")}</div>`;
  const t = m.training || {}, ds = m.dataset_counts || {};
  html += `<div class="card glass"><h2>Training</h2>
    <p class="kv"><b>Model type:</b> ${esc(t.model_type || "—")} · <b>Epochs:</b> ${esc(t.epochs ?? "—")} ·
    <b>Best val accuracy:</b> ${pct(t.best_val_accuracy)} · <b>Trained at:</b> ${esc(t.trained_at || "—")}</p>
    <p class="kv"><b>Dataset:</b> ${esc(ds.total ?? "—")} images (train ${esc(ds.train ?? "—")}, val ${esc(ds.val ?? "—")}, test ${esc(ds.test ?? "—")})</p></div>`;
  if (m.per_class) {
    html += `<div class="card glass"><h2>Per-class performance</h2><div class="table-scroll"><table>
      <tr><th>Spice</th><th>Precision</th><th>Recall</th><th>F1</th><th>Accuracy</th><th>Support</th></tr>
      ${Object.entries(m.per_class).map(([label, v]) => `<tr><td>${esc(pretty(label))}</td>
        <td>${pct(v.precision)}</td><td>${pct(v.recall)}</td><td>${pct(v.f1)}</td>
        <td>${pct(v.accuracy)}</td><td>${esc(v.support ?? "—")}</td></tr>`).join("")}
      </table></div></div>`;
  }
  if (g.confusion_matrix) html += `<div class="card glass"><h2>Confusion matrix</h2>
    <img class="perf-img" src="${esc(apiBase + g.confusion_matrix)}" alt="Confusion matrix"></div>`;
  else if (m.confusion_matrix?.labels) {
    const cm = m.confusion_matrix;
    html += `<div class="card glass"><h2>Confusion matrix</h2><div class="table-scroll"><table class="cm">
      <tr><th></th>${cm.labels.map((l) => `<th>${esc(pretty(l))}</th>`).join("")}</tr>
      ${cm.matrix.map((row, i) => `<tr><th>${esc(pretty(cm.labels[i]))}</th>
        ${row.map((v, j) => `<td class="${i === j ? "hot" : ""}">${esc(v)}</td>`).join("")}</tr>`).join("")}
      </table></div></div>`;
  }
  if (g.training_curves) html += `<div class="card glass"><h2>Training curves</h2>
    <img class="perf-img" src="${esc(apiBase + g.training_curves)}" alt="Training curves"></div>`;
  if (g.dataset_distribution) html += `<div class="card glass"><h2>Dataset distribution</h2>
    <img class="perf-img" src="${esc(apiBase + g.dataset_distribution)}" alt="Dataset distribution"></div>`;
  box.innerHTML = html;
}

/* ---------------------------------------------------------------- compare */
function fillCompare() {
  const opts = spices.map((s) => `<option value="${esc(s.label)}">${esc(s.emoji || "")} ${esc(s.name)}</option>`).join("");
  $("compareA").innerHTML = opts; $("compareB").innerHTML = opts;
  if (spices.length > 1) { $("compareA").value = spices[0].label; $("compareB").value = spices[1].label; }
  renderCompare();
}
function renderCompare() {
  const a = spices.find((s) => s.label === $("compareA").value);
  const b = spices.find((s) => s.label === $("compareB").value);
  if (!a || !b) return;
  $("compareResult").innerHTML = [a, b].map((s) =>
    `<div class="card glass">${spiceDetailHtml(s)}</div>`).join("");
  $("compareResult").querySelectorAll(".card").forEach((card, i) =>
    wireTts(card, [a, b][i]));
}
["compareA", "compareB"].forEach((id) => $(id).addEventListener("change", renderCompare));

/* -------------------------------------------------------------- assistant */
function findSpices(text) {
  const t = " " + text.toLowerCase() + " ";
  return spices.filter((s) => {
    const names = [s.name, s.label.replace(/_/g, " "), s.common_names?.hindi,
                   s.common_names?.telugu, s.label.split("_")[0]]
      .filter(Boolean).map((n) => n.toLowerCase().replace(/\(.*?\)/g, "").trim());
    return names.some((n) => n.length > 2 && t.includes(n));
  });
}
function assistantAnswer(question) {
  const q = question.toLowerCase();
  const found = findSpices(question);
  if (/list|which spices|all spices|supported/.test(q))
    return "SpiceAI supports these " + spices.length + " spices:\n" +
      spices.map((s) => "• " + s.name + " (" + (s.common_names?.telugu || "") + ")").join("\n");
  if (!found.length)
    return "I don't have that in the SpiceAI database, so I won't guess. Ask me about one of the 20 supported spices — for example turmeric, cumin or cardamom — or type 'list spices'.";
  if (found.length >= 2 && /differ|vs|versus|compare|between/.test(q)) {
    const [a, b] = found;
    return `${a.name} vs ${b.name}\n\n` +
      `• Appearance: ${a.name} — ${a.appearance} ${b.name} — ${b.appearance}\n` +
      `• Uses: ${a.name} — ${a.culinary_uses} ${b.name} — ${b.culinary_uses}\n` +
      `• Names: ${a.name} = ${a.common_names?.hindi} / ${a.common_names?.telugu}; ` +
      `${b.name} = ${b.common_names?.hindi} / ${b.common_names?.telugu}.`;
  }
  const s = found[0];
  if (/store|storage|keep|fresh|shelf/.test(q)) return `Storing ${s.name}: ${s.storage}`;
  if (/use|cook|recipe|dish|add/.test(q)) return `Uses of ${s.name}: ${s.culinary_uses}`;
  if (/identif|recogn|look|tell|difference|distinguish/.test(q))
    return `Identifying ${s.name}: ${s.appearance} ${s.description}`;
  if (/origin|from|grow|where/.test(q)) return `${s.name} origin: ${s.origin}. ${s.description}`;
  if (/variet|type|kind/.test(q)) return `${s.name} varieties: ${s.varieties}`;
  if (/nutrition|health|benefit|vitamin/.test(q))
    return `Nutrition notes for ${s.name}: ${s.nutrition} (General information only, not medical advice.)`;
  if (/hindi|telugu|name|called/.test(q))
    return `${s.name} — Hindi: ${s.common_names?.hindi}, Telugu: ${s.common_names?.telugu}, Scientific: ${s.scientific_name}.`;
  return `${s.emoji || ""} ${s.name} (${s.scientific_name})\nHindi: ${s.common_names?.hindi} · Telugu: ${s.common_names?.telugu}\n${s.description}\nUses: ${s.culinary_uses}`;
}
function addMsg(text, who) {
  const div = document.createElement("div");
  div.className = "msg " + who; div.textContent = text;
  $("chatBox").appendChild(div);
  $("chatBox").scrollTop = $("chatBox").scrollHeight;
}
function askAssistant() {
  const input = $("chatInput"), q = input.value.trim();
  if (!q) return;
  addMsg(q, "user"); input.value = "";
  setTimeout(() => addMsg(assistantAnswer(q), "bot"), 250);
}
$("chatSend").addEventListener("click", askAssistant);
$("chatInput").addEventListener("keydown", (e) => { if (e.key === "Enter") askAssistant(); });
function fillChatChips() {
  const chips = ["List spices", "How do I store turmeric?",
    "Difference between cumin and carom seeds", "Uses of cardamom",
    "How to identify saffron?"];
  $("chatChips").innerHTML = chips.map((c) =>
    `<button class="chip">${esc(c)}</button>`).join("");
  $("chatChips").querySelectorAll(".chip").forEach((chip) =>
    chip.addEventListener("click", () => { $("chatInput").value = chip.textContent; askAssistant(); }));
}

/* --------------------------------------------------------------- settings */
$("apiBaseInput").value = apiBase;
$("thresholdInput").value = threshold;
$("settingsSave").addEventListener("click", () => {
  apiBase = $("apiBaseInput").value.trim().replace(/\/$/, "");
  threshold = Math.min(100, Math.max(0, Number($("thresholdInput").value) || 50));
  localStorage.setItem("spiceai_api_base", apiBase);
  localStorage.setItem("spiceai_threshold", String(threshold));
  $("settingsSaved").textContent = "Saved ✓ Reconnecting…";
  loadSpices().then(loadDashboard);
});

/* ---------------------------------------------------- PWA install + SW */
let deferredInstall = null;
const installBtn = $("installBtn");
if (window.matchMedia("(display-mode: standalone)").matches || window.navigator.standalone)
  installBtn.hidden = true;
window.addEventListener("beforeinstallprompt", (e) => {
  e.preventDefault(); deferredInstall = e; installBtn.hidden = false;
});
installBtn.addEventListener("click", async () => {
  if (deferredInstall) {
    deferredInstall.prompt();
    await deferredInstall.userChoice;
    deferredInstall = null; installBtn.hidden = true;
  } else {
    const isIOS = /iPhone|iPad|iPod/.test(navigator.userAgent);
    alert(isIOS
      ? "iPhone lo Safari lo ee page open cheyyi → Share (⬆) → Add to Home Screen → Add."
      : "Browser menu (⋮) → Install app / Add to Home screen. If the option is missing, refresh and wait a few seconds.");
  }
});
window.addEventListener("appinstalled", () => { installBtn.hidden = true; });
if ("serviceWorker" in navigator)
  window.addEventListener("load", () => navigator.serviceWorker.register("sw.js").catch(() => {}));

/* ------------------------------------------------------------------- init */
addMsg("Namaste! 🙏 Ask me about any of the 20 spices — uses, storage, differences or identification tips.", "bot");
loadSpices().then(() => show("home"));
