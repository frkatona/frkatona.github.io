const controls = {
  spacing: document.getElementById("spacing"),
  wavelength: document.getElementById("wavelength"),
  size: document.getElementById("size"),
  strain: document.getElementById("strain"),
  tilt: document.getElementById("tilt"),
  order: document.getElementById("order"),
};

const outputs = {
  spacing: document.getElementById("spacing-value"),
  wavelength: document.getElementById("wavelength-value"),
  size: document.getElementById("size-value"),
  strain: document.getElementById("strain-value"),
  tilt: document.getElementById("tilt-value"),
  order: document.getElementById("order-value"),
  visibleOrders: document.getElementById("visible-orders"),
  selectedAngle: document.getElementById("selected-angle"),
  selectedWidth: document.getElementById("selected-width"),
  orientationFactor: document.getElementById("orientation-factor"),
  spectrumCaption: document.getElementById("spectrum-caption"),
  eqBragg: document.getElementById("eq-bragg-values"),
  eqPosition: document.getElementById("eq-position-values"),
  eqWidth: document.getElementById("eq-width-values"),
  eqProfile: document.getElementById("eq-profile-values"),
  peakPills: document.getElementById("peak-pills"),
  materialVisual: document.getElementById("material-visual"),
  spectrumCanvas: document.getElementById("spectrum-canvas"),
};

const plotRange = {
  min: 5,
  max: 110,
  count: 1200,
};

const SQRT_TWO_PI = Math.sqrt(2 * Math.PI);
const DEG = "\u00B0";
const LAMBDA = "\u03BB";
const EPSILON = "\u03B5";
const PHI = "\u03C6";
const THETA = "\u03B8";
const BETA = "\u03B2";
const SIGMA = "\u03C3";
const LEQ = "\u2264";
const APPROX = "\u2248";
const FLOATING_TOOLTIP_OFFSET = 10;

const floatingTooltip = document.createElement("div");
floatingTooltip.className = "floating-tooltip";
floatingTooltip.setAttribute("role", "tooltip");
floatingTooltip.setAttribute("aria-hidden", "true");
document.body.appendChild(floatingTooltip);

let activeTooltipTarget = null;

function degToRad(value) {
  return (value * Math.PI) / 180;
}

function radToDeg(value) {
  return (value * 180) / Math.PI;
}

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function mapRange(value, inMin, inMax, outMin, outMax) {
  const ratio = (value - inMin) / (inMax - inMin);
  return outMin + ratio * (outMax - outMin);
}

function formatNumber(value, decimals = 2) {
  return Number(value).toFixed(decimals);
}

function formatAngle(value, decimals = 2) {
  return `${formatNumber(value, decimals)}${DEG}`;
}

function positionFloatingTooltip(target = activeTooltipTarget) {
  if (!target || !floatingTooltip.classList.contains("is-visible")) {
    return;
  }

  const rect = target.getBoundingClientRect();
  const pad = 12;
  const tipRect = floatingTooltip.getBoundingClientRect();

  let left = rect.left;
  if (left + tipRect.width > window.innerWidth - pad) {
    left = window.innerWidth - pad - tipRect.width;
  }
  left = Math.max(pad, left);

  let top = rect.bottom + FLOATING_TOOLTIP_OFFSET;
  if (top + tipRect.height > window.innerHeight - pad) {
    top = rect.top - tipRect.height - FLOATING_TOOLTIP_OFFSET;
  }
  top = Math.max(pad, top);

  floatingTooltip.style.left = `${left}px`;
  floatingTooltip.style.top = `${top}px`;
}

function showFloatingTooltip(target) {
  const tip = target.getAttribute("data-tip") || target.getAttribute("aria-label");
  if (!tip) {
    return;
  }

  activeTooltipTarget = target;
  floatingTooltip.textContent = tip;
  floatingTooltip.classList.add("is-visible");
  floatingTooltip.setAttribute("aria-hidden", "false");
  positionFloatingTooltip(target);
}

function hideFloatingTooltip(target = activeTooltipTarget) {
  if (target && activeTooltipTarget && target !== activeTooltipTarget) {
    return;
  }

  activeTooltipTarget = null;
  floatingTooltip.classList.remove("is-visible");
  floatingTooltip.setAttribute("aria-hidden", "true");
}

