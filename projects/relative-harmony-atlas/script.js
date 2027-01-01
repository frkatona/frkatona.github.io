const featureMeta = {
  offTonicStarts: {
    label: "Phrase starts off tonic",
    logic: "Phrase launches can begin on vi, ii, IV, or V before the first tonic arrival."
  },
  modeMixture: {
    label: "Primary mode mixture",
    logic: "Borrowed iv, bVI, and bVII introduce parallel-minor color and backdoor motion."
  },
  secondaryDominants: {
    label: "Secondary dominants",
    logic: "Applied dominants briefly tonicize ii, iii, vi, and V before handing off to their targets."
  },
  colorTones: {
    label: "Extensions, sus, altered",
    logic: "Extensions and altered dominants decorate the same functional lane instead of replacing it."
  },
  chromaticism: {
    label: "Chromaticism",
    logic: "Chromatic approach sonorities create directional detours that still resolve with purpose."
  },
  modulation: {
    label: "Modulation",
    logic: "A pivot harmony can reinterpret the key center, then move through a new dominant to a new tonic."
  }
};

const keyCenterOptions = [
  { value: "none", label: "None", root: null, preferSharps: true },
  { value: "C", label: "C major", root: 0, preferSharps: true },
  { value: "Db", label: "Db major", root: 1, preferSharps: false },
  { value: "D", label: "D major", root: 2, preferSharps: true },
  { value: "Eb", label: "Eb major", root: 3, preferSharps: false },
  { value: "E", label: "E major", root: 4, preferSharps: true },
  { value: "F", label: "F major", root: 5, preferSharps: false },
  { value: "F#", label: "F# major", root: 6, preferSharps: true },
  { value: "G", label: "G major", root: 7, preferSharps: true },
  { value: "Ab", label: "Ab major", root: 8, preferSharps: false },
  { value: "A", label: "A major", root: 9, preferSharps: true },
  { value: "Bb", label: "Bb major", root: 10, preferSharps: false },
  { value: "B", label: "B major", root: 11, preferSharps: true }
];

const keyCenterMap = new Map(keyCenterOptions.map((option) => [option.value, option]));
const sharpNoteNames = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
const flatNoteNames = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"];

const absoluteChordSpecs = {
  i: { offset: 0, suffix: "" },
  iii: { offset: 4, suffix: "m" },
  vi: { offset: 9, suffix: "m" },
  IV: { offset: 5, suffix: "" },
  ii: { offset: 2, suffix: "m" },
  V: { offset: 7, suffix: "" },
  vii: { offset: 11, suffix: "dim" },
  iv: { offset: 5, suffix: "m" },
  bVII: { offset: 10, suffix: "" },
  bVI: { offset: 8, suffix: "" },
  V_iii: { offset: 11, suffix: "7" },
  V_vi: { offset: 4, suffix: "7" },
  V_ii: { offset: 9, suffix: "7" },
  V_V: { offset: 2, suffix: "7" },
  Imaj9: { offset: 0, suffix: "maj9" },
  ii9: { offset: 2, suffix: "m9" },
  V7sus: { offset: 7, suffix: "7sus4" },
  V7alt: { offset: 7, suffix: "7alt" },
  sharpIVdim: { offset: 6, suffix: "dim7" },
  bII7: { offset: 1, suffix: "7" },
  bIII: { offset: 3, suffix: "" }
};

const logicRules = [
  {
    feature: null,
    text: "Core gravity runs tonic family -> predominant -> dominant -> tonic, with vi as the main deceptive landing."
  },
  {
    feature: null,
    text: "IV and ii both prepare dominant space, while V and viio carry the highest direct pull back to I."
  },
  {
    feature: null,
    text: "Tonic substitutes iii and vi prolong home function before the phrase leans outward."
  },
  ...Object.entries(featureMeta).map(([feature, item]) => ({ feature, text: item.logic }))
];

