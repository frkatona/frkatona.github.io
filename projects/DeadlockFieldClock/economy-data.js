/* Economy reviewed: 2026-11-29, through the 2026-11-27 follow-up patch.
 * Curated hero-guide snapshot: 2026-10-12. No live API or game connection.
 * Formulas are full, unshared bounties. Fractions are retained for plotting.
 * Guide milestones are editorial build advice; their minute marks are our model,
 * NOT timings claimed by the guide authors. See plots.html for assumptions.
 */
(() => {
  "use strict";
  const heroes = [
    ["abrams", "Abrams"], ["apollo", "Apollo"], ["baba", "Baba"],
    ["bebop", "Bebop"], ["billy", "Billy"], ["calico", "Calico"],
    ["celeste", "Celeste"], ["deadman-danny", "Deadman Danny"],
    ["the-doorman", "The Doorman"], ["drifter", "Drifter"], ["dynamo", "Dynamo"],
    ["graves", "Graves"], ["grey-talon", "Grey Talon"], ["haze", "Haze"],
    ["holliday", "Holliday"], ["infernus", "Infernus"], ["ivy", "Ivy"],
    ["kelvin", "Kelvin"], ["lady-geist", "Lady Geist"], ["lash", "Lash"],
    ["mcginnis", "McGinnis"], ["mina", "Mina"], ["mirage", "Mirage"],
    ["mo-and-krill", "Mo & Krill"], ["nurse-harrow", "Nurse Harrow"],
    ["paige", "Paige"], ["paradox", "Paradox"], ["pocket", "Pocket"],
    ["rat-king", "Rat King"], ["rem", "Rem"], ["seven", "Seven"],
    ["shiv", "Shiv"], ["silver", "Silver"], ["sinclair", "Sinclair"],
    ["solomon", "Solomon"], ["venator", "Venator"], ["victor", "Victor"],
    ["vindicta", "Vindicta"], ["violet", "Violet"], ["viscous", "Viscous"],
    ["vyper", "Vyper"], ["warden", "Warden"], ["wraith", "Wraith"], ["yamato", "Yamato"],
  ].map(([id, name]) => ({ id, name, image: `counterbuy-assets/heroes/${id}.webp` }));

  // Short paraphrases of the linked author guides, not universal build prescriptions.
  const guides = {
    "calico": { title: "4.8k Spirit investment", kind: "investment", souls: 4800,
      author: "Hydration", updated: "2026-03-09", slug: "calico",
      note: "The Spirit build aims for this investment bonus before committing to all-ins." },
    "graves": { title: "Toxic Bullets", kind: "item", souls: 3200,
      author: "Hydration", updated: "2026-03-09", slug: "graves-build",
      note: "A key mid-game damage purchase for this carry build." },
    "grey-talon": { title: "Charged Shot · T2 rush", kind: "ability", souls: 2600,
      author: "Vegas", updated: "2026-02-05", slug: "grey-talon",
      note: "The guide prioritizes the second upgrade. The earliest threshold assumes all first 3 AP go into Charged Shot." },
    "lash": { title: "Stamina Mastery", kind: "item", souls: 3200,
      author: "Hydration", updated: "2026-05-10", slug: "hydration-lash",
      note: "A mobility spike for initiating, finding isolated targets, and escaping." },
    "paradox": { title: "Spirit Burn", kind: "item", souls: 6400,
      author: "Sharky", updated: "2026-08-03", slug: "sharky-paradox",
      note: "A late-build Spirit damage spike. Increase earlier spending to fit your actual buy order." },
    "sinclair": { title: "4.8k Weapon investment", kind: "investment", souls: 4800,
      author: "Vegas", updated: "2026-02-05", slug: "sinclair",
      note: "After the Spirit core, the guide targets the Weapon investment bonus for stronger bolt follow-ups." },
    "vindicta": { title: "4.8k Vitality investment", kind: "investment", souls: 4800,
      author: "Suzu", updated: "2026-10-06", slug: "suzu-hybrid-vindicta",
      note: "This hybrid guide emphasizes the Vitality bonus to make a fragile carry harder to kill." },
    "viscous": { title: "4.8k Vitality investment", kind: "investment", souls: 4800,
      author: "Vegas", updated: "2026-02-05", slug: "viscous",
      note: "Lifestrike plus Battle Vest reaches the first Vitality spike in this Spirit/ball build." },
    "wraith": { title: "Ricochet", kind: "item", souls: 6400,
      author: "Rina", updated: "2026-07-26", slug: "carry-wraith-rina",
      note: "A farming spike for this carry build, helping generate cards and clear groups." },
  };
  const sources = {
    trooper: "https://deadlock.wiki/Trooper",
    box: "https://deadlock.wiki/Crates",
    sinner: "https://deadlock.wiki/Sinner",
    spawns: "https://deadlock.wiki/The_Cursed_Apple",
    boons: "https://deadlock.wiki/Boon",
    investment: "https://deadlock.wiki/Items",
    waves: "https://dramalock.org/guides/deadlock-creeps-troopers-lane-guide/",
    camps: "https://deadlock.wiki/Haunt",
    campModel: "https://mobalytics.gg/deadlock/guides/jungle-guide",
    kills: "https://deadlock.wiki/Deadlock:Tools",
    killDistribution: "https://www.dltimes.com/articles/deadlock-comeback-system",
    rift: "https://deadlock.wiki/Unstable_Rift",
    urn: "https://deadlock.wiki/Soul_Urn",
    patch: "https://store.steampowered.com/news/app/1422450/view/680768104678032838",
  };
  // Representative composition means, NOT a census weighted by map locations.
  // Medium: mean of [2S+M, S+2M, 3M]. Large: mean of [L+2M, 3L].
  const campCompositions = Object.freeze({
    "small-camp": { start: 2, small: 3, medium: 0, large: 0 },
    "medium-camp": { start: 5, small: 1, medium: 2, large: 0 },
    "large-camp": { start: 8, small: 0, medium: 1, large: 2 },
  });
  const rewardRules = Object.freeze({
    npcComebackCap: 0.285,
    // Nov 26 says approximately 5% less comeback souls from all sources.
    // Apply that reduction to the prior special-bonus model, not the base.
    // These two special-bonus bands are estimates, not verified hard caps.
    specialComebackScale: 0.95,
    firstKillBonus: 175,
  });
  const hauntValues = minute => ({ small: 43 + 0.46 * minute,
    medium: 71 + 0.77 * minute, large: 189 + 2.04 * minute });
  const initiallyHidden = Object.freeze(["rift", "urn", "hero-kill"]);
  const initialHiddenSeries = saved => [...new Set([
    ...(Array.isArray(saved) ? saved.filter(id => typeof id === "string") : []),
    ...initiallyHidden,
  ])];
  const bounty = (type, minute, { wave = false, run = false, onDrop = false, soloKill = true, riftTeam = false } = {}) => {
    const t = Math.max(0, minute);
    if (type === "creep") return (100 + 2 * t) * (wave ? 4 : 1);
    if (type === "box") return t < 3 ? null : (18 + 2 * t) * (onDrop ? 1 : 0.6) * (run ? 10 : 1);
    if (type === "sinner") return t < 8 ? null : 310 + 3.35 * t;
    // Nominal first Rift; actual availability varies. No comeback bonus.
    if (type === "rift") return t < 13 ? null : (1482 + 222 * (t - 13)) / (riftTeam ? 1 : 6);
    // Latest scheduled Urn spawn, not a tracked live urn. No decay or sharing.
    if (type === "urn") return t < 10 ? null : 250 + 70 * (Math.floor(t / 5) * 5);
    const camp = campCompositions[type];
    // Published post-Nov-26 tier coefficients; curves retain fractions.
    if (camp) {
      const values = hauntValues(t);
      return t < camp.start ? null : camp.small * values.small + camp.medium * values.medium + camp.large * values.large;
    }
    // Equal team net worth, victim at killer-team average; no first-kill,
    // comeback or hero-specific bonus, no dropped haunted souls. Continuous
    // reward curve (actual per-kill rounding can differ by about one soul).
    if (type === "hero-kill") return Math.min(2200, 200 + 50 * t) * (soloKill ? 1.25 : 1);
    throw new Error(`Unknown bounty type: ${type}`);
  };
  const waveInterval = minute => minute >= 35 ? 20 : minute >= 20 ? 25 : 30;
  const laneSupply = minute => bounty("creep", minute, { wave: true }) * 60 / waveInterval(minute);
  // Scenario envelopes, not confidence intervals. First-kill/item bonuses and
  // passive catch-up pools are excluded. Rift/hero special bonuses use the
  // linked reward-formula reference; no generic NPC bonus is stacked on them.
  const bountyRange = (type, minute, options = {}) => {
    const value = bounty(type, minute, options);
    if (value == null) return null;
    if (type === "hero-kill") {
      const base = bounty(type, minute, { soloKill: false });
      const cap = minute < 8 ? 5 : 7;
      return { min: base * 0.498 * 2.2 / 7.2,
        max: base * 1.25 * (1 + 0.30 * 0.40 * rewardRules.specialComebackScale * (cap + 0.15 - 1)),
        note: "Killer payout: five assisters without bonuses → solo plus modeled maximum direct comeback share, assuming no redirect. Prior special-bonus formula adjusted down 5% per Nov 26; approximate, not a verified hard cap. First-kill, passive catch-up and hero/item bonuses excluded." };
    }
    if (type === "creep") return { min: value * 0.16, max: value * (1 + rewardRules.npcComebackCap),
      note: "Personal reward: six-player lane share → solo with up to 28.5% NPC comeback bonus and no redirect. Full wave when selected. No denies or passive catch-up pool." };
    if (type === "box") return { min: options.onDrop ? value : 0,
      max: bounty(type, minute, { ...options, onDrop: true }),
      note: options.onDrop ? "Every selected box is assumed to drop; no random-drop band in this mode."
        : "Possible drop outcomes: zero drops → every selected box drops. The line is the 60% drop-rate mean, not the center of a confidence interval." };
    if (type === "urn") return { min: 0, max: value,
      note: "Zero after decay/denies → full courier bounty before bonuses. Orb sharing can reduce the courier's reward. Urn's special comeback bonus has no verified cap here and is excluded; rewards can exceed this band." };
    if (type === "rift") return { min: value, max: value * (1 + 10 / 7 * rewardRules.specialComebackScale),
      note: "Successful capture: normal reward → prior special-bonus estimate reduced by 5% per Nov 26. Selected per-hero or team basis, no redirect. Approximate, not a verified hard cap; draw/orb outcomes excluded." };
    if (type === "sinner") return { min: value / 6, max: value * (1 + rewardRules.npcComebackCap),
      note: "One machine, shared six ways → solo with up to 28.5% NPC comeback bonus and no redirect. Excludes permanent buffs and passive catch-up pools." };
    const { small: s, medium: m, large: l } = hauntValues(Math.max(0, minute));
    const layouts = { "small-camp": [3 * s, 3 * s], "medium-camp": [2 * s + m, 3 * m], "large-camp": [l + 2 * m, 3 * l] };
    const [low, high] = layouts[type];
    return { min: low / 6, max: high * (1 + rewardRules.npcComebackCap),
      note: "Modeled camp layouts: lowest modeled composition shared six ways → highest modeled composition solo with up to 28.5% NPC comeback bonus and no redirect. Current map has additional layouts outside this model." };
  };
  const laneRange = minute => ({ min: laneSupply(minute) * 0.16, max: laneSupply(minute) * (1 + rewardRules.npcComebackCap) });
  const milestoneTime = (totalSouls, income) => Math.max(0, (totalSouls - 600) / Math.max(1, income));
  const api = Object.freeze({ heroes, guides, sources, campCompositions, rewardRules, initialHiddenSeries, bounty, bountyRange, laneRange, waveInterval, laneSupply, milestoneTime });
  if (typeof window !== "undefined") window.DeadlockEconomy = api;
  if (typeof module !== "undefined") module.exports = api;
})();