function getState() {
  return {
    spacing: Number(controls.spacing.value),
    wavelength: Number(controls.wavelength.value),
    size: Number(controls.size.value),
    strain: Number(controls.strain.value),
    tilt: Number(controls.tilt.value),
    order: Number(controls.order.value),
  };
}

function updateControlLabels(state) {
  outputs.spacing.textContent = `${formatNumber(state.spacing, 3)} nm`;
  outputs.wavelength.textContent = `${formatNumber(state.wavelength, 3)} nm`;
  outputs.size.textContent = `${formatNumber(state.size, 0)} nm`;
  outputs.strain.textContent = `${formatNumber(state.strain, 2)}%`;
  outputs.tilt.textContent = formatAngle(state.tilt, 0);
  outputs.order.textContent = `${state.order}`;
}

function computePeaks(state) {
  const peaks = [];
  const orientationFactor = Math.exp(-Math.pow(Math.abs(state.tilt) / 30, 2));
  const maxOrder = Math.min(8, Math.floor((2 * state.spacing) / state.wavelength + 1e-9));
  const strainFraction = state.strain / 100;

  for (let n = 1; n <= maxOrder; n += 1) {
    const sinTheta = (n * state.wavelength) / (2 * state.spacing);
    if (sinTheta > 1) {
      break;
    }

    const theta = Math.asin(clamp(sinTheta, 0, 1));
    const twoTheta = radToDeg(2 * theta);
    const betaSize = (0.9 * state.wavelength) / (state.size * Math.cos(theta));
    const betaStrain = 4 * strainFraction * Math.tan(theta);
    const beta = radToDeg(Math.sqrt(betaSize ** 2 + betaStrain ** 2));
    const sigma = Math.max(beta / 2.35482, 0.045);
    const area =
      0.16 *
      orientationFactor *
      Math.exp(-0.42 * (n - 1)) *
      Math.exp(-0.012 * Math.max(twoTheta - 10, 0));
    const peakHeight = area / (sigma * SQRT_TWO_PI);

    peaks.push({
      order: n,
      theta,
      thetaDeg: radToDeg(theta),
      twoTheta,
      beta,
      sigma,
      area,
      peakHeight,
    });
  }

  const selectedPeak = peaks.find((peak) => peak.order === state.order) || null;

  return {
    peaks,
    selectedPeak,
    orientationFactor,
  };
}

function generateProfile(peaks) {
  const profile = [];
  const step = (plotRange.max - plotRange.min) / plotRange.count;

  for (let index = 0; index <= plotRange.count; index += 1) {
    const twoTheta = plotRange.min + index * step;
    let intensity =
      0.018 +
      0.003 * Math.sin(degToRad(twoTheta * 2.3)) +
      0.005 * Math.pow(twoTheta / plotRange.max, 1.5);

    peaks.forEach((peak) => {
      const deviation = (twoTheta - peak.twoTheta) / peak.sigma;
      intensity += (peak.area / (peak.sigma * SQRT_TWO_PI)) * Math.exp(-0.5 * deviation * deviation);
    });

    profile.push({ twoTheta, intensity });
  }

  return profile;
}