const nodeDefinitions = [
  {
    id: "start",
    label: "Start",
    subtitle: "phrase launch",
    description: "Entry point for a phrase. In the core map it points to I, and advanced toggles expose alternate openings.",
    functionLabel: "Entry",
    feature: null,
    category: "entry",
    x: 88,
    y: 360
  },
  {
    id: "i",
    label: "I",
    subtitle: "tonic",
    description: "Home base, strongest point of arrival, and the default launch pad for the whole graph.",
    functionLabel: "Tonic",
    feature: null,
    category: "tonic",
    x: 220,
    y: 360
  },
  {
    id: "iii",
    label: "iii",
    subtitle: "tonic substitute",
    description: "A weaker tonic-family substitute that often prolongs I or drifts toward vi.",
    functionLabel: "Tonic family",
    feature: null,
    category: "tonic",
    x: 340,
    y: 194
  },
  {
    id: "vi",
    label: "vi",
    subtitle: "relative minor",
    description: "Relative minor and common deceptive target. It can also open a phrase when off-tonic starts are enabled.",
    functionLabel: "Tonic family",
    feature: null,
    category: "tonic",
    x: 340,
    y: 528
  },
  {
    id: "IV",
    label: "IV",
    subtitle: "predominant",
    description: "Plagal and predominant color. It can move directly to V, circle into ii, or relax back to I.",
    functionLabel: "Predominant",
    feature: null,
    category: "predominant",
    x: 518,
    y: 210
  },
  {
    id: "ii",
    label: "ii",
    subtitle: "predominant",
    description: "The workhorse predominant. Its main job is to load energy into the dominant area.",
    functionLabel: "Predominant",
    feature: null,
    category: "predominant",
    x: 518,
    y: 512
  },
  {
    id: "V",
    label: "V",
    subtitle: "dominant",
    description: "Highest functional tension in the home key. It points most strongly to I and sometimes slips to vi.",
    functionLabel: "Dominant",
    feature: null,
    category: "dominant",
    x: 730,
    y: 304
  },
  {
    id: "vii",
    label: "viio",
    subtitle: "leading-tone",
    description: "Leading-tone substitute for dominant function with an especially tight pull into I.",
    functionLabel: "Dominant family",
    feature: null,
    category: "dominant",
    x: 704,
    y: 514
  },
  {
    id: "iv",
    label: "iv",
    subtitle: "borrowed",
    description: "Borrowed minor iv from the parallel minor. It often returns to I or intensifies the approach to V.",
    functionLabel: "Mode mixture",
    feature: "modeMixture",
    category: "mixture",
    x: 500,
    y: 92
  },
  {
    id: "bVII",
    label: "bVII",
    subtitle: "borrowed",
    description: "Borrowed subtonic color that can move backdoor-style into I or support IV.",
    functionLabel: "Mode mixture",
    feature: "modeMixture",
    category: "mixture",
    x: 676,
    y: 98
  },
  {
    id: "bVI",
    label: "bVI",
    subtitle: "borrowed",
    description: "Borrowed bVI, often used as a broad color detour before bVII or V.",
    functionLabel: "Mode mixture",
    feature: "modeMixture",
    category: "mixture",
    x: 360,
    y: 654
  },
  {
    id: "V_iii",
    label: "V/iii",
    subtitle: "applied dominant",
    description: "Secondary dominant that points at iii as a temporary local tonic target.",
    functionLabel: "Secondary dominant",
    feature: "secondaryDominants",
    category: "secondary",
    x: 178,
    y: 122
  },
  {
    id: "V_vi",
    label: "V/vi",
    subtitle: "applied dominant",
    description: "Secondary dominant that sharpens the arrival on vi.",
    functionLabel: "Secondary dominant",
    feature: "secondaryDominants",
    category: "secondary",
    x: 180,
    y: 598
  },
  {
    id: "V_ii",
    label: "V/ii",
    subtitle: "applied dominant",
    description: "Secondary dominant that prepares ii and energizes the predominant lane.",
    functionLabel: "Secondary dominant",
    feature: "secondaryDominants",
    category: "secondary",
    x: 512,
    y: 638
  },
  {
    id: "V_V",
    label: "V/V",
    subtitle: "applied dominant",
    description: "Secondary dominant that tonicizes V before the actual home-key dominant arrives.",
    functionLabel: "Secondary dominant",
    feature: "secondaryDominants",
    category: "secondary",
    x: 760,
    y: 154
  },
  {
    id: "Imaj9",
    label: "Imaj9",
    subtitle: "extension",
    description: "Tonic with added color tones. The function stays tonic even while the surface gets richer.",
    functionLabel: "Tonic coloration",
    feature: "colorTones",
    category: "color",
    x: 170,
    y: 218
  },
  {
    id: "ii9",
    label: "ii9",
    subtitle: "extension",
    description: "A colored predominant that still funnels into dominant territory.",
    functionLabel: "Predominant coloration",
    feature: "colorTones",
    category: "color",
    x: 432,
    y: 412
  },
  {
    id: "V7sus",
    label: "V7sus4",
    subtitle: "suspension",
    description: "Dominant tension with the third delayed, holding the cadence open for a moment longer.",
    functionLabel: "Dominant coloration",
    feature: "colorTones",
    category: "color",
    x: 642,
    y: 388
  },
  {
    id: "V7alt",
    label: "V7alt",
    subtitle: "altered",
    description: "Altered dominant built to maximize pull into tonic or a deceptive vi landing.",
    functionLabel: "Dominant coloration",
    feature: "colorTones",
    category: "color",
    x: 886,
    y: 336
  },
  {
    id: "sharpIVdim",
    label: "#ivdim7",
    subtitle: "chromatic lead",
    description: "Chromatic leading-tone sonority that tightens motion into V.",
    functionLabel: "Chromatic approach",
    feature: "chromaticism",
    category: "chromatic",
    x: 642,
    y: 592
  },
  {
    id: "bII7",
    label: "bII7",
    subtitle: "tritone sub",
    description: "Tritone-sub dominant option that resolves to I by chromatic contrary pull.",
    functionLabel: "Chromatic dominant",
    feature: "chromaticism",
    category: "chromatic",
    x: 886,
    y: 222
  },
  {
    id: "bIII",
    label: "bIII",
    subtitle: "chromatic mediant",
    description: "Chromatic mediant color that can bloom outward to IV or tilt downward to vi.",
    functionLabel: "Chromatic color",
    feature: "chromaticism",
    category: "chromatic",
    x: 336,
    y: 60
  },
  {
    id: "pivot",
    label: "Pivot",
    subtitle: "shared chord",
    description: "A harmony that can be reinterpreted in more than one key, allowing the phrase to leave the home center.",
    functionLabel: "Modulation",
    feature: "modulation",
    category: "modulation",
    x: 792,
    y: 634
  },
  {
    id: "newV",
    label: "New V",
    subtitle: "destination dominant",
    description: "Dominant of the destination key, used to make the modulation feel deliberate instead of accidental.",
    functionLabel: "Modulation",
    feature: "modulation",
    category: "modulation",
    x: 930,
    y: 530
  },
  {
    id: "newI",
    label: "New I",
    subtitle: "new tonic",
    description: "Arrival point in the destination key once the modulation resolves.",
    functionLabel: "Modulation",
    feature: "modulation",
    category: "modulation",
    x: 940,
    y: 668
  }
];