function drawSpectrum(profile, peaks, selectedPeak) {
  const canvas = outputs.spectrumCanvas;
  const rect = canvas.getBoundingClientRect();
  const width = Math.max(rect.width, 320);
  const height = Math.max(rect.height, 280);
  const ratio = window.devicePixelRatio || 1;
  const ctx = canvas.getContext("2d");

  canvas.width = Math.round(width * ratio);
  canvas.height = Math.round(height * ratio);
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  ctx.clearRect(0, 0, width, height);

  const padding = { top: 24, right: 24, bottom: 42, left: 56 };
  const plotWidth = width - padding.left - padding.right;
  const plotHeight = height - padding.top - padding.bottom;
  const maxIntensity = Math.max(
    0.8,
    ...profile.map((point) => point.intensity * 1.08),
  );

  const xToPx = (value) =>
    padding.left + ((value - plotRange.min) / (plotRange.max - plotRange.min)) * plotWidth;
  const yToPx = (value) => padding.top + (1 - value / maxIntensity) * plotHeight;

  const gradient = ctx.createLinearGradient(0, padding.top, 0, height - padding.bottom);
  gradient.addColorStop(0, "rgba(13, 122, 127, 0.18)");
  gradient.addColorStop(1, "rgba(13, 122, 127, 0.02)");
  ctx.fillStyle = gradient;
  ctx.fillRect(padding.left, padding.top, plotWidth, plotHeight);

  ctx.strokeStyle = "rgba(18, 38, 58, 0.08)";
  ctx.lineWidth = 1;
  for (let tick = 10; tick <= plotRange.max; tick += 10) {
    const x = xToPx(tick);
    ctx.beginPath();
    ctx.moveTo(x, padding.top);
    ctx.lineTo(x, height - padding.bottom);
    ctx.stroke();
  }

  for (let row = 0; row <= 4; row += 1) {
    const y = padding.top + (plotHeight / 4) * row;
    ctx.beginPath();
    ctx.moveTo(padding.left, y);
    ctx.lineTo(width - padding.right, y);
    ctx.stroke();
  }

  ctx.strokeStyle = "rgba(18, 38, 58, 0.32)";
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.moveTo(padding.left, padding.top);
  ctx.lineTo(padding.left, height - padding.bottom);
  ctx.lineTo(width - padding.right, height - padding.bottom);
  ctx.stroke();

  ctx.beginPath();
  profile.forEach((point, index) => {
    const x = xToPx(point.twoTheta);
    const y = yToPx(point.intensity);
    if (index === 0) {
      ctx.moveTo(x, height - padding.bottom);
      ctx.lineTo(x, y);
    } else {
      ctx.lineTo(x, y);
    }
  });
  ctx.lineTo(xToPx(profile[profile.length - 1].twoTheta), height - padding.bottom);
  ctx.closePath();
  ctx.fillStyle = "rgba(13, 122, 127, 0.12)";
  ctx.fill();

  ctx.strokeStyle = "#0d7a7f";
  ctx.lineWidth = 2.6;
  ctx.beginPath();
  profile.forEach((point, index) => {
    const x = xToPx(point.twoTheta);
    const y = yToPx(point.intensity);
    if (index === 0) {
      ctx.moveTo(x, y);
    } else {
      ctx.lineTo(x, y);
    }
  });
  ctx.stroke();

  peaks.forEach((peak) => {
    const x = xToPx(peak.twoTheta);
    const y = yToPx(peak.peakHeight + 0.02);
    const isSelected = selectedPeak && peak.order === selectedPeak.order;

    ctx.strokeStyle = isSelected ? "#cd6c2f" : "rgba(18, 38, 58, 0.2)";
    ctx.lineWidth = isSelected ? 1.8 : 1;
    ctx.setLineDash(isSelected ? [6, 6] : [4, 8]);
    ctx.beginPath();
    ctx.moveTo(x, height - padding.bottom);
    ctx.lineTo(x, padding.top + 10);
    ctx.stroke();
    ctx.setLineDash([]);

    ctx.fillStyle = isSelected ? "#cd6c2f" : "rgba(18, 38, 58, 0.55)";
    ctx.font = "12px Aptos, Trebuchet MS, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(`n=${peak.order}`, x, Math.max(padding.top + 16, y - 8));
  });

  ctx.fillStyle = "#12263a";
  ctx.font = "13px Aptos, Trebuchet MS, sans-serif";
  ctx.textAlign = "center";
  for (let tick = 10; tick <= plotRange.max; tick += 10) {
    ctx.fillText(`${tick}`, xToPx(tick), height - padding.bottom + 20);
  }

  ctx.save();
  ctx.translate(18, padding.top + plotHeight / 2);
  ctx.rotate(-Math.PI / 2);
  ctx.textAlign = "center";
  ctx.fillText("Intensity (a.u.)", 0, 0);
  ctx.restore();
  ctx.fillText(`2${THETA} (${DEG})`, padding.left + plotWidth / 2, height - 10);
}

function renderPeakPills(peaks, selectedOrder) {
  if (!peaks.length) {
    outputs.peakPills.innerHTML =
      `<div class="peak-pill status">No valid Bragg reflections. Increase d or decrease ${LAMBDA}.</div>`;
    return;
  }

  outputs.peakPills.innerHTML = peaks
    .map(
      (peak) => `
        <button class="peak-pill ${peak.order === selectedOrder ? "active" : ""}" data-order="${peak.order}" type="button">
          n = ${peak.order}
          <span>2${THETA} ${formatAngle(peak.twoTheta, 2)}</span>
        </button>
      `,
    )
    .join("");
}