const edgeDefinitions = [
  { from: "start", to: "i", label: "default launch", feature: null, bend: 0 },
  { from: "i", to: "iii", label: "tonic prolongation", feature: null, bend: -28 },
  { from: "i", to: "vi", label: "soft deceptive color", feature: null, bend: 28 },
  { from: "i", to: "IV", label: "move outward", feature: null, bend: -18 },
  { from: "i", to: "ii", label: "prepare motion", feature: null, bend: 18 },
  { from: "i", to: "V", label: "direct dominant push", feature: null, bend: -10 },
  { from: "iii", to: "vi", label: "tonic family slide", feature: null, bend: 0 },
  { from: "vi", to: "ii", label: "circle progression", feature: null, bend: 8 },
  { from: "vi", to: "IV", label: "retrogressive color", feature: null, bend: -22 },
  { from: "IV", to: "ii", label: "tighten predominant", feature: null, bend: 10 },
  { from: "IV", to: "V", label: "cadential lift", feature: null, bend: -8 },
  { from: "IV", to: "i", label: "plagal return", feature: null, bend: 24 },
  { from: "ii", to: "V", label: "classical setup", feature: null, bend: -10 },
  { from: "ii", to: "vii", label: "dominant substitute", feature: null, bend: 8 },
  { from: "V", to: "i", label: "authentic cadence", feature: null, bend: -32 },
  { from: "V", to: "vi", label: "deceptive cadence", feature: null, bend: 28 },
  { from: "vii", to: "i", label: "leading-tone resolution", feature: null, bend: 34 },
  { from: "start", to: "vi", label: "off-tonic opening", feature: "offTonicStarts", bend: 22 },
  { from: "start", to: "ii", label: "pickup into motion", feature: "offTonicStarts", bend: 38 },
  { from: "start", to: "IV", label: "plagal opening", feature: "offTonicStarts", bend: -36 },
  { from: "start", to: "V", label: "upbeat dominant", feature: "offTonicStarts", bend: -26 },
  { from: "i", to: "iv", label: "borrowed color", feature: "modeMixture", bend: -24 },
  { from: "iv", to: "i", label: "modal plagal return", feature: "modeMixture", bend: 30 },
  { from: "iv", to: "V", label: "borrowed predominant", feature: "modeMixture", bend: -16 },
  { from: "i", to: "bVI", label: "parallel-minor detour", feature: "modeMixture", bend: 18 },
  { from: "bVI", to: "bVII", label: "broad cinematic rise", feature: "modeMixture", bend: -26 },
  { from: "bVI", to: "V", label: "borrowed tension", feature: "modeMixture", bend: -14 },
  { from: "bVII", to: "i", label: "backdoor color", feature: "modeMixture", bend: 24 },
  { from: "bVII", to: "IV", label: "support IV", feature: "modeMixture", bend: 14 },
  { from: "i", to: "V_iii", label: "apply dominant to iii", feature: "secondaryDominants", bend: -20 },
  { from: "i", to: "V_vi", label: "apply dominant to vi", feature: "secondaryDominants", bend: 24 },
  { from: "i", to: "V_ii", label: "apply dominant to ii", feature: "secondaryDominants", bend: 16 },
  { from: "IV", to: "V_V", label: "prepare dominant of dominant", feature: "secondaryDominants", bend: -16 },
  { from: "V_iii", to: "iii", label: "temporary tonicization", feature: "secondaryDominants", bend: 16 },
  { from: "V_vi", to: "vi", label: "temporary tonicization", feature: "secondaryDominants", bend: -14 },
  { from: "V_ii", to: "ii", label: "temporary tonicization", feature: "secondaryDominants", bend: -12 },
  { from: "V_V", to: "V", label: "dominant of dominant", feature: "secondaryDominants", bend: 16 },
  { from: "i", to: "Imaj9", label: "decorate tonic", feature: "colorTones", bend: -10 },
  { from: "Imaj9", to: "IV", label: "release into motion", feature: "colorTones", bend: 16 },
  { from: "Imaj9", to: "ii", label: "color to predominant", feature: "colorTones", bend: 18 },
  { from: "ii", to: "ii9", label: "add upper color", feature: "colorTones", bend: -18 },
  { from: "ii9", to: "V", label: "same function, richer surface", feature: "colorTones", bend: -10 },
  { from: "V", to: "V7sus", label: "delay the third", feature: "colorTones", bend: 10 },
  { from: "V7sus", to: "V7alt", label: "increase tension", feature: "colorTones", bend: -12 },
  { from: "V7alt", to: "i", label: "altered release", feature: "colorTones", bend: -36 },
  { from: "V7alt", to: "vi", label: "altered deceptive motion", feature: "colorTones", bend: 26 },
  { from: "i", to: "bIII", label: "chromatic mediant lift", feature: "chromaticism", bend: -18 },
  { from: "bIII", to: "IV", label: "color to predominant", feature: "chromaticism", bend: 18 },
  { from: "bIII", to: "vi", label: "chromatic drift", feature: "chromaticism", bend: 26 },
  { from: "IV", to: "sharpIVdim", label: "tight chromatic lead", feature: "chromaticism", bend: -18 },
  { from: "sharpIVdim", to: "V", label: "resolve upward", feature: "chromaticism", bend: -12 },
  { from: "ii", to: "bII7", label: "tritone-sub detour", feature: "chromaticism", bend: -24 },
  { from: "bII7", to: "i", label: "chromatic dominant release", feature: "chromaticism", bend: -26 },
  { from: "vi", to: "pivot", label: "reinterpret shared harmony", feature: "modulation", bend: 18 },
  { from: "ii", to: "pivot", label: "predominant as pivot", feature: "modulation", bend: 24 },
  { from: "IV", to: "pivot", label: "shared plagal pivot", feature: "modulation", bend: 30 },
  { from: "pivot", to: "newV", label: "commit to destination key", feature: "modulation", bend: -10 },
  { from: "newV", to: "newI", label: "land in new key", feature: "modulation", bend: 12 },
  { from: "newI", to: "newV", label: "continue in new key", feature: "modulation", bend: -14 }
];

const svg = document.getElementById("progression-graph");
const selectionTitle = document.getElementById("selection-title");
const selectionDescription = document.getElementById("selection-description");
const selectionFunction = document.getElementById("selection-function");
const selectionConcept = document.getElementById("selection-concept");
const selectionAbsolute = document.getElementById("selection-absolute");
const selectionExits = document.getElementById("selection-exits");
const logicList = document.getElementById("logic-list");
const visibleNodeCount = document.getElementById("visible-node-count");
const activeLayerCount = document.getElementById("active-layer-count");
const bpmInput = document.getElementById("bpm-input");
const bpmSlider = document.getElementById("bpm-slider");
const keyCenterSelect = document.getElementById("key-center-select");
const sliderNote = document.getElementById("slider-note");
const metronomeButton = document.getElementById("metronome-toggle");
const beatDots = Array.from(document.querySelectorAll(".beat-dot"));
const featureInputs = Array.from(document.querySelectorAll("[data-feature]"));
const AudioContextClass = window.AudioContext || window.webkitAudioContext;

const state = {
  activeFeatures: new Set(),
  selectedNodeId: "i",
  keyCenter: "none",
  bpm: 90,
  isPlaying: false,
  audioContext: null,
  schedulerId: null,
  animationFrameId: null,
  nextBeatTime: 0,
  currentBeat: 0,
  scheduledVisualBeats: [],
  traversalEdgeKey: null,
  traversalBeatCounter: 0
};

featureInputs.forEach((input) => {
  input.addEventListener("change", () => {
    if (input.checked) {
      state.activeFeatures.add(input.dataset.feature);
    } else {
      state.activeFeatures.delete(input.dataset.feature);
    }

    renderGraph();
    updateLogicPanel();
  });
});