function makePoint(cx, cy, ux, uy, vx, vy, t, s) {
  return {
    x: cx + ux * t + vx * s,
    y: cy + uy * t + vy * s,
  };
}

function project(point, angle, distance) {
  return {
    x: point.x + Math.cos(angle) * distance,
    y: point.y - Math.sin(angle) * distance,
  };
}

function buildWavefronts(start, end, angle, spacing, count) {
  const frontAngle = angle + Math.PI / 2;
  const dx = Math.cos(angle);
  const dy = -Math.sin(angle);
  const lineDx = Math.cos(frontAngle) * 10;
  const lineDy = -Math.sin(frontAngle) * 10;
  const segments = [];

  for (let index = 1; index <= count; index += 1) {
    const point = {
      x: start.x + dx * spacing * index,
      y: start.y + dy * spacing * index,
    };
    const distanceToEnd = Math.hypot(end.x - point.x, end.y - point.y);
    if (distanceToEnd < 28) {
      continue;
    }

    segments.push(`
      <line x1="${point.x - lineDx}" y1="${point.y - lineDy}" x2="${point.x + lineDx}" y2="${point.y + lineDy}" stroke="rgba(205, 108, 47, 0.58)" stroke-width="2" stroke-linecap="round" />
    `);
  }

  return segments.join("");
}