bpmSlider.addEventListener("input", (event) => {
  setBpm(Number.parseInt(event.target.value, 10));
});

bpmInput.addEventListener("input", (event) => {
  const value = event.target.value.trim();

  if (value === "" || value === "-") {
    return;
  }

  const parsed = Number.parseInt(value, 10);
  if (Number.isInteger(parsed)) {
    setBpm(parsed);
  }
});

bpmInput.addEventListener("blur", () => {
  bpmInput.value = String(state.bpm);
});

keyCenterSelect.addEventListener("change", (event) => {
  state.keyCenter = event.target.value;
  renderGraph();
});

metronomeButton.addEventListener("click", async () => {
  if (state.isPlaying) {
    stopMetronome();
    return;
  }

  await startMetronome();
});

if (!AudioContextClass) {
  metronomeButton.disabled = true;
  sliderNote.textContent = "This browser does not expose Web Audio, so the metronome is unavailable here.";
}

init();

function init() {
  populateKeyCenterSelect();
  updateTempoUi();
  renderGraph();
  updateLogicPanel();
}

function setBpm(nextBpm) {
  if (!Number.isInteger(nextBpm)) {
    return;
  }

  state.bpm = Math.max(1, nextBpm);
  updateTempoUi();
}

function updateTempoUi() {
  bpmInput.value = String(state.bpm);

  const sliderValue = clamp(Math.round(state.bpm / 10) * 10, 60, 160);
  bpmSlider.value = String(sliderValue);

  if (state.bpm < 60 || state.bpm > 160 || state.bpm % 10 !== 0) {
    sliderNote.textContent = `Exact tempo is ${state.bpm} BPM. The slider stays snapped to ${sliderValue} BPM because it only moves in 10 BPM steps from 60 to 160.`;
  } else {
    sliderNote.textContent = "Slider snaps to 10 BPM steps from 60 to 160. Type any integer for the exact tempo.";
  }
}

function getVisibleGraph() {
  const visibleEdges = edgeDefinitions.filter((edge) => isFeatureActive(edge.feature));
  const nodeIds = new Set();

  visibleEdges.forEach((edge) => {
    nodeIds.add(edge.from);
    nodeIds.add(edge.to);
  });

  const visibleNodes = nodeDefinitions.filter(
    (node) => nodeIds.has(node.id) && isFeatureActive(node.feature)
  );

  return { visibleNodes, visibleEdges };
}

function renderGraph() {
  const { visibleNodes, visibleEdges } = getVisibleGraph();
  const nodeMap = new Map(visibleNodes.map((node) => [node.id, node]));

  if (!nodeMap.has(state.selectedNodeId)) {
    state.selectedNodeId = nodeMap.has("i") ? "i" : visibleNodes[0]?.id;
  }

  const traversalEdge = state.isPlaying ? syncTraversalEdge(visibleEdges, nodeMap) : null;
  const traversalEdgeKey = traversalEdge ? getEdgeKey(traversalEdge) : null;
  const selectedNode = nodeMap.get(state.selectedNodeId);
  const outgoingEdges = visibleEdges.filter((edge) => edge.from === state.selectedNodeId);
  const incomingEdges = visibleEdges.filter((edge) => edge.to === state.selectedNodeId);
  const nextNodeIds = new Set(outgoingEdges.map((edge) => edge.to));
  const previousNodeIds = new Set(incomingEdges.map((edge) => edge.from));

  svg.replaceChildren();
  svg.appendChild(buildDefs());
  svg.appendChild(buildRegions());

  const edgeLayer = createSvgElement("g");

  visibleEdges.forEach((edge) => {
    const source = nodeMap.get(edge.from);
    const target = nodeMap.get(edge.to);

    if (!source || !target) {
      return;
    }

    const path = createSvgElement("path", {
      d: buildEdgePath(source, target, edge.bend ?? 0),
      class: buildEdgeClass(edge)
    });
    const edgeKey = getEdgeKey(edge);
    const isTraversalEdge = traversalEdgeKey && edgeKey === traversalEdgeKey;

    if (state.selectedNodeId) {
      if (isTraversalEdge) {
        path.classList.add("is-outgoing", "is-traversal");
      } else if (!traversalEdgeKey && edge.from === state.selectedNodeId) {
        path.classList.add("is-outgoing");
      } else if (edge.to === state.selectedNodeId) {
        path.classList.add("is-connected");
      } else if (traversalEdgeKey && edge.from === state.selectedNodeId) {
        path.classList.add("is-connected");
      } else {
        path.classList.add("is-muted");
      }
    }

    edgeLayer.appendChild(path);
  });

  svg.appendChild(edgeLayer);

  const nodeLayer = createSvgElement("g");

  visibleNodes.forEach((node) => {
    const absoluteLabel = getNodeAbsoluteLabel(node);
    const hasAbsolute = Boolean(absoluteLabel);
    const group = createSvgElement("g", {
      class: buildNodeClass(node, nextNodeIds, previousNodeIds, traversalEdge?.to ?? null),
      transform: `translate(${node.x} ${node.y})`,
      tabindex: "0",
      role: "button",
      "aria-label": hasAbsolute
        ? `${node.label}, ${absoluteLabel}, ${node.subtitle}`
        : `${node.label}, ${node.subtitle}`
    });

    const width = getNodeWidth(node, absoluteLabel);
    const height = hasAbsolute ? 82 : node.id === "start" ? 54 : 62;

    const rect = createSvgElement("rect", {
      class: "node-box",
      x: String(-width / 2),
      y: String(-height / 2),
      width: String(width),
      height: String(height),
      rx: "18",
      ry: "18"
    });

    const strip = createSvgElement("rect", {
      class: "node-strip",
      x: String(-width / 2),
      y: String(-height / 2),
      width: String(width),
      height: "7",
      rx: "18",
      ry: "18"
    });

    const label = createSvgElement("text", {
      class: "node-label",
      x: "0",
      y: hasAbsolute ? "-12" : node.id === "start" ? "4" : "-2"
    });
    label.textContent = node.label;

    const absolute = createSvgElement("text", {
      class: "node-absolute",
      x: "0",
      y: "12"
    });
    absolute.textContent = absoluteLabel;

    const subtitle = createSvgElement("text", {
      class: "node-subtitle",
      x: "0",
      y: hasAbsolute ? "30" : node.id === "start" ? "20" : "18"
    });
    subtitle.textContent = node.subtitle;

    group.append(rect, strip, label);
    if (hasAbsolute) {
      group.appendChild(absolute);
    }
    group.appendChild(subtitle);
    group.addEventListener("click", () => selectNode(node.id));
    group.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        selectNode(node.id);
      }
    });

    nodeLayer.appendChild(group);
  });

  svg.appendChild(nodeLayer);

  updateSelectionPanel(selectedNode, outgoingEdges, nodeMap);
  visibleNodeCount.textContent = `${visibleNodes.length} nodes`;
  activeLayerCount.textContent = state.activeFeatures.size
    ? `${state.activeFeatures.size} layer${state.activeFeatures.size === 1 ? "" : "s"} active`
    : "Core only";
}