function renderMaterial(state, selectedPeak, orientationFactor) {
  const width = 600;
  const height = 420;
  const sizeScale = mapRange(state.size, 10, 150, 0, 1);
  const crystalWidth = 250 + sizeScale * 180;
  const crystalHeight = 185 + sizeScale * 105;
  const crystalX = (width - crystalWidth) / 2;
  const crystalY = (height - crystalHeight) / 2 + 8;
  const centerX = width / 2;
  const centerY = height / 2 + 10;
  const planeAngle = degToRad(28 + state.tilt);
  const ux = Math.cos(planeAngle);
  const uy = -Math.sin(planeAngle);
  const vx = Math.sin(planeAngle);
  const vy = Math.cos(planeAngle);
  const planeSpacing = mapRange(state.spacing, 0.08, 0.4, 18, 72);
  const atomSpacing = planeSpacing * 0.88;
  const atomRadius = 3.8 + sizeScale * 2.4;
  const strainAmplitude = mapRange(state.strain, 0, 0.6, 0, 12);
  const halfRows = Math.ceil(crystalHeight / planeSpacing) + 3;
  const halfCols = Math.ceil(crystalWidth / atomSpacing) + 4;

  let planesMarkup = "";
  for (let row = -halfRows; row <= halfRows; row += 1) {
    const offset = row * planeSpacing;
    const lineA = makePoint(centerX, centerY, ux, uy, vx, vy, -crystalWidth, offset);
    const lineB = makePoint(centerX, centerY, ux, uy, vx, vy, crystalWidth, offset);
    const isHighlighted = row === 0 || row === 1;
    planesMarkup += `
      <line x1="${lineA.x}" y1="${lineA.y}" x2="${lineB.x}" y2="${lineB.y}" stroke="${isHighlighted ? "rgba(205, 108, 47, 0.9)" : "rgba(18, 38, 58, 0.14)"}" stroke-width="${isHighlighted ? 3.4 : 1.3}" stroke-linecap="round" />
    `;
  }

  let atomsMarkup = "";
  for (let row = -halfRows; row <= halfRows; row += 1) {
    for (let col = -halfCols; col <= halfCols; col += 1) {
      const tOffset = (col + (row % 2) * 0.15) * atomSpacing;
      const deterministicWarp =
        Math.sin(col * 0.72 + row * 0.44) * strainAmplitude +
        Math.cos(col * 0.33 - row * 0.58) * strainAmplitude * 0.3;
      const point = makePoint(centerX, centerY, ux, uy, vx, vy, tOffset, row * planeSpacing + deterministicWarp);

      if (
        point.x < crystalX + 8 ||
        point.x > crystalX + crystalWidth - 8 ||
        point.y < crystalY + 8 ||
        point.y > crystalY + crystalHeight - 8
      ) {
        continue;
      }

      const highlightAtom = Math.abs(row) <= 1;
      atomsMarkup += `
        <circle cx="${point.x}" cy="${point.y}" r="${highlightAtom ? atomRadius + 0.6 : atomRadius}" fill="${highlightAtom ? "rgba(13, 122, 127, 0.9)" : "rgba(18, 38, 58, 0.78)"}" fill-opacity="${highlightAtom ? 0.88 : 0.7}" />
      `;
    }
  }

  const referencePoint = makePoint(centerX, centerY, ux, uy, vx, vy, 10, planeSpacing * 0.5);
  const waveSpacing = mapRange(state.wavelength, 0.05, 0.22, 22, 54);
  let beamsMarkup = "";
  let labelsMarkup = "";
  let hardwareMarkup = "";

  if (selectedPeak) {
    const incomingAngle = planeAngle - selectedPeak.theta;
    const outgoingAngle = planeAngle + selectedPeak.theta;
    const source = project(referencePoint, incomingAngle + Math.PI, 170);
    const detector = project(referencePoint, outgoingAngle, 228);
    const incomingWaves = buildWavefronts(source, referencePoint, incomingAngle, waveSpacing, 6);
    const outgoingWaves = buildWavefronts(referencePoint, detector, outgoingAngle, waveSpacing, 6);
    const dA = makePoint(centerX, centerY, ux, uy, vx, vy, crystalWidth * 0.22, 0);
    const dB = makePoint(centerX, centerY, ux, uy, vx, vy, crystalWidth * 0.22, planeSpacing);
    const dMid = { x: (dA.x + dB.x) / 2, y: (dA.y + dB.y) / 2 };
    const sourceBody = {
      x: source.x - 40,
      y: source.y - 22,
      width: 58,
      height: 44,
    };
    const sourcePort = project(source, incomingAngle, 22);
    const detectorAngleDeg = radToDeg(outgoingAngle);
    const detectorBody = {
      x: detector.x - 17,
      y: detector.y - 20,
      width: 38,
      height: 40,
    };
    const detectorFaceX = detector.x - 5;
    const detectorFaceY = detector.y - 14;

    beamsMarkup = `
      <line x1="${source.x}" y1="${source.y}" x2="${referencePoint.x}" y2="${referencePoint.y}" stroke="#cd6c2f" stroke-width="4" stroke-linecap="round" />
      <line x1="${referencePoint.x}" y1="${referencePoint.y}" x2="${detector.x}" y2="${detector.y}" stroke="#cd6c2f" stroke-width="4" stroke-linecap="round" />
      ${incomingWaves}
      ${outgoingWaves}
      <line x1="${dA.x}" y1="${dA.y}" x2="${dB.x}" y2="${dB.y}" stroke="#0d7a7f" stroke-width="3" stroke-linecap="round" />
      <circle cx="${referencePoint.x}" cy="${referencePoint.y}" r="7" fill="#cd6c2f" />
      <circle cx="${referencePoint.x}" cy="${referencePoint.y}" r="14" fill="rgba(205, 108, 47, 0.12)" />
      <text x="${source.x + 12}" y="${source.y - 8}" fill="#cd6c2f" font-size="14" font-weight="700">incident beam</text>
      <text x="${detector.x - 90}" y="${detector.y - 8}" fill="#cd6c2f" font-size="14" font-weight="700">diffracted beam</text>
      <text x="${dMid.x + 10}" y="${dMid.y - 8}" fill="#0d7a7f" font-size="14" font-weight="700">d = ${formatNumber(state.spacing, 3)} nm</text>
    `;

    hardwareMarkup = `
      <g>
        <rect x="${sourceBody.x}" y="${sourceBody.y}" width="${sourceBody.width}" height="${sourceBody.height}" rx="12" ry="12" fill="rgba(18, 38, 58, 0.92)" />
        <rect x="${sourceBody.x + 7}" y="${sourceBody.y + 8}" width="26" height="28" rx="7" ry="7" fill="rgba(255, 255, 255, 0.14)" />
        <circle cx="${sourcePort.x}" cy="${sourcePort.y}" r="8" fill="rgba(205, 108, 47, 0.25)" />
        <circle cx="${sourcePort.x}" cy="${sourcePort.y}" r="4.2" fill="#cd6c2f" />
        <text x="${sourceBody.x - 4}" y="${sourceBody.y - 8}" fill="#12263a" font-size="14" font-weight="700">x-ray source</text>
      </g>
      <g transform="rotate(${detectorAngleDeg} ${detector.x} ${detector.y})">
        <rect x="${detectorBody.x}" y="${detectorBody.y}" width="${detectorBody.width}" height="${detectorBody.height}" rx="12" ry="12" fill="rgba(18, 38, 58, 0.94)" />
        <rect x="${detectorFaceX}" y="${detectorFaceY}" width="12" height="28" rx="4" ry="4" fill="rgba(245, 249, 250, 0.92)" />
        <rect x="${detectorFaceX + 2}" y="${detectorFaceY + 4}" width="8" height="20" rx="2.5" ry="2.5" fill="rgba(13, 122, 127, 0.30)" />
      </g>
      <text x="${detector.x - 22}" y="${detector.y + 34}" fill="#12263a" font-size="14" font-weight="700">detector</text>
      <text x="${detector.x - 10}" y="${detector.y + 50}" fill="#5d6b77" font-size="13">sensor</text>
    `;

    labelsMarkup = `
      <text x="${crystalX + 18}" y="${crystalY + 24}" fill="#12263a" font-size="14" font-weight="700">n = ${selectedPeak.order}</text>
      <text x="${crystalX + 18}" y="${crystalY + 46}" fill="#5d6b77" font-size="14">${THETA}_B = ${formatAngle(selectedPeak.thetaDeg, 2)}</text>
      <text x="${crystalX + 18}" y="${crystalY + 68}" fill="#5d6b77" font-size="14">${LAMBDA} = ${formatNumber(state.wavelength, 3)} nm</text>
      <text x="${crystalX + 18}" y="${crystalY + 90}" fill="#5d6b77" font-size="14">${PHI} = ${formatAngle(state.tilt, 0)}</text>
      <text x="${crystalX + 18}" y="${crystalY + crystalHeight + 28}" fill="#12263a" font-size="14">domain size L = ${formatNumber(state.size, 0)} nm</text>
    `;
  } else {
    labelsMarkup = `
      <text x="${crystalX + 18}" y="${crystalY + 24}" fill="#12263a" font-size="14" font-weight="700">No valid Bragg reflection for the selected n.</text>
      <text x="${crystalX + 18}" y="${crystalY + 46}" fill="#5d6b77" font-size="14">The condition n${LAMBDA} ${LEQ} 2d is not satisfied.</text>
      <text x="${crystalX + 18}" y="${crystalY + 68}" fill="#5d6b77" font-size="14">Try increasing d or lowering ${LAMBDA}.</text>
    `;
  }

  outputs.materialVisual.innerHTML = `
    <defs>
      <clipPath id="crystal-clip">
        <rect x="${crystalX}" y="${crystalY}" width="${crystalWidth}" height="${crystalHeight}" rx="28" ry="28"></rect>
      </clipPath>
      <linearGradient id="crystal-fill" x1="0%" x2="100%" y1="0%" y2="100%">
        <stop offset="0%" stop-color="rgba(255, 255, 255, 0.92)" />
        <stop offset="100%" stop-color="rgba(240, 233, 222, 0.85)" />
      </linearGradient>
    </defs>
    <rect x="${crystalX}" y="${crystalY}" width="${crystalWidth}" height="${crystalHeight}" rx="28" ry="28" fill="url(#crystal-fill)" stroke="rgba(18, 38, 58, 0.12)" />
    <g clip-path="url(#crystal-clip)">
      <rect x="${crystalX}" y="${crystalY}" width="${crystalWidth}" height="${crystalHeight}" fill="rgba(13, 122, 127, ${0.03 + orientationFactor * 0.05})"></rect>
      ${planesMarkup}
      ${atomsMarkup}
    </g>
    ${hardwareMarkup}
    ${beamsMarkup}
    ${labelsMarkup}
  `;
}