function updateSelectionPanel(selectedNode, outgoingEdges, nodeMap) {
  if (!selectedNode) {
    return;
  }

  selectionTitle.textContent = `${selectedNode.label} - ${selectedNode.functionLabel}`;
  selectionDescription.textContent = selectedNode.description;
  selectionFunction.textContent = selectedNode.functionLabel;
  selectionConcept.textContent = selectedNode.feature
    ? featureMeta[selectedNode.feature].label
    : "Core diatonic grammar";
  selectionAbsolute.textContent = getSelectionAbsoluteText(selectedNode);

  selectionExits.replaceChildren();

  if (outgoingEdges.length === 0) {
    const item = document.createElement("li");
    item.innerHTML = "<strong>Destination node</strong><span>This point is mainly an arrival. Use it as a new local center or final landing.</span>";
    selectionExits.appendChild(item);
    return;
  }

  outgoingEdges.forEach((edge) => {
    const target = nodeMap.get(edge.to);

    if (!target) {
      return;
    }

    const item = document.createElement("li");
    const absoluteLabel = getNodeAbsoluteLabel(target);
    item.innerHTML = `<strong>${target.label}${absoluteLabel ? ` (${absoluteLabel})` : ""}</strong><span>${edge.label}</span>`;
    selectionExits.appendChild(item);
  });
}

function updateLogicPanel() {
  logicList.replaceChildren();

  logicRules
    .filter((rule) => isFeatureActive(rule.feature))
    .forEach((rule) => {
      const item = document.createElement("li");
      item.textContent = rule.text;
      logicList.appendChild(item);
    });
}

function selectNode(nodeId) {
  state.selectedNodeId = nodeId;
  if (state.isPlaying) {
    state.traversalBeatCounter = 0;
    state.traversalEdgeKey = null;
  }
  renderGraph();
}

async function startMetronome() {
  if (!AudioContextClass) {
    return;
  }

  if (!state.audioContext) {
    state.audioContext = new AudioContextClass();
  }

  await state.audioContext.resume();

  state.isPlaying = true;
  state.currentBeat = 0;
  state.nextBeatTime = state.audioContext.currentTime + 0.08;
  state.scheduledVisualBeats = [];
  state.traversalBeatCounter = 0;
  state.traversalEdgeKey = null;

  scheduleBeat(state.currentBeat, state.nextBeatTime);
  advanceBeat();
  state.schedulerId = window.setInterval(runScheduler, 25);
  state.animationFrameId = window.requestAnimationFrame(runVisualLoop);

  metronomeButton.textContent = "Stop";
  metronomeButton.setAttribute("aria-pressed", "true");
  renderGraph();
}