function updateSummary(state, computed) {
  const { peaks, selectedPeak, orientationFactor } = computed;
  outputs.visibleOrders.textContent = peaks.length ? peaks.map((peak) => peak.order).join(", ") : "none";
  outputs.orientationFactor.textContent = formatNumber(orientationFactor, 2);

  if (selectedPeak) {
    outputs.selectedAngle.textContent = formatAngle(selectedPeak.twoTheta);
    outputs.selectedWidth.textContent = formatAngle(selectedPeak.beta);
    outputs.spectrumCaption.textContent =
      `The highlighted peak sits at 2${THETA} = ${formatAngle(selectedPeak.twoTheta, 2)} with ${BETA} ${APPROX} ${formatAngle(selectedPeak.beta, 2)}. Smaller crystallites and larger strain broaden this peak noticeably.`;
    outputs.eqBragg.textContent =
      `${selectedPeak.order} x ${formatNumber(state.wavelength, 3)} nm = 2 x ${formatNumber(state.spacing, 3)} nm x sin(${formatAngle(selectedPeak.thetaDeg, 2)})`;
    outputs.eqPosition.textContent =
      `2${THETA}_${selectedPeak.order} = ${formatAngle(selectedPeak.twoTheta, 2)} for d = ${formatNumber(state.spacing, 3)} nm and ${LAMBDA} = ${formatNumber(state.wavelength, 3)} nm.`;
    outputs.eqWidth.textContent =
      `With L = ${formatNumber(state.size, 0)} nm and ${EPSILON} = ${formatNumber(state.strain, 2)}%, the combined width for n = ${selectedPeak.order} is ${BETA} = ${formatAngle(selectedPeak.beta, 2)}.`;
  } else {
    outputs.selectedAngle.textContent = "not allowed";
    outputs.selectedWidth.textContent = "not allowed";
    outputs.spectrumCaption.textContent =
      `The selected order is missing from the trace. Only orders with n${LAMBDA} ${LEQ} 2d can produce peaks in this simplified model.`;
    outputs.eqBragg.textContent =
      `${state.order} x ${formatNumber(state.wavelength, 3)} nm is larger than 2 x ${formatNumber(state.spacing, 3)} nm, so sin(${THETA}) would exceed 1.`;
    outputs.eqPosition.textContent =
      `2${THETA}_${state.order} is undefined because order n = ${state.order} is not physically allowed for the current d and ${LAMBDA} values.`;
    outputs.eqWidth.textContent =
      `Peak width ${BETA} is only computed for allowed reflections. Lower ${LAMBDA} or raise d to recover the selected order.`;
  }

  outputs.eqProfile.textContent =
    `${peaks.length} reflection${peaks.length === 1 ? "" : "s"} are summed as Gaussian peaks with ${SIGMA}_n = ${BETA}_n / 2.3548, scaled by a simple orientation factor T(${PHI}) = ${formatNumber(orientationFactor, 2)}.`;
}