function stopMetronome() {
  state.isPlaying = false;

  if (state.schedulerId) {
    window.clearInterval(state.schedulerId);
    state.schedulerId = null;
  }

  if (state.animationFrameId) {
    window.cancelAnimationFrame(state.animationFrameId);
    state.animationFrameId = null;
  }

  state.scheduledVisualBeats = [];
  state.traversalBeatCounter = 0;
  state.traversalEdgeKey = null;
  updateBeatDots(-1);

  metronomeButton.textContent = "Start";
  metronomeButton.setAttribute("aria-pressed", "false");
  renderGraph();
}

function runScheduler() {
  if (!state.audioContext) {
    return;
  }

  while (state.nextBeatTime < state.audioContext.currentTime + 0.12) {
    scheduleBeat(state.currentBeat, state.nextBeatTime);
    advanceBeat();
  }
}

function advanceBeat() {
  state.nextBeatTime += 60 / state.bpm;
  state.currentBeat = (state.currentBeat + 1) % 4;
}

function scheduleBeat(beatIndex, time) {
  if (!state.audioContext) {
    return;
  }

  const oscillator = state.audioContext.createOscillator();
  const gainNode = state.audioContext.createGain();
  const isAccent = beatIndex === 0;

  oscillator.type = "triangle";
  oscillator.frequency.value = isAccent ? 1680 : 1120;

  gainNode.gain.setValueAtTime(0.0001, time);
  gainNode.gain.exponentialRampToValueAtTime(isAccent ? 0.18 : 0.1, time + 0.003);
  gainNode.gain.exponentialRampToValueAtTime(0.0001, time + 0.05);

  oscillator.connect(gainNode);
  gainNode.connect(state.audioContext.destination);

  oscillator.start(time);
  oscillator.stop(time + 0.05);

  state.scheduledVisualBeats.push({ beatIndex, time });
}

function runVisualLoop() {
  if (!state.isPlaying || !state.audioContext) {
    return;
  }

  const now = state.audioContext.currentTime;

  while (state.scheduledVisualBeats.length && state.scheduledVisualBeats[0].time <= now + 0.02) {
    const nextVisual = state.scheduledVisualBeats.shift();
    updateBeatDots(nextVisual.beatIndex);
    handleTraversalBeat();
  }

  state.animationFrameId = window.requestAnimationFrame(runVisualLoop);
}

function updateBeatDots(activeBeat) {
  beatDots.forEach((dot, index) => {
    dot.classList.toggle("is-live", index === activeBeat);
  });
}

function populateKeyCenterSelect() {
  keyCenterSelect.replaceChildren();

  keyCenterOptions.forEach((option) => {
    const selectOption = document.createElement("option");
    selectOption.value = option.value;
    selectOption.textContent = option.label;
    keyCenterSelect.appendChild(selectOption);
  });

  keyCenterSelect.value = state.keyCenter;
}

function handleTraversalBeat() {
  if (!state.isPlaying) {
    return;
  }

  state.traversalBeatCounter += 1;

  if (state.traversalBeatCounter >= 16) {
    state.traversalBeatCounter = 0;
    advanceTraversal();
  }
}

function advanceTraversal() {
  const { visibleNodes, visibleEdges } = getVisibleGraph();
  const nodeMap = new Map(visibleNodes.map((node) => [node.id, node]));
  const traversalEdge = visibleEdges.find((edge) => getEdgeKey(edge) === state.traversalEdgeKey);

  if (traversalEdge) {
    state.selectedNodeId = traversalEdge.to;
  }

  state.traversalEdgeKey = null;
  syncTraversalEdge(visibleEdges, nodeMap);
  renderGraph();
}

function syncTraversalEdge(visibleEdges, nodeMap) {
  if (!state.isPlaying || !visibleEdges.length) {
    state.traversalEdgeKey = null;
    return null;
  }

  const activeEdge = visibleEdges.find((edge) => getEdgeKey(edge) === state.traversalEdgeKey);
  if (activeEdge && activeEdge.from === state.selectedNodeId) {
    return activeEdge;
  }

  const { edge, sourceId } = pickTraversalEdge(state.selectedNodeId, visibleEdges);
  if (!edge) {
    state.traversalEdgeKey = null;
    return null;
  }

  if (nodeMap.has(sourceId)) {
    state.selectedNodeId = sourceId;
  }

  state.traversalEdgeKey = getEdgeKey(edge);
  return edge;
}