function render(state) {
  updateControlLabels(state);
  const computed = computePeaks(state);
  const profile = generateProfile(computed.peaks);
  updateSummary(state, computed);
  renderPeakPills(computed.peaks, state.order);
  renderMaterial(state, computed.selectedPeak, computed.orientationFactor);
  drawSpectrum(profile, computed.peaks, computed.selectedPeak);
}

function syncSelectedOrder(order) {
  controls.order.value = String(order);
  render(getState());
}

Object.values(controls).forEach((control) => {
  control.addEventListener("input", () => {
    render(getState());
  });
});

document.querySelectorAll(".control-help").forEach((help) => {
  help.addEventListener("mouseenter", () => {
    showFloatingTooltip(help);
  });

  help.addEventListener("mouseleave", () => {
    hideFloatingTooltip(help);
  });

  help.addEventListener("focus", () => {
    showFloatingTooltip(help);
  });

  help.addEventListener("blur", () => {
    hideFloatingTooltip(help);
  });
});

outputs.peakPills.addEventListener("click", (event) => {
  const target = event.target.closest("[data-order]");
  if (!target) {
    return;
  }

  syncSelectedOrder(Number(target.getAttribute("data-order")));
});

window.addEventListener("resize", () => {
  positionFloatingTooltip();
  render(getState());
});

window.addEventListener(
  "scroll",
  () => {
    positionFloatingTooltip();
  },
  true,
);

render(getState());