function pickTraversalEdge(fromNodeId, visibleEdges) {
  let sourceId = fromNodeId;
  let candidates = visibleEdges.filter((edge) => edge.from === sourceId);

  if (!candidates.length) {
    sourceId = visibleEdges.some((edge) => edge.from === "i") ? "i" : visibleEdges[0].from;
    candidates = visibleEdges.filter((edge) => edge.from === sourceId);
  }

  if (!candidates.length) {
    return { edge: null, sourceId };
  }

  const edge = candidates[Math.floor(Math.random() * candidates.length)];
  return { edge, sourceId };
}

function buildDefs() {
  const defs = createSvgElement("defs");
  const marker = createSvgElement("marker", {
    id: "arrow-head",
    markerWidth: "10",
    markerHeight: "10",
    refX: "8",
    refY: "5",
    orient: "auto",
    markerUnits: "strokeWidth"
  });
  const arrowPath = createSvgElement("path", {
    d: "M 0 0 L 10 5 L 0 10 z",
    fill: "rgba(23, 48, 71, 0.35)"
  });

  marker.appendChild(arrowPath);
  defs.appendChild(marker);
  return defs;
}

function buildRegions() {
  const group = createSvgElement("g");
  const regions = [
    { x: 96, label: "Launch" },
    { x: 272, label: "Tonic Gravity" },
    { x: 518, label: "Predominant" },
    { x: 734, label: "Dominant" },
    { x: 900, label: "New Center" }
  ];

  regions.forEach((region) => {
    const guide = createSvgElement("line", {
      class: "region-guide",
      x1: String(region.x),
      y1: "68",
      x2: String(region.x),
      y2: "676"
    });

    const label = createSvgElement("text", {
      class: "region-label",
      x: String(region.x),
      y: "42"
    });
    label.textContent = region.label;

    group.append(guide, label);
  });

  return group;
}

function buildEdgePath(source, target, bend) {
  const dx = target.x - source.x;
  const dy = target.y - source.y;
  const distance = Math.hypot(dx, dy) || 1;
  const nx = -dy / distance;
  const ny = dx / distance;
  const cx = (source.x + target.x) / 2 + nx * bend;
  const cy = (source.y + target.y) / 2 + ny * bend;
  return `M ${source.x} ${source.y} Q ${cx} ${cy} ${target.x} ${target.y}`;
}

function buildNodeClass(node, nextNodeIds, previousNodeIds, traversalTargetId) {
  const classes = ["node-group", `category-${node.category}`];

  if (node.id === state.selectedNodeId) {
    classes.push("is-selected");
  } else if (traversalTargetId && node.id === traversalTargetId) {
    classes.push("is-traversal-target");
  } else if (nextNodeIds.has(node.id)) {
    classes.push("is-next");
  } else if (previousNodeIds.has(node.id)) {
    classes.push("is-previous");
  } else if (state.selectedNodeId) {
    classes.push("is-muted");
  }

  return classes.join(" ");
}

function buildEdgeClass(edge) {
  const classes = ["edge-path"];

  if (edge.feature) {
    classes.push(`feature-${edge.feature}`);
  }

  return classes.join(" ");
}

function getNodeWidth(node, absoluteLabel = "") {
  const labelWidth = node.label.length * 15;
  const absoluteWidth = absoluteLabel.length * 9.5;
  const subtitleWidth = node.subtitle.length * 6.5;
  return Math.max(98, Math.min(188, Math.max(labelWidth, absoluteWidth, subtitleWidth) + 34));
}

function getNodeAbsoluteLabel(node) {
  if (state.keyCenter === "none") {
    return "";
  }

  const spec = absoluteChordSpecs[node.id];
  const keyCenter = keyCenterMap.get(state.keyCenter);

  if (!spec || !keyCenter) {
    return "";
  }

  const noteNames = keyCenter.preferSharps ? sharpNoteNames : flatNoteNames;
  const root = noteNames[normalizeSemitone(keyCenter.root + spec.offset)];
  return `${root}${spec.suffix}`;
}

function getSelectionAbsoluteText(node) {
  if (state.keyCenter === "none") {
    return "No key selected";
  }

  const absoluteLabel = getNodeAbsoluteLabel(node);
  if (absoluteLabel) {
    return absoluteLabel;
  }

  if (node.id === "start") {
    return "Not a chord";
  }

  return "Varies by route";
}

function isFeatureActive(feature) {
  return !feature || state.activeFeatures.has(feature);
}

function clamp(value, min, max) {
  return Math.min(Math.max(value, min), max);
}

function normalizeSemitone(value) {
  return ((value % 12) + 12) % 12;
}

function getEdgeKey(edge) {
  return `${edge.from}->${edge.to}->${edge.feature ?? "core"}->${edge.label}`;
}

function createSvgElement(tagName, attributes = {}) {
  const element = document.createElementNS("http://www.w3.org/2000/svg", tagName);

  Object.entries(attributes).forEach(([name, value]) => {
    element.setAttribute(name, value);
  });

  return element;
}
